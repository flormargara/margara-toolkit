# Checklist de validación — [nombre del modelo] v[versión]

> Versión de fraude de la plantilla genérica de `ml-foundations/templates/`. Incluye todos sus puntos más los específicos de fraude.

Marcar cada punto. Si un punto no aplica o no se cumple, dejarlo sin marcar y escribir la excepción con su justificación al final.

## Trazabilidad y problem framing
- [ ] Cobertura de cada salto predicción → decisión → resultado medida para el período del universo
- [ ] Cadena evento → score → reglas → acción → revisión → etiqueta reconstruible, también para lo bloqueado
- [ ] Justificado que hace falta ML (comparado contra una regla por valor, no por cobertura)
- [ ] Decisión, población, momento de la predicción, demora hasta la acción y población excluida escritos
- [ ] Consumidor, modo de entrega, respaldo ante fallas y responsable de mantenimiento acordados
- [ ] Costo de cada tipo de error y forma de medir el impacto definidos
- [ ] Target elegido por la decisión que apoya
- [ ] Tipo de fraude, punto de decisión, latencia, acciones por banda, capacidad de revisión y quién paga cada fraude acordados con prevención (`templates/problem-framing.md`)
- [ ] Inventario de reglas vigentes con dueño, hit rate, precisión y aporte frente al modelo (`templates/inventario-reglas.md`)

## Etiquetas
- [ ] Fuentes de etiqueta, jerarquía, unidad y propagación escritas
- [ ] Alertas sin confirmar fuera de los positivos; friendly fraud e indeterminados con su volumen
- [ ] `check_label_sources.py` en verde, con las fuentes y la propagación acordadas
- [ ] `label_maturity.py` en verde; horizonte por canal tomado de la curva
- [ ] Frontera con el impago acordada con el dueño del modelo de riesgo (si el producto da crédito)
- [ ] Lo bloqueado sin resultado queda sin target; volumen y monto por zona (pasó, revisado, step-up, bloqueado)

## Universo y particiones
- [ ] Target perfilado por período; `target_profile.py` viable o rango viable justificado
- [ ] Validación final fuera de tiempo (si hay estructura temporal)
- [ ] Validación final reportada completa y sin entidades vistas; árbitro elegido antes de mirar resultados
- [ ] Test rotulado como conjunto de selección si se usó para elegir
- [ ] Elegibilidad idéntica en train, validación y predicción
- [ ] `check_universe.py` en verde (orden, horizonte, madurez, entidades, duplicados)
- [ ] Hueco igual al horizonte entre particiones
- [ ] Ninguna campaña partida por folds aleatorios dentro de train
- [ ] Ninguna entidad en dos particiones de la búsqueda (train, test, folds)
- [ ] Transformaciones y sampling ajustados solo con train
- [ ] Early stopping y búsqueda sin usar el conjunto del veredicto
- [ ] Validación final mirada una sola vez

## Leakage
- [ ] Diccionario de variables con fecha de disponibilidad
- [ ] `check_leakage.py` en verde sobre la lista final
- [ ] La lista de patrones del proyecto incluye la de fraude
- [ ] `check_point_in_time.py` en verde sobre las features de velocidad, novedad y riesgo, con filas que distinguen el cálculo correcto
- [ ] Features fuera de ese chequeo (grafo, secuencias, scores externos) verificadas a mano y listadas
- [ ] Scores y listas externas en la versión vigente al momento del evento
- [ ] Las 10 variables más importantes revisadas una por una
- [ ] Variables verificadas contra una muestra de producción

## Features y modelo
- [ ] Semántica de faltantes, capping y población mínima definidas
- [ ] Grupo de latencia, atraso y valor ante falla de cada feature
- [ ] Decidido si los intentos bloqueados cuentan en la velocidad
- [ ] Estabilidad por período (nulos, distribución, relación con el target sin inversión)
- [ ] Embudo de variables documentado con conteos, separando selección sin target y predictiva
- [ ] Selección predictiva solo dentro de train
- [ ] Dataset de una sola receta para train, validación y scoring; `check_dataset.py` en verde y contrato escrito
- [ ] Leaderboard completo, con linaje y sin filas borradas, dentro de una sola versión del dataset
- [ ] Antes de tunear, diagnóstico escrito (brecha vs. techo); estudio corto antes que largo
- [ ] Spec escrita (métrica principal, "suficientemente bueno", restricciones)
- [ ] Baselines construidos: ingenuo, regla y modelo sin tunear
- [ ] Reglas vigentes, modelo y modelo + reglas comparados con la misma tasa de alertas
- [ ] Experimentos registrados como ablaciones con veredicto
- [ ] `check_concentration.py` en verde (o concentración justificada)
- [ ] Segmentación adoptada solo si mejora al modelo único
- [ ] Si hubo rebalanceo y la probabilidad se usa como número: recalibrado
- [ ] Población de entrenamiento vs. de predicción comparada

## Desempeño
- [ ] Métrica principal con intervalo de confianza en la validación final; diferencias menores que la dispersión tratadas como empate
- [ ] Métrica principal en el punto de operación (recall o monto detectado con tasa de alertas o FPR fijos), no AUC-ROC
- [ ] Umbral elegido en otro conjunto; `fraud_metrics.py` en verde (capacidad de revisión, FPR máximo)
- [ ] Recall y monto detectado reportados juntos, con FP por fraude y cantidad de fraudes
- [ ] FPR y recall por grupo, segmento y acción, con el mismo umbral e intervalos; decisión escrita sobre las diferencias
- [ ] Dicho para qué población valen las métricas (qué parte bloqueada no cubren)
- [ ] Métricas por período y por segmento
- [ ] Calibración verificada (si la predicción se usa como número)
- [ ] PSI de la predicción desarrollo vs. validación

## Regulación
- [ ] Normas aplicables listadas con fecha de lectura y validadas por legales o cumplimiento
- [ ] Scores y listas externas: finalidad permitida, evidencia de uso y ninguna decisión tomada solo con ellos
- [ ] Variables sensibles fuera del modelo; proxies revisados
- [ ] Razones de cada bloqueo guardadas, explicación para el cliente y revisión humana con plazo
- [ ] Retención del registro de decisiones definida

## Producción
- [ ] Todas las variables existen en producción con la misma definición
- [ ] Features en línea comparadas con las de batch en shadow mode
- [ ] Se registra la predicción para toda la población, incluida la excluida por reglas
- [ ] Cada predicción guarda versión del modelo y de la regla o campaña
- [ ] Se registran todas las reglas que disparan, la acción y la propensión de toda decisión, también las bloqueadas
- [ ] Umbrales y acción por banda decididos por el dueño del riesgo de fraude; definido qué pasa con las alertas que superan la capacidad
- [ ] Comportamiento si el modelo no responde dentro de la latencia
- [ ] Exploración decidida: con topes, propensión y aprobación, y `check_exploration.py` en verde una vez que corre; o la decisión de no explorar, con su consecuencia
- [ ] Grupo de control diseñado si la acción cambia el resultado
- [ ] Monitoreo en tres capas con umbrales y responsable
- [ ] Monitoreo en tres velocidades (tiempo real, días y etiquetas maduras), con tasa de alertas y cola del score además del PSI
- [ ] Frecuencia de reentrenamiento justificada con backtesting
- [ ] Respuesta a incidentes escrita y respaldo probado; reglas de contención con dueño y vencimiento
- [ ] Monitoreo referido a la validación final de la versión vigente y a los artefactos del modelo vigente
- [ ] Gate de entradas (esquema, volumen, frescura) antes de cada corrida, con falla cerrada
- [ ] Ficha de impacto con contrafactual y ventana de maduración
- [ ] Regla de promoción con margen mínimo definida
- [ ] Promoción en el punto de operación (`promotion.py --metric recall_at_alert_rate` o `recall_at_fpr`), sin perder monto detectado
- [ ] Artefactos con tag inmutable
- [ ] Documentación verificada contra el código
- [ ] Ficha del modelo completa

## Excepciones

| Punto | Alcance | Motivo | Mitigación | Responsable | Vence o se revisa |
|---|---|---|---|---|---|
| | | | | | |
