#!/usr/bin/env python3
"""Curva de llegada de etiquetas de fraude y madurez de las cohortes de entrenamiento.

En fraude casi todas las etiquetas llegan tarde. Este chequeo mide, por canal, qué
porcentaje del fraude que se termina conociendo ya se sabía a los d días del evento,
sugiere el horizonte del target y verifica que las cohortes del train estén maduras.

Entrada: un CSV con una fila por evento (o solo los positivos), con la fecha del
evento y la fecha en que llegó la etiqueta de fraude. Las filas sin fecha de etiqueta
son eventos no etiquetados como fraude.

Uso:
  label_maturity.py eventos.csv
  label_maturity.py eventos.csv --channel-col canal --min-maturity 0.95 \
      --extracted 2026-11-30 --train-until 2026-06-30

Curva: F(d) = positivos con demora <= d / positivos, calculada solo con eventos de
hasta --extracted menos --window días (cohortes viejas, que ya tuvieron tiempo de
madurar). F se mide contra lo conocido a --window días, que aproxima el fraude final.

Chequeos (FAIL hace salir con 1):
  1. Ninguna etiqueta tiene fecha anterior a la del evento.                    FAIL
  2. Hay positivos suficientes para la curva (al menos uno; menos de
     --min-positives es advertencia y el canal usa la curva total).            FAIL
  3. Con --train-until, cada cohorte mensual del train (eventos hasta esa fecha)
     tiene madurez F(edad) >= --min-maturity, con edad = --extracted − último
     evento de la cohorte.                                                     FAIL
Informa el horizonte sugerido: el menor día de la grilla con F(d) >= --min-maturity.
Es el --horizon-days de check_universe.py.

Salida: 0 si todo pasa; 1 si algún chequeo falla. Solo biblioteca estándar.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

NULLS = {"", "na", "nan", "null", "none"}
ALL = "(total)"


def parse_date(text: str) -> date:
    text = text.strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y%m%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise SystemExit(f"fecha no reconocida: {text!r}")


class Curve:
    """Función de distribución empírica de las demoras de etiqueta, en días."""

    def __init__(self, delays: list[int], window: int):
        self.delays = sorted(min(d, window) for d in delays)
        self.window = window

    def __len__(self) -> int:
        return len(self.delays)

    def at(self, days: int) -> float:
        if not self.delays:
            return 0.0
        if days >= self.window:
            return 1.0
        return bisect.bisect_right(self.delays, days) / len(self.delays)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("data")
    p.add_argument("--event-col", default="fecha_evento")
    p.add_argument("--label-col", default="fecha_etiqueta")
    p.add_argument("--channel-col", help="Canal o producto; la curva se mide por canal")
    p.add_argument("--days", default="7,15,30,45,60,90,120,180", help="Grilla de días de la curva")
    p.add_argument("--window", type=int, help="Días a los que se considera conocido el fraude final "
                                               "(por defecto, el máximo de --days)")
    p.add_argument("--extracted", help="Fecha de extracción de las etiquetas (por defecto, la última fecha de etiqueta)")
    p.add_argument("--min-maturity", type=float, default=0.95)
    p.add_argument("--min-positives", type=int, default=30, help="Mínimo de positivos para una curva por canal")
    p.add_argument("--train-until", help="Último día de eventos del train; activa el chequeo de cohortes")
    args = p.parse_args()

    grid = sorted({int(x) for x in args.days.split(",") if x.strip()})
    window = args.window or grid[-1]
    if not 0 < args.min_maturity <= 1:
        raise SystemExit("--min-maturity tiene que estar en (0, 1]")

    events = []   # (canal, fecha_evento, fecha_etiqueta | None)
    with open(args.data, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        needed = [args.event_col, args.label_col, args.channel_col]
        missing = [c for c in needed if c and c not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(f"columnas ausentes en {args.data}: {', '.join(missing)}")
        for row in reader:
            ev = parse_date(row[args.event_col])
            raw = row[args.label_col].strip()
            lab = None if raw.lower() in NULLS else parse_date(raw)
            ch = row[args.channel_col].strip() if args.channel_col else ALL
            events.append((ch or "(vacío)", ev, lab))

    if not events:
        print("no hay filas para evaluar", file=sys.stderr)
        return 1

    label_dates = [lab for _, _, lab in events if lab]
    extracted = parse_date(args.extracted) if args.extracted else (max(label_dates) if label_dates else None)
    results: list[tuple[str, str]] = []

    # 1. Etiquetas anteriores al evento
    before = [(ch, ev, lab) for ch, ev, lab in events if lab and lab < ev]
    ex = "; ".join(f"{ch} evento {ev} etiqueta {lab}" for ch, ev, lab in before[:3])
    results.append(("OK" if not before else "FAIL",
                    f"etiquetas con fecha anterior al evento: {len(before)}" + (f" (ej.: {ex})" if before else "")))

    if extracted is None:
        results.append(("FAIL", "no hay ninguna etiqueta de fraude: no se puede medir la curva"))
        return report(results)

    # 2. Curvas por canal, solo con cohortes viejas
    limit = extracted - timedelta(days=window)
    delays = defaultdict(list)
    for ch, ev, lab in events:
        if lab and lab >= ev and ev <= limit:
            delay = (lab - ev).days
            delays[ch].append(delay)
            if args.channel_col:
                delays[ALL].append(delay)
    curves = {ch: Curve(d, window) for ch, d in delays.items()}
    total = curves.get(ALL)
    if not total:
        results.append(("FAIL", f"no hay positivos con evento anterior a {limit} (extracción {extracted} "
                                f"− ventana {window} días): no se puede medir la curva"))
        return report(results)

    channels = sorted(ch for ch in curves if ch != ALL)
    print(f"Extracción de etiquetas: {extracted}. Curva con eventos hasta {limit} "
          f"(fraude final aproximado a {window} días).\n")
    head = f"{'canal':<16}{'positivos':>10}" + "".join(f"{str(d) + 'd':>7}" for d in grid) + f"{'horizonte':>11}"
    print(head)
    horizons = {}
    for ch in [ALL, *channels]:
        c = curves[ch]
        h = next((d for d in grid if c.at(d) >= args.min_maturity), None)
        horizons[ch] = h
        cells = "".join(f"{c.at(d):>7.0%}" for d in grid)
        print(f"{ch:<16}{len(c):>10}{cells}{(str(h) + 'd') if h else '> ' + str(grid[-1]) + 'd':>11}")
    print()

    for ch in channels:
        if len(curves[ch]) < args.min_positives:
            results.append(("WARN", f"canal {ch}: {len(curves[ch])} positivos para la curva "
                                    f"(mínimo {args.min_positives}); se usa la curva total"))
    h = horizons[ALL]
    if h:
        results.append(("OK", f"horizonte sugerido con madurez {args.min_maturity:.0%}: {h} días "
                              f"(--horizon-days de check_universe.py)"))
    else:
        results.append(("WARN", f"la curva no llega a {args.min_maturity:.0%} dentro de {grid[-1]} días: "
                                f"ampliar --days y --window"))

    # 3. Madurez de las cohortes del train
    if args.train_until:
        until = parse_date(args.train_until)
        last = {}  # (canal, cohorte) -> último evento
        for ch, ev, _ in events:
            if ev <= until:
                key = (ch, ev.strftime("%Y-%m"))
                last[key] = max(last.get(key, ev), ev)
        if not last:
            results.append(("FAIL", f"no hay eventos hasta --train-until {until}"))
        print(f"{'canal':<16}{'cohorte':>9}{'último evento':>15}{'edad':>7}{'madurez':>9}")
        for (ch, cohort), ev in sorted(last.items()):
            curve = curves.get(ch)
            if curve is None or len(curve) < args.min_positives:
                curve = total
            age = (extracted - ev).days
            m = curve.at(age)
            print(f"{ch:<16}{cohort:>9}{str(ev):>15}{age:>7}{m:>9.0%}")
            if m < args.min_maturity:
                results.append(("FAIL", f"cohorte {cohort} ({ch}): madurez {m:.0%} < {args.min_maturity:.0%} "
                                        f"(edad {age} días a la extracción)"))
        print()

    return report(results)


def report(results: list[tuple[str, str]]) -> int:
    for status, msg in results:
        print(f"{status:<5} {msg}")
    failed = any(s == "FAIL" for s, _ in results)
    print("\nVeredicto:", "❌ etiquetas inmaduras o inconsistentes" if failed
          else "✅ curva de llegada medida y cohortes de train maduras")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
