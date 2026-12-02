# Guardrails de fraude

Reglas específicas de fraude. Se usan junto con `ml-guardrails.md`, que tiene las reglas generales de ML. La metodología completa está en la skill `fraud-ml`.

- El horizonte del target sale de la curva de llegada de etiquetas por canal; `label_maturity.py` en verde antes de entrenar.
- Entre particiones hay un hueco igual al horizonte. Un evento inmaduro no es legítimo.
- No usar como positivo una alerta sin confirmar, ni como legítimo un evento bloqueado sin resultado o un reclamo sin cerrar; `check_label_sources.py` en verde.
- No usar variables posteriores al evento: contracargos, reclamos, estado actual de la cuenta, resultado de la revisión ni bloqueos posteriores.
- Las features de riesgo que agregan etiquetas usan una demora y solo etiquetas ya conocidas al momento del evento. Las ventanas de velocidad no incluyen el evento actual. `check_point_in_time.py` en verde antes de entrenar.
- Los scores y listas externas se usan en la versión vigente al momento del evento.
- La métrica que decide es el recall o el monto detectado con una tasa de alertas o un FPR fijos (`fraud_metrics.py`). Un AUC-ROC alto es habitual en fraude transaccional: no alcanza para aceptar el modelo ni, por sí solo, indica leakage.
- El umbral no se elige en la validación final.
- Siempre se compara contra las reglas vigentes, con la misma tasa de alertas.
- La exploración de lo bloqueado es al azar, con topes aprobados y la propensión registrada para todo evento (`check_exploration.py`).
- El fraude de las últimas semanas no maduró: comparar cohortes a igual edad y no leer su baja como mejora.
- Monitorear la tasa de alertas y la cola del score, no solo el PSI. Con cada modelo nuevo se vuelve a elegir el umbral.
- Un reintegro al cliente no confirma un fraude, y un score externo nunca decide solo.
- El FPR por grupo se mide con el mismo umbral para todos. Las variables sensibles solo se usan para auditar.
- Al citar una norma, decir cuándo se leyó y si fue el texto oficial. La interpretación la valida legales.
- Los umbrales y la acción de cada banda los decide el dueño del riesgo de fraude.
