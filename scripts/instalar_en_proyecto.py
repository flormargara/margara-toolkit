#!/usr/bin/env python3
"""Instala una versión fija del toolkit en un proyecto nuevo que usa ai-mllc o ai-adlc.

El proyecto queda con su propia copia: un cambio en el toolkit no le llega hasta volver a
correr esto. El contenido sale del tag de git, no de los archivos de esta carpeta, así que no
importa qué rama esté abierta.

Uso:
  instalar_en_proyecto.py <proyecto> --proceso mllc --dominio credit-scoring
  instalar_en_proyecto.py <proyecto> --proceso adlc
  instalar_en_proyecto.py <proyecto> --proceso mllc adlc --dominio fraud --version 0.1.0
  instalar_en_proyecto.py <proyecto>                # actualiza a la última versión
  instalar_en_proyecto.py <proyecto> --verificar    # ¿la copia sigue igual a lo instalado?

  instalar_en_proyecto.py <proyecto> --vincular     # después del bootstrap de ai-mllc

Con ai-mllc (o galgo-mllc): instalar, correr su bootstrap, que respeta el catálogo que
encuentra, y después --vincular, que deja las skills de la copia como soporte de las etapas en
mllc-bindings.json. Si las etapas ya nombran skills del toolkit, cambia solo esas; si ninguna
las nombra, las suma a todas. No toca las demás skills ni las nucleares.

Qué deja en .claude/ del proyecto:
  margara-toolkit/            dominios que usa, shared/ e instalado.json (versión, commit, hashes)
  skills/<skill>-proyecto/    las skills. El sufijo evita que las tape la skill global del mismo
                              nombre, que sigue a la última versión del toolkit
  rules/margara-toolkit.md    qué versión usa el proyecto y de dónde leerla
  rules/*-guardrails.md       las reglas que corresponden
  mllc-golden-rules.md        (mllc) el catálogo, con los chequeos de la copia
  settings.json               (adlc) agrega ADLC_CRITERIO a env; el resto no se toca

No instala en un proyecto que ya usaba el toolkit sin versión fija. Si un archivo que va a
escribir existe y no es el que instaló, lo lista y no escribe nada, salvo con --pisar.

Salida: 0 si instaló o la copia está intacta; 1 ante un problema. Solo biblioteca estándar.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BASE = ".claude/margara-toolkit"
MANIFIESTO = f"{BASE}/instalado.json"
CATALOGO = ".claude/mllc-golden-rules.md"
AJUSTES = ".claude/settings.json"
BINDINGS = ".claude/mllc-bindings.json"
SUFIJO = "-proyecto"

# Dominio elegido -> los dominios que necesita (en orden de composición), sus skills y sus reglas.
DOMINIOS = {
    "ml-foundations": (["ml-foundations"], ["ml-practices"], ["ml-guardrails.md"]),
    "credit-scoring": (["ml-foundations", "credit-scoring"], ["ml-practices", "credit-scoring-ml"],
                       ["ml-guardrails.md", "credit-scoring-guardrails.md"]),
    "collections": (["ml-foundations", "credit-scoring", "collections"],
                    ["ml-practices", "credit-scoring-ml", "collections-ml"],
                    ["ml-guardrails.md", "credit-scoring-guardrails.md"]),
    "fraud": (["ml-foundations", "fraud"], ["ml-practices", "fraud-ml"],
              ["ml-guardrails.md", "fraud-guardrails.md"]),
}
AGENTES = (["agents"], ["agents-adlc"], ["agents-guardrails.md"])
CRITERIO = f".claude/skills/agents-adlc{SUFIJO}"


class Problema(Exception):
    pass


def git(*args: str) -> bytes:
    r = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True)
    if r.returncode:
        raise Problema(f"git {' '.join(args)}: {r.stderr.decode().strip()}")
    return r.stdout


def elegir_tag(version: str | None) -> str:
    tags = [t for t in git("tag", "--list", "v*", "--sort=-v:refname").decode().split()
            if re.fullmatch(r"v\d+\.\d+\.\d+", t)]
    if not tags:
        raise Problema("el toolkit no tiene ninguna versión publicada (tag vX.Y.Z)")
    if version is None:
        return tags[0]
    tag = "v" + version.removeprefix("v")
    if tag not in tags:
        raise Problema(f"no existe la versión {version}; hay: {', '.join(tags)}")
    return tag


def extraer(tag: str, destino: Path) -> None:
    with tarfile.open(fileobj=io.BytesIO(git("archive", tag))) as tar:
        if hasattr(tarfile, "data_filter"):
            tar.extractall(destino, filter="data")
        else:
            tar.extractall(destino)
    archivo = destino / "VERSION"
    escrita = archivo.read_text(encoding="utf-8").strip() if archivo.is_file() else "(sin VERSION)"
    if f"v{escrita}" != tag:
        raise Problema(f"el tag {tag} no coincide con su archivo VERSION: {escrita}")


def huella(path: Path) -> str | None:
    """Identifica el contenido de un archivo o enlace; None si no existe."""
    if path.is_symlink():
        return f"enlace:{os.readlink(path)}"
    if path.is_file():
        return hashlib.sha256(path.read_bytes()).hexdigest()
    return "carpeta" if path.exists() else None


def archivos(carpeta: Path) -> list[str]:
    """Archivos y enlaces, sin entrar en los enlaces a carpetas."""
    out = []
    for raiz, dirs, files in os.walk(carpeta):
        for nombre in [*files, *(d for d in dirs if (Path(raiz) / d).is_symlink())]:
            out.append((Path(raiz) / nombre).relative_to(carpeta).as_posix())
    return sorted(out)


def con_nombres_del_proyecto(texto: str, skills: list[str]) -> str:
    """Cambia `<skill>` por `<skill>-proyecto` donde el texto nombra una skill."""
    for s in skills:
        texto = texto.replace(f"`{s}`", f"`{s}{SUFIJO}`")
    return texto


def preparar(fuente: Path, obra: Path, version: str, proceso: list[str], dominio: str | None) -> None:
    """Arma en `obra` todo lo que va al proyecto, con las mismas rutas."""
    dominios, skills, reglas = [], [], []
    for grupo in ([DOMINIOS[dominio]] if "mllc" in proceso else []) + ([AGENTES] if "adlc" in proceso else []):
        dominios += grupo[0]
        skills += grupo[1]
        reglas += grupo[2]

    sin_cache = shutil.ignore_patterns("__pycache__")
    for d in dominios:
        shutil.copytree(fuente / "domains" / d, obra / BASE / "domains" / d, ignore=sin_cache)
    shutil.copytree(fuente / "shared", obra / BASE / "shared", ignore=sin_cache)

    for s in skills:
        origen, destino = fuente / "adapters/claude/skills" / s, obra / ".claude/skills" / f"{s}{SUFIJO}"
        destino.mkdir(parents=True)
        md = (origen / "SKILL.md").read_text(encoding="utf-8")
        md = md.replace(f"\nname: {s}\n", f"\nname: {s}{SUFIJO}\n", 1)
        md = md.replace("\ndescription: ", f"\ndescription: (Versión {version}, fijada en este proyecto; usar esta y no {s}.) ", 1)
        (destino / "SKILL.md").write_text(con_nombres_del_proyecto(md, skills), encoding="utf-8")
        for enlace in origen.iterdir():
            if enlace.is_symlink():
                interno = enlace.resolve().relative_to(fuente.resolve())
                (destino / enlace.name).symlink_to(Path("../../margara-toolkit") / interno)

    (obra / ".claude/rules").mkdir(parents=True)
    for r in reglas:
        texto = (fuente / "adapters/claude/rules" / r).read_text(encoding="utf-8")
        (obra / ".claude/rules" / r).write_text(con_nombres_del_proyecto(texto, skills), encoding="utf-8")
    lista = ", ".join(f"`{s}{SUFIJO}`" for s in skills)
    (obra / ".claude/rules/margara-toolkit.md").write_text(f"""# margara-toolkit {version}

Este proyecto usa una copia fija de margara-toolkit, versión {version}, en `{BASE}/`.

- **Skills:** usar {lista}. Las globales del mismo nombre sin `{SUFIJO}` siguen a la última versión: no usarlas acá.
- **Chequeos:** correr los de `{BASE}/domains/*/checks/`, desde la raíz del proyecto. No usar los de `~/projects/margara-toolkit`.
- **Corridas:** registrar `toolkit {version}` junto a los resultados de cada experimento, eval o cierre.
- **No editar la copia.** Una corrección va en el toolkit y llega con una versión nueva.
""", encoding="utf-8")

    if "mllc" in proceso:
        r = subprocess.run([sys.executable, str(fuente / "adapters/mllc/compose.py"), *DOMINIOS[dominio][0],
                            "--checks-root", f"{BASE}/domains", "--out", str(obra / CATALOGO)],
                           capture_output=True, text=True)
        if r.returncode:
            raise Problema(f"no se pudo componer el catálogo:\n{r.stderr.strip()}")


def uso_sin_version(proyecto: Path) -> list[str]:
    """Señales de que el proyecto ya usaba el toolkit leyéndolo en vivo."""
    senales = []
    catalogo = proyecto / CATALOGO
    if catalogo.is_file() and "Generado desde margara-toolkit" in catalogo.read_text(encoding="utf-8"):
        senales.append(CATALOGO)
    carpeta = proyecto / ".claude/skills"
    for skill in sorted(carpeta.iterdir()) if carpeta.is_dir() else []:
        if skill.is_symlink() and (".agents/skills" in os.readlink(skill) or "margara-toolkit" in str(skill.resolve())):
            senales.append(skill.relative_to(proyecto).as_posix())
    return senales


def leer_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        datos = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise Problema(f"{path} no es JSON válido: {e}") from None
    if not isinstance(datos, dict):
        raise Problema(f"{path} tiene que ser un objeto JSON")
    return datos


def con_criterio(ajustes: dict) -> dict:
    env = ajustes.setdefault("env", {})
    if not isinstance(env, dict):
        raise Problema(f"{AJUSTES}: env tiene que ser un objeto")
    if env.get("ADLC_CRITERIO", CRITERIO) != CRITERIO:
        raise Problema(f"{AJUSTES} ya define ADLC_CRITERIO con otro valor: {env['ADLC_CRITERIO']}")
    env["ADLC_CRITERIO"] = CRITERIO
    return ajustes


def revisar_rutas(proyecto: Path, rutas: list[str]) -> None:
    """Que escribir no siga un enlace y termine fuera de la carpeta esperada."""
    for rel in rutas:
        for padre in list(Path(rel).parents)[:-1]:
            p = proyecto / padre
            if p.is_symlink() or (p.exists() and not p.is_dir()):
                raise Problema(f"{padre} tiene que ser una carpeta, y es un enlace o un archivo")


def verificar(proyecto: Path, previo: dict) -> int:
    if not previo:
        print(f"{proyecto} no tiene una versión instalada", file=sys.stderr)
        return 1
    mal = []
    for rel, h in previo["archivos"].items():
        actual = huella(proyecto / rel)
        if actual != h:
            mal.append(f"{'falta' if actual is None else 'cambió'}: {rel}")
    if "adlc" in previo["proceso"]:
        if leer_json(proyecto / AJUSTES).get("env", {}).get("ADLC_CRITERIO") != CRITERIO:
            mal.append(f"falta ADLC_CRITERIO en {AJUSTES}")
    for m in mal:
        print(f"FAIL {m}")
    print(f"margara-toolkit {previo['version']} ({previo['commit'][:7]}): "
          + (f"{len(mal)} diferencias" if mal else "la copia está intacta"))
    return 1 if mal else 0


def vincular(proyecto: Path, previo: dict) -> int:
    if "mllc" not in previo.get("proceso", []):
        raise Problema("primero instalar el toolkit con --proceso mllc")
    datos = leer_json(proyecto / BINDINGS)
    etapas = datos.get("bindings")
    if not isinstance(etapas, dict) or not all(isinstance(e, dict) for e in etapas.values()):
        raise Problema(f"falta {BINDINGS}, o no tiene etapas: correr antes el bootstrap de ai-mllc")
    if not all(isinstance(e.get("support", []), list) for e in etapas.values()):
        raise Problema(f"{BINDINGS}: support tiene que ser una lista")
    propias = [f"{s}{SUFIJO}" for s in DOMINIOS[previo["dominio"]][1]]
    todas = {s for d in DOMINIOS.values() for s in d[1]}
    todas |= {f"{s}{SUFIJO}" for s in todas}
    con_toolkit = [n for n, e in etapas.items() if todas & set(e.get("support", []))]
    elegidas = con_toolkit or list(etapas)
    for nombre in elegidas:
        soporte = etapas[nombre].get("support", [])
        etapas[nombre]["support"] = [s for s in soporte if s not in todas] + propias
    (proyecto / BINDINGS).write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{', '.join(propias)} como soporte de: {', '.join(elegidas)}")
    return 0


def instalar(proyecto: Path, args: argparse.Namespace, previo: dict) -> int:
    if not previo and (senales := uso_sin_version(proyecto)):
        raise Problema("este proyecto ya usa el toolkit sin versión fija; no se migra:\n  " + "\n  ".join(senales))
    proceso = sorted(set(args.proceso or []) | set(previo.get("proceso", [])))
    dominio = args.dominio or previo.get("dominio")
    if not proceso:
        raise Problema("falta --proceso mllc o --proceso adlc")
    if "mllc" in proceso and not dominio:
        raise Problema(f"con mllc hace falta --dominio: {', '.join(DOMINIOS)}")
    if "mllc" not in proceso and dominio:
        raise Problema("--dominio solo se usa con --proceso mllc")

    tag = elegir_tag(args.version)
    version = tag.removeprefix("v")
    with tempfile.TemporaryDirectory() as tmp:
        fuente, obra = Path(tmp, "fuente"), Path(tmp, "obra")
        fuente.mkdir()
        extraer(tag, fuente)
        preparar(fuente, obra, version, proceso, dominio)
        nuevos = {rel: huella(obra / rel) for rel in archivos(obra)}
        viejos = previo.get("archivos", {})

        # Todo lo que puede fallar se revisa antes de escribir.
        revisar_rutas(proyecto, sorted({*nuevos, *viejos, MANIFIESTO, AJUSTES}))
        ajustes = con_criterio(leer_json(proyecto / AJUSTES)) if "adlc" in proceso else None
        ajenos = []
        for rel in sorted({*nuevos, *viejos}):
            actual = huella(proyecto / rel)
            if actual == "carpeta":
                raise Problema(f"{rel} es una carpeta y ahí va un archivo")
            if actual not in (None, viejos.get(rel), nuevos.get(rel)):
                ajenos.append(rel)
        if ajenos and not args.pisar:
            raise Problema("estos archivos tienen cambios del proyecto, o no los puso este instalador:\n  "
                           + "\n  ".join(ajenos)
                           + "\nNo se escribió nada. Con --pisar se reemplazan: guardar antes lo que haga falta.")

        for rel in viejos:
            if rel not in nuevos:
                (proyecto / rel).unlink(missing_ok=True)
                padre = (proyecto / rel).parent
                while padre != proyecto / ".claude" and padre.is_dir() and not any(padre.iterdir()):
                    padre.rmdir()
                    padre = padre.parent
        for rel in nuevos:
            destino = proyecto / rel
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.unlink(missing_ok=True)
            shutil.copy2(obra / rel, destino, follow_symlinks=False)

    if ajustes is not None:
        (proyecto / AJUSTES).write_text(json.dumps(ajustes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    commit = git("rev-parse", f"{tag}^{{commit}}").decode().strip()
    datos = {"version": version, "commit": commit, "proceso": proceso, "dominio": dominio, "archivos": nuevos}
    (proyecto / MANIFIESTO).write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    antes = previo.get("version")
    print(f"margara-toolkit {version} instalado en {proyecto}" + (f" (antes {antes})" if antes else ""))
    if antes and antes != version:
        print(f"Revisar qué cambió desde {antes} en CHANGELOG.md del toolkit y volver a correr los chequeos.")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("proyecto", help="Carpeta del proyecto")
    p.add_argument("--proceso", nargs="+", choices=("mllc", "adlc"), help="Qué proceso usa el proyecto: mllc (modelos de ML), adlc (agentes) o los dos")
    p.add_argument("--dominio", choices=tuple(DOMINIOS), help="Dominio del modelo, con mllc")
    p.add_argument("--version", help="Versión a instalar (por defecto, la última)")
    p.add_argument("--pisar", action="store_true", help="Reemplazar archivos que cambió el proyecto")
    accion = p.add_mutually_exclusive_group()
    accion.add_argument("--verificar", action="store_true", help="Solo comparar la copia con lo instalado")
    accion.add_argument("--vincular", action="store_true", help="Solo poner las skills de la copia en mllc-bindings.json")
    args = p.parse_args()
    proyecto = Path(args.proyecto).expanduser().resolve()
    try:
        if not proyecto.is_dir():
            raise Problema(f"no existe la carpeta {proyecto}")
        if (proyecto / "adapters/mllc/compose.py").is_file():
            raise Problema("esa carpeta es el toolkit; indicar la del proyecto")
        previo = leer_json(proyecto / MANIFIESTO)
        if args.verificar:
            return verificar(proyecto, previo)
        return vincular(proyecto, previo) if args.vincular else instalar(proyecto, args, previo)
    except Problema as e:
        print(f"No se pudo: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
