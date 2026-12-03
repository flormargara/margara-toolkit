---
name: fraud-ml
description: Metodología para modelos de detección y prevención de fraude (originación e identidad sintética, transaccional en tarjetas y transferencias, toma de cuenta o ATO, first-party y bust-out, cuentas mula). Usar al definir el problem framing de un modelo de fraude, las fuentes y la madurez de las etiquetas (contracargos, desconocimientos, reclamos), las particiones con hueco de madurez, el leakage propio de fraude, las features de velocidad, dispositivo, destino y grafo calculadas al momento del evento, las métricas en el punto de operación (recall, monto detectado, falsos positivos por fraude, tasa de alertas), los umbrales por capacidad de revisión y costo, la comparación con las reglas vigentes, el tratamiento de lo bloqueado, la exploración con propensión, el registro de decisiones, la deriva adversarial, el monitoreo, el reentrenamiento, la regulación de fraude (Argentina, Brasil, México, Colombia) o la paridad de FPR. Incluye las prácticas generales de ML.
---

# Modelos de fraude

Fraude usa dos capas de conocimiento: las prácticas generales de ML (`ml-foundations/`) y las específicas de este dominio (`references/`). Lo que lo distingue: **la etiqueta llega tarde, lo bloqueado nunca muestra su resultado y el modelo opera en una franja muy chica**.

## Flujo

Seguir `references/00-flujo.md`, que indica para cada etapa el archivo general y el de fraude. Al empezar una etapa, leer sus archivos; no cargar todos de entrada.

| Etapa | Leer |
|---|---|
| Tipos de fraude, problem framing, trazabilidad | `references/00-flujo.md` |
| Fuentes de etiqueta, madurez y horizonte, friendly fraud, frontera con el impago | `references/01-target-y-etiquetas.md` |
| Universo y particiones | `ml-foundations/knowledge/01-universo-particiones.md`, `references/02-particiones-y-validacion.md` |
| Leakage | `ml-foundations/knowledge/02-leakage.md`, `references/03-leakage.md` |
| Features y dataset | `ml-foundations/knowledge/03-features.md`, `ml-foundations/knowledge/03b-dataset.md`, `references/04-features.md` |
| Modelado, métricas, umbrales y costo | `ml-foundations/knowledge/04-modelado.md`, `references/05-metricas-y-umbrales.md` |
| Reglas vigentes, lo bloqueado, exploración | `ml-foundations/knowledge/05-poblacion-y-sesgo.md`, `references/06-reglas-y-sesgo.md` |
| Deriva, monitoreo, reentrenamiento, incidentes y promoción | `ml-foundations/knowledge/06-monitoreo.md`, `references/07-deriva-y-monitoreo.md` |
| Normas por país, equidad, explicación de bloqueos | `references/08-regulacion-y-equidad.md` |

Las normas tienen fecha de revisión y nivel de lectura: decirlos al citarlas, y no presentar una interpretación como definitiva sin legales.

Empezar completando `templates/problem-framing.md` y `templates/inventario-reglas.md` con prevención de fraude. Al cerrar, `templates/model-card.md` y `templates/checklist-validacion.md`.

## Reglas que no se negocian

Todas las de la skill `ml-practices`, y además:

1. **El horizonte sale de la curva de llegada de etiquetas**, medida por canal. No de una convención ni del plazo legal.
2. Entre particiones hay un hueco igual al horizonte. Ningún evento inmaduro entra como legítimo.
3. Las alertas del sistema vigente sin confirmar no son positivos, y lo bloqueado sin resultado no es legítimo: queda sin target.
4. Las features que agregan etiquetas usan una demora y solo etiquetas ya conocidas al momento del evento. Las ventanas de velocidad son estrictamente anteriores.
5. La métrica que decide se mide en el punto de operación: recall y monto detectado con una tasa de alertas o un FPR fijos. Nunca solo AUC-ROC.
6. El umbral se elige en un conjunto y se mide en otro.
7. El modelo se compara siempre contra las reglas vigentes, con la misma tasa de alertas.
8. Se registran score, versión, reglas y acción de toda decisión, también las bloqueadas.
9. Los umbrales y la fricción aceptable los decide el dueño del riesgo de fraude.
10. Se explora solo al azar, con topes aprobados y la propensión registrada para todo evento. Nadie elige a mano qué casos dejar pasar.

## Chequeos

Propios de fraude, en `checks/`:

| Chequeo | Uso |
|---|---|
| Fuentes de las etiquetas | `python3 checks/check_label_sources.py universo.csv --confirmed <fuentes> --unconfirmed <fuentes> --legit <fuentes> --neutral <fuentes>`: de dónde vienen los positivos, indeterminados marcados como legítimos, bloqueados con target y propagación |
| Madurez de las etiquetas | `python3 checks/label_maturity.py eventos.csv --channel-col <canal> --extracted AAAA-MM-DD --train-until AAAA-MM-DD`: curva de llegada, horizonte sugerido y madurez de las cohortes del train |
| Métricas en el punto de operación | `python3 checks/fraud_metrics.py val.csv --reference test.csv --alert-rate 0.001 --amount-col <monto> --review-capacity <n>`: recall, monto, FP por fraude y alertas por día, por período |
| Features al momento del evento | `python3 checks/check_point_in_time.py --log log.csv --dataset muestra.csv --spec features.csv`: recalcula velocidad, novedad y riesgo desde el log y dice qué error explica cada diferencia |
| Exploración | `python3 checks/check_exploration.py decisiones.csv --max-amount <tope> --max-daily-count <n>`: registro completo, topes y propensión coherente con lo que pasó |
| Promoción | `python3 ml-foundations/checks/promotion.py cohorte.csv --champion <col> --challenger <col> --metric recall_at_alert_rate --alert-rate <tasa>` (o `--metric recall_at_fpr --fpr <tasa>`), nunca con AUC o KS como principal |
| Leakage | `python3 ml-foundations/checks/check_leakage.py --features lista.txt --patterns checks/forbidden_columns.example.txt` (en un proyecto, con su `forbidden_columns.txt`) |

Además, los genéricos de `ml-foundations/checks/` (`target_profile.py`, `check_universe.py` con el horizonte de la curva, `check_dataset.py`, `check_concentration.py`, `check_traceability.py`, `psi.py`).
