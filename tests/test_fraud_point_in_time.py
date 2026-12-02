"""Tests de domains/fraud/checks/check_point_in_time.py."""

from __future__ import annotations

import random
import unittest
from datetime import datetime, timedelta

from _util import CheckTest, run, script

POINT_IN_TIME = script("fraud", "check_point_in_time.py")


class PointInTimeTest(CheckTest):
    LOG = ["id", "fecha_evento", "cuenta", "comercio", "dispositivo", "tipo", "monto", "fecha_etiqueta"]
    SPEC = ["feature", "op", "entidad", "ventana", "valor", "demora", "filtro", "vacio"]
    FEATURES = [
        ["cnt_24h", "cnt", "cuenta", "24H", "", "", "", ""],
        ["sum_7d", "sum", "cuenta", "7D", "monto", "", "", ""],
        ["avg_7d", "avg", "cuenta", "7D", "monto", "", "", ""],
        ["disp_7d", "distinct", "cuenta", "7D", "dispositivo", "", "", ""],
        ["nuevo_disp", "new", "cuenta+dispositivo", "30D", "", "", "", ""],
        ["transf_7d", "cnt", "cuenta", "7D", "", "", "tipo=transferencia", ""],
        ["riesgo_com", "fraud_rate", "comercio", "30D", "", "7D", "", ""],
    ]

    def setUp(self):
        super().setUp()
        rng = random.Random(3)
        t0 = datetime(2026, 1, 1)
        self.log = []
        for i in range(2500):
            t = t0 + timedelta(minutes=rng.randrange(120 * 24 * 60))
            label = t + timedelta(days=rng.randint(1, 40)) if rng.random() < 0.10 else None
            self.log.append([i, t, f"c{rng.randrange(25)}", f"m{rng.randrange(8)}", f"d{rng.randrange(40)}",
                             rng.choice(["transferencia", "compra"]), rng.randint(1, 900), label])

    def compute(self, ev, own=False, whole_day=False, future_labels=False, delay=7):
        """Cálculo independiente del chequeo, por fuerza bruta, con errores opcionales."""
        def prior(e, days, lag=0):
            end = ev[1] - timedelta(days=lag)
            if e[0] == ev[0]:
                return own
            if whole_day and e[1].date() == ev[1].date():
                return True
            return end - timedelta(days=days) <= e[1] < end

        mine = [e for e in self.log if e[2] == ev[2]]
        week = [e for e in mine if prior(e, 7)]
        shop = [e for e in self.log if e[3] == ev[3] and prior(e, 30, delay)]
        bad = [e for e in shop if e[7] and (future_labels or e[7] < ev[1])]
        return [ev[0], sum(prior(e, 1) for e in mine), sum(e[6] for e in week),
                sum(e[6] for e in week) / len(week) if week else "", len({e[4] for e in week}),
                int(not any(prior(e, 30) for e in mine if e[4] == ev[4])),
                sum(e[5] == "transferencia" for e in week), len(bad) / len(shop) if shop else ""]

    def check(self, rows=None, *args, spec=None, **errors):
        if rows is None:
            rows = [self.compute(e, **errors) for e in self.log[::10]]
        log = [[r[0], r[1].isoformat(sep=" "), *r[2:7], r[7].isoformat(sep=" ") if r[7] else ""] for r in self.log]
        return run(POINT_IN_TIME, "--log", self.csv("log.csv", self.LOG, log),
                   "--dataset", self.csv("data.csv", ["id", *(f[0] for f in self.FEATURES)], rows),
                   "--spec", self.csv("spec.csv", self.SPEC, spec or self.FEATURES), *args)

    def test_features_correctas(self):
        r = self.check()
        self.assertPasses(r)
        for f in self.FEATURES:
            self.assertIn(f"{f[0]}: coincide en", r.stdout)

    def test_incluye_el_evento_actual(self):
        self.assertFails(self.check(own=True), "cnt_24h: incluye el evento actual",
                         "sum_7d: incluye el evento actual", "nuevo_disp: incluye el evento actual")

    def test_incluye_el_dia_entero(self):
        self.assertFails(self.check(whole_day=True, own=True), "sum_7d: incluye el día entero del evento")

    def test_etiquetas_que_no_se_conocian(self):
        r = self.check(future_labels=True)
        self.assertFails(r, "riesgo_com: usa etiquetas que todavía no se conocían")
        self.assertIn("cnt_24h: coincide", r.stdout)

    def test_no_respeta_la_demora(self):
        self.assertFails(self.check(delay=0), "riesgo_com: no respeta la demora")

    def test_la_tolerancia_no_tapa_un_leakage_explicado(self):
        sample = self.log[::10]
        rows = [self.compute(e) for e in sample]
        i = next(i for i, e in enumerate(sample) if e[1] > datetime(2026, 3, 1))
        rows[i] = self.compute(sample[i], own=True)
        self.assertFails(self.check(rows, "--max-mismatch", "0.5"), "cnt_24h: incluye el evento actual, en 1 de")

    def test_diferencia_sin_causa_conocida(self):
        sample = self.log[::10]
        rows = [self.compute(e) for e in sample]
        i = next(i for i, e in enumerate(sample) if e[1] > datetime(2026, 3, 1))
        rows[i][2] = 123456
        self.assertFails(self.check(rows), "sum_7d: 1 de", "sin una causa conocida")
        self.assertPasses(self.check(rows, "--max-mismatch", "0.05"))

    def test_etiquetas_sin_demora_declarada(self):
        spec = [f[:5] + ["", "", ""] if f[0] == "riesgo_com" else f for f in self.FEATURES]
        self.assertFails(self.check(spec=spec, delay=0), "riesgo_com: agrega etiquetas y no declara su demora")

    def test_evento_fuera_del_log(self):
        rows = [self.compute(e) for e in self.log[::10]]
        self.assertFails(self.check(rows + [[99999, *rows[0][1:]]]), "no están en el log: 1")

    def test_sin_historia_suficiente(self):
        self.assertFails(self.check(None, "--log-from", "2026-04-29"), "riesgo_com: ninguna fila con historia")

    def test_etiqueta_con_fecha_se_conoce_al_terminar_el_dia(self):
        # La etiqueta llega el mismo día del segundo evento: para ese evento todavía no cuenta.
        log = self.csv("l.csv", self.LOG, [
            [1, "2026-01-10 10:00", "c", "m", "d", "compra", 5, "2026-01-30"],
            [2, "2026-01-30 12:00", "c", "m", "d", "compra", 5, ""],
            [3, "2026-01-31 12:00", "c", "m", "d", "compra", 5, ""]])
        spec = self.csv("s.csv", self.SPEC, [["f", "fraud_cnt", "comercio", "30D", "", "7D", "", ""]])
        args = ("--log", log, "--spec", spec, "--log-from", "2025-01-01", "--dataset")
        self.assertPasses(run(POINT_IN_TIME, *args, self.csv("a.csv", ["id", "f"], [[2, 0], [3, 1]])))
        self.assertFails(run(POINT_IN_TIME, *args, self.csv("b.csv", ["id", "f"], [[2, 1], [3, 1]])),
                         "usa etiquetas que todavía no se conocían, en 1 de 2")

    def test_avisa_si_ninguna_fila_distingue(self):
        log = self.csv("l.csv", self.LOG, [[i, f"2026-01-{i:02d} 10:00", "c", "m", "d", "compra", 5, ""]
                                           for i in range(1, 29)])
        spec = self.csv("s.csv", self.SPEC, [["f", "fraud_rate", "comercio", "5D", "", "2D", "", ""]])
        r = run(POINT_IN_TIME, "--log", log, "--spec", spec,
                "--dataset", self.csv("a.csv", ["id", "f"], [[20, 0], [21, 0]]))
        self.assertPasses(r)
        self.assertIn("ninguna fila distingue", r.stdout)


if __name__ == "__main__":
    unittest.main()
