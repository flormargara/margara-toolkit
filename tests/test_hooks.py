"""Hooks que bloquean el entrenamiento y el cierre."""

from __future__ import annotations

import json
import shlex
import subprocess
import unittest

from _util import ROOT, CheckTest, run, script

UNIVERSE = script("ml-foundations", "check_universe.py")
CARD = script("ml-foundations", "check_model_card.py")


def payload(command: str) -> str:
    return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})


class TrainingHookTest(CheckTest):
    def universe(self, val_date: str = "2025-09-30") -> None:
        rows = [[i, "2025-06-30", "train"] for i in range(10)] + [[i, val_date, "val"] for i in range(20, 30)]
        self.csv("u.csv", ["id", "fecha_corte", "split"], rows)

    def hook(self, command: str, *extra, pattern: str = r"python3? .*src/train", stdin: str | None = None):
        # cwd distinto del proyecto: la ruta del universo se resuelve con CLAUDE_PROJECT_DIR.
        return run(UNIVERSE, "u.csv", "--horizon-days", 30, "--last-data-date", "2026-03-31", "--order", "train,val",
                   "--hook", "--training-cmd", pattern, *extra, stdin=stdin or payload(command),
                   cwd=ROOT, env={"CLAUDE_PROJECT_DIR": str(self.tmp)})

    def test_universo_sano_deja_entrenar(self):
        self.universe()
        self.assertPasses(self.hook("python3 src/train.py"))

    def test_universo_con_fallas_bloquea(self):
        self.universe(val_date="2025-07-01")
        r = self.hook("uv run python src/train.py --trials 50")
        self.assertFails(r, "Entrenamiento bloqueado", "horizonte train → val", code=2)
        self.assertIn("horizonte", r.stderr)  # Claude solo recibe stderr

    def test_otros_comandos_pasan(self):
        self.universe(val_date="2025-07-01")
        self.assertPasses(self.hook("git diff src/train.py"))

    def test_lo_que_no_se_puede_verificar_bloquea(self):
        self.assertFails(self.hook("python src/train.py"), "no se pudo verificar", code=2)
        self.csv("u.csv", ["id", "split"], [[1, "train"]])
        self.assertFails(self.hook("python src/train.py"), "columnas ausentes", code=2)
        self.csv("u.csv", ["id", "fecha_corte", "split"], [[1, "ayer", "train"]])
        self.assertFails(self.hook("python src/train.py"), "fecha no reconocida", code=2)
        self.assertFails(self.hook("", stdin="no es json"), code=2)
        self.assertFails(self.hook("python src/train.py", pattern="("), code=2)


class ModelCardTest(CheckTest):
    def setUp(self) -> None:
        super().setUp()
        self.git("init", "-q")
        for d in ("src", "docs"):
            (self.tmp / d).mkdir()
        self.first = self.commit("código", src="v1")

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
            cwd=self.tmp, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, message: str, src: str | None = None, anchor: str | None = None) -> str:
        if src:
            self.text("src/model.py", src)
        if anchor:
            self.text("docs/card.md", f"# Ficha\n<!-- doc-anchor: repo=r rama=main commit={anchor} revisado=2026-12-20 -->\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "--short=7", "HEAD")

    def check(self, code: str = "src"):
        return run(CARD, "docs/card.md", "--code", code, cwd=self.tmp)

    def hook(self, command: str):
        return run(CARD, "docs/card.md", "--code", "src", "--hook", stdin=payload(command),
                   cwd=ROOT, env={"CLAUDE_PROJECT_DIR": str(self.tmp)})

    def test_ficha_al_dia(self):
        self.commit("ficha", anchor=self.first)
        self.assertPasses(self.check())
        self.assertPasses(self.hook("git push"))

    def test_codigo_posterior(self):
        self.commit("ficha", anchor=self.first)
        self.commit("cambia el target", src="v2")
        self.assertFails(self.check(), "1 commits", "cambia el target")
        for command in ("git push -u origin rama", "git -C . push", "gh pr create --fill", "cd x && git push"):
            self.assertFails(self.hook(command), "Cierre bloqueado", "cambia el target", code=2)
        for command in ("git status", "git commit -m 'antes del push'", "git stash push", "python src/model.py"):
            self.assertPasses(self.hook(command))

    def test_codigo_y_ancla_en_el_mismo_commit(self):
        self.commit("modelo y ficha", src="v2", anchor=self.first)
        self.assertPasses(self.check())

    def test_ancla_que_se_saltea_un_commit(self):
        self.commit("sin revisar", src="v2")
        self.commit("ficha", anchor=self.first)
        self.assertFails(self.check(), "sin revisar")

    def test_cambiar_la_ficha_sin_el_ancla_no_alcanza(self):
        self.commit("ficha", anchor=self.first)
        card = self.tmp / "docs/card.md"
        card.write_text(card.read_text(encoding="utf-8") + "texto\n", encoding="utf-8")
        self.commit("código y texto", src="v2")
        self.assertFails(self.check(), "código y texto")

    def test_commit_del_ancla_perdido_por_un_squash(self):
        self.commit("squash", src="v2", anchor="abcdef1")
        r = self.check()
        self.assertPasses(r)
        self.assertIn("no existe en este repo", r.stdout)
        self.commit("después", src="v3")
        self.assertFails(self.check(), "después")

    def test_ficha_ausente_o_sin_completar(self):
        self.assertFails(self.check(), "no existe la ficha")
        self.assertFails(self.hook("git push"), "no existe la ficha", code=2)
        self.commit("plantilla", anchor="<sha corto>")
        self.assertFails(self.check(), "sin completar")

    def test_ruta_de_codigo_inexistente(self):
        self.commit("ficha", anchor=self.first)
        self.assertFails(self.check(code="scr"), "no hay archivos versionados")

    def test_commit_y_push_juntos(self):
        self.commit("ficha", anchor=self.first)
        self.text("src/model.py", "v2")
        self.assertPasses(self.hook("git push"))
        self.assertFails(self.hook("git commit -am x && git push"), "subir en otro comando", code=2)


class SettingsTest(CheckTest):
    def test_los_ejemplos_nombran_chequeos_que_existen(self):
        for path in sorted((ROOT / "adapters/claude").glob("settings*.json")):
            for groups in json.loads(path.read_text(encoding="utf-8"))["hooks"].values():
                for command in (h["command"] for g in groups for h in g["hooks"]):
                    args = shlex.split(command)
                    check = ROOT / args[1].replace("$HOME/projects/margara-toolkit/", "")
                    self.assertTrue(check.is_file(), command)
                    # Con un comando o un archivo cualquiera, los argumentos se aceptan y el hook no bloquea.
                    self.assertPasses(run(check, *args[2:], stdin=payload("ls"), cwd=self.tmp))


if __name__ == "__main__":
    unittest.main()
