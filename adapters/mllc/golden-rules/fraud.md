# Golden rules de fraud

Catálogo de reglas de `domains/fraud` en el formato de golden rules de ai-mllc. Se compone solo con `ml-foundations`: `compose.py ml-foundations fraud`. Acá solo va lo propio de fraude. Cada regla remite al archivo del toolkit que la explica. Los chequeos viven en `~/projects/margara-toolkit/domains/fraud/checks/` y `~/projects/margara-toolkit/domains/ml-foundations/checks/`; el código de salida 0 es `cumple`, 1 es `no_cumple`, y si no se pudo correr por falta de insumos es `evidencia_insuficiente`.

## fr-problem-framing (v1)

- fuerza: bloqueante
- etapa: intake
- mecanismo: discusion
- estado: active

Acordar con el Data Scientist, y que él lo valide con prevención de fraude, y registrar en el frame: tipo de fraude, punto de decisión y latencia máxima, acciones posibles por banda, capacidad de revisión por día, quién paga cada fraude por canal y fricción aceptable sobre clientes buenos. Usar `domains/fraud/templates/problem-framing.md`. Ver `domains/fraud/knowledge/00-flujo.md`, "Etapa 1".

## fr-reglas-vigentes-relevadas (v1)

- fuerza: bloqueante
- etapa: understand
- mecanismo: atestacion
- estado: active

Presentar el inventario de las reglas y revisiones que hoy bloquean (`domains/fraud/templates/inventario-reglas.md`), con su hit rate, su precisión y su dueño, y qué se registra de lo que bloquean (score, regla disparada, acción). Lo que no se registra se dice: limita la etiqueta y la evaluación. Ver `00-flujo.md`, "Etapa 0" y "Etapa 1".

## fr-fuentes-de-etiqueta (v2)

- fuerza: bloqueante
- etapa: observe
- mecanismo: check_determinista
- estado: active

Queda escrito qué fuente cuenta como positivo y con qué prioridad, qué pasa con las sospechas sin cierre y los indeterminados (con su volumen), la unidad del target y la regla de propagación. Las alertas del sistema vigente sin confirmar no son positivos. Con eso acordado, correr `python3 check_label_sources.py <universo.csv> --confirmed <fuentes> --unconfirmed <fuentes> --legit <fuentes> --neutral <fuentes> --max-unconfirmed <proporcion> --blocked-col <col> --entity-col <col> --date-col <col> --propagation <event|since-first|entity>`. FAIL es `no_cumple`; si no se guarda la fuente de cada etiqueta, es `evidencia_insuficiente`. No pasar una fuente a otro grupo para que el chequeo pase. Ver `domains/fraud/knowledge/01-target-y-etiquetas.md`, "Componentes que hay que fijar por escrito".

## fr-madurez-de-etiqueta (v1)

- fuerza: bloqueante
- etapa: observe
- mecanismo: check_determinista
- estado: active

Correr `python3 label_maturity.py <eventos.csv> --channel-col <canal> --min-maturity <0.95> --extracted <AAAA-MM-DD> --train-until <AAAA-MM-DD>`. Cualquier FAIL es `no_cumple`. El horizonte que sugiere la curva es el `--horizon-days` de `ml-integridad-temporal`; si se usa otro, decir por qué. Ver `01-target-y-etiquetas.md`, "Curva de llegada de etiquetas".

## fr-frontera-con-default (v1)

- fuerza: alerta
- etapa: observe
- mecanismo: atestacion
- estado: active

Si el producto da crédito, atestar cómo se separa el first-party fraud del impago, que el criterio está acordado con el dueño del modelo de riesgo, que cada caso va a un solo target y cuántos quedan indeterminados. Si el producto no da crédito, es `no_aplica`. Ver `01-target-y-etiquetas.md`, "Frontera con el impago".

## fr-particion-por-madurez-y-entidad (v1)

- fuerza: bloqueante
- etapa: observe
- mecanismo: atestacion
- estado: active

Atestar, con las fechas, que entre particiones hay un hueco igual al horizonte, y que ninguna entidad (tarjeta, cuenta, dispositivo) cruza train y test. La búsqueda dentro de train usa folds temporales o por grupo, para no partir una misma campaña. La validación final se reporta completa y sin entidades vistas. Ver `domains/fraud/knowledge/02-particiones-y-validacion.md`.

## fr-leakage-de-fraude (v1)

- fuerza: bloqueante
- etapa: features
- mecanismo: check_determinista
- estado: active

Correr `python3 check_leakage.py --features <lista.txt> --patterns <forbidden_columns.txt>` con un `forbidden_columns.txt` que combine la lista genérica con `domains/fraud/checks/forbidden_columns.example.txt`. El chequeo mira nombres: además, revisar a mano cómo se calcula cada feature de riesgo. Ver `domains/fraud/knowledge/03-leakage.md`.

## fr-features-point-in-time (v1)

- fuerza: bloqueante
- etapa: features
- mecanismo: check_determinista
- estado: active

Las features de velocidad usan una ventana estrictamente anterior al evento. Las que agregan etiquetas usan además una demora d, y solo etiquetas ya conocidas en la fecha de corte. Correr `python3 check_point_in_time.py --log <log.csv> --dataset <muestra.csv> --spec <features.csv>` con todas las features de velocidad, novedad y riesgo en la spec. FAIL es `no_cumple`; si avisa que ninguna fila distingue el cálculo correcto del incorrecto, es `evidencia_insuficiente` para esa feature. De las que el chequeo no cubre (grafo, secuencias), mostrar el código y la demora d. Ver `domains/fraud/knowledge/04-features.md`.

## fr-score-externo-versionado (v1)

- fuerza: alerta
- etapa: features
- mecanismo: atestacion
- estado: active

Los scores y listas externas (por ejemplo, el score de la Com. "A" 8473 del BCRA) se usan en la versión vigente al momento del evento, y la versión consultada queda registrada. Ninguna decisión se toma solo con el score externo. Si no se usan fuentes externas, es `no_aplica`. Ver `03-leakage.md`, "Fuentes típicas en fraude".

## fr-sesgo-por-reglas (v1)

- fuerza: bloqueante
- etapa: dataset
- mecanismo: atestacion
- estado: active

Atestar cómo se tratan en train y en la evaluación los eventos bloqueados y los no revisados, con su volumen. Lo bloqueado sin resultado conocido no se marca como legítimo ni como fraude confirmado: queda sin target. Decir qué zona de la población no tiene etiqueta por esa causa. Ver `domains/fraud/knowledge/06-reglas-y-sesgo.md`, "Qué etiqueta tiene cada evento".

## fr-baseline-reglas (v1)

- fuerza: bloqueante
- etapa: model
- mecanismo: atestacion
- estado: active

Entre los baselines están las reglas vigentes y la combinación modelo + reglas, medidas con la misma tasa de alertas y sobre la misma muestra que el modelo. Si el modelo no las mejora, decirlo. Ver `domains/fraud/knowledge/05-metricas-y-umbrales.md`, "Baseline: las reglas vigentes".

## fr-metrica-en-punto-de-operacion (v1)

- fuerza: bloqueante
- etapa: model
- mecanismo: check_determinista
- estado: active

Correr `python3 fraud_metrics.py <validacion.csv> --reference <test.csv> --alert-rate <tasa> --amount-col <monto> --review-capacity <alertas_por_dia>` (o `--fpr` en lugar de `--alert-rate`; sin `--review-capacity` si la acción es automática). FAIL es `no_cumple`. Presentar recall, monto detectado y FP por fraude por período, con el intervalo del recall. El AUC-ROC nunca es la métrica que decide. Ver `05-metricas-y-umbrales.md`.

## fr-paridad-de-fpr (v1)

- fuerza: alerta
- etapa: model
- mecanismo: atestacion
- estado: active

Presentar el FPR (clientes buenos alertados o bloqueados) por grupo y segmento, en el punto de operación, con la cantidad de casos de cada uno. Explicar las diferencias grandes antes de desplegar. Si no hay datos para medir un grupo, decirlo. Ver `domains/fraud/knowledge/08-regulacion-y-equidad.md`, "Equidad".

## fr-umbral-por-capacidad-y-costo (v1)

- fuerza: bloqueante
- etapa: deploy
- mecanismo: discusion
- estado: active

Los umbrales y la acción de cada banda salen de la capacidad de revisión y del costo de cada error, y los decide el dueño del riesgo de fraude. Discutir con una tabla de umbrales posibles: alertas por día, recall, monto detectado, FP por fraude y costo. Registrar qué pasa con las alertas que superan la capacidad. Ver `05-metricas-y-umbrales.md`, "Umbral".

## fr-registro-de-decisiones (v1)

- fuerza: bloqueante
- etapa: deploy
- mecanismo: atestacion
- estado: active

Atestar, con una muestra real del registro, que toda decisión guarda score, versión del modelo, reglas disparadas, acción y, si hay exploración, la probabilidad con que se dejó pasar. También las bloqueadas. Si se usa un score externo, queda evidencia de su uso. Ver `00-flujo.md`, "Etapa 0".

## fr-exploracion-con-propension (v1)

- fuerza: alerta
- etapa: deploy
- mecanismo: check_determinista
- estado: active

Discutir si se deja pasar al azar una parte de lo que se bloquearía, para conocer su resultado. Si se hace: tope de monto y de volumen, propensión mayor que cero registrada para cada caso (salvo reglas duras y montos sobre el tope, que quedan sin medir) y aprobación del dueño del riesgo de fraude. Con las decisiones acumuladas, del piloto o de producción, correr `python3 check_exploration.py <decisiones.csv> --max-amount <tope> --max-daily-count <n> --max-daily-amount <monto>`; FAIL es `no_cumple`. Antes de tener decisiones es `evidencia_insuficiente`. Si se decide no explorar, es `no_aplica` y se registra quién lo decidió y que el recall y el FPR medidos no cubren lo bloqueado. Ver `domains/fraud/knowledge/06-reglas-y-sesgo.md`, "Exploración con propensión".

## fr-monitoreo-con-etiqueta-demorada (v1)

- fuerza: alerta
- etapa: deploy
- mecanismo: atestacion
- estado: active

El plan de monitoreo tiene tres velocidades: en tiempo real (tasa de alertas, distribución del score, hit rate de las reglas), en días (confirmación de las revisiones, reclamos) y con etiquetas maduras (métricas en el punto de operación). Define la frecuencia de reentrenamiento, que sale de un backtesting. Para promover un modelo, la evidencia de `ml-regla-de-promocion` es la salida de `python3 promotion.py <cohorte.csv> --champion <col> --challenger <col> --metric recall_at_alert_rate --alert-rate <tasa>` (o `--metric recall_at_fpr --fpr <tasa>`), nunca con AUC o KS como principal, y además `fraud_metrics.py` muestra que no se pierde monto detectado ni se supera la capacidad. Ver `domains/fraud/knowledge/07-deriva-y-monitoreo.md` y `05-metricas-y-umbrales.md`, "Promoción de un modelo nuevo".
