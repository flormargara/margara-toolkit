#!/usr/bin/env python3
"""Métricas de un modelo de fraude en su punto de operación, por período.

Fija un umbral y mide con él cada período, como en producción: el umbral no se
recalcula con los datos que se evalúan.

Entrada: un CSV con una fila por evento scoreado: fecha, score (más alto = más
riesgo) y target (1 fraude, 0 legítimo, vacío = indeterminado o inmaduro). Los
indeterminados cuentan como alertas y volumen, no para recall, precisión ni FPR.

Uso:
  fraud_metrics.py val.csv --alert-rate 0.001 --reference test.csv --amount-col monto
  fraud_metrics.py val.csv --fpr 0.005 --reference test.csv --period week
  fraud_metrics.py val.csv --threshold 0.83 --review-capacity 200 --top-k 100 \
      --entity-col id_tarjeta --amount-col monto --review-cost 2 --fp-cost 5
  fraud_metrics.py val.csv --score-col regla_vigente --threshold 1    (reglas, flag 0/1)

Umbral (se alerta si score >= umbral), una de tres formas:
  --threshold    fijo.
  --alert-rate   el menor umbral que alerta a lo sumo esa proporción de --reference.
  --fpr          el menor umbral con a lo sumo ese FPR en --reference.
Los empates no se parten: si un grupo de scores iguales no entra entero, queda afuera.
Sin --reference, el umbral sale de los mismos datos y el resultado es optimista (WARN).

Chequeos (FAIL hace salir con 1):
  1. Toda fila tiene score.                                                   FAIL
  2. Hay fraudes y legítimos etiquetados, y el umbral genera alguna alerta.   FAIL
  3. Con --review-capacity, las alertas por día de cada período no la superan
     (promedio de los días con eventos; el pico se informa).                  FAIL
  4. Con --max-fpr (por defecto, --fpr más 25%), ningún período lo supera.    FAIL

Costo (con --review-cost, --fp-cost o --loss-rate; pide --amount-col):
  alertas × review-cost + FP × fp-cost + monto de fraude no alertado × loss-rate.
  El ahorro compara contra no alertar nada. Supone que toda alerta de fraude evita
  la pérdida completa.

Salida: 0 si todo pasa; 1 si algún chequeo falla. Solo biblioteca estándar.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from collections import Counter, defaultdict
from datetime import date, datetime
from itertools import groupby

NULLS = {"", "na", "nan", "null", "none"}


def parse_date(text: str) -> date:
    text = text.strip()
    try:
        return datetime.fromisoformat(text).date()
    except ValueError:
        pass
    for fmt in ("%Y%m%d", "%d/%m/%Y", "%d/%m/%Y %H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise SystemExit(f"fecha no reconocida: {text!r}")


def number(text: str, col: str, line: int) -> float | None:
    text = text.strip()
    if text.lower() in NULLS:
        return None
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        raise SystemExit(f"línea {line}: valor no numérico en {col}: {text!r}")
    return value


def load(path: str, args, full: bool) -> tuple[list[dict], int]:
    """Filas con score y cantidad de filas sin score. full=False lee solo score y target."""
    needed = [args.score_col, args.target_col]
    if full:
        needed += [c for c in (args.date_col, args.amount_col, args.entity_col) if c]
    rows, unscored = [], 0
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in needed if c not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(f"columnas ausentes en {path}: {', '.join(missing)}")
        for i, raw in enumerate(reader, start=2):
            score = number(raw[args.score_col], args.score_col, i)
            if score is None:
                unscored += 1
                continue
            y = number(raw[args.target_col], args.target_col, i)
            if y not in (None, 0, 1):
                raise SystemExit(f"línea {i}: el target tiene que ser 0, 1 o vacío: {raw[args.target_col]!r}")
            row = {"score": score, "y": y}
            if full:
                row["day"] = parse_date(raw[args.date_col])
                if args.amount_col:
                    row["amount"] = number(raw[args.amount_col], args.amount_col, i)
                    if y == 1 and (row["amount"] is None or row["amount"] < 0):
                        raise SystemExit(f"línea {i}: fraude con monto vacío o negativo")
                row["entity"] = raw[args.entity_col].strip() if args.entity_col else str(i)
                if args.entity_col and row["entity"].lower() in NULLS:
                    raise SystemExit(f"línea {i}: {args.entity_col} vacío")
            rows.append(row)
    return rows, unscored


def derive_threshold(scores: list[float], rate: float) -> float:
    """Menor umbral con a lo sumo rate de los scores por encima o iguales; inf si ninguno entra."""
    allowed = math.floor(rate * len(scores) + 1e-9)
    threshold, taken = math.inf, 0
    for score, n in sorted(Counter(scores).items(), reverse=True):
        taken += n
        if taken > allowed:
            break
        threshold = score
    return threshold


def average_precision(rows: list[dict]) -> float:
    """PR-AUC como precisión promedio, con los empates en un solo escalón."""
    ranked = sorted((r for r in rows if r["y"] is not None), key=lambda r: -r["score"])
    pos = sum(r["y"] for r in ranked)
    tp = seen = total = 0
    for _, group in groupby(ranked, key=lambda r: r["score"]):
        ys = [r["y"] for r in group]
        tp += sum(ys)
        seen += len(ys)
        total += sum(ys) / pos * tp / seen
    return total


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    center = (k + z * z / 2) / (n + z * z)
    half = z / (n + z * z) * math.sqrt(k * (n - k) / n + z * z / 4)
    return max(0.0, center - half), min(1.0, center + half)


def top_k_precision(rows: list[dict], k: int) -> float:
    """Precisión diaria en las k entidades de mayor score, promediada entre días.

    En un empate en el corte se usa la precisión esperada de elegir al azar.
    """
    days: dict[date, dict[str, list[float]]] = defaultdict(dict)
    for r in rows:
        if r["y"] is None:
            continue
        ent = days[r["day"]].setdefault(r["entity"], [r["score"], 0])
        ent[0] = max(ent[0], r["score"])
        ent[1] = max(ent[1], r["y"])
    if not days:
        return math.nan
    out = []
    for entities in days.values():
        size = left = min(k, len(entities))
        hits = 0.0
        for _, group in groupby(sorted(entities.values(), key=lambda e: -e[0]), key=lambda e: e[0]):
            ys = [y for _, y in group]
            take = min(left, len(ys))
            hits += sum(ys) * take / len(ys)
            left -= take
            if not left:
                break
        out.append(hits / size)
    return sum(out) / len(out)


def ratio(a: float, b: float) -> float:
    return a / b if b else math.nan


def measure(rows: list[dict], threshold: float, args) -> dict:
    alerts = [r for r in rows if r["score"] >= threshold]
    pos = sum(r["y"] == 1 for r in rows)
    neg = sum(r["y"] == 0 for r in rows)
    tp = sum(r["y"] == 1 for r in alerts)
    fp = sum(r["y"] == 0 for r in alerts)
    per_day = Counter(r["day"] for r in alerts)
    m = {"n": len(rows), "pos": pos, "tp": tp, "alerts": len(alerts), "rate": ratio(len(alerts), len(rows)),
         "recall": ratio(tp, pos), "precision": ratio(tp, tp + fp), "fp_per_fraud": ratio(fp, tp),
         "fpr": ratio(fp, neg), "daily": len(alerts) / len({r["day"] for r in rows}),
         "peak": max(per_day.values(), default=0)}
    if args.amount_col:
        total = sum(r["amount"] for r in rows if r["y"] == 1)
        caught = sum(r["amount"] for r in alerts if r["y"] == 1)
        m["amount"] = ratio(caught, total)
        m["cost"] = (len(alerts) * (args.review_cost or 0) + fp * (args.fp_cost or 0)
                     + (total - caught) * args.loss)
        m["saving"] = 1 - ratio(m["cost"], total * args.loss)
    if args.top_k:
        m["top_k"] = top_k_precision(rows, args.top_k)
    return m


def period_of(day: date, kind: str) -> str:
    if kind == "day":
        return day.isoformat()
    if kind == "week":
        iso = day.isocalendar()
        return f"{iso[0]}-S{iso[1]:02d}"
    return day.strftime("%Y-%m")


def fmt(value: float, spec: str) -> str:
    return "—" if math.isnan(value) else format(value, spec)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("data")
    point = p.add_mutually_exclusive_group(required=True)
    point.add_argument("--threshold", type=float)
    point.add_argument("--alert-rate", type=float)
    point.add_argument("--fpr", type=float)
    p.add_argument("--reference", help="CSV del que sale el umbral (por ejemplo, el test de selección)")
    p.add_argument("--date-col", default="fecha_evento")
    p.add_argument("--score-col", default="score")
    p.add_argument("--target-col", default="target")
    p.add_argument("--amount-col", help="Monto del evento; activa el monto detectado")
    p.add_argument("--entity-col", help="Entidad que revisa el analista (tarjeta, cuenta) para --top-k")
    p.add_argument("--period", choices=["day", "week", "month"], default="month")
    p.add_argument("--top-k", type=int, help="Precisión diaria en las k entidades de mayor score")
    p.add_argument("--review-capacity", type=float, help="Alertas por día que se pueden revisar")
    p.add_argument("--max-fpr", type=float)
    p.add_argument("--review-cost", type=float, help="Costo de revisar una alerta")
    p.add_argument("--fp-cost", type=float, help="Costo de molestar a un cliente bueno")
    p.add_argument("--loss-rate", type=float, help="Parte del monto que se pierde en un fraude (por defecto, 1)")
    args = p.parse_args()

    for name in ("alert_rate", "fpr", "max_fpr"):
        value = getattr(args, name)
        if value is not None and not 0 < value < 1:
            p.error(f"--{name.replace('_', '-')} tiene que estar en (0, 1)")
    if args.top_k is not None and args.top_k < 1:
        p.error("--top-k tiene que ser al menos 1")
    if args.reference and args.threshold is not None:
        p.error("--reference no se usa con --threshold")
    with_cost = any(c is not None for c in (args.review_cost, args.fp_cost, args.loss_rate))
    if with_cost and not args.amount_col:
        p.error("el costo necesita --amount-col")
    args.loss = 1.0 if args.loss_rate is None else args.loss_rate
    max_fpr = args.max_fpr if args.max_fpr is not None else (args.fpr * 1.25 if args.fpr else None)

    rows, unscored = load(args.data, args, full=True)
    results: list[tuple[str, str]] = [
        ("FAIL" if unscored else "OK", f"filas sin score en {args.data}: {unscored}")]
    if not any(r["y"] == 1 for r in rows) or not any(r["y"] == 0 for r in rows):
        results.append(("FAIL", "hacen falta fraudes y legítimos etiquetados para medir"))
        return report(results)

    if args.threshold is not None:
        threshold, origin = args.threshold, "fijo"
    else:
        ref = rows
        if args.reference:
            ref, ref_unscored = load(args.reference, args, full=False)
            if ref_unscored:
                results.append(("FAIL", f"filas sin score en {args.reference}: {ref_unscored}"))
        else:
            results.append(("WARN", "umbral elegido con los mismos datos que se evalúan: resultado optimista; "
                                    "usar --reference"))
        if args.fpr:
            base, goal, origin = [r["score"] for r in ref if r["y"] == 0], args.fpr, f"FPR {args.fpr:.3%}"
        else:
            base, goal, origin = [r["score"] for r in ref], args.alert_rate, f"tasa de alertas {args.alert_rate:.3%}"
        threshold = derive_threshold(base, goal)
        origin += f" en {args.reference or args.data}"
        if math.isinf(threshold):
            results.append(("FAIL", f"ningún umbral cumple {origin}: pocas filas o demasiados scores empatados"))
            return report(results)

    total = measure(rows, threshold, args)
    print(f"Umbral: {threshold:.6g} ({origin})\n")
    by_period = defaultdict(list)
    for r in rows:
        by_period[period_of(r["day"], args.period)].append(r)
    table = [(name, measure(group, threshold, args)) for name, group in sorted(by_period.items())]

    cols = [("eventos", "n", "d"), ("fraudes", "pos", "d"), ("alertas", "alerts", "d"), ("% alert.", "rate", ".3%"),
            ("alert/día", "daily", ".1f"), ("pico", "peak", "d"), ("recall", "recall", ".1%"),
            ("precis.", "precision", ".1%"), ("FP/fraude", "fp_per_fraud", ".1f"), ("FPR", "fpr", ".3%")]
    if args.amount_col:
        cols.append(("% monto", "amount", ".1%"))
    if args.top_k:
        cols.append((f"prec@{args.top_k}", "top_k", ".1%"))
    if with_cost:
        cols += [("costo", "cost", ".0f"), ("ahorro", "saving", ".1%")]
    print(f"{'período':<12}" + "".join(f"{title:>11}" for title, _, _ in cols))
    for name, m in [*table, ("(total)", total)]:
        print(f"{name:<12}" + "".join(f"{fmt(m[key], spec):>11}" for _, key, spec in cols))

    lo, hi = wilson(total["tp"], total["pos"])
    pending = sum(r["y"] is None for r in rows)
    print(f"\nRecall total {total['recall']:.1%}, IC 95% [{lo:.1%}, {hi:.1%}] con {total['pos']} fraudes "
          f"(supone fraudes independientes: con campañas, el intervalo real es más ancho)")
    print(f"PR-AUC {average_precision(rows):.4f} (tasa de fraude {total['pos'] / (len(rows) - pending):.3%})\n")

    if pending:
        results.append(("WARN", f"{pending} filas sin target: cuentan como volumen y alertas, "
                                f"no para recall, precisión ni FPR"))
    results.append(("OK" if total["alerts"] else "FAIL", f"alertas con el umbral: {total['alerts']}"))
    empty = [name for name, m in table if not m["pos"]]
    if empty:
        results.append(("WARN", f"períodos sin fraudes etiquetados, sin recall: {', '.join(empty)}"))
    if args.review_capacity is not None:
        over = [f"{name} ({m['daily']:.1f})" for name, m in table if m["daily"] > args.review_capacity]
        results.append(("FAIL" if over else "OK",
                        f"alertas por día contra la capacidad de {args.review_capacity:g}"
                        + (f": superada en {', '.join(over)}" if over else "")))
        if not over and total["peak"] > args.review_capacity:
            results.append(("WARN", f"el día pico tiene {total['peak']} alertas, más que la capacidad"))
    if max_fpr is not None:
        over = [f"{name} ({m['fpr']:.3%})" for name, m in table if m["fpr"] > max_fpr]
        results.append(("FAIL" if over else "OK",
                        f"FPR por período contra el máximo de {max_fpr:.3%}"
                        + (f": superado en {', '.join(over)}" if over else "")))
    return report(results)


def report(results: list[tuple[str, str]]) -> int:
    for status, msg in results:
        print(f"{status:<5} {msg}")
    failed = any(s == "FAIL" for s, _ in results)
    print("\nVeredicto:", "❌ el punto de operación no se puede medir o no cumple los límites" if failed
          else "✅ punto de operación medido y dentro de los límites pedidos")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
