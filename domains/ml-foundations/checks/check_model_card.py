#!/usr/bin/env python3
"""Verifica que la ficha del modelo se haya revisado contra el último código.

Usa el ancla de la ficha (ver knowledge/09-documentacion.md):

  <!-- doc-anchor: repo=<repo> rama=<rama> commit=<sha> revisado=<AAAA-MM-DD> -->

Uso, desde la raíz del proyecto:
  check_model_card.py docs/model-card.md --code src --code sql

Chequeos:
  1. La ficha existe y tiene el ancla completa.                              FAIL
  2. Ningún commit posterior al del ancla toca --code. No cuenta el commit
     que además actualiza el ancla: ahí se revisaron juntos.                 FAIL
  3. El commit del ancla no existe (squash, rebase o clon parcial): se
     cuenta desde el último commit que actualizó el ancla.                   WARN
  4. Código sin commitear: la ficha todavía no lo puede citar.               WARN

Con --hook, se usa antes de cada comando de Claude Code (PreToolUse): lee el JSON por
stdin y, si el comando coincide con --closing-cmd (por defecto, git push o gh pr create),
lo bloquea si la ficha está pendiente. También bloquea si el mismo comando commitea código
y lo sube, porque ese commit todavía no existe al chequear.

No mira si el contenido de la ficha es correcto: solo si se declaró revisada.

Salida: 0 si está al día; 1 si no, o si no se pudo verificar; en modo hook, 2 si bloquea.
Solo biblioteca estándar; necesita git.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ANCHOR = re.compile(r"<!--\s*doc-anchor:(.*?)-->")
GIT = r"\bgit(?:\s+-\S+(?:\s+[^\s-]\S*)?)*\s+"
CLOSING = GIT + r"push\b|\bgh\s+pr\s+create\b"
COMMIT = GIT + r"commit\b"


class Problem(Exception):
    pass


def git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if r.returncode:
        raise Problem(f"git {args[0]}: {r.stderr.strip()}")
    return r.stdout.strip()


def read_anchor(card: Path) -> str:
    """Devuelve el commit que declara el ancla."""
    if not card.is_file():
        raise Problem(f"no existe la ficha {card}")
    match = ANCHOR.search(card.read_text(encoding="utf-8"))
    if not match:
        raise Problem(f"{card} no tiene doc-anchor")
    commit = re.search(r"\bcommit=([0-9a-fA-F]{7,40})(?=\s|$)", match.group(1))
    if not commit or not re.search(r"\brevisado=\d{4}-\d{2}-\d{2}(?=\s|$)", match.group(1)):
        raise Problem(f"{card}: el ancla está sin completar (commit y revisado)")
    return commit.group(1)


def check(root: Path, card: Path, code: list[str]) -> tuple[list[tuple[str, str]], bool]:
    """Devuelve (resultados, si hay código sin commitear)."""
    results = []
    for path in code:
        # Una ruta mal escrita no tiene commits y daría verde siempre.
        if not git(root, "ls-files", "--", path):
            raise Problem(f"--code {path}: no hay archivos versionados ahí")
    anchor = read_anchor(root / card)
    # La ficha puede vivir dentro de --code: cambiarla no la desactualiza.
    paths = [*code, f":(exclude){card.as_posix()}"]
    known = subprocess.run(["git", "-C", str(root), "cat-file", "-e", f"{anchor}^{{commit}}"],
                           capture_output=True).returncode == 0
    reviewed = git(root, "log", "--format=%H", "-Gdoc-anchor:", "--", str(card)).split()
    if known:
        start = anchor
    elif reviewed:
        start = reviewed[0]
        results.append(("WARN", f"el commit del ancla ({anchor}) no existe en este repo; "
                                f"se cuenta desde {start[:7]}, el último que la actualizó"))
    else:
        raise Problem(f"el commit del ancla ({anchor}) no existe en este repo")

    pending = [line for line in git(root, "log", "--format=%H %h %s", f"{start}..HEAD", "--", *paths).splitlines()
               if line.split()[0] not in reviewed]
    if pending:
        shown = "\n".join("        " + line.split(" ", 1)[1] for line in pending[:10])
        more = f"\n        y {len(pending) - 10} más" if len(pending) > 10 else ""
        results.append(("FAIL", f"{len(pending)} commits de código posteriores a la última revisión de {card}:\n{shown}{more}"))
    else:
        results.append(("OK", f"{card} revisada contra el último código commiteado"))

    dirty = bool(git(root, "status", "--porcelain", "--untracked-files=all", "--", *paths))
    if dirty:
        results.append(("WARN", "hay código sin commitear, que la ficha todavía no puede citar"))
    return results, dirty


def run_hook(args) -> int:
    """Bloquea (2) el comando de cierre si la ficha está pendiente o no se puede verificar."""
    # Claude Code solo bloquea con 2: cualquier error inesperado tiene que terminar en 2.
    try:
        payload = json.load(sys.stdin)
        command = (payload.get("tool_input") or {}).get("command") or ""
        if not re.search(args.closing_cmd, command):
            return 0
        root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or Path.cwd())
        results, dirty = check(root, Path(args.card), args.code)
        reasons = [msg for status, msg in results if status == "FAIL"]
        if dirty and re.search(COMMIT, command):
            reasons.append("el comando commitea código y lo sube a la vez: commitear primero y subir en otro comando")
        if not reasons:
            return 0
        reason = "\n".join(reasons)
    except Exception as exc:
        reason = f"no se pudo verificar la ficha: {exc}"
    print(f"Cierre bloqueado: la ficha del modelo está pendiente de revisión.\n{reason}\n\n"
          "Releer la ficha contra el código, corregir lo que cambió y recién después actualizar "
          "commit y revisado en el doc-anchor. No mover el ancla sin releer.", file=sys.stderr)
    return 2


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("card", help="Ficha del modelo, relativa a la raíz del proyecto")
    p.add_argument("--code", action="append", required=True,
                   help="Carpeta o archivo de código que describe la ficha. Repetible.")
    p.add_argument("--hook", action="store_true", help="Modo hook: lee JSON por stdin")
    p.add_argument("--closing-cmd", default=CLOSING, metavar="REGEX",
                   help="En modo hook, expresión regular de los comandos de cierre (por defecto, git push y gh pr create)")
    args = p.parse_args()
    if args.hook:
        return run_hook(args)

    try:
        results, _ = check(Path.cwd(), Path(args.card), args.code)
    except Problem as exc:
        results = [("FAIL", str(exc))]
    for status, msg in results:
        print(f"{status:<5} {msg}")
    failed = any(status == "FAIL" for status, _ in results)
    print("\nVeredicto:", "❌ la ficha está pendiente de revisión" if failed else "✅ ficha al día")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
