"""Tests de domains/fraud/checks/check_exploration.py."""

from __future__ import annotations

import random
import unittest
from datetime import date, timedelta

from _util import CheckTest, run, script

EXPLORATION = script("fraud", "check_exploration.py")
START = date(2026, 1, 1)


class ExplorationTest(CheckTest):
    HEADER = ["fecha", "score", "bloquearia", "paso", "propension", "monto", "regla_dura"]

    def decisions(self, n: int = 20000, real=lambda p, amount: p):
        """Se bloquea el 20% de mayor score; lo que supera 500 nunca se explora.

        real es la probabilidad con que de verdad se sortea, dada la registrada.
        """
        rng = random.Random(11)
        rows = []
        for i in range(n):
            score, amount = round(rng.random(), 4), rng.randint(1, 600)
            block = int(score >= 0.8)
            p = 1 if not block else 0 if amount > 500 else round(0.30 - 0.28 * (score - 0.8) / 0.2, 4)
            passed = int(rng.random() < (real(p, amount) if 0 < p < 1 else p))
            rows.append([(START + timedelta(days=i % 50)).isoformat(), score, block, passed, p, amount, 0])
        return rows

    def check(self, rows, *args):
        return run(EXPLORATION, self.csv("d.csv", self.HEADER, rows), "--max-amount", "500", *args)

    def first(self, rows, block, passed):
        return next(r for r in rows if r[2] == block and r[3] == passed and r[5] <= 500)

    def test_registro_sano(self):
        r = self.check(self.decisions(), "--max-daily-count", "40", "--max-daily-amount", "12000")
        self.assertPasses(r)
        self.assertIn("Sin medir (propensión 0)", r.stdout)

    def test_bloqueado_sin_score_ni_propension(self):
        rows = self.decisions()
        row = self.first(rows, 1, 0)
        row[1] = row[4] = ""
        self.assertFails(self.check(rows), "decisiones con datos vacíos: 1", "score 1", "propension 1")

    def test_se_deja_pasar_mas_de_lo_registrado(self):
        self.assertFails(self.check(self.decisions(real=lambda p, a: p * 1.5)),
                         "total: pasaron", "no se explica por azar")

    def test_se_eligen_los_montos_chicos(self):
        # El total coincide con la propensión, pero se dejan pasar los chicos y se frenan los grandes.
        r = self.check(self.decisions(real=lambda p, a: p * (1.6 if a <= 250 else 0.4)))
        self.assertFails(r, "FAIL  monto hasta", "FAIL  monto mayor que")
        self.assertNotIn("FAIL  total", r.stdout)

    def test_topes(self):
        rows = self.decisions()
        self.assertFails(self.check(rows, "--max-daily-count", "5"), "eventos explorados por día", "lo superan")
        self.assertFails(self.check(rows, "--max-daily-amount", "100"), "monto explorado por día")
        self.first(rows, 1, 1)[5] = 900
        self.assertFails(self.check(rows), "monto mayor que 500: 1")

    def test_propension_cero_sin_justificar(self):
        rows = self.decisions()
        row = self.first(rows, 1, 0)
        row[4] = 0
        self.assertFails(self.check(rows), "propensión 0 sin exclusión ni monto sobre el tope: 1")
        row[6] = 1
        self.assertPasses(self.check(rows, "--excluded-col", "regla_dura"))

    def test_resultados_imposibles(self):
        rows = self.decisions()
        self.first(rows, 0, 1)[3] = 0
        self.first(rows, 1, 0)[4] = 1
        self.assertFails(self.check(rows), "no pasaron o no tienen propensión 1: 1",
                         "resultado imposible según su propensión: 1")

    def test_propension_fuera_de_rango(self):
        rows = self.decisions()
        self.first(rows, 1, 1)[4] = 12
        self.assertFails(self.check(rows), "propensión fuera de [0, 1]: 1")

    def test_sin_exploracion(self):
        self.assertFails(self.check([r for r in self.decisions() if not r[2]]), "no hubo exploración")

    def test_pocos_casos_avisa(self):
        r = self.check(self.decisions(n=300))
        self.assertPasses(r)
        self.assertIn("mínimo sugerido 100", r.stdout)

    def test_el_azar_no_dispara_fallas(self):
        rows = self.decisions(n=3000)
        rng = random.Random(5)
        for _ in range(15):
            for r in rows:
                if r[2] and r[4]:
                    r[3] = int(rng.random() < r[4])
            self.assertPasses(self.check(rows))


if __name__ == "__main__":
    unittest.main()
