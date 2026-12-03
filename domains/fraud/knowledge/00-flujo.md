# Modelos de fraude: flujo y diseño

Un modelo de fraude es un modelo de ML supervisado: aplica todo `ml-foundations/knowledge/` y además lo específico de fraude que está en este dominio. Para cada etapa, leer primero el archivo general y después el de fraude.

Este dominio se apoya **solo** en `ml-foundations`. No depende de `credit-scoring` ni de `collections`: lo que fraude necesita de esos temas (por ejemplo, la frontera entre el first-party fraud y el impago) está escrito acá, con criterio propio. Si un proyecto necesita los dos dominios, se combinan a mano.

No avanzar a la etapa siguiente sin cerrar el punto de control de la actual.

| # | Etapa | Punto de control | General | Específico de fraude |
|---|---|---|---|---|
| 0 | Trazabilidad | La cadena evento → score → reglas → acción → revisión → etiqueta se puede reconstruir, también para lo bloqueado | `ml-foundations/knowledge/08-trazabilidad.md` | Abajo |
| 1 | Problem framing | Tipo de fraude, punto de decisión y latencia, acciones, capacidad de revisión, quién paga, reglas vigentes; `templates/problem-framing.md` aprobado con prevención de fraude | `ml-foundations/knowledge/00-flujo.md` | Abajo |
| 2 | Target y etiquetas | Fuentes de etiqueta, unidad y propagación; `check_label_sources.py` y `label_maturity.py` en verde y horizonte justificado con la curva | — | `01-target-y-etiquetas.md` |
| 3 | Universo y particiones | Hueco de madurez entre train y test, partición por entidad y por campaña; `check_universe.py` en verde | `ml-foundations/knowledge/01-universo-particiones.md` | `02-particiones-y-validacion.md` |
| 4 | Leakage | Variables con fecha de disponibilidad; features de riesgo con demora; `check_leakage.py` en verde con la lista de fraude | `ml-foundations/knowledge/02-leakage.md` | `03-leakage.md` |
| 5 | Features | Velocidad, novedad, dispositivo y grafo calculados point-in-time, con paridad entre producción y entrenamiento; `check_point_in_time.py` en verde | `ml-foundations/knowledge/03-features.md` | `04-features.md` |
| 6 | Modelo y métricas | Baseline de las reglas vigentes; recall y monto detectado en el punto de operación, no solo AUC-ROC; `fraud_metrics.py` en verde | `ml-foundations/knowledge/04-modelado.md` | `05-metricas-y-umbrales.md` |
| 7 | Reglas y sesgo de selección | Cómo se tratan lo bloqueado y lo no revisado; exploración con propensión registrada (`check_exploration.py`) o decisión escrita de no explorar | `ml-foundations/knowledge/05-poblacion-y-sesgo.md` | `06-reglas-y-sesgo.md` |
| 8 | Deploy y monitoreo | Umbrales por capacidad y costo; registro de toda decisión; monitoreo en tres velocidades; respuesta a incidentes escrita | `ml-foundations/knowledge/06-monitoreo.md` | `07-deriva-y-monitoreo.md` |
| 9 | Regulación y equidad | Normas aplicables revisadas con su fecha y validadas por legales; paridad de FPR | — | `08-regulacion-y-equidad.md` |
| 10 | Documentación | Ficha del modelo y checklist completos | `ml-foundations/knowledge/09-documentacion.md` | `templates/model-card.md`, `templates/checklist-validacion.md` |

## Tipos de fraude

El tipo de fraude define quién es el fraudador, cuándo se decide, qué es una fila y de dónde sale la etiqueta. No mezclar tipos bajo un mismo target sin decidirlo.

| Tipo | Quién es el fraudador | Punto de decisión | Unidad del target | Dónde aparece la etiqueta |
|---|---|---|---|---|
| Originación (identidad robada o sintética) | Un tercero que se hace pasar por otro, o una identidad armada | Alta de cliente, solicitud de producto | Solicitud o cuenta | Denuncia de la víctima, investigación, impago sin ningún contacto |
| Transaccional (tarjeta no presente, transferencias) | Un tercero con las credenciales o los datos de la tarjeta | Cada transacción, en tiempo real | Transacción, o tarjeta o cuenta desde que se compromete | Contracargo con código de fraude, desconocimiento del cliente |
| Toma de cuenta (ATO) | Un tercero que toma el control de la cuenta | Login, cambio de credenciales o de dispositivo, alta de destinatario | Sesión o evento | Reclamo del titular, investigación |
| First-party / bust-out | El propio titular, sin intención de pagar | Originación y comportamiento (aumentos de línea) | Cuenta | Casi nunca hay denuncia: queda como pérdida de crédito (ver `01-target-y-etiquetas.md`) |
| Mulas | El titular de la cuenta que recibe los fondos (cómplice o captado) | Alta y monitoreo de cuentas receptoras | Cuenta | Reportes de otras entidades, cierre por investigación |

Los ejemplos de este dominio usan sobre todo transferencias y tarjetas. El marco vale para los cinco tipos.

## Etapa 0: trazabilidad en fraude

Además de lo general, la cadena tiene que cubrir lo que **no** pasó:

- Score, versión del modelo, reglas disparadas, acción tomada y, si hubo exploración, la probabilidad con que se dejó pasar el caso. Para **toda** decisión, también las bloqueadas.
- Si hubo revisión manual: quién, cuándo y con qué resultado.
- La etiqueta con su fuente y su fecha de llegada, separada de la fecha del evento.

Sin el registro de lo bloqueado no se puede medir cuánto fraude evita el sistema ni evaluar un modelo nuevo contra el vigente.

## Etapa 1: problem framing en fraude

Además del problem framing general, responder por escrito (`templates/problem-framing.md`):

- **Tipo de fraude** (tabla de arriba) y si el modelo cubre uno o varios.
- **Punto de decisión y latencia.** En qué evento se scorea (solicitud, login, transacción, alta de destinatario) y cuántos milisegundos hay para responder. La latencia limita qué features se pueden calcular.
- **Acciones posibles.** Aprobar, pedir un factor más de autenticación (step-up), mandar a revisión manual, demorar, bloquear. Cada banda de score tiene una acción, y cada acción tiene un costo distinto para el cliente bueno.
- **Capacidad de revisión.** Cuántas alertas por día puede revisar el equipo de prevención. Esa capacidad fija el punto de operación del modelo, no al revés.
- **Quién paga cada fraude.** El cliente, la entidad emisora, la receptora, el comercio o la red. Define la matriz de costos y depende del canal y de la regulación.
- **Fuentes de etiqueta y su demora.** Qué cuenta como fraude, quién lo marca y cuántos días tarda en conocerse (`01-target-y-etiquetas.md`).
- **Reglas vigentes.** Qué reglas y revisiones bloquean hoy, con su hit rate y su precisión, y qué se registra de lo que bloquean. Son el baseline y la fuente del sesgo de selección. Relevarlas con `templates/inventario-reglas.md`.
- **Fricción aceptable.** Cuántos clientes buenos se puede bloquear o molestar por cada fraude evitado. Es una decisión del dueño del riesgo de fraude, no de Data Science.

## Diferencias con crédito y cobranzas

| Aspecto | Crédito | Cobranzas | Fraude |
|---|---|---|---|
| Quién causa el evento | El cliente que no puede pagar | El cliente en mora | Un tercero adversario, o el titular con intención de no pagar |
| Tasa de eventos | Unidades de % | Decenas de % | 0,01% a 1% |
| Cuándo llega la etiqueta | Al cumplirse la ventana de desempeño, fija | Al cumplirse el horizonte, corto | Con una demora variable, por canal, que hay que medir |
| Latencia de la decisión | Minutos u horas | Diaria | Milisegundos |
| Efecto de la acción | Lo rechazado no tiene target | La gestión cambia el resultado | Lo bloqueado nunca muestra si era fraude |
| Deriva | Por ciclo económico y política | Por política de gestión | Adversarial: el fraudador se adapta al modelo |
| Métrica que decide | Discriminación y calibración en toda la población | Impacto contra control | Recall y monto detectado en una tasa de alertas fija |
| Baseline | Política y modelo vigentes | Segmentación vigente | Reglas vigentes |

## Señales de alarma propias

- Un AUC-ROC de 0,95 o más **no** es señal de leakage en fraude transaccional: es habitual. La alarma es una caída grande entre la validación y la producción, o un recall en el punto de operación que no se explica con las features.
- Ninguna fecha de llegada de la etiqueta: sin ella no se puede medir la madurez.
- El modelo solo se compara contra "no hacer nada" y no contra las reglas vigentes.
- Nadie sabe cuántas alertas por día se pueden revisar.
