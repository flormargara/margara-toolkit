"""Tests de domains/agents/checks/compare_evals.py."""

from __future__ import annotations

import unittest

from _util import CheckTest, run, script

COMPARE = script("agents", "compare_evals.py")
OK, MINOR, GRAVE = "correcto", "omitido", "error_silencioso"


class CompareEvalsTest(CheckTest):
    HEADER = ["caso", "repeticion", "resultado"]

    def runs(self, n: int = 24, reps: int = 3, **changes):
        """n casos que pasan siempre, salvo los de changes: c03=[resultado por repetición]."""
        rows = []
        for i in range(n):
            case = f"c{i:02d}"
            for r, result in enumerate(changes.get(case, [OK] * reps), 1):
                rows.append([case, r, result])
        return rows

    def compare(self, base, cand, *args):
        return run(COMPARE, self.csv("base.csv", self.HEADER, base), self.csv("cand.csv", self.HEADER, cand), *args)

    def test_iguales(self):
        r = self.compare(self.runs(), self.runs())
        self.assertPasses(r)
        self.assertNotIn("WARN", r.stdout)

    def test_corrige_un_error_grave(self):
        r = self.compare(self.runs(c03=[GRAVE] * 3), self.runs())
        self.assertPasses(r)
        self.assertIn("1 en la base, 0 en la candidata", r.stdout)
        self.assertIn("no se distingue del azar", r.stdout)  # un solo caso no mueve el promedio

    def test_un_error_grave_no_se_compensa_con_el_promedio(self):
        base = self.runs(**{f"c{i:02d}": [MINOR] * 3 for i in range(10)})
        r = self.compare(base, self.runs(c20=[OK, OK, GRAVE]))
        self.assertFails(r, "1 casos con error grave", "Nuevos: c20")
        self.assertIn("se distingue del azar", r.stdout)

    def test_error_grave_que_ya_estaba(self):
        rows = self.runs(c03=[GRAVE] * 3)
        self.assertFails(self.compare(rows, rows), "Ya estaban en la base")
        self.assertPasses(self.compare(rows, rows, "--max-grave", "1"))

    def test_caso_roto(self):
        self.assertFails(self.compare(self.runs(), self.runs(c05=[MINOR] * 3)), "ahora fallan siempre: c05")

    def test_un_caso_que_empeora_a_medias_avisa(self):
        r = self.compare(self.runs(), self.runs(c05=[OK, OK, "falla"]))
        self.assertPasses(r)
        self.assertIn("WARN  1 casos empeoraron a medias", r.stdout)

    def test_muchos_casos_empeoran_un_poco(self):
        worse = {f"c{i:02d}": [OK, OK, MINOR] for i in range(8)}
        self.assertFails(self.compare(self.runs(), self.runs(**worse)), "el promedio empeoró")

    def test_muchas_diferencias_usa_sorteos(self):
        worse = {f"c{i:02d}": [OK, OK, MINOR] for i in range(20)}
        self.assertFails(self.compare(self.runs(), self.runs(**worse)), "el promedio empeoró")

    def test_sacar_casos_o_corridas_no_mejora(self):
        self.assertFails(self.compare(self.runs(c03=[MINOR] * 3), [r for r in self.runs() if r[0] != "c03"]),
                         "no tiene 1 casos de la base: c03")
        self.assertFails(self.compare(self.runs(), self.runs(c03=[OK, OK])), "menos repeticiones en 1 casos: c03")

    def test_casos_nuevos_no_se_comparan_pero_sus_graves_cuentan(self):
        r = self.compare(self.runs(), self.runs(n=25))
        self.assertPasses(r)
        self.assertIn("solo están en la candidata", r.stdout)
        self.assertFails(self.compare(self.runs(), self.runs(n=25, c24=[GRAVE] * 3)), "Nuevos: c24")

    def test_varios_campos_por_corrida(self):
        header = [*self.HEADER, "campo"]
        good = [[f"c{i:02d}", r, OK, f] for i in range(20) for r in (1, 2, 3) for f in ("a", "b")]
        bad = [[c, r, "duda" if (c, f) == ("c01", "b") else x, f] for c, r, x, f in good]
        base, cand = self.csv("b.csv", header, good), self.csv("c.csv", header, bad)
        self.assertFails(run(COMPARE, base, cand), "ahora fallan siempre: c01")
        self.assertPasses(run(COMPARE, base, cand, "--ok", "correcto,duda"))

    def test_pocos_casos_y_repeticiones_avisa(self):
        r = self.compare(self.runs(n=5, reps=1), self.runs(n=5, reps=1))
        self.assertPasses(r)
        self.assertIn("5 casos comparables", r.stdout)
        self.assertIn("1 repeticiones", r.stdout)

    def test_filas_por_revisar_no_se_comparan(self):
        r = self.compare(self.runs(), self.runs(c04=[OK, "revisar", OK]))
        self.assertFails(r, "PENDIENTE candidata", "c04", code=3)
        self.assertNotIn("Veredicto", r.stdout)
        r = self.compare(self.runs(c01=["revisar"] * 3), self.runs())
        self.assertFails(r, "PENDIENTE base", "c01", code=3)

    def test_revisar_con_otro_nombre_o_apagado(self):
        rows = self.runs(c04=[OK, "dudoso", OK])
        self.assertFails(self.compare(self.runs(), rows, "--revisar", "dudoso"), "PENDIENTE", code=3)
        # Sin --revisar, "revisar" es una falla menor: c04 empeora a medias y solo avisa.
        r = self.compare(self.runs(), self.runs(c04=[OK, "revisar", OK]), "--revisar", "")
        self.assertPasses(r)
        self.assertIn("empeoraron a medias", r.stdout)

    def test_entradas_que_no_se_pueden_comparar(self):
        rows = self.runs()
        self.assertFails(self.compare(rows, [*rows, rows[0]]), "fila repetida", code=2)
        self.assertFails(self.compare(rows, [["x", 1, OK]]), "casos en común", code=2)
        self.assertFails(self.compare(rows, [["c00", 1, ""]]), "no pueden estar vacíos", code=2)
        self.assertFails(self.compare(rows, rows, "--ok", "pass"), "revisar los nombres", code=2)
        self.assertFails(self.compare(rows, rows, "--ok", OK, "--grave", OK), "no puede ser", code=2)
        self.assertFails(self.compare(rows, rows, "--revisar", OK), "no puede ser --revisar", code=2)
        self.assertFails(run(COMPARE, self.tmp / "no.csv", self.tmp / "no.csv"), "no se pudo leer", code=2)


if __name__ == "__main__":
    unittest.main()
