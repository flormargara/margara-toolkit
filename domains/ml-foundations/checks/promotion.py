#!/usr/bin/env python3
"""Regla de promoción: champion, recalibrado o challenger.

Compara los candidatos sobre la misma cohorte madura que ninguno usó para entrenar
(ver knowledge/06-monitoreo.md, "Promoción") y aplica la regla:

  1. El challenger gana si su métrica principal (--metric) supera a la del champion por
     al menos --min-margin, o si el intervalo bootstrap pareado de la diferencia excluye
     el cero (con --require both, hacen falta las dos cosas), y además su error de
     calibración no es peor que el del champion en más de --cal-tolerance. Con
     --secondary-tolerance, la métrica secundaria (KS si la principal es AUC, AUC en los
     demás casos) tampoco puede caer más que ese valor.
  2. Si no, el recalibrado gana si reduce el error de calibración del champion en
     al menos --min-cal-gain sin perder métrica principal más allá de --cal-tolerance.
  3. En cualquier otro caso, o con datos insuficientes, se queda el champion.

Métricas: AUC por rangos (Gini = 2·AUC − 1) y KS, la máxima distancia entre las
distribuciones acumuladas de eventos y no eventos. Se reportan las dos siempre; la
principal es la que decide. Para eventos raros, donde el modelo opera en una franja
chica del score, la principal puede ser:

  recall_at_alert_rate  Proporción de eventos que caen en el --alert-rate de filas con
                        score más alto (0.001 = se alerta el 0,1%).
  recall_at_fpr         Proporción de eventos alertados con el umbral que alerta al
                        --fpr de los no eventos.
  pr_auc                Precisión promedio: Σ (recall_i − recall_i−1) · precisión_i,
                        sin interpolar, con un punto por valor distinto del score.

Con estas tres, --require vale both por defecto (either en auc y ks): con pocos eventos,
un solo evento más ya supera cualquier margen razonable, así que el margen no alcanza.

Desempate de scores: el orden de las filas nunca influye. En los dos recall, si el cupo
(alert_rate · filas, o fpr · no eventos) se agota dentro de un grupo de scores iguales,
el grupo aporta la fracción de sus eventos que entra en el cupo. Es el recall esperado
si se desempata al azar. El cupo no se redondea: con 2,5 alertas, la tercera fila cuenta
por la mitad. Si el cupo es menor que 1, los datos son insuficientes. En pr_auc, cada
grupo empatado entra completo, como un solo punto.

recall_at_alert_rate y pr_auc dependen de la tasa de eventos: la cohorte tiene que
conservar la tasa real, sin submuestrear no eventos. recall_at_fpr no depende de ella.

Entrada: CSV con una fila por entidad de la cohorte, el target binario (0/1) y una
columna de probabilidad por candidato. El recalibrado es opcional. Las filas con algún
valor vacío se descartan y se informan.

Error de calibración: promedio ponderado de |tasa observada − probabilidad media| en
--bins grupos de igual tamaño ordenados por la probabilidad de cada candidato.

Uso:
  promotion.py cohorte.csv --champion score_v3 --challenger score_v4
  promotion.py cohorte.csv --champion v3 --recalibrated v3_recal --challenger v4 \\
      --min-margin 0.01 --where grupo=control --json decision.json
  promotion.py cohorte.csv --champion v3 --challenger v4 --metric ks \\
      --min-margin 0.02 --secondary-tolerance 0.005
  promotion.py cohorte.csv --champion v3 --challenger v4 \\
      --metric recall_at_alert_rate --alert-rate 0.001 --min-margin 0.02 --cal-tolerance 0.0005
  promotion.py cohorte.csv --champion v3 --challenger v4 --metric recall_at_fpr --fpr 0.01

Salida: imprime la decisión y sale con 0. Sale con 2 si el archivo o las columnas
no existen, o si los parámetros no son válidos. Solo biblioteca estándar.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from pathlib import Path


def auc(y: list[int], p: list[float]) -> float:
    """AUC por rangos (Mann-Whitney), con empates promediados."""
    order = sorted(range(len(p)), key=p.__getitem__)
    ranks = [0.0] * len(p)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and p[order[j + 1]] == p[order[i]]:
            j += 1
        r = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = r
        i = j + 1
    pos = sum(y)
    neg = len(y) - pos
    rank_sum = sum(r for r, t in zip(ranks, y) if t == 1)
    return (rank_sum - pos * (pos + 1) / 2) / (pos * neg)


def ks(y: list[int], p: list[float]) -> float:
    """KS: máxima |F_eventos(t) − F_no_eventos(t)|, evaluada solo entre valores distintos de p."""
    pos = sum(y)
    neg = len(y) - pos
    order = sorted(range(len(p)), key=p.__getitem__)
    best = cum_pos = cum_neg = 0
    i = 0
    while i < len(order):
        j = i
        while j < len(order) and p[order[j]] == p[order[i]]:
            if y[order[j]] == 1:
                cum_pos += 1
            else:
                cum_neg += 1
            j += 1
        best = max(best, abs(cum_pos / pos - cum_neg / neg))
        i = j
    return best


def score_groups(y: list[int], p: list[float]):
    """(eventos, no eventos) de cada valor distinto de p, del score más alto al más bajo."""
    order = sorted(range(len(p)), key=p.__getitem__, reverse=True)
    i = 0
    while i < len(order):
        j, pos = i, 0
        while j < len(order) and p[order[j]] == p[order[i]]:
            pos += y[order[j]]
            j += 1
        yield pos, j - i - pos
        i = j


def recall_at_alert_rate(y: list[int], p: list[float], rate: float) -> float:
    """Recall alertando rate · n filas, las de score más alto. Desempate: ver el docstring del módulo."""
    # El redondeo evita que 0.29 · 100 = 28.999… corte antes de la fila 29.
    left = round(rate * len(y), 9)
    caught = 0.0
    for pos, neg in score_groups(y, p):
        if pos + neg > left:
            caught += pos * left / (pos + neg)
            break
        caught += pos
        left -= pos + neg
    return caught / sum(y)


def recall_at_fpr(y: list[int], p: list[float], fpr: float) -> float:
    """Recall alertando fpr · no eventos. Desempate: ver el docstring del módulo."""
    left = round(fpr * (len(y) - sum(y)), 9)
    caught = 0.0
    for pos, neg in score_groups(y, p):
        if neg > left:
            caught += pos * left / neg
            break
        caught += pos
        left -= neg
    return caught / sum(y)


def pr_auc(y: list[int], p: list[float]) -> float:
    """Precisión promedio, con cada grupo de scores iguales como un solo punto."""
    total = sum(y)
    tp = seen = 0
    area = 0.0
    for pos, neg in score_groups(y, p):
        tp += pos
        seen += pos + neg
        area += pos / total * tp / seen
    return area


METRICS = ("auc", "ks", "pr_auc", "recall_at_alert_rate", "recall_at_fpr")


def rate(text: str) -> float:
    value = float(text)
    if not 0 < value < 1:
        raise argparse.ArgumentTypeError(f"{text} tiene que estar entre 0 y 1, sin incluirlos")
    return value


def primary_metric(args):
    """(función, nombre para mostrar) de la métrica principal."""
    if args.metric == "recall_at_alert_rate":
        return (lambda y, p: recall_at_alert_rate(y, p, args.alert_rate)), f"recall con {args.alert_rate * 100:.4g}% de alertas"
    if args.metric == "recall_at_fpr":
        return (lambda y, p: recall_at_fpr(y, p, args.fpr)), f"recall con FPR {args.fpr * 100:.4g}%"
    return {"auc": (auc, "AUC"), "ks": (ks, "KS"), "pr_auc": (pr_auc, "PR-AUC")}[args.metric]


def calibration_error(y: list[int], p: list[float], bins: int) -> float:
    order = sorted(range(len(p)), key=p.__getitem__)
    n = len(order)
    total = 0.0
    for b in range(bins):
        idx = order[b * n // bins:(b + 1) * n // bins]
        if not idx:
            continue
        obs = sum(y[i] for i in idx) / len(idx)
        pred = sum(p[i] for i in idx) / len(idx)
        total += len(idx) * abs(obs - pred)
    return total / n


def bootstrap_diff(y, a, b, n_boot: int, seed: int, level: float, metric=auc) -> tuple[float, float]:
    """Intervalo percentil de metric(b) − metric(a), remuestreando las mismas filas para ambos."""
    rng = random.Random(seed)
    n = len(y)
    diffs = []
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        yy = [y[i] for i in idx]
        if 0 < sum(yy) < n:
            diffs.append(metric(yy, [b[i] for i in idx]) - metric(yy, [a[i] for i in idx]))
    diffs.sort()
    lo = diffs[int((1 - level) / 2 * len(diffs))]
    hi = diffs[min(len(diffs) - 1, int((1 + level) / 2 * len(diffs)))]
    return lo, hi


def load(path: Path, target: str, cols: list[str], where: list[str]):
    filters = []
    for w in where:
        k, _, v = w.partition("=")
        filters.append((k, v))
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        missing = [c for c in [target, *cols, *(k for k, _ in filters)] if c not in header]
        if missing:
            raise KeyError(", ".join(missing))
        y, scores, dropped = [], {c: [] for c in cols}, 0
        for row in reader:
            if any(row[k] != v for k, v in filters):
                continue
            values = [row[target], *(row[c] for c in cols)]
            if any(v is None or not v.strip() for v in values):
                dropped += 1
                continue
            y.append(int(float(row[target])))
            for c in cols:
                scores[c].append(float(row[c]))
    return y, scores, dropped


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cohort")
    p.add_argument("--target", default="target")
    p.add_argument("--champion", required=True, help="Columna del modelo vigente")
    p.add_argument("--challenger", required=True, help="Columna del modelo reentrenado")
    p.add_argument("--recalibrated", help="Columna del vigente recalibrado (opcional)")
    p.add_argument("--where", action="append", default=[], help="Filtro columna=valor, repetible")
    p.add_argument("--metric", choices=METRICS, default="auc",
                   help="Métrica principal: auc (equivale a Gini), ks, pr_auc o un punto de operación")
    p.add_argument("--alert-rate", type=rate, help="Proporción de filas alertadas, para recall_at_alert_rate")
    p.add_argument("--fpr", type=rate, help="Proporción de no eventos alertados, para recall_at_fpr")
    p.add_argument("--min-margin", type=float, default=0.01, help="Mejora mínima de la métrica principal del challenger")
    p.add_argument("--require", choices=["either", "both"],
                   help="either: margen o intervalo (por defecto en auc y ks); "
                        "both: margen e intervalo (por defecto en las demás)")
    p.add_argument("--cal-tolerance", type=float, default=0.005,
                   help="Empeoramiento máximo aceptado del error de calibración (y de la métrica principal del recalibrado)")
    p.add_argument("--secondary-tolerance", type=float,
                   help="Si se pasa, la métrica secundaria del challenger no puede caer más que esto")
    p.add_argument("--min-cal-gain", type=float, default=0.002, help="Mejora mínima de calibración del recalibrado")
    p.add_argument("--bins", type=int, default=10)
    p.add_argument("--n-boot", type=int, default=300)
    p.add_argument("--level", type=float, default=0.95)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--min-events", type=int, default=30, help="Eventos y no eventos mínimos en la cohorte")
    p.add_argument("--json", help="Escribe la decisión y las métricas en este archivo")
    args = p.parse_args()
    for metric, flag, value in [("recall_at_alert_rate", "--alert-rate", args.alert_rate),
                                ("recall_at_fpr", "--fpr", args.fpr)]:
        if args.metric == metric and value is None:
            p.error(f"--metric {metric} necesita {flag}")
        if args.metric != metric and value is not None:
            p.error(f"{flag} solo se usa con --metric {metric}")
    if args.require is None:
        args.require = "either" if args.metric in ("auc", "ks") else "both"

    cols = [args.champion, args.challenger] + ([args.recalibrated] if args.recalibrated else [])
    try:
        y, s, dropped = load(Path(args.cohort), args.target, cols, args.where)
    except FileNotFoundError:
        print(f"ERROR: no existe {args.cohort}", file=sys.stderr)
        return 2
    except KeyError as e:
        print(f"ERROR: faltan columnas: {e.args[0]}", file=sys.stderr)
        return 2

    n, events = len(y), sum(y)
    print(f"cohorte: {n} filas, {events} eventos" + (f", {dropped} descartadas por valores vacíos" if dropped else ""))
    out = {"n": n, "events": events, "dropped": dropped, "metrics": {}}

    def finish(decision: str, reason: str) -> int:
        out["decision"], out["reason"] = decision, reason
        print(f"\nDECISIÓN: {decision} — {reason}")
        if args.json:
            Path(args.json).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
        return 0

    if min(events, n - events) < args.min_events:
        return finish("champion", f"datos insuficientes: hacen falta al menos {args.min_events} eventos y no eventos")

    key = args.metric
    other = "ks" if key == "auc" else "auc"
    metric, name = primary_metric(args)
    other_name = other.upper()
    extra = key not in ("auc", "ks")
    out["require"] = args.require
    if key == "recall_at_alert_rate":
        out["alert_rate"], quota, unit = args.alert_rate, args.alert_rate * n, "alertas"
    elif key == "recall_at_fpr":
        out["fpr"], quota, unit = args.fpr, args.fpr * (n - events), "no eventos alertados"
    else:
        quota = None
    if quota is not None:
        out["quota"] = quota
        print(f"punto de operación: {quota:.4g} {unit}")
        if round(quota, 9) < 1:
            return finish("champion", f"datos insuficientes: el punto de operación equivale a menos de 1 ({unit})")
        if key == "recall_at_alert_rate" and quota < events:
            print(f"recall máximo posible con ese cupo: {quota / events:.4f}")
    if args.cal_tolerance >= events / n:
        print(f"AVISO: --cal-tolerance ({args.cal_tolerance}) no es menor que la tasa de eventos ({events / n:.4g}): "
              "la calibración casi no frena al challenger. Bajarla, y también --min-cal-gain")
    m = {}
    for c in cols:
        a = auc(y, s[c])
        m[c] = {"auc": a, "gini": 2 * a - 1, "ks": ks(y, s[c]), "cal": calibration_error(y, s[c], args.bins)}
        if extra:
            m[c][key] = metric(y, s[c])
    out["metric"], out["metrics"] = key, m
    print(f"\nmétrica principal: {name}")
    print(f"{'candidato':<24}{'AUC':>8}{'Gini':>8}{'KS':>8}{'error calib.':>14}" + (f"{'principal':>11}" if extra else ""))
    for role, c in [("champion", args.champion), ("recalibrado", args.recalibrated), ("challenger", args.challenger)]:
        if c:
            r = m[c]
            print(f"{role + ' (' + c + ')':<24}{r['auc']:>8.4f}{r['gini']:>8.4f}{r['ks']:>8.4f}{r['cal']:>14.4f}"
                  + (f"{r[key]:>11.4f}" if extra else ""))

    ch, cl = m[args.champion], m[args.challenger]
    diff = cl[key] - ch[key]
    lo, hi = bootstrap_diff(y, s[args.champion], s[args.challenger], args.n_boot, args.seed, args.level,
                            metric)
    out["diff"], out["diff_ci"] = diff, [lo, hi]
    if key == "auc":
        out["auc_diff"], out["auc_diff_ci"] = diff, [lo, hi]
    print(f"\n{name} challenger − champion: {diff:+.4f}  IC {args.level:.0%} [{lo:+.4f}, {hi:+.4f}]")
    other_diff = cl[other] - ch[other]
    out["secondary_diff"] = other_diff
    print(f"{other_name} challenger − champion: {other_diff:+.4f} (secundaria)")

    by_margin, by_ci = diff >= args.min_margin, lo > 0
    better = (by_margin and by_ci) if args.require == "both" else (by_margin or by_ci)
    cal_ok = cl["cal"] <= ch["cal"] + args.cal_tolerance
    secondary_ok = args.secondary_tolerance is None or other_diff >= -args.secondary_tolerance
    if better and cal_ok and secondary_ok:
        why = " y ".join(x for x, ok in [(f"margen ≥ {args.min_margin}", by_margin), ("IC sin el cero", by_ci)] if ok)
        guard = f" ni el {other_name}" if args.secondary_tolerance is not None else ""
        return finish("challenger", f"mejora el {name} ({why}) sin empeorar la calibración{guard}")
    if better and not cal_ok:
        print(f"el challenger mejora el {name} pero empeora la calibración: {cl['cal']:.4f} vs {ch['cal']:.4f}")
    elif better:
        print(f"el challenger mejora el {name} pero empeora el {other_name} más que la tolerancia "
              f"({other_diff:+.4f} < −{args.secondary_tolerance})")
    else:
        print(f"el challenger no supera el margen mínimo ({args.min_margin}) y su IC incluye el cero"
              if args.require == "either" else "el challenger no cumple margen e IC a la vez")

    if args.recalibrated:
        rc = m[args.recalibrated]
        if rc["cal"] <= ch["cal"] - args.min_cal_gain and rc[key] >= ch[key] - args.cal_tolerance:
            return finish("recalibrado", f"reduce el error de calibración de {ch['cal']:.4f} a {rc['cal']:.4f}")
        print("el recalibrado no reduce la calibración lo suficiente")

    return finish("champion", "ningún candidato cumple la regla")


if __name__ == "__main__":
    sys.exit(main())
