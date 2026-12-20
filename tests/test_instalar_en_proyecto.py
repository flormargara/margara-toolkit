"""Tests de scripts/instalar_en_proyecto.py, sobre un repo temporal con sus propios tags."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from _util import ROOT, CheckTest, run

PIEZAS = ("adapters", "domains", "shared", "scripts", "VERSION", "CHANGELOG.md")
UNIVERSE = ".claude/margara-toolkit/domains/ml-foundations/checks/check_universe.py"


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com",
                    "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                   check=True, capture_output=True)


def publicar(repo: Path, version: str) -> None:
    (repo / "VERSION").write_text(version + "\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "--allow-empty", "-m", version)
    git(repo, "tag", f"v{version}")


class InstalarTest(CheckTest):
    @classmethod
    def setUpClass(cls) -> None:
        cls._base = tempfile.TemporaryDirectory()
        cls.base = Path(cls._base.name) / "toolkit"
        cls.base.mkdir()
        for pieza in PIEZAS:
            if (ROOT / pieza).is_dir():
                shutil.copytree(ROOT / pieza, cls.base / pieza, symlinks=True,
                                ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy(ROOT / pieza, cls.base / pieza)
        git(cls.base, "init", "-q")
        publicar(cls.base, "0.1.0")

    @classmethod
    def tearDownClass(cls) -> None:
        cls._base.cleanup()

    def setUp(self) -> None:
        super().setUp()
        self.toolkit = self.tmp / "toolkit"
        shutil.copytree(self.base, self.toolkit, symlinks=True)
        self.proyecto = self.tmp / "proyecto"
        self.proyecto.mkdir()

    def instalar(self, *args: str):
        return run(self.toolkit / "scripts/instalar_en_proyecto.py", self.proyecto, *args)

    def foto(self) -> dict:
        return {p.relative_to(self.proyecto).as_posix(): os.readlink(p) if p.is_symlink() else p.read_bytes()
                for p in self.proyecto.rglob("*") if p.is_symlink() or p.is_file()}

    def test_mllc_deja_todo_en_el_proyecto(self):
        self.assertPasses(self.instalar("--proceso", "mllc", "--dominio", "collections"))
        catalogo = (self.proyecto / ".claude/mllc-golden-rules.md").read_text(encoding="utf-8")
        comandos = re.findall(r"python3 (\S+\.py)", catalogo)
        self.assertTrue(comandos)
        for c in comandos:
            self.assertTrue(c.startswith(".claude/margara-toolkit/domains/"), c)
            self.assertTrue((self.proyecto / c).is_file(), c)
        for skill in ("ml-practices", "credit-scoring-ml", "collections-ml"):
            carpeta = self.proyecto / ".claude/skills" / f"{skill}-proyecto"
            md = (carpeta / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(f"\nname: {skill}-proyecto\n", md)
            for enlace in (p for p in carpeta.iterdir() if p.is_symlink()):
                self.assertFalse(os.path.isabs(os.readlink(enlace)))
                self.assertTrue(enlace.resolve().is_relative_to(self.proyecto.resolve()))
                self.assertTrue(enlace.exists(), enlace)
        self.assertFalse((self.proyecto / ".claude/margara-toolkit/domains/fraud").exists())
        self.assertFalse((self.proyecto / ".claude/settings.json").exists())
        self.assertPasses(self.instalar("--verificar"))

    def test_el_proyecto_sigue_andando_si_se_mueve_y_no_hay_toolkit(self):
        self.assertPasses(self.instalar("--proceso", "mllc", "--dominio", "fraud"))
        shutil.rmtree(self.toolkit)
        self.proyecto = self.proyecto.rename(self.tmp / "otro-lugar")
        self.assertPasses(run(self.proyecto / UNIVERSE, "--help"))
        self.assertTrue((self.proyecto / ".claude/skills/fraud-ml-proyecto/references").exists())

    def test_adlc_agrega_el_criterio_sin_tocar_el_resto(self):
        ajustes = self.proyecto / ".claude/settings.json"
        ajustes.parent.mkdir()
        ajustes.write_text('{"permissions": {"ask": ["x"]}, "env": {"A": "1"}}', encoding="utf-8")
        self.assertPasses(self.instalar("--proceso", "adlc"))
        datos = json.loads(ajustes.read_text(encoding="utf-8"))
        self.assertEqual(datos["permissions"], {"ask": ["x"]})
        self.assertEqual(datos["env"]["A"], "1")
        self.assertTrue((self.proyecto / datos["env"]["ADLC_CRITERIO"] / "checks/compare_evals.py").is_file())
        self.assertFalse((self.proyecto / ".claude/mllc-golden-rules.md").exists())

    def test_sumar_adlc_conserva_mllc(self):
        self.assertPasses(self.instalar("--proceso", "mllc", "--dominio", "fraud"))
        self.assertPasses(self.instalar("--proceso", "adlc"))
        self.assertTrue((self.proyecto / ".claude/mllc-golden-rules.md").is_file())
        self.assertTrue((self.proyecto / ".claude/skills/agents-adlc-proyecto/SKILL.md").is_file())

    def test_un_cambio_en_el_toolkit_no_llega_hasta_actualizar(self):
        self.assertPasses(self.instalar("--proceso", "mllc", "--dominio", "ml-foundations"))
        antes = self.foto()
        checks = self.toolkit / "domains/ml-foundations/checks"
        (checks / "check_universe.py").write_text("print('nuevo')\n", encoding="utf-8")
        (checks / "psi.py").unlink()
        self.assertPasses(self.instalar("--version", "0.1.0"))  # sale del tag, no de la carpeta
        self.assertEqual(self.foto(), antes)

        shutil.copy(self.base / "domains/ml-foundations/checks/psi.py", checks / "psi.py")
        (checks / "check_concentration.py").rename(checks / "check_otro.py")
        catalogo = self.toolkit / "adapters/mllc/golden-rules/ml-foundations.md"
        catalogo.write_text(catalogo.read_text(encoding="utf-8").replace("check_concentration.py", "check_otro.py"),
                            encoding="utf-8")
        publicar(self.toolkit, "0.2.0")
        r = self.instalar()
        self.assertPasses(r)
        self.assertIn("antes 0.1.0", r.stdout)
        self.assertEqual((self.proyecto / UNIVERSE).read_text(encoding="utf-8"), "print('nuevo')\n")
        self.assertFalse((self.proyecto / UNIVERSE).with_name("check_concentration.py").exists())
        self.assertPasses(self.instalar("--verificar"))

    def test_no_pisa_lo_que_edito_el_proyecto(self):
        self.assertPasses(self.instalar("--proceso", "mllc", "--dominio", "ml-foundations"))
        catalogo = self.proyecto / ".claude/mllc-golden-rules.md"
        catalogo.write_text(catalogo.read_text(encoding="utf-8") + "\nregla propia\n", encoding="utf-8")
        antes = self.foto()
        publicar(self.toolkit, "0.2.0")
        self.assertFails(self.instalar(), "mllc-golden-rules.md", "No se escribió nada")
        self.assertEqual(self.foto(), antes)
        self.assertFails(self.instalar("--verificar"), "cambió: .claude/mllc-golden-rules.md")
        self.assertPasses(self.instalar("--pisar"))
        self.assertNotIn("regla propia", catalogo.read_text(encoding="utf-8"))

    def test_no_pisa_un_catalogo_que_no_instalo(self):
        (self.proyecto / ".claude").mkdir()
        (self.proyecto / ".claude/mllc-golden-rules.md").write_text("# Otro\n", encoding="utf-8")
        antes = self.foto()
        self.assertFails(self.instalar("--proceso", "mllc", "--dominio", "fraud"), "mllc-golden-rules.md")
        self.assertEqual(self.foto(), antes)

    def test_rechaza_proyectos_que_ya_lo_usaban(self):
        skills = self.proyecto / ".claude/skills"
        skills.mkdir(parents=True)
        enlace = skills / "ml-practices"
        enlace.symlink_to(Path.home() / ".agents/skills/ml-practices")
        for extra in ((), ("--pisar",)):
            self.assertFails(self.instalar("--proceso", "adlc", *extra), "no se migra", ".claude/skills/ml-practices")
        enlace.unlink()
        (self.proyecto / ".claude/mllc-golden-rules.md").write_text(
            "Generado desde margara-toolkit (adapters/mllc)\n", encoding="utf-8")
        self.assertFails(self.instalar("--proceso", "adlc", "--pisar"), "no se migra")

    def test_no_escribe_a_traves_de_un_enlace(self):
        afuera = self.tmp / "afuera"
        afuera.mkdir()
        (self.proyecto / ".claude").symlink_to(afuera)
        self.assertFails(self.instalar("--proceso", "adlc"), "es un enlace")
        self.assertEqual(list(afuera.iterdir()), [])

    def vincular(self, bindings: dict) -> dict:
        archivo = self.proyecto / ".claude/mllc-bindings.json"
        archivo.write_text(json.dumps({"bindings": bindings}), encoding="utf-8")
        self.assertPasses(self.instalar("--vincular"))
        primero = archivo.read_text(encoding="utf-8")
        self.assertPasses(self.instalar("--vincular"))
        self.assertEqual(archivo.read_text(encoding="utf-8"), primero)
        return json.loads(primero)["bindings"]

    def test_vincular_reemplaza_las_globales_donde_estaban(self):
        self.assertPasses(self.instalar("--proceso", "mllc", "--dominio", "credit-scoring"))
        b = self.vincular({"model": {"nuclear": "lab", "support": ["notebook-report", "ml-practices", "fraud-ml"]},
                           "understand": {"nuclear": "lake", "support": ["otra"]}})
        self.assertEqual(b["model"], {"nuclear": "lab", "support": [
            "notebook-report", "ml-practices-proyecto", "credit-scoring-ml-proyecto"]})
        self.assertEqual(b["understand"]["support"], ["otra"])

    def test_vincular_suma_a_todas_si_ninguna_las_nombra(self):
        self.assertPasses(self.instalar("--proceso", "mllc", "--dominio", "ml-foundations"))
        b = self.vincular({"model": {"nuclear": "lab", "support": ["x"]}, "deploy": {"nuclear": "d"}})
        self.assertEqual(b["model"]["support"], ["x", "ml-practices-proyecto"])
        self.assertEqual(b["deploy"]["support"], ["ml-practices-proyecto"])

    def test_vincular_necesita_instalar_y_el_bootstrap(self):
        self.assertFails(self.instalar("--vincular"), "primero instalar")
        self.assertPasses(self.instalar("--proceso", "mllc", "--dominio", "fraud"))
        self.assertFails(self.instalar("--vincular"), "bootstrap")

    def test_errores_de_uso(self):
        self.assertFails(self.instalar(), "falta --proceso")
        self.assertFails(self.instalar("--proceso", "mllc"), "hace falta --dominio")
        self.assertFails(self.instalar("--proceso", "adlc", "--version", "9.9.9"), "no existe la versión 9.9.9")
        self.assertFails(self.instalar("--verificar"), "no tiene una versión instalada")
        git(self.toolkit, "tag", "v0.3.0")
        self.assertFails(self.instalar("--proceso", "adlc"), "no coincide con su archivo VERSION")


class VersionTest(unittest.TestCase):
    def test_la_version_tiene_su_entrada_arriba_en_el_changelog(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        entradas = re.findall(r"^## (\S+)$", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
        self.assertEqual(entradas[0], version)


if __name__ == "__main__":
    unittest.main()
