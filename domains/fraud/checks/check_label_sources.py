#!/usr/bin/env python3
"""Composición del target de fraude: de qué fuentes viene y si contradice lo acordado.

label_maturity.py mira cuándo llega la etiqueta. Este chequeo mira quién la puso: que
los positivos vengan de fuentes permitidas, que nada dudoso figure como legítimo, que lo
bloqueado sin resultado quede sin target y que la regla de propagación se haya aplicado.

Entrada: un CSV con una fila por evento del universo:
  target   1 fraude, 0 legítimo, vacío = indeterminado, inmaduro o sin resultado
  fuente   qué dijo algo sobre el evento; varias se separan con | y vacío es ninguna
Cada fuente se declara en un solo grupo (sin distinguir mayúsculas):
  --confirmed     prueba fraude: investigación cerrada, contracargo aceptado
  --unconfirmed   se acepta como positivo, pero no está probada: desconocimiento, reporte
  --legit         prueba que el evento era legítimo: revisión cerrada, cliente que confirma
  --neutral       no dice nada del resultado: alerta del sistema, reintegro al cliente
Una fuente sin declarar no alcanza para un positivo ni se acepta en un legítimo.

Uso:
  check_label_sources.py universo.csv --confirmed investigacion,contracargo \\
      --unconfirmed desconocimiento --legit revision_legitima --neutral alerta,reintegro
  check_label_sources.py universo.csv --confirmed investigacion --unconfirmed desconocimiento \\
      --max-unconfirmed 0.4 --blocked-col bloqueado \\
      --entity-col id_tarjeta --date-col fecha_evento --propagation since-first \\
      --until-col fecha_bloqueo

Chequeos (FAIL hace salir con 1):
  1. Todo positivo tiene una fuente confirmada o sin confirmar permitida.        FAIL
  2. Ningún positivo tiene una fuente que pruebe que era legítimo.               FAIL
  3. Ningún legítimo tiene una fuente de fraude, o sin declarar, sin otra que lo
     cierre como legítimo. Es un indeterminado: va sin target.                   FAIL
  4. Con --max-unconfirmed, los positivos sin confirmar no superan esa proporción;
     con --date-col, además avisa qué meses la superan.                          FAIL
  5. Con --blocked-col (1 = bloqueado), lo bloqueado con target tiene una fuente
     confirmada o legítima.                                                      FAIL
  6. Con --id-col, un mismo evento no aparece con targets distintos.             FAIL
  7. Con --entity-col, se cumple la regla de --propagation:                      FAIL
       event        cada evento vale por sí mismo; solo informa entidades mixtas
       since-first  ningún legítimo posterior al primer fraude de la entidad (pide
                    --date-col), salvo después de --until-col (fin del compromiso)
       entity       todos los eventos de la entidad tienen el mismo target

Salida: 0 si todo pasa; 1 si algún chequeo falla. Solo biblioteca estándar.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter, defaultdict
from datetime import datetime, time, timezone

NULLS = {"", "na", "nan", "null", "none"}
GROUPS = ("confirmed", "unconfirmed", "legit", "neutral")
NAMES = {"confirmed": "confirmada", "unconfirmed": "sin confirmar", "legit": "legítima",
         "neutral": "neutra", None: "SIN DECLARAR"}


def is_null(text: str | None) -> bool:
    return text is None or text.strip().lower() in NULLS


def parse_moment(text: str, end_of_day: bool = False) -> datetime:
    """Momento del evento. Una fecha sin hora vale su comienzo, o su final con end_of_day."""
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
    return datetime.combine(moment.date(), time.max) if end_of_day and ":" not in text else moment


def flag(text: str | None, col: str, line: int) -> int | None:
    if is_null(text):
        return None
    try:
        value = float(text)
    except ValueError:
        value = -1
    if value not in (0, 1):
        raise SystemExit(f"línea {line}: {col} tiene que ser 0, 1 o vacío: {text!r}")
    return int(value)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("data")
    p.add_argument("--target-col", default="target")
    p.add_argument("--source-col", default="fuente")
    p.add_argument("--confirmed", required=True, help="Fuentes que prueban fraude, separadas por coma")
    p.add_argument("--unconfirmed", default="", help="Fuentes aceptadas como positivo sin estar probadas")
    p.add_argument("--legit", default="", help="Fuentes que prueban que el evento era legítimo")
    p.add_argument("--neutral", default="", help="Fuentes que no dicen nada del resultado")
    p.add_argument("--max-unconfirmed", type=float, help="Proporción máxima de positivos sin confirmar")
    p.add_argument("--blocked-col", help="Columna 0/1: 1 = el evento se bloqueó")
    p.add_argument("--id-col", help="Identificador del evento")
    p.add_argument("--entity-col", help="Tarjeta, cuenta o dispositivo")
    p.add_argument("--date-col", help="Fecha del evento")
    p.add_argument("--propagation", choices=["event", "since-first", "entity"], default="event")
    p.add_argument("--until-col", help="Fin del compromiso de la entidad (por ejemplo, fecha de bloqueo)")
    args = p.parse_args()

    if args.propagation != "event" and not args.entity_col:
        raise SystemExit(f"--propagation {args.propagation} necesita --entity-col")
    if args.propagation == "since-first" and not args.date_col:
        raise SystemExit("--propagation since-first necesita --date-col")
    if args.until_col and args.propagation != "since-first":
        raise SystemExit("--until-col solo se usa con --propagation since-first")
    if args.max_unconfirmed is not None and not 0 <= args.max_unconfirmed <= 1:
        raise SystemExit("--max-unconfirmed tiene que estar entre 0 y 1")
    group = {}
    for g in GROUPS:
        for name in (s.strip().lower() for s in getattr(args, g).split(",")):
            if name and group.setdefault(name, g) != g:
                raise SystemExit(f"la fuente {name!r} está declarada en dos grupos")

    rows = []
    with open(args.data, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        needed = [args.target_col, args.source_col, args.blocked_col, args.id_col, args.entity_col,
                  args.date_col, args.until_col]
        missing = [c for c in needed if c and c not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(f"columnas ausentes en {args.data}: {', '.join(missing)}")
        for i, raw in enumerate(reader, start=2):
            sources = {s.strip().lower() for s in (raw[args.source_col] or "").split("|") if not is_null(s)}
            rows.append({
                "line": i,
                "y": flag(raw[args.target_col], args.target_col, i),
                "sources": sources,
                "groups": {group.get(s) for s in sources},
                "blocked": flag(raw[args.blocked_col], args.blocked_col, i) if args.blocked_col else None,
                "id": raw[args.id_col].strip() if args.id_col else None,
                "entity": None if not args.entity_col or is_null(raw[args.entity_col]) else raw[args.entity_col].strip(),
                "t": parse_moment(raw[args.date_col]) if args.date_col else None,
                "until": (None if not args.until_col or is_null(raw[args.until_col])
                          else parse_moment(raw[args.until_col], end_of_day=True)),
            })
    if not rows:
        print("no hay filas para evaluar", file=sys.stderr)
        return 1

    results: list[tuple[str, str]] = []

    def check(bad: list[dict], msg: str) -> None:
        where = ""
        if bad:
            top = Counter("|".join(sorted(r["sources"])) or "(ninguna)" for r in bad).most_common(3)
            where = (f" (línea {', '.join(str(r['line']) for r in bad[:3])}; fuentes: "
                     + ", ".join(f"{s} {n}" for s, n in top) + ")")
        results.append(("FAIL" if bad else "OK", f"{msg}: {len(bad)}{where}"))

    positives = [r for r in rows if r["y"] == 1]
    negatives = [r for r in rows if r["y"] == 0]
    print(f"Eventos: {len(rows)}. Fraude {len(positives)}, legítimos {len(negatives)}, "
          f"sin target {len(rows) - len(positives) - len(negatives)}.\n")

    table = defaultdict(Counter)
    for r in rows:
        for s in r["sources"] or {"(ninguna)"}:
            table[s][r["y"]] += 1
    print(f"{'fuente':<28}{'grupo':<15}{'fraude':>9}{'legítimo':>10}{'sin target':>12}")
    for s, c in sorted(table.items(), key=lambda x: (-x[1][1], x[0])):
        kind = "" if s == "(ninguna)" else NAMES[group.get(s)]
        print(f"{s:<28}{kind:<15}{c[1]:>9}{c[0]:>10}{c[None]:>12}")
    print("Un evento con varias fuentes cuenta en cada una.\n")

    # 1 a 3. Fuentes contra target
    if not positives:
        results.append(("FAIL", "no hay ningún positivo"))
    check([r for r in positives if not r["groups"] & {"confirmed", "unconfirmed"}],
          "positivos sin una fuente permitida")
    check([r for r in positives if "legit" in r["groups"]], "positivos con una fuente que los cierra como legítimos")
    check([r for r in negatives if r["groups"] & {"confirmed", "unconfirmed", None} and "legit" not in r["groups"]],
          "legítimos con una señal de fraude o una fuente sin declarar, sin cierre")

    # 4. Positivos sin confirmar
    if positives:
        weak = [r for r in positives if "confirmed" not in r["groups"]]
        share = len(weak) / len(positives)
        cap = args.max_unconfirmed
        results.append(("FAIL" if cap is not None and share > cap else "OK",
                        f"positivos sin confirmar: {len(weak)} de {len(positives)} ({share:.0%})"
                        + (f", máximo {cap:.0%}" if cap is not None else ", sin máximo fijado")))
        if args.date_col and cap is not None:
            months = defaultdict(lambda: [0, 0])
            for r in positives:
                m = months[r["t"].strftime("%Y-%m")]
                m[0] += "confirmed" not in r["groups"]
                m[1] += 1
            over = [f"{m} {a / n:.0%} de {n}" for m, (a, n) in sorted(months.items()) if a / n > cap]
            if over:
                results.append(("WARN", f"meses sobre el máximo sin confirmar: {'; '.join(over)}. Si son los últimos, "
                                        f"puede faltar el cierre de las investigaciones"))

    # 5. Bloqueados
    if args.blocked_col:
        blocked = [r for r in rows if r["blocked"] == 1]
        check([r for r in blocked if r["y"] is not None and not r["groups"] & {"confirmed", "legit"}],
              f"bloqueados con target y sin resultado probado, de {len(blocked)} bloqueados")

    # 6. Mismo evento con targets distintos
    if args.id_col:
        by_id = defaultdict(set)
        for r in rows:
            by_id[r["id"]].add(r["y"])
        bad_ids = [k for k, ys in by_id.items() if len(ys) > 1]
        results.append(("FAIL" if bad_ids else "OK", f"eventos repetidos con targets distintos: {len(bad_ids)}"
                        + (f" (ej.: {', '.join(bad_ids[:3])})" if bad_ids else "")))

    # 7. Propagación
    if args.entity_col:
        by_entity = defaultdict(list)
        for r in rows:
            if r["entity"] is not None and r["y"] is not None:
                by_entity[r["entity"]].append(r)
        mixed = {e: rs for e, rs in by_entity.items() if len({r["y"] for r in rs}) > 1}
        no_entity = sum(r["entity"] is None for r in rows)
        if no_entity:
            results.append(("WARN", f"eventos sin {args.entity_col}: {no_entity}; no entran en la propagación"))
        if args.propagation == "event":
            results.append(("OK", f"entidades con fraudes y legítimos: {len(mixed)} "
                                  f"(propagación por evento: se informa, no se exige)"))
        else:
            bad_rows = {}
            for e, rs in mixed.items():
                wrong = [r for r in rs if r["y"] == 0]
                if args.propagation == "since-first":
                    first = min(r["t"] for r in rs if r["y"] == 1)
                    ends = [r["until"] for r in rs if r["until"] is not None and r["until"] >= first]
                    end = min(ends) if ends else None
                    wrong = [r for r in wrong if r["t"] > first and (end is None or r["t"] <= end)]
                if wrong:
                    bad_rows[e] = len(wrong)
            what = ("legítimos posteriores al primer fraude de su entidad" if args.propagation == "since-first"
                    else "legítimos en entidades con fraude")
            results.append(("FAIL" if bad_rows else "OK",
                            f"{what}: {sum(bad_rows.values())}"
                            + (f", en {len(bad_rows)} entidades (ej.: {', '.join(list(bad_rows)[:3])})" if bad_rows else "")))

    for status, msg in results:
        print(f"{status:<5} {msg}")
    failed = any(s == "FAIL" for s, _ in results)
    print("\nVeredicto:", "❌ el target no respeta las fuentes o la propagación declaradas" if failed
          else "✅ el target respeta las fuentes declaradas")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
