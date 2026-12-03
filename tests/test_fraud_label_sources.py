"""Tests de domains/fraud/checks/check_label_sources.py."""

from __future__ import annotations

import unittest

from _util import CheckTest, run, script

SOURCES = script("fraud", "check_label_sources.py")


class LabelSourcesTest(CheckTest):
    HEADER = ["id", "fecha", "tarjeta", "target", "fuente", "bloqueado", "fin"]
    ARGS = ("--confirmed", "investigacion,contracargo", "--unconfirmed", "desconocimiento",
            "--legit", "revision_legitima", "--neutral", "alerta,reintegro")
    SINCE = ("--entity-col", "tarjeta", "--date-col", "fecha", "--propagation", "since-first")

    def healthy(self):
        return [
            [1, "2026-01-05 10:00", "A", 0, "", 0, ""],
            [2, "2026-01-06 10:00", "A", 1, "investigacion|alerta", 0, ""],
            [3, "2026-01-06 11:00", "A", 1, "Contracargo", 0, ""],
            [4, "2026-01-07 10:00", "B", 1, "desconocimiento|reintegro", 0, ""],
            [5, "2026-01-07 11:00", "C", 0, "alerta", 0, ""],
            [6, "2026-01-07 12:00", "C", 0, "desconocimiento|revision_legitima", 0, ""],
            [7, "2026-01-08 10:00", "D", "", "sospecha", 1, ""],
            [8, "2026-01-08 11:00", "E", 0, "revision_legitima", 1, ""],
            [9, "2026-01-08 12:00", "F", 1, "investigacion", 1, ""],
        ]

    def check(self, rows, *args):
        return run(SOURCES, self.csv("u.csv", self.HEADER, rows), *self.ARGS, *args)

    def test_target_sano(self):
        r = self.check(self.healthy(), "--blocked-col", "bloqueado", "--id-col", "id",
                       "--max-unconfirmed", "0.25", *self.SINCE)
        self.assertPasses(r)
        self.assertIn("positivos sin confirmar: 1 de 4 (25%)", r.stdout)

    def test_positivo_sin_fuente_permitida(self):
        # Ni una alerta, ni un reintegro, ni una fuente sin declarar, ni ninguna alcanzan.
        for source in ("alerta", "reintegro", "sospecha", ""):
            with self.subTest(source=source):
                rows = self.healthy() + [[10, "2026-01-09", "G", 1, source, 0, ""]]
                self.assertFails(self.check(rows), "positivos sin una fuente permitida: 1 (línea 11")

    def test_positivo_cerrado_como_legitimo(self):
        rows = self.healthy() + [[10, "2026-01-09", "G", 1, "desconocimiento|revision_legitima", 0, ""]]
        self.assertFails(self.check(rows), "cierra como legítimos: 1")

    def test_indeterminado_como_legitimo(self):
        for source in ("desconocimiento", "investigacion", "sospecha"):
            with self.subTest(source=source):
                rows = self.healthy() + [[10, "2026-01-09", "G", 0, source, 0, ""]]
                self.assertFails(self.check(rows), "sin declarar, sin cierre: 1")

    def test_demasiados_sin_confirmar(self):
        r = self.check(self.healthy(), "--max-unconfirmed", "0.2", "--date-col", "fecha")
        self.assertFails(r, "FAIL  positivos sin confirmar: 1 de 4 (25%), máximo 20%", "2026-01 25% de 4")

    def test_avisa_el_mes_aunque_el_total_pase(self):
        rows = self.healthy() + [[10, "2026-02-09", "G", 1, "desconocimiento", 0, ""]]
        r = self.check(rows, "--max-unconfirmed", "0.5", "--date-col", "fecha")
        self.assertPasses(r)
        self.assertIn("WARN  meses sobre el máximo sin confirmar: 2026-02 100% de 1", r.stdout)

    def test_bloqueado_sin_resultado(self):
        for target, source in ((0, ""), (1, "desconocimiento")):
            with self.subTest(target=target):
                rows = self.healthy() + [[10, "2026-01-09", "G", target, source, 1, ""]]
                self.assertPasses(self.check(rows))
                self.assertFails(self.check(rows, "--blocked-col", "bloqueado"),
                                 "bloqueados con target y sin resultado probado, de 4 bloqueados: 1")

    def test_mismo_evento_con_targets_distintos(self):
        rows = self.healthy() + [[1, "2026-01-05 10:00", "A", "", "", 0, ""]]
        self.assertFails(self.check(rows, "--id-col", "id"), "targets distintos: 1 (ej.: 1)")

    def test_propagacion_desde_el_primer_fraude(self):
        rows = self.healthy() + [[10, "2026-01-06 15:00", "A", 0, "", 0, ""]]
        self.assertFails(self.check(rows, *self.SINCE), "primer fraude de su entidad: 1, en 1 entidades (ej.: A)")
        r = self.check(rows, "--entity-col", "tarjeta")
        self.assertPasses(r)
        self.assertIn("entidades con fraudes y legítimos: 1", r.stdout)

    def test_propagacion_termina_con_el_bloqueo(self):
        rows = self.healthy() + [[10, "2026-01-20 15:00", "A", 0, "", 0, ""]]
        rows[1][6] = "2026-01-10"
        self.assertPasses(self.check(rows, *self.SINCE, "--until-col", "fin"))
        # Un legítimo el mismo día del fin, informado sin hora, todavía está adentro.
        rows[-1][1] = "2026-01-10 09:00"
        self.assertFails(self.check(rows, *self.SINCE, "--until-col", "fin"), "primer fraude de su entidad: 1")

    def test_propagacion_por_entidad(self):
        self.assertFails(self.check(self.healthy(), "--entity-col", "tarjeta", "--propagation", "entity"),
                         "legítimos en entidades con fraude: 1")

    def test_sin_positivos(self):
        self.assertFails(self.check([r for r in self.healthy() if r[3] != 1]), "no hay ningún positivo")

    def test_fuente_en_dos_grupos(self):
        path = self.csv("u.csv", self.HEADER, self.healthy())
        self.assertFails(run(SOURCES, path, "--confirmed", "a,b", "--legit", "B"), "'b' está declarada en dos grupos")

    def test_propagacion_sin_columnas(self):
        self.assertFails(self.check(self.healthy(), "--propagation", "entity"), "necesita --entity-col")


if __name__ == "__main__":
    unittest.main()
