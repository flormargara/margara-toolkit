"""Tests de los chequeos de domains/fraud/checks."""

from __future__ import annotations

import random
import unittest
from datetime import date, timedelta

from _util import ROOT, CheckTest, run, script

MATURITY = script("fraud", "label_maturity.py")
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
