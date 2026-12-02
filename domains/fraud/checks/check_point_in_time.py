#!/usr/bin/env python3
"""Recalcula features de velocidad y de riesgo desde el log y las compara con el dataset.

check_leakage.py mira nombres. Este chequeo mira el cálculo: reconstruye cada feature
con lo que se sabía en el momento del evento y, cuando el dataset trae otro valor,
prueba qué error lo explica (incluye el evento actual, el día entero, eventos
posteriores, etiquetas que todavía no se conocían, o no respeta la demora).

Entradas, tres CSV:
  log       una fila por evento: id, fecha y hora, entidades, valores y fecha de etiqueta
            (vacía si no es fraude conocido). Tiene que incluir los eventos del dataset.
  dataset   una fila por evento scoreado: id y features. Puede ser una muestra; el log no,
            porque faltarían eventos en las ventanas.
  spec      una fila por feature, con estas columnas:
              feature   nombre de la columna en el dataset
              op        cnt, sum, avg, max, distinct, new, fraud_cnt o fraud_rate
              entidad   columna del log, o varias unidas con + (cuenta+dispositivo)
              ventana   <n>MIN, <n>H, <n>D, o NO para toda la historia
              valor     columna del log que se agrega (sum, avg, max, distinct)
              demora    igual que ventana; obligatoria en fraud_cnt y fraud_rate
              filtro    opcional, columna=valor: solo cuentan esos eventos
              vacio     opcional, valor que usa el dataset cuando no hay eventos

Uso:
  check_point_in_time.py --log log.csv --dataset dataset.csv --spec features.csv
  check_point_in_time.py --log log.csv --dataset muestra.csv --spec features.csv \\
      --log-from 2024-01-01 --tol 0.005

Definición (c = momento del evento, v = ventana, d = demora): entran los eventos de la
misma entidad en [c − d − v, c − d), y de sus etiquetas solo las conocidas antes de c.
Un evento justo en el borde inferior puede entrar o no: no es leakage. Una etiqueta con
fecha y sin hora se considera conocida al terminar ese día. new vale 1 si no hay ningún
evento anterior en la ventana. Sin eventos, cnt, sum, distinct y fraud_cnt valen 0 (o
vacío) y avg, max y fraud_rate quedan vacías, salvo que la spec diga otra cosa en vacio.

Chequeos (FAIL hace salir con 1):
  1. Todo evento del dataset está en el log.                                    FAIL
  2. Las features de etiquetas declaran su demora (0 es advertencia).           FAIL
  3. Hay filas con historia suficiente para recalcular cada feature: la ventana
     empieza después de --log-from (por defecto, el primer evento del log).     FAIL
  4. Ninguna diferencia se explica por uno de los errores que prueba.           FAIL
  5. Las diferencias sin explicación no superan --max-mismatch (por defecto, 0). FAIL
Avisa (WARN) si ninguna fila distingue el cálculo correcto del incorrecto: ahí el
resultado no prueba nada. Las columnas del dataset que no están en la spec no se miran.

Salida: 0 si todo pasa; 1 si algún chequeo falla. Solo biblioteca estándar.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, time, timedelta, timezone

NULLS = {"", "na", "nan", "null", "none"}
OPS = ("cnt", "sum", "avg", "max", "distinct", "new", "fraud_cnt", "fraud_rate")
LABEL_OPS = {"fraud_cnt", "fraud_rate"}
VALUE_OPS = {"sum", "avg", "max", "distinct"}
ZERO_OPS = {"cnt", "sum", "distinct", "fraud_cnt"}
SPAN = re.compile(r"(\d+)(MIN|H|D)")
UNITS = {"MIN": "minutes", "H": "hours", "D": "days"}
ZERO = timedelta(0)
TICK = timedelta(microseconds=1)
DAY = timedelta(days=1)


def is_null(text: str | None) -> bool:
    return text is None or text.strip().lower() in NULLS


def parse_moment(text: str) -> tuple[datetime, bool]:
    """Momento y si trae hora. Las fechas con zona horaria se llevan a UTC."""
    text = text.strip()
    moment = None
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        for fmt in ("%d/%m/%Y", "%d/%m/%Y %H:%M:%S"):
            try:
                moment = datetime.strptime(text, fmt)
                break
            except ValueError:
                continue
    if moment is None:
        raise SystemExit(f"fecha no reconocida: {text!r}")
    if moment.tzinfo is not None:
        moment = moment.astimezone(timezone.utc).replace(tzinfo=None)
    return moment, ":" in text


def parse_span(text: str, feature: str, col: str) -> timedelta:
    text = text.strip().upper()
    if text == "0":
        return ZERO
    m = SPAN.fullmatch(text)
    if not m:
        raise SystemExit(f"{feature}: {col} {text!r} no reconocida (usar <n>MIN, <n>H o <n>D)")
    return timedelta(**{UNITS[m[2]]: int(m[1])})


def to_number(text: str, where: str) -> float:
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        raise SystemExit(f"{where}: valor no numérico: {text!r}")
    return value


def read_csv(path: str) -> tuple[list[str], list[dict]]:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return list(reader.fieldnames or []), list(reader)


def need(columns: list[str], wanted, path: str) -> None:
    missing = sorted({c for c in wanted if c not in columns})
    if missing:
        raise SystemExit(f"columnas ausentes en {path}: {', '.join(missing)}")


class Feature:
    def __init__(self, row: dict):
        get = lambda k: (row.get(k) or "").strip()
        self.name, self.op = get("feature"), get("op").lower()
        if self.op not in OPS:
            raise SystemExit(f"{self.name}: op {self.op!r} no reconocida ({', '.join(OPS)})")
        self.entity = [c.strip() for c in get("entidad").split("+")]
        self.value = get("valor")
        if self.op in VALUE_OPS and not self.value:
            raise SystemExit(f"{self.name}: {self.op} necesita la columna valor")
        window = get("ventana").upper()
        self.window = None if window == "NO" else parse_span(window, self.name, "ventana")
        if self.window == ZERO:
            raise SystemExit(f"{self.name}: la ventana tiene que ser mayor que 0")
        self.delay_declared = bool(get("demora"))
        self.delay = parse_span(get("demora"), self.name, "demora") if self.delay_declared else ZERO
        self.filter = None
        if get("filtro"):
            col, sep, val = get("filtro").partition("=")
            if not sep:
                raise SystemExit(f"{self.name}: filtro tiene que ser columna=valor")
            self.filter = (col.strip(), val.strip())
        self.empty = to_number(get("vacio"), self.name) if get("vacio") else None

    def columns(self) -> list[str]:
        return self.entity + [c for c in (self.value, self.filter and self.filter[0]) if c]

    def key(self, ev: dict) -> tuple | None:
        parts = [ev["raw"][c] for c in self.entity]
        return None if any(is_null(p) for p in parts) else tuple(p.strip() for p in parts)

    def counts(self, ev: dict) -> bool:
        return self.filter is None or (ev["raw"][self.filter[0]] or "").strip() == self.filter[1]

    def aggregate(self, events: list[dict], cut: datetime | None) -> float | None:
        """Valor de la feature; cut=None usa todas las etiquetas que se conocen hoy."""
        if self.op == "new":
            return 0.0 if events else 1.0
        result = None
        if self.op == "cnt":
            result = float(len(events)) if events else None
        elif self.op in LABEL_OPS:
            if events:
                known = sum(1 for e in events if e["known"] and (cut is None or e["known"] < cut))
                result = known / len(events) if self.op == "fraud_rate" else float(known)
        else:
            raws = [e["raw"][self.value].strip() for e in events if not is_null(e["raw"][self.value])]
            if raws and self.op == "distinct":
                result = float(len(set(raws)))
            elif raws:
                nums = [to_number(r, f"log, columna {self.value}") for r in raws]
                result = {"sum": math.fsum, "max": max, "avg": lambda x: math.fsum(x) / len(x)}[self.op](nums)
        if result is None:
            if self.empty is not None:
                return self.empty
            return 0.0 if self.op in ZERO_OPS else None
        return result


class Index:
    """Eventos de cada entidad ordenados en el tiempo, para una feature."""

    def __init__(self, feature: Feature, log: list[dict]):
        self.f = feature
        self.events = defaultdict(list)
        for ev in log:   # el log ya viene ordenado
            key = feature.key(ev)
            if key is not None and feature.counts(ev):
                self.events[key].append(ev)
        self.times = {k: [e["t"] for e in evs] for k, evs in self.events.items()}

    def values(self, ev: dict) -> tuple[list, list[tuple[str, list]]]:
        """Valores correctos (uno por borde) y, por cada error conocido, los que daría."""
        f, cut, key = self.f, ev["t"], self.f.key(ev)
        if key is None:
            none = f.empty if f.empty is not None else (0.0 if f.op in ZERO_OPS else None)
            return [none], []
        events, times = self.events.get(key, []), self.times.get(key, [])

        def between(start, end, closed: bool = False) -> list[list[dict]]:
            hi = (bisect.bisect_right if closed else bisect.bisect_left)(times, end)
            if start is None:
                return [events[:hi]]
            los = {bisect.bisect_left(times, start), bisect.bisect_right(times, start)}
            return [events[lo:hi] for lo in sorted(los)]

        start = None if f.window is None else cut - f.delay - f.window
        near = None if f.window is None else cut - f.window
        end = cut - f.delay
        midnight = datetime.combine(cut.date(), time.min) + DAY
        good = between(start, end)
        own = [ev] if f.counts(ev) else []
        right = [f.aggregate(s, cut) for s in good]

        wrong = []
        if f.op in LABEL_OPS:
            wrong.append(("usa etiquetas que todavía no se conocían", [f.aggregate(s, None) for s in good]))
            if f.delay:
                late = between(near, cut)
                wrong.append(("no respeta la demora", [f.aggregate(s, cut) for s in late]))
                wrong.append(("no respeta la demora y usa etiquetas que todavía no se conocían",
                              [f.aggregate(s, None) for s in late]))
        with_own = [s + own for s in between(near, cut)]
        wrong.append(("incluye el evento actual", [f.aggregate(s, None) for s in with_own]))
        wrong.append(("incluye eventos del mismo instante",
                      [f.aggregate(s, None) for s in between(near, cut, closed=True)]))
        wrong.append(("incluye el día entero del evento", [f.aggregate(s, None) for s in between(near, midnight)]))
        wrong.append(("incluye eventos posteriores (toda la historia de la entidad)", [f.aggregate(events, None)]))
        return right, wrong


def same(a: float | None, b: float | None, tol: float) -> bool:
    if a is None or b is None:
        return a is b
    return math.isclose(a, b, rel_tol=1e-6, abs_tol=tol)


def check_feature(f: Feature, log: list[dict], rows: list[tuple[dict, dict]], log_from: datetime,
                  args, results: list[tuple[str, str]]) -> str:
    """Compara una feature y devuelve su línea de la tabla."""
    index = Index(f, log)
    evaluated = different = telling = 0
    causes, examples, unexplained, example = Counter(), {}, 0, ""
    for raw, ev in rows:
        if f.window is not None and ev["t"] - f.delay - f.window < log_from:
            continue
        evaluated += 1
        text = raw[f.name]
        got = None if is_null(text) else to_number(text, f"dataset, {f.name}")
        right, wrong = index.values(ev)
        if any(not same(w, r, args.tol) for _, ws in wrong for w in ws for r in right):
            telling += 1
        if any(same(got, r, args.tol) for r in right):
            continue
        if got is None and f.op in ZERO_OPS and 0.0 in right:
            continue
        different += 1
        detail = f"{args.id_col}={raw[args.id_col].strip()}: dataset {show(got)}, recalculado {show(right[0])}"
        cause = next((name for name, ws in wrong if any(same(got, w, args.tol) for w in ws)), None)
        if cause:
            causes[cause] += 1
            examples.setdefault(cause, detail)
        else:
            unexplained += 1
            example = example or detail

    if not evaluated:
        results.append(("FAIL", f"{f.name}: ninguna fila con historia suficiente en el log "
                                f"(empieza en {log_from:%Y-%m-%d}); no se pudo recalcular"))
    for cause, n in causes.most_common():
        results.append(("FAIL", f"{f.name}: {cause}, en {n} de {evaluated} filas (ej.: {examples[cause]})"))
    if unexplained:
        share = unexplained / evaluated
        results.append(("FAIL" if share > args.max_mismatch else "WARN",
                        f"{f.name}: {unexplained} de {evaluated} filas difieren ({share:.2%}) sin una causa "
                        f"conocida (ej.: {example})"))
    if evaluated and not different:
        if telling:
            results.append(("OK", f"{f.name}: coincide en {evaluated} filas"))
        else:
            results.append(("WARN", f"{f.name}: coincide, pero ninguna fila distingue el cálculo correcto del "
                                    f"incorrecto; usar una muestra con más historia o más fraudes"))
    return f"{f.name:<34}{evaluated:>10}{len(rows) - evaluated:>14}{different:>11}{telling:>12}"


def show(value: float | None) -> str:
    return "vacío" if value is None else f"{value:g}"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--log", required=True)
    p.add_argument("--dataset", required=True)
    p.add_argument("--spec", required=True)
    p.add_argument("--id-col", default="id")
    p.add_argument("--event-col", default="fecha_evento")
    p.add_argument("--label-col", default="fecha_etiqueta")
    p.add_argument("--log-from", help="Desde cuándo está completo el log (por defecto, su primer evento)")
    p.add_argument("--tol", type=float, default=1e-6,
                   help="Diferencia absoluta admitida; subirla solo si el dataset está redondeado")
    p.add_argument("--max-mismatch", type=float, default=0.0,
                   help="Proporción admitida de diferencias sin explicación; las explicadas siempre fallan")
    args = p.parse_args()

    cols, spec_rows = read_csv(args.spec)
    need(cols, ["feature", "op", "entidad", "ventana"], args.spec)
    features = [Feature(r) for r in spec_rows]
    if not features:
        raise SystemExit(f"{args.spec} no tiene features")

    log_cols, log_rows = read_csv(args.log)
    uses_labels = any(f.op in LABEL_OPS for f in features)
    need(log_cols, [args.id_col, args.event_col, *([args.label_col] if uses_labels else []),
                    *(c for f in features for c in f.columns())], args.log)
    data_cols, data_rows = read_csv(args.dataset)
    need(data_cols, [args.id_col, *(f.name for f in features)], args.dataset)
    if not log_rows or not data_rows:
        raise SystemExit("el log y el dataset tienen que tener filas")

    log, by_id, timed = [], {}, False
    for raw in log_rows:
        t, has_time = parse_moment(raw[args.event_col])
        timed = timed or has_time
        known = None
        if uses_labels and not is_null(raw[args.label_col]):
            known, label_timed = parse_moment(raw[args.label_col])
            if not label_timed:
                known += DAY - TICK
        ev = {"t": t, "known": known, "raw": raw}
        key = raw[args.id_col].strip()
        if key in by_id:
            raise SystemExit(f"{args.id_col} repetido en el log: {key}")
        by_id[key] = ev
        log.append(ev)
    log.sort(key=lambda e: e["t"])
    log_from = parse_moment(args.log_from)[0] if args.log_from else log[0]["t"]

    results: list[tuple[str, str]] = []
    rows = [(r, by_id[r[args.id_col].strip()]) for r in data_rows if r[args.id_col].strip() in by_id]
    lost = len(data_rows) - len(rows)
    results.append(("FAIL" if lost else "OK", f"eventos del dataset que no están en el log: {lost}"))
    if not timed:
        results.append(("WARN", "el log no tiene hora: los eventos del mismo día no cuentan como anteriores"))
    if any(f.window is None for f in features):
        results.append(("WARN", f"hay features con ventana NO: se recalculan con el log desde {log_from:%Y-%m-%d}; "
                                f"si la historia real es más larga, van a diferir"))

    print(f"{'feature':<34}{'evaluadas':>10}{'sin historia':>14}{'difieren':>11}{'distinguen':>12}")
    for f in features:
        if f.op in LABEL_OPS and not f.delay_declared:
            results.append(("FAIL", f"{f.name}: agrega etiquetas y no declara su demora"))
        elif f.op in LABEL_OPS and not f.delay:
            results.append(("WARN", f"{f.name}: demora 0; casi ningún fraude reciente se conoce y la tasa queda baja"))
        print(check_feature(f, log, rows, log_from, args, results))
    declared = {args.id_col, *(f.name for f in features)}
    print(f"\nColumnas del dataset sin recalcular (no están en la spec): "
          f"{sum(c not in declared for c in data_cols)}\n")

    for status, msg in results:
        print(f"{status:<5} {msg}")
    failed = any(s == "FAIL" for s, _ in results)
    print("\nVeredicto:", "❌ hay features que no se reproducen con lo que se sabía en el momento del evento" if failed
          else "✅ las features declaradas se reproducen con lo que se sabía en el momento del evento")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
