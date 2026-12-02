#!/usr/bin/env python3
"""Verifica el registro de una exploración: casos que se bloquearían y se dejan pasar al azar.

La exploración sirve para conocer el resultado de lo que el sistema bloquea, ponderando
cada caso que pasó por 1/propensión. Eso solo vale si la propensión registrada es la que
se usó de verdad. Este chequeo lo contrasta con lo que pasó y controla los topes.

Entrada: un CSV con una fila por decisión, también las bloqueadas:
  fecha       día de la decisión
  score       score del modelo
  bloquearia  1 si la política (modelo y reglas) bloquearía el evento; 0 si no
  paso        1 si el evento finalmente pasó; 0 si se bloqueó
  propension  probabilidad de pasar que se usó en el sorteo: 1 si la política no lo
              bloquea, entre 0 y 1 si lo bloquearía
  monto       monto del evento

Un evento explorado es uno con bloquearia = 1 y paso = 1.

Uso:
  check_exploration.py decisiones.csv --max-amount 50000
  check_exploration.py decisiones.csv --max-amount 50000 --max-daily-count 30 \\
      --max-daily-amount 400000 --excluded-col regla_dura --band-col banda

Chequeos (FAIL hace salir con 1):
  1. Toda fila tiene score, bloquearia, paso, propensión y monto.                FAIL
  2. La propensión está entre 0 y 1 y es coherente: lo que la política no bloquea
     pasa con propensión 1; nada pasa con propensión 0 ni se bloquea con 1.      FAIL
  3. Todo lo bloqueable tiene propensión mayor que 0, salvo lo que supera
     --max-amount o está marcado en --excluded-col (por ejemplo, reglas duras
     que nunca se exploran). Esa zona queda sin medir y se informa.              FAIL
  4. Ningún evento explorado supera --max-amount, y ningún día supera
     --max-daily-count ni --max-daily-amount.                                    FAIL
  5. La proporción que pasó coincide con la propensión registrada, en total, por
     banda de score y por mitad de monto. Falla si una diferencia así tiene
     probabilidad menor que --alpha de ser azar (cota de Hoeffding).             FAIL
Avisa (WARN) si hay menos de --min-explored casos explorados o si un solo caso pesa más
del 10% del total ponderado.

Salida: 0 si todo pasa; 1 si algún chequeo falla. Solo biblioteca estándar.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from collections import defaultdict
from datetime import date, datetime

NULLS = {"", "na", "nan", "null", "none"}


def parse_date(text: str) -> date:
    text = text.strip()
    try:
        return datetime.fromisoformat(text).date()
    except ValueError:
        pass
    for fmt in ("%d/%m/%Y", "%d/%m/%Y %H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise SystemExit(f"fecha no reconocida: {text!r}")


def number(text: str | None, col: str, line: int) -> float | None:
    text = (text or "").strip()
    if text.lower() in NULLS:
        return None
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        raise SystemExit(f"línea {line}: valor no numérico en {col}: {text!r}")
    return value


def chance(passed: int, probs: list[float]) -> float:
    """Cota de la probabilidad de una diferencia así o mayor, si las propensiones son ciertas.

    Hoeffding (1963): P(media >= x) <= exp(-n KL(x || p)), también con probabilidades
    distintas entre casos, con p el promedio. Vale para las dos colas.
    """
    n = len(probs)
    p, x = math.fsum(probs) / n, passed / n
    kl = 0.0
    if x > 0:
        kl += x * math.log(x / p)
    if x < 1:
        kl += (1 - x) * math.log((1 - x) / (1 - p))
    return min(1.0, 2 * math.exp(-n * max(kl, 0.0)))


def score_bands(rows: list[dict], bands: int) -> list[tuple[str, list[dict]]]:
    """Bandas de tamaño parecido, sin partir scores iguales."""
    ranked = sorted(rows, key=lambda r: r["score"])
    groups = defaultdict(list)
    first = {}
    for i, r in enumerate(ranked):
        first.setdefault(r["score"], i)
        groups[first[r["score"]] * bands // len(ranked)].append(r)
    return [(f"score {g[0]['score']:g} a {g[-1]['score']:g}", g) for _, g in sorted(groups.items())]


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("data")
    p.add_argument("--date-col", default="fecha")
    p.add_argument("--score-col", default="score")
    p.add_argument("--policy-col", default="bloquearia")
    p.add_argument("--passed-col", default="paso")
    p.add_argument("--propensity-col", default="propension")
    p.add_argument("--amount-col", default="monto")
    p.add_argument("--excluded-col", help="Columna 0/1: 1 = nunca se explora (reglas duras, tope diario agotado)")
    p.add_argument("--band-col", help="Banda de score; sin ella se arman --bands de tamaño parecido")
    p.add_argument("--bands", type=int, default=5)
    p.add_argument("--max-amount", type=float, required=True, help="Tope de monto por evento explorado")
    p.add_argument("--max-daily-count", type=int, help="Tope de eventos explorados por día")
    p.add_argument("--max-daily-amount", type=float, help="Tope de monto explorado por día")
    p.add_argument("--alpha", type=float, default=0.001)
    p.add_argument("--min-explored", type=int, default=100)
    args = p.parse_args()
    if args.bands < 1 or not 0 < args.alpha < 1:
        raise SystemExit("--bands tiene que ser al menos 1 y --alpha estar entre 0 y 1")

    fields = {"score": args.score_col, "policy": args.policy_col, "passed": args.passed_col,
              "p": args.propensity_col, "amount": args.amount_col}
    rows, missing_values, total = [], defaultdict(int), 0
    with open(args.data, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        needed = [args.date_col, *fields.values(), args.excluded_col, args.band_col]
        missing = [c for c in needed if c and c not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(f"columnas ausentes en {args.data}: {', '.join(missing)}")
        for i, raw in enumerate(reader, start=2):
            total += 1
            row = {k: number(raw[c], c, i) for k, c in fields.items()}
            for k in ("policy", "passed"):
                if row[k] not in (None, 0, 1):
                    raise SystemExit(f"línea {i}: {fields[k]} tiene que ser 0 o 1: {raw[fields[k]]!r}")
            empty = [k for k, v in row.items() if v is None]
            for k in empty:
                missing_values[fields[k]] += 1
            if empty:
                continue
            row["line"] = i
            row["day"] = parse_date(raw[args.date_col])
            excluded = number(raw[args.excluded_col], args.excluded_col, i) if args.excluded_col else 0
            if excluded not in (None, 0, 1):
                raise SystemExit(f"línea {i}: {args.excluded_col} tiene que ser 0 o 1")
            row["excluded"] = excluded == 1
            row["band"] = (raw[args.band_col] or "").strip() or "(vacía)" if args.band_col else None
            rows.append(row)
    if not total:
        print("no hay filas para evaluar", file=sys.stderr)
        return 1

    results: list[tuple[str, str]] = []

    def flag(bad: list[dict], msg: str) -> None:
        where = f" (ej.: línea {', '.join(str(r['line']) for r in bad[:3])})" if bad else ""
        results.append(("FAIL" if bad else "OK", f"{msg}: {len(bad)}{where}"))

    # 1. Registro completo
    if missing_values:
        detail = ", ".join(f"{c} {n}" for c, n in missing_values.items())
        results.append(("FAIL", f"decisiones con datos vacíos: {total - len(rows)} de {total} ({detail})"))
    else:
        results.append(("OK", f"las {total} decisiones tienen score, política, resultado, propensión y monto"))

    # 2. Coherencia
    flag([r for r in rows if not 0 <= r["p"] <= 1], "propensión fuera de [0, 1]")
    flag([r for r in rows if not r["policy"] and (r["p"] != 1 or not r["passed"])],
         "eventos que la política no bloquea y que no pasaron o no tienen propensión 1")
    flag([r for r in rows if r["policy"] and ((r["passed"] and r["p"] == 0) or (not r["passed"] and r["p"] == 1))],
         "eventos con un resultado imposible según su propensión")

    # 3. Cobertura de lo bloqueable
    blockable = [r for r in rows if r["policy"]]
    zero = [r for r in blockable if r["p"] == 0]
    flag([r for r in zero if not r["excluded"] and r["amount"] <= args.max_amount],
         "bloqueables con propensión 0 sin exclusión ni monto sobre el tope")
    explored = [r for r in blockable if r["passed"]]

    # 4. Topes
    flag([r for r in explored if r["amount"] > args.max_amount],
         f"eventos explorados con monto mayor que {args.max_amount:g}")
    per_day = defaultdict(lambda: [0, 0.0])
    for r in explored:
        per_day[r["day"]][0] += 1
        per_day[r["day"]][1] += r["amount"]
    for k, cap, what in ((0, args.max_daily_count, "eventos explorados"), (1, args.max_daily_amount, "monto explorado")):
        if cap is None:
            continue
        day, worst = max(((d, v[k]) for d, v in per_day.items()), key=lambda x: x[1], default=(None, 0))
        over = sum(v[k] > cap for v in per_day.values())
        results.append(("FAIL" if over else "OK",
                        f"{what} por día: máximo {worst:g}" + (f" el {day}" if day else "")
                        + f", tope {cap:g}" + (f"; {over} días lo superan" if over else "")))

    # 5. El sorteo coincide con la propensión
    drawn = [r for r in blockable if 0 < r["p"] < 1]
    if not drawn:
        results.append(("FAIL", "no hay eventos bloqueables con propensión entre 0 y 1: no hubo exploración"))
    else:
        if args.band_col:
            by_band = defaultdict(list)
            for r in drawn:
                by_band[r["band"]].append(r)
            bands = [(f"banda {b}", g) for b, g in sorted(by_band.items())]
        else:
            bands = score_bands(drawn, args.bands)
        middle = sorted(r["amount"] for r in drawn)[(len(drawn) - 1) // 2]
        halves = [(f"monto hasta {middle:g}", [r for r in drawn if r["amount"] <= middle]),
                  (f"monto mayor que {middle:g}", [r for r in drawn if r["amount"] > middle])]
        print(f"{'grupo':<34}{'sorteados':>10}{'pasaron':>9}{'esperados':>11}{'azar':>9}")
        bad = 0
        for name, group in [("total", drawn), *bands, *halves]:
            if not group:
                continue
            passed, probs = int(sum(r["passed"] for r in group)), [r["p"] for r in group]
            c = chance(passed, probs)
            print(f"{name:<34}{len(group):>10}{passed:>9}{math.fsum(probs):>11.1f}{c:>9.2g}")
            if c < args.alpha:
                bad += 1
                results.append(("FAIL", f"{name}: pasaron {passed} y la propensión registrada da "
                                        f"{math.fsum(probs):.1f}; no se explica por azar"))
        print()
        if not bad:
            results.append(("OK", "lo que pasó coincide con la propensión registrada en todos los grupos"))

    weights = [1 / r["p"] for r in explored if r["p"] > 0]
    if weights:
        effective = sum(weights) ** 2 / sum(w * w for w in weights)
        print(f"Explorados: {len(explored)} de {len(blockable)} bloqueables, monto {sum(r['amount'] for r in explored):g}. "
              f"Tamaño efectivo al ponderar: {effective:.0f}.")
        if max(weights) / sum(weights) > 0.10:
            results.append(("WARN", f"un solo caso pesa {max(weights) / sum(weights):.0%} del total ponderado: "
                                    f"la estimación es muy inestable"))
    if zero:
        print(f"Sin medir (propensión 0): {len(zero)} de {len(blockable)} bloqueables, "
              f"monto {sum(r['amount'] for r in zero):g}. Las estimaciones no cubren esa zona.")
    if len(explored) < args.min_explored:
        results.append(("WARN", f"{len(explored)} casos explorados (mínimo sugerido {args.min_explored}): "
                                f"alcanza para auditar el registro, no para estimar con precisión"))
    print()

    for status, msg in results:
        print(f"{status:<5} {msg}")
    failed = any(s == "FAIL" for s, _ in results)
    print("\nVeredicto:", "❌ el registro de la exploración no sirve para evaluar o no respeta los topes" if failed
          else "✅ exploración registrada, dentro de los topes y coherente con su propensión")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
