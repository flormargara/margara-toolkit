"""Tests de los chequeos de domains/fraud/checks."""

from __future__ import annotations

import random
import unittest
from datetime import date, timedelta

from _util import ROOT, CheckTest, run, script

MATURITY = script("fraud", "label_maturity.py")
METRICS = script("fraud", "fraud_metrics.py")
LEAKAGE = script("ml-foundations", "check_leakage.py")
FRAUD_PATTERNS = ROOT / "domains" / "fraud" / "checks" / "forbidden_columns.example.txt"

START = date(2025, 1, 1)
EXTRACTED = "2026-11-30"


class LabelMaturityTest(CheckTest):
    HEADER = ["id", "canal", "fecha_evento", "fecha_etiqueta"]

    def events(self, days: int = 690, fraud_rate: float = 0.02, max_delay: dict | None = None,
               label_before_event: bool = False, extracted: date = date(2026, 11, 30)):
        """Eventos diarios; los fraudes reciben la etiqueta con demora uniforme hasta max_delay del canal.

        Las etiquetas posteriores a la extracción no se conocen todavía (quedan vacías).
        """
        max_delay = max_delay or {"tarjeta": 40, "transferencia": 20}
        rng = random.Random(7)
        rows, i = [], 0
        for day in range(days):
            ev = START + timedelta(days=day)
            for canal, top in max_delay.items():
                for _ in range(10):
                    i += 1
                    lab = ""
                    if rng.random() < fraud_rate:
                        d = ev + timedelta(days=rng.randint(0, top))
                        lab = d.isoformat() if d <= extracted else ""
                    rows.append([i, canal, ev.isoformat(), lab])
        if label_before_event:
            rows.append([i + 1, "tarjeta", "2025-06-10", "2025-06-01"])
        return self.csv("eventos.csv", self.HEADER, rows)

    def test_curva_y_horizonte(self):
        r = run(MATURITY, self.events(), "--channel-col", "canal", "--extracted", EXTRACTED)
        self.assertPasses(r)
        self.assertIn("horizonte sugerido", r.stdout)
        tarjeta = next(line for line in r.stdout.splitlines() if line.startswith("tarjeta"))
        transfer = next(line for line in r.stdout.splitlines() if line.startswith("transferencia"))
        self.assertTrue(tarjeta.rstrip().endswith("45d"), tarjeta)
        self.assertTrue(transfer.rstrip().endswith("30d"), transfer)

    def test_cohortes_maduras(self):
        r = run(MATURITY, self.events(), "--channel-col", "canal", "--extracted", EXTRACTED,
                "--train-until", "2026-06-30")
        self.assertPasses(r)

    def test_cohorte_inmadura(self):
        # Train hasta fines de noviembre: las cohortes recientes no tuvieron tiempo de madurar.
        r = run(MATURITY, self.events(), "--channel-col", "canal", "--extracted", EXTRACTED,
                "--train-until", "2026-11-15")
        self.assertFails(r, "cohorte 2026-11 (tarjeta)", "madurez")

    def test_madurez_por_canal(self):
        # A fin de octubre, transferencias (demora corta) ya maduró y tarjetas (demora larga) no.
        r = run(MATURITY, self.events(), "--channel-col", "canal", "--extracted", EXTRACTED,
                "--train-until", "2026-10-31")
        self.assertFails(r, "cohorte 2026-10 (tarjeta)")
        self.assertNotIn("cohorte 2026-10 (transferencia)", r.stdout)

    def test_etiqueta_anterior_al_evento(self):
        r = run(MATURITY, self.events(label_before_event=True), "--extracted", EXTRACTED)
        self.assertFails(r, "etiquetas con fecha anterior al evento: 1")

    def test_sin_etiquetas(self):
        path = self.csv("e.csv", self.HEADER, [[1, "tarjeta", "2026-01-01", ""]])
        self.assertFails(run(MATURITY, path), "no hay ninguna etiqueta")

    def test_sin_cohortes_viejas(self):
        # Todo el fraude es más reciente que la ventana: la curva no se puede medir.
        r = run(MATURITY, self.events(days=60), "--extracted", "2025-03-01")
        self.assertFails(r, "no se puede medir la curva")

    def test_canal_con_pocos_positivos_usa_la_curva_total(self):
        r = run(MATURITY, self.events(fraud_rate=0.002), "--channel-col", "canal",
                "--extracted", EXTRACTED, "--min-positives", "1000")
        self.assertPasses(r)
        self.assertIn("se usa la curva total", r.stdout)

    def test_curva_que_no_llega_a_la_madurez(self):
        r = run(MATURITY, self.events(max_delay={"tarjeta": 170}), "--extracted", EXTRACTED,
                "--days", "7,30,60", "--window", "180")
        self.assertPasses(r)
        self.assertIn("la curva no llega a 95%", r.stdout)


class FraudMetricsTest(CheckTest):
    HEADER = ["fecha_evento", "score", "target", "monto", "tarjeta"]

    def small(self, name="v.csv"):
        """Diez eventos en dos días: 3 fraudes de 100, 300 y 600; con umbral 0.8 se alertan 3 (2 fraudes)."""
        rows = [["2026-01-01 10:00:00", 0.95, 1, 100, "A"], ["2026-01-01", 0.90, 0, 50, "B"],
                ["2026-01-01", 0.30, 1, 600, "C"], ["2026-01-01", 0.20, 0, 50, "D"],
                ["2026-01-01", 0.10, 0, 50, "E"],
                ["2026-01-02", 0.80, 1, 300, "F"], ["2026-01-02", 0.40, 0, 50, "G"],
                ["2026-01-02", 0.25, 0, 50, "H"], ["2026-01-02", 0.15, 0, 50, "I"],
                ["2026-01-02", 0.05, 0, 50, "J"]]
        return self.csv(name, self.HEADER, rows)

    def total(self, result) -> dict:
        lines = result.stdout.splitlines()
        head = next(line for line in lines if line.startswith("período"))
        row = next(line for line in lines if line.startswith("(total)"))
        cells = lambda line: [line[12 + i:23 + i].strip() for i in range(0, len(line) - 12, 11)]
        return dict(zip(cells(head), cells(row)))

    def test_valores_a_mano(self):
        r = run(METRICS, self.small(), "--threshold", "0.8", "--amount-col", "monto",
                "--review-cost", "10", "--fp-cost", "20")
        self.assertPasses(r)
        t = self.total(r)
        self.assertEqual((t["alertas"], t["recall"], t["precis."], t["FP/fraude"], t["FPR"], t["% monto"]),
                         ("3", "66.7%", "66.7%", "0.5", "14.286%", "40.0%"))
        # 3 alertas × 10 + 1 FP × 20 + 600 no detectados = 650, contra 1000 sin modelo.
        self.assertEqual((t["costo"], t["ahorro"]), ("650", "35.0%"))
        # PR-AUC: (1/1 + 2/3 + 3/5) / 3
        self.assertIn("PR-AUC 0.7556", r.stdout)

    def test_umbral_por_tasa_de_alertas_sin_referencia(self):
        r = run(METRICS, self.small(), "--alert-rate", "0.3")
        self.assertPasses(r)
        self.assertIn("Umbral: 0.8 ", r.stdout)
        self.assertIn("resultado optimista", r.stdout)

    def test_umbral_sale_de_la_referencia(self):
        ref = self.csv("ref.csv", ["score", "target"], [[i / 10, int(i == 9)] for i in range(10)])
        r = run(METRICS, self.small(), "--alert-rate", "0.1", "--reference", ref)
        self.assertPasses(r)
        self.assertIn("Umbral: 0.9 ", r.stdout)
        self.assertNotIn("optimista", r.stdout)

    def test_empates_no_se_parten(self):
        rows = [["2026-01-01", 0.9 if i < 5 else 0.1, int(i == 0), 1, i] for i in range(10)]
        path = self.csv("v.csv", self.HEADER, rows)
        self.assertFails(run(METRICS, path, "--alert-rate", "0.3"), "demasiados scores empatados")
        r = run(METRICS, path, "--alert-rate", "0.5")
        self.assertPasses(r)
        self.assertEqual(self.total(r)["alertas"], "5")

    def test_capacidad_superada_en_un_periodo(self):
        args = ["--threshold", "0.8", "--period", "day"]
        self.assertFails(run(METRICS, self.small(), *args, "--review-capacity", "1"), "superada en 2026-01-01 (2.0)")
        self.assertPasses(run(METRICS, self.small(), *args, "--review-capacity", "2"))

    def test_pico_sobre_la_capacidad_avisa(self):
        r = run(METRICS, self.small(), "--threshold", "0.8", "--review-capacity", "1.5")
        self.assertPasses(r)
        self.assertIn("el día pico tiene 2 alertas", r.stdout)

    def test_fpr_que_sube_despues_de_fijar_el_umbral(self):
        ref = self.csv("ref.csv", ["score", "target"], [[i / 100, 0] for i in range(100)])
        val = [[f"2026-0{m}-01", i / 100 + (0.2 if m == 2 else 0), int(i == 99), 1, i]
               for m in (1, 2) for i in range(100)]
        r = run(METRICS, self.csv("v.csv", self.HEADER, val), "--fpr", "0.05", "--reference", ref)
        self.assertFails(r, "superado en 2026-02")
        self.assertNotIn("2026-01 (", r.stdout)

    def test_indeterminados_cuentan_como_alerta_y_no_como_legitimos(self):
        rows = [["2026-01-01", 0.9, 1, 1, "A"], ["2026-01-01", 0.8, "", 1, "B"], ["2026-01-01", 0.1, 0, 1, "C"]]
        r = run(METRICS, self.csv("v.csv", self.HEADER, rows), "--threshold", "0.5")
        self.assertPasses(r)
        t = self.total(r)
        self.assertEqual((t["alertas"], t["precis."], t["FPR"]), ("2", "100.0%", "0.000%"))
        self.assertIn("1 filas sin target", r.stdout)

    def test_fila_sin_score(self):
        rows = [["2026-01-01", "", 1, 1, "A"], ["2026-01-01", 0.8, 1, 1, "B"], ["2026-01-01", 0.1, 0, 1, "C"]]
        self.assertFails(run(METRICS, self.csv("v.csv", self.HEADER, rows), "--threshold", "0.5"),
                         "filas sin score")

    def test_sin_fraudes(self):
        rows = [["2026-01-01", 0.8, 0, 1, "B"]]
        self.assertFails(run(METRICS, self.csv("v.csv", self.HEADER, rows), "--threshold", "0.5"),
                         "hacen falta fraudes")

    def test_top_k_por_entidad(self):
        # Cada tarjeta cuenta una vez: las tres transacciones de A no ocupan el top 2.
        rows = [["2026-01-01", s, 1, 1, "A"] for s in (0.9, 0.89, 0.88)]
        rows += [["2026-01-01", 0.7, 0, 1, "B"], ["2026-01-01", 0.1, 0, 1, "C"]]
        path = self.csv("v.csv", self.HEADER, rows)
        args = ["--threshold", "0.5", "--top-k", "2"]
        self.assertEqual(self.total(run(METRICS, path, *args, "--entity-col", "tarjeta"))["prec@2"], "50.0%")
        self.assertEqual(self.total(run(METRICS, path, *args))["prec@2"], "100.0%")

    def test_reglas_vigentes_como_score(self):
        rows = [["2026-01-01", int(i < 4), int(i in (0, 7)), 1, i] for i in range(10)]
        r = run(METRICS, self.csv("v.csv", self.HEADER, rows), "--threshold", "1")
        self.assertPasses(r)
        self.assertEqual((self.total(r)["alertas"], self.total(r)["recall"]), ("4", "50.0%"))

    def test_costo_sin_monto(self):
        self.assertFails(run(METRICS, self.small(), "--threshold", "0.8", "--fp-cost", "5"),
                         "necesita --amount-col", code=2)


class FraudPatternsTest(CheckTest):
    def test_detecta_columnas_de_fraude(self):
        feats = self.text("features.txt", "monto\ncant_tx_1h\ntiene_contracargo\nresultado_revision\n"
                                          "tarjeta_bloqueada\nregla_disparada_r12\n")
        r = run(LEAKAGE, "--features", feats, "--patterns", FRAUD_PATTERNS)
        self.assertFails(r, "tiene_contracargo", "resultado_revision", "tarjeta_bloqueada", "regla_disparada_r12")
        self.assertNotIn("'cant_tx_1h'", r.stderr)
        self.assertNotIn("'monto'", r.stderr)

    def test_features_legitimas_pasan(self):
        # Incluye históricas con _prev/_hist y "desconocido" como novedad del dispositivo.
        feats = self.text("features.txt", "monto\ncant_tx_1h\nmonto_prom_cliente_30d\ndispositivo_nuevo\n"
                                          "es_destinatario_nuevo\nedad_cuenta_dias\n"
                                          "cant_reclamos_prev_90d\ncant_contracargos_hist\n"
                                          "dispositivo_desconocido\nip_desconocida\n")
        self.assertPasses(run(LEAKAGE, "--features", feats, "--patterns", FRAUD_PATTERNS))

    def test_detecta_desconocimiento_en_el_medio(self):
        feats = self.text("features.txt", "fecha_desconocimiento\nmonto_reclamado_total\n")
        self.assertFails(run(LEAKAGE, "--features", feats, "--patterns", FRAUD_PATTERNS),
                         "fecha_desconocimiento", "monto_reclamado_total")


if __name__ == "__main__":
    unittest.main()
