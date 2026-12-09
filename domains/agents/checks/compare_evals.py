#!/usr/bin/env python3
"""Compara dos corridas de una eval de un agente y dice si la candidata puede reemplazar a la base.

Entrada: dos CSV (base y candidata), con una fila por salida evaluada:
  caso        identificador del caso
  repeticion  número de repetición
  resultado   cómo se calificó (correcto, omitido, error_silencioso, falla, ...)
  campo       opcional: qué salida se evaluó, si cada corrida tiene varias

Una corrida que falló lleva una fila con un resultado propio (por ejemplo "falla"). No se omite.

Una corrida pasa si todas sus filas tienen un resultado de --ok, y es grave si alguna tiene uno
de --grave. Lo demás es una falla menor, salvo los resultados de --revisar (por defecto "revisar"):
lo que todavía no calificó una persona no es ni correcto ni grave, y no se compara. La unidad es el caso: las repeticiones se promedian,
porque no son independientes.

Uso:
  compare_evals.py base.csv candidata.csv
  compare_evals.py base.csv candidata.csv --ok correcto,duda --grave error_silencioso,senuelo
  compare_evals.py base.csv candidata.csv --revisar revisar,dudoso

Antes de comparar:
  0. Ninguna fila de las dos corridas espera revisión (--revisar).    PENDIENTE (sale con 3)

Chequeos (FAIL hace salir con 1):
  1. La candidata tiene todos los casos de la base, con al menos las mismas
     repeticiones.                                                               FAIL
     Los casos que solo están en la candidata no entran en la comparación.       WARN
  2. Como mucho --max-grave casos de la candidata tienen un error grave.         FAIL
  3. Ningún caso que pasaba siempre en la base falla siempre en la candidata.    FAIL
     Un caso que empeoró a medias puede ser azar.                                WARN
  4. El promedio no empeoró más de lo que explica el azar (prueba de
     permutación pareada por caso, con --alpha).                                 FAIL
  5. Hay al menos 3 repeticiones por caso y 20 casos comparables.                WARN

Que pase no prueba que la candidata sea mejor: con pocos casos, un empeoramiento chico no se
distingue del azar. La salida dice si la mejora promedio se distingue.

Salida: 0 si puede reemplazar a la base; 1 si no; 2 si no se pudo comparar; 3 si quedan filas por
revisar. Solo biblioteca estándar.
"""

from __future__ import annotations

import argparse
import csv
import random
import sys
from collections import defaultdict
from itertools import product

EXACT_UP_TO = 16  # casos con diferencia; por encima se aproxima con sorteos
DRAWS = 20000
EPS = 1e-9


class BadInput(Exception):
    pass


PENDING = 3


def load(path: str, ok: set[str], grave: set[str], pending: set[str]) -> tuple[dict[str, dict[str, tuple[bool, bool]]], list[str]]:
    """(caso -> repetición -> (pasa, grave), casos con alguna fila por revisar)."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            missing = {"caso", "repeticion", "resultado"} - set(reader.fieldnames or [])
            if missing:
                raise BadInput(f"{path}: faltan columnas: {', '.join(sorted(missing))}")
            rows = list(reader)
    except (OSError, UnicodeDecodeError) as e:
        raise BadInput(f"{path}: no se pudo leer ({e})") from None
    if not rows:
        raise BadInput(f"{path}: no tiene filas")
    runs: dict[str, dict[str, tuple[bool, bool]]] = defaultdict(dict)
    seen = set()
    to_review: set[str] = set()
    for n, row in enumerate(rows, 2):
        case, rep, result = ((row[c] or "").strip() for c in ("caso", "repeticion", "resultado"))
        if not (case and rep and result):
            raise BadInput(f"{path}:{n}: caso, repeticion y resultado no pueden estar vacíos")
        key = (case, rep, (row.get("campo") or "").strip())
        if key in seen:
            raise BadInput(f"{path}:{n}: fila repetida para el caso {case}, repetición {rep}")
        seen.add(key)
        if result in pending:
            to_review.add(case)
        passed, is_grave = runs[case].get(rep, (True, False))
        runs[case][rep] = (passed and result in ok, is_grave or result in grave)
    return runs, sorted(to_review)


def rate(reps: dict[str, tuple[bool, bool]]) -> float:
    return sum(p for p, _ in reps.values()) / len(reps)


def count(reps: dict[str, tuple[bool, bool]]) -> str:
    return f"{sum(p for p, _ in reps.values())}/{len(reps)}"


def chance_at_least(diffs: list[float]) -> float:
    """Probabilidad de una suma igual o mayor si el signo de cada diferencia fuera al azar."""
    sizes = [abs(d) for d in diffs if abs(d) > EPS]
    target = sum(diffs) - EPS
    if not sizes:
        return 1.0
    if len(sizes) <= EXACT_UP_TO:
        hits = sum(sum(s * x for s, x in zip(signs, sizes)) >= target for signs in product((1, -1), repeat=len(sizes)))
        return hits / 2 ** len(sizes)
    rng = random.Random(0)
    hits = sum(sum(x if rng.random() < 0.5 else -x for x in sizes) >= target for _ in range(DRAWS))
    return (hits + 1) / (DRAWS + 1)


def names(cases: list[str], limit: int = 10) -> str:
    return ", ".join(cases[:limit]) + (f" y {len(cases) - limit} más" if len(cases) > limit else "")


def split(text: str) -> set[str]:
    return {t.strip() for t in text.split(",") if t.strip()}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("base")
    p.add_argument("candidata")
    p.add_argument("--ok", default="correcto", help="resultados que pasan, separados por coma")
    p.add_argument("--grave", default="error_silencioso", help="resultados graves, separados por coma")
    p.add_argument("--revisar", default="revisar",
                   help="resultados que esperan revisión de una persona, separados por coma (vacío: ninguno)")
    p.add_argument("--max-grave", type=int, default=0, help="casos con error grave que se toleran")
    p.add_argument("--alpha", type=float, default=0.05)
    args = p.parse_args()

    ok, grave, pending = split(args.ok), split(args.grave), split(args.revisar)
    try:
        if not ok or not grave:
            raise BadInput("--ok y --grave necesitan al menos un resultado")
        if ok & grave:
            raise BadInput(f"un resultado no puede ser --ok y --grave: {', '.join(sorted(ok & grave))}")
        if pending & (ok | grave):
            raise BadInput(f"un resultado no puede ser --revisar y --ok o --grave: {', '.join(sorted(pending & (ok | grave)))}")
        (base, review_base), (cand, review_cand) = load(args.base, ok, grave, pending), load(args.candidata, ok, grave, pending)
        shared = sorted(base.keys() & cand.keys())
        if not shared:
            raise BadInput("las dos corridas no tienen casos en común")
        if not any(passed for runs in (base, cand) for reps in runs.values() for passed, _ in reps.values()):
            raise BadInput(f"ninguna corrida pasa con --ok {args.ok}: revisar los nombres de los resultados")
    except BadInput as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2

    # 0. Nada por revisar
    if review_base or review_cand:
        for label, cases in (("base", review_base), ("candidata", review_cand)):
            if cases:
                print(f"PENDIENTE {label}: {len(cases)} casos con filas por revisar: {names(cases)}")
        print("\nNo se compara: que una persona califique esas filas y volver a correr.")
        return PENDING

    results: list[tuple[str, str]] = []

    # 1. Los mismos casos y repeticiones
    gone = sorted(base.keys() - cand.keys())
    fewer = [c for c in shared if len(cand[c]) < len(base[c])]
    new = sorted(cand.keys() - base.keys())
    if gone:
        results.append(("FAIL", f"la candidata no tiene {len(gone)} casos de la base: {names(gone)}"))
    if fewer:
        results.append(("FAIL", f"la candidata tiene menos repeticiones en {len(fewer)} casos: {names(fewer)}"))
    if not gone and not fewer:
        results.append(("OK", f"la candidata cubre los {len(base)} casos de la base"))
    if new:
        results.append(("WARN", f"{len(new)} casos solo están en la candidata y no se comparan: {names(new)}. "
                                f"Medirlos también con la versión base"))

    # 2. Errores graves (también en los casos nuevos)
    def graves(runs):
        return sorted(c for c, reps in runs.items() if any(g for _, g in reps.values()))
    grave_base, grave_cand = graves(base), graves(cand)
    if len(grave_cand) > args.max_grave:
        fresh = [c for c in grave_cand if c not in grave_base]
        results.append(("FAIL", f"{len(grave_cand)} casos con error grave (máximo {args.max_grave}): {names(grave_cand)}"
                                + (f". Nuevos: {names(fresh)}" if fresh else ". Ya estaban en la base")))
    else:
        results.append(("OK", f"casos con error grave: {len(grave_base)} en la base, {len(grave_cand)} en la candidata"))

    # 3. Caso por caso
    diffs = {c: rate(cand[c]) - rate(base[c]) for c in shared}
    changed = [c for c in shared if abs(diffs[c]) > EPS]
    if changed:
        print(f"{'caso que cambió':<30}{'base':>8}{'candidata':>12}")
        for c in sorted(changed, key=lambda c: diffs[c]):
            print(f"{c:<30}{count(base[c]):>8}{count(cand[c]):>12}")
        print()
    broken = [c for c in shared if rate(base[c]) == 1 and rate(cand[c]) == 0]
    worse = [c for c in shared if diffs[c] < -EPS and c not in broken]
    if broken:
        results.append(("FAIL", f"{len(broken)} casos pasaban siempre y ahora fallan siempre: {names(broken)}"))
    else:
        results.append(("OK", "ningún caso pasó de pasar siempre a fallar siempre"))
    if worse:
        results.append(("WARN", f"{len(worse)} casos empeoraron a medias; puede ser azar, mirar por qué fallaron: {names(worse)}"))

    # 4. Promedio
    mean_base = sum(rate(base[c]) for c in shared) / len(shared)
    mean_cand = sum(rate(cand[c]) for c in shared) / len(shared)
    print(f"Pasan, en promedio por caso ({len(shared)} casos): base {mean_base:.1%}, candidata {mean_cand:.1%}")
    p_worse = chance_at_least([-d for d in diffs.values()])
    p_better = chance_at_least(list(diffs.values()))
    if mean_cand < mean_base - EPS and p_worse < args.alpha:
        results.append(("FAIL", f"el promedio empeoró y no se explica por azar (p = {p_worse:.2g})"))
    else:
        results.append(("OK", "el promedio no empeoró más de lo que explica el azar"))
    if mean_cand > mean_base + EPS:
        print(f"La mejora promedio {'se distingue' if p_better < args.alpha else 'no se distingue'} del azar "
              f"(p = {p_better:.2g}).")
    print()

    # 5. Tamaño
    reps = min(len(runs[c]) for runs in (base, cand) for c in shared)
    if reps < 3:
        results.append(("WARN", f"hay casos con {reps} repeticiones: con menos de 3 no se ve si un caso es inestable"))
    if len(shared) < 20:
        results.append(("WARN", f"{len(shared)} casos comparables: con menos de 20 solo se ven cambios grandes"))

    for status, msg in results:
        print(f"{status:<5} {msg}")
    failed = any(s == "FAIL" for s, _ in results)
    print("\nVeredicto:", "❌ la candidata no reemplaza a la base" if failed
          else "✅ la candidata puede reemplazar a la base; la decisión es del responsable")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
