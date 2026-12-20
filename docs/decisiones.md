# Decisiones

Registro breve de por qué el toolkit es como es. Una entrada por decisión, la más reciente arriba.

## 2026-12-20 — Hooks que bloquean el entrenamiento y el cierre

**Decisión:** `check_universe.py` suma `--hook`, y `check_model_card.py` es nuevo. Los dos corren antes de un comando de terminal y van en un ejemplo aparte, `settings.gates.example.json`.

**Cómo se reconoce un entrenamiento:** con una expresión regular que pone cada proyecto. Era lo que frenaba este hook, y no hay un valor por defecto que sirva para todos.

**El chequeo corre en el momento:** se descartó guardar un resultado anterior, porque el universo puede cambiar después. Cuesta unos segundos por entrenamiento.

**La ficha se exige al subir y no al terminar cada respuesta:** durante la exploración el código cambia todo el tiempo, y pedir la ficha en cada pausa llevaría a mover el ancla sin releer. Al subir ya hay commits contra los que comparar.

**Ante la duda, bloquean:** un archivo que falta o un error cuentan como no verificado. Es lo contrario del hook de leakage, que avisa después de editar.

## 2026-12-20 — Versiones del toolkit y copia fija por proyecto

**Decisión:** el toolkit entero lleva una versión, y cada proyecto nuevo se queda con su copia, instalada desde un tag (`scripts/instalar_en_proyecto.py`).

**Por qué:** los proyectos leían las skills y los chequeos de la carpeta del toolkit. Lo que veían dependía de la rama abierta, un experimento viejo podía no repetirse y las golden rules, que sí se copiaban, quedaban en otra versión que los chequeos.

**Una sola versión, no una por herramienta:** los dominios se apilan y las reglas nombran chequeos, así que las piezas se prueban juntas. Las golden rules conservan además la suya, porque ai-mllc la usa para saber qué reevaluar.

**Copia, no paquete:** los chequeos usan solo la biblioteca estándar y el agente tiene que leer también el conocimiento. Es lo mismo que hace ai-adlc con su motor. El costo es que una corrección no llega sola a cada proyecto.

**Sufijo `-proyecto`:** entre dos skills con el mismo nombre, Claude Code prefiere la global. Sin el sufijo, la copia fija quedaría tapada.

**Los proyectos en curso no se migran:** el script se niega a instalar en ellos, para no cambiarles el criterio a mitad de camino.

## 2026-12-09 — Diseño y despliegue de agentes

**Decisión:** escribir las etapas `design` (`03-diseno.md`) y `deploy` (`04-despliegue.md`) de agentes, con una plantilla cada una.

**De dónde sale:** del segundo caso, un chat sobre los datos de una aplicación. Se diseñaron dos candidatas (flujo fijo y agente) con lo mismo en código, se eligió por la eval con una regla escrita antes y se acordó con la responsable la puerta, el registro de uso y su tratamiento de datos personales.

**Por qué ahora y no antes:** el dominio decía que estas etapas se escribían con un caso real que las probara. Este caso las probó, pero es uno solo y chico: no hubo salida gradual con tráfico ni alertas fuera de la aplicación. Los archivos lo dicen.

**Las candidatas varían solo el nivel:** si cambian a la vez el nivel y los validadores, la eval no dice qué explicó la diferencia. Por eso lo que no depende del modelo va en código y es común.

**Huella del prompt:** es la forma más barata de saber si la versión en producción es la que se midió, porque la eval con el modelo real no corre en CI.

## 2026-12-09 — Correcciones a agentes desde un segundo caso

**Decisión:** corregir `00-flujo.md`, `01-evals.md`, `02-permisos-y-ataques.md`, la ficha y la plantilla del criterio con lo que encontró el segundo caso: un chat que responde en texto libre sobre los datos de una aplicación (26 huecos relevados en esa prueba).

**Qué cambia:** discovery antes de la línea base cuando el agente ya existe; graves propios del texto libre; firma de la respuesta esperada; correr y calificar por separado, con las respuestas crudas fuera de git; leer cada grave antes de iterar; probar los patrones contra su negación; dos superficies de permisos; ataques buscados en todos los pasos.

**Qué no entra acá:** el estado `revisar` en `compare_evals.py` (va con sus tests en otro cambio), las etapas `design` y `deploy` (otro cambio) y la convención de nombres de módulos entre evals de un mismo repo, que es del repo y no de la metodología.

**Usar otro modelo como juez** quedó dicho como no probado: el caso calificó con reglas y revisión humana.

## 2026-12-05 — Reglas de agentes para Claude Code y Cursor

**Decisión:** sumar `adapters/claude/rules/agents-guardrails.md` y `adapters/cursor/rules/agents.mdc`, como tienen los demás dominios.

**Por qué:** `agents` llegaba solo por la skill y por `AGENTS.md`. La skill se carga cuando la tarea la pide; la regla queda en el proyecto y se aplica aunque no se pida. Las reglas resumen lo que ya está en `domains/agents/knowledge/`, sin sumar práctica nueva.

**No dependen de las de ML:** un proyecto con agentes no tiene por qué tener un modelo. Diseño y despliegue siguen sin escribir; la regla dice que se resuelven con el responsable.

## 2026-12-03 — Dominio de agentes (ADLC)

**Decisión:** sumar `agents`, con el flujo, evals, permisos y ataques, dos plantillas, `compare_evals.py` y la skill `agents-adlc`.

**De dónde sale:** de un ciclo completo sobre un agente real que lee documentos: criterio, casos, línea base, dos correcciones y nueva medición. Es un solo caso, así que las prácticas pueden cambiar con el segundo. Diseño, despliegue y monitoreo quedan nombrados y sin escribir hasta tener uno que los pruebe.

**`compare_evals.py` no corre la eval:** cada proyecto tiene su cliente, sus casos y su forma de calificar. El chequeo recibe dos CSV con el resultado ya calificado, y así sirve con cualquier modelo o herramienta.

**La unidad es el caso:** las repeticiones de un caso no son independientes. Contarlas como observaciones sueltas haría parecer segura una diferencia que viene de dos o tres casos.

**Lo grave no depende de una prueba estadística:** un error grave o un caso que pasó de 3/3 a 0/3 hace fallar aunque el promedio mejore. La prueba de permutación solo cubre el empeoramiento repartido en muchos casos.

**Sin catálogo para ai-mllc:** sus etapas son las de un modelo de ML y están fijas en el núcleo. Las reglas de `agents` se pasan a ese formato cuando las etapas sean configurables.

## 2026-12-02 — Fuentes de etiqueta e inventario de reglas en fraude

**Decisión:** sumar `check_label_sources.py` y `templates/inventario-reglas.md` a `fraud`. Con esto se cierra el plan inicial del dominio.

**Las fuentes se declaran en cuatro grupos:** confirmada, sin confirmar, legítima y neutra. Una lista única de fuentes permitidas no alcanza para detectar el error inverso, un reclamo sin cerrar marcado como legítimo. Una fuente sin declarar hace fallar tanto a un positivo como a un legítimo, así un código nuevo no entra en silencio.

**Sin máximo por defecto para los positivos sin confirmar:** depende del canal y de cuánto se investiga. Se informa siempre y solo falla si el proyecto fijó un número.

**Regla de ai-mllc:** `fr-fuentes-de-etiqueta` pasa a v2, porque cambia el mecanismo de atestación a chequeo.

**Qué sigue:** no sumar más contenido hasta tener un caso real. Los chequeos se probaron solo con datos sintéticos.

## 2026-12-02 — Regulación y equidad en fraude

**Decisión:** sumar `08-regulacion-y-equidad.md` a `fraud`, con Argentina, Brasil, México y Colombia, y la paridad de FPR.

**Cada norma dice cómo se leyó:** texto oficial, transcripción, lectura parcial o fuente secundaria, con fecha. Una norma conocida por un resumen puede estar mal contada: el plan atribuía a la Com. "A" 8298 la creación de la Central de Prevención de Fraude, y el texto oficial crea el registro de cuentas por CUIL/CUIT.

**Consecuencias y no resúmenes:** lo que importa para el modelo es qué cambia en etiquetas, features, costos y registro. Por ejemplo, un reintegro obligatorio en días no confirma un fraude.

**Vencimiento:** las normas se releen a los seis meses o cuando cambian. El archivo no reemplaza a legales.

**Afuera:** las instrucciones de la Superintendencia Financiera de Colombia sobre monitoreo y las reglas de Bre-B, porque no se encontró su texto vigente. Tampoco Chile ni el reintegro obligatorio del Reino Unido.

## 2026-12-02 — Deriva y monitoreo en fraude

**Decisión:** sumar `07-deriva-y-monitoreo.md` a `fraud`, organizado por cuándo se conoce cada señal (horas, días, etiquetas maduras), con respuesta a desvíos, reentrenamiento e incidentes.

**Sin chequeo nuevo:** `psi.py`, `label_maturity.py`, `fraud_metrics.py` y `promotion.py` cubren lo que se puede verificar con un CSV. Los indicadores en tiempo real dependen de la plataforma de cada proyecto.

**La frecuencia de reentrenamiento se mide:** no se fija un número. Sale de un backtesting, y el horizonte de la etiqueta limita cuánto ayuda reentrenar más seguido.

**Regla de ai-mllc:** `fr-monitoreo-con-etiqueta-demorada` sigue en v1. Ya pedía definir la frecuencia; ahora dice de dónde sale y remite al archivo nuevo.

**Regulación aparte:** va en otro cambio, porque antes hay que leer las normas.

## 2026-12-02 — Features y sesgo por reglas en fraude

**Decisión:** sumar a `fraud` los archivos `04-features.md` y `06-reglas-y-sesgo.md`, los chequeos `check_point_in_time.py` y `check_exploration.py`, y la ficha y el checklist propios. Las dos reglas que esperaban su chequeo pasan a `active`.

**`check_point_in_time.py` recalcula en lugar de revisar el código:** las features se declaran en una spec corta y se reconstruyen desde el log. Cuando hay diferencias, prueba los errores conocidos y nombra el que las explica. La tolerancia solo vale para diferencias sin explicación: las etiquetas que todavía no se conocían cambian pocas filas, y un margen de 1% las taparía. Avisa cuando ninguna fila distingue el cálculo correcto del incorrecto, porque ahí el verde no prueba nada.

**El evento actual queda fuera de la ventana también en features de volumen:** su monto se conoce al decidir, así que no es leakage del target. Se excluye para tener una sola definición y evitar diferencias entre producción y entrenamiento.

**`check_exploration.py` y la propensión 0:** el plan pedía propensión mayor que 0 para todo lo bloqueable, pero un tope de monto obliga a que sea 0 por encima. Se admite solo sobre el tope o en casos marcados como excluidos, y se informa cuánto queda sin medir.

**Cota de Hoeffding y no aproximación normal:** la propensión cambia entre casos y hay bandas con muy pocos eventos esperados, donde la normal da falsas alarmas. La cota vale con cualquier tamaño, a cambio de detectar menos con pocos datos.

**Versión de las reglas:** `fr-features-point-in-time` y `fr-exploracion-con-propension` siguen en v1. En `draft` no llegaron a exigirse, así que esta es su primera versión vigente.

**Afuera por ahora:** el cálculo de métricas ponderadas por propensión. Se suma cuando haya una exploración real con la que probarlo.

## 2026-12-02 — Dominio de fraude

**Decisión:** crear el dominio `fraud` con un marco común para cinco tipos (originación, transaccional, toma de cuenta, first-party y mulas), sus chequeos (`label_maturity.py`, `fraud_metrics.py`), la skill `fraud-ml` y un catálogo de 17 golden rules con prefijo `fr-`.

**Cómo se apila:** solo sobre `ml-foundations`. No enlaza ni se compone con `credit-scoring` ni `collections`. Las reglas de crédito (WoE, PD, roll rate) no aplican, y algunas dan señales falsas: la alarma de AUC > 0.90 saltaría en casi todo modelo transaccional. El costo es que la frontera entre el first-party fraud y el impago se escribe en fraude, y en un proyecto que use los dos dominios hay que acordarla.

**Métricas:** la que decide se mide en el punto de operación, con un umbral elegido en otro conjunto. Los eventos sin target cuentan como volumen y alertas, pero no como legítimos.

**Exploración como alerta y no bloqueante:** dejar pasar casos al azar cuesta plata y depende del apetito de riesgo. Lo bloqueante es registrar toda decisión, que no tiene ese costo.

**Reglas en `draft`:** `fr-features-point-in-time` y `fr-exploracion-con-propension` esperan su chequeo. Pasan a `active` cuando exista (hecho: ver la entrada de arriba).

**Hook aparte:** la lista de leakage de fraude va en `settings.fraud.example.json` y no en el ejemplo general, porque marcaría columnas válidas en proyectos de otros dominios.

**Excepción al criterio de crecimiento:** el dominio nace de un relevamiento de fuentes públicas, no de un proyecto propio. Hay que ajustarlo con el primer caso real; las señales de first-party, sobre todo, son una hipótesis de trabajo.
## 2026-12-02 — Punto de operación como métrica principal en `promotion.py`

**Decisión:** `promotion.py` suma `--metric recall_at_alert_rate --alert-rate <tasa>`, `--metric recall_at_fpr --fpr <tasa>` y `--metric pr_auc`. Usan el mismo margen mínimo y el mismo bootstrap pareado. El valor por defecto sigue siendo `auc` y los usos con `auc` y `ks` deciden igual que antes.

**Por qué:** con eventos raros el modelo opera en una franja muy chica. El AUC y el KS resumen toda la curva y pueden promover al peor en esa franja. Los tests tienen los dos casos: AUC casi igual con recall muy distinto en el 0,1% de alertas, y un challenger que gana en AUC y pierde en la franja. Va en `ml-foundations` porque sirve para cualquier evento raro, no solo fraude.

**Margen e intervalo por defecto en las tres nuevas:** `--require` vale `both` en lugar de `either`. Con 35 eventos, acertar dos más suma 0,057 de recall y supera el margen por azar. `--require either` sigue disponible si se pide.

**Desempate:** el cupo no se redondea y, si se agota dentro de un grupo de scores iguales, el grupo aporta la fracción de sus eventos que entra. Es el recall esperado al desempatar al azar. Se descartó desempatar por orden de fila, porque el resultado dependería de cómo se exportó el CSV, y también incluir o excluir el grupo entero, porque un modelo con pocos valores distintos alertaría más o menos que el otro.

**Calibración:** la tolerancia por defecto no cambia, pero el script avisa si no es menor que la tasa de eventos, porque ahí no frena nada.

**Reglas de ai-mllc:** `ml-regla-de-promocion` pasa a v2. A diferencia de cuando se sumó KS, cambia lo que exige: con un evento raro y una franja chica pide el punto de operación, y margen e intervalo a la vez. La v2 reemplaza a la v1 en el catálogo, que tiene una sola versión por regla.

**En fraude:** `fr-monitoreo-con-etiqueta-demorada` pide promover con esta métrica.

## 2026-11-27 — KS como métrica principal en `promotion.py`

**Decisión:** `promotion.py` suma `--metric {auc,ks}` (por defecto `auc`, así no cambia ningún uso actual) y `--secondary-tolerance`. La métrica elegida es la que pasa por el margen mínimo y el bootstrap pareado; la otra se reporta siempre y, si se pasa la tolerancia, no puede empeorar más que eso. Así un proyecto cuya spec fija KS como principal y Gini como secundaria aplica la regla con el chequeo en lugar de compararla aparte.

**Por qué una tolerancia y no exigir que mejoren las dos:** exigir mejoras simultáneas sin margen pasa o falla por azar (ver `06-monitoreo.md`); la secundaria funciona como guarda, igual que la calibración. KS y AUC pueden ir en direcciones opuestas: un modelo que separa mejor en un corte puede ordenar peor en las colas.

**Reglas de ai-mllc:** `ml-regla-de-promocion` mantiene fuerza y mecanismo; solo nombra el flag, así que no cambia de versión.

## 2026-11-27 — `check_inputs.py` y `check_traceability.py`

**Decisión:** sumar los dos a `ml-foundations/checks/` antes de tenerlos probados en un proyecto real, a pedido de la usuaria. Cuando se usen con datos reales se ajustan los defaults.

**`check_inputs.py` no se conecta a la base:** lee un contrato JSON por tabla y dos exports baratos, el esquema (`information_schema.columns`) y las filas por partición. Así sirve con cualquier motor y el chequeo no necesita credenciales. JSON y no YAML porque los chequeos usan solo la biblioteca estándar. Una tabla no crítica advierte en lugar de fallar, para que una tabla auxiliar no frene la corrida.

**`check_traceability.py` mide desde el primer paso:** el período y el segmento salen de la primera tabla y la cobertura por celda se cuenta sobre los registros del primer paso que llegaron a cada salto. Así una caída en un salto intermedio se ve en el período y canal donde ocurre. Los saltos van en cadena; una cadena con ramas se mide con una corrida por rama.

**Formato de clave como falla, no advertencia:** si una clave sin par lo encuentra al normalizar espacios, mayúsculas, ceros o decimales, el join está mal escrito y la cobertura medida es falsa. Las claves repetidas del lado destino solo advierten, porque una decisión puede tener varios resultados legítimos.

**Reglas de ai-mllc:** `ml-gate-de-entradas` y `cr-trazabilidad-de-la-cadena` mantienen fuerza y mecanismo; solo nombran el comando como forma de cumplirlas, así que no cambian de versión.

## 2026-11-26 — Prioridades B del relevamiento

**Decisión:** sumar `promotion.py` a `ml-foundations/checks/`, `scripts/lint_skills.py` con sus tests, la plantilla `discovery.md`, métricas de negocio por banda (07), cadena de consumo (08), estándar de Python y cambios después de producción (09), y en `shared/` el diagnóstico con cadena de evidencia y la revisión adversarial de skills por perfil de riesgo.

**`promotion.py` decide, no falla:** sale con 0 y devuelve champion, recalibrado o challenger; con datos insuficientes se queda el champion, como dice la regla. Por eso la regla `ml-regla-de-promocion` del catálogo de ai-mllc sigue como atestación y usa la salida del script como evidencia, sin cambiar de versión. Mide orden con AUC y calibración por deciles porque son comunes a cualquier clasificador binario; un dominio con otra métrica principal la compara aparte.

**Margen o intervalo:** por defecto alcanza con uno de los dos, como en `06-monitoreo.md`; `--require both` exige ambos. El bootstrap es pareado (las mismas filas para los dos modelos), porque la diferencia entre modelos sobre la misma cohorte varía mucho menos que cada AUC por separado.

**El lint corre en los tests:** `tests/test_toolkit.py` lo corre sobre el repo real, así una referencia rota se nota antes de commitear. Respeta dos convenciones del toolkit: los chequeos se nombran sin carpeta y los archivos de cada proyecto (`forbidden_columns.txt`, nombres en mayúsculas) no se buscan en el repo.

**Ya estaban:** "reentrenar o versión nueva" (06) y las señales de alarma del discovery (00).

## 2026-11-26 — Prioridades M del relevamiento que eran texto

**Decisión:** sumar `templates/modeling-spec.md`, el ancla entre documentación y código y el estándar de SQL en `09-documentacion.md`, y en `shared/knowledge/agent-workflow.md` la revisión en dos niveles y cómo escribir skills.

**Por qué:** la spec se nombraba como `MODELING_SPEC.md` en los archivos de memoria del proyecto, pero no tenía plantilla. El ancla vuelve detectable la documentación desactualizada sin releerla entera: el commit revisado se compara con el último que tocó el código.

**Diferencia con el relevamiento:** proponía la `description` de las skills en inglés. Se descartó porque las del toolkit están en español, que es el idioma en que se piden las tareas; la regla quedó como "en el idioma en que se piden".

**Pendiente de esa prioridad:** `check_inputs.py`, que se hace cuando un proyecto real tenga un contrato de tablas para probarlo. Se sumó el 2026-11-27 (ver esa entrada).

## 2026-11-26 — Golden rules de crédito y cobranzas

**Decisión:** sumar `golden-rules/credit-scoring.md` (20 reglas, prefijo `cr-`) y `golden-rules/collections.md` (13, `co-`). Se componen después de `ml-foundations` y solo agregan lo propio del dominio.

**Por qué:** las reglas generales ya cubren particiones, leakage, baselines o grupo de control; repetirlas duplicaría evaluaciones. Las de dominio suman lo que no está en lo general: roll rate y componentes del target, WoE, PD y ratings, punto de corte del dueño del riesgo, entrenar solo con control y gestiones del episodio actual.

**Cómo:** el binning WoE va en la etapa `model` y no en `features`, porque mira el target y en `features` rige la selección sin target. Las reglas que no siempre corresponden (PD como número, ratings, auditoría de equidad) dicen cuándo son `no_aplica`. `tests/test_mllc_catalogs.py` verifica que los comandos de las reglas existan con esos flags.

## 2026-11-25 — ai-mllc como repo propio, con adaptador para Claude Code

**Decisión:** ai-mllc vive en `~/projects/ai-mllc`, separado del toolkit, importado desde la copia del repo del equipo. Ahí se sumó `adapters/claude/`. El toolkit conserva solo `adapters/mllc/` (catálogo de golden rules y `compose.py`).

**Por qué:** ai-mllc es otra herramienta (proceso, estado, etapas); el toolkit es criterio. El adaptador de una herramienta para Claude Code pertenece a esa herramienta, no al toolkit. El equipo y el repo original ya no existen, así que se mantiene como repo propio y privado.

## 2026-11-25 — Se saca el dominio productividad

**Decisión:** quitar `domains/productividad/cv-con-evidencia` y su skill del catálogo, por ahora.

**Por qué:** el toolkit se concentra en ML y crédito. La skill queda en el historial de git; para recuperarla: `git checkout 91bcc38 -- domains/productividad adapters/claude/skills/cv-con-evidencia`.

## 2026-11-23 — Tests de los chequeos

**Decisión:** sumar `tests/` con `unittest`, un archivo por dominio, que corre cada chequeo como un usuario (subproceso) y verifica el código de salida y el mensaje.

**Por qué:** los chequeos son la garantía del toolkit; si un cambio rompe uno, tiene que notarse antes de usarlo en un proyecto. Se prueba el contrato de línea de comandos y no las funciones internas, para poder reescribir un script sin reescribir sus tests.

**Sin dependencias:** `unittest` en lugar de `pytest`, porque los chequeos corren con la biblioteca estándar y los tests también tienen que correr en cualquier entorno. Los datos sintéticos se generan con semilla fija dentro de cada test; ningún dato real entra al repo.

## 2026-11-23 — Chequeos propios de crédito y cobranzas

**Decisión:** sumar tres chequeos a `credit-scoring/checks/` (`roll_rate.py`, `check_woe_bins.py`, `check_ratings.py`) y dos a `collections/checks/` (`check_training_population.py`, `check_control_group.py`).

**Por qué:** las reglas centrales de esos dominios (default justificado con roll rate, binning monótono, ratings calibrados, entrenar solo con control) estaban solo en texto. Siguiendo el principio de que lo crítico se verifica con scripts, ahora fallan con error.

**Entradas neutrales:** cada chequeo lee un CSV con columnas configurables (historia mensual de atrasos, tabla de binning, muestra puntuada, registro de asignaciones), no la salida de una librería concreta.

**Qué falla y qué advierte:** falla lo que invalida el resultado (bins con WoE infinito, ratings no monótonos o fuera de tolerancia, cortes superpuestos, filas tratadas en el entrenamiento, control que cambia de grupo). Advierte lo que requiere juicio (bandas que podrían unirse, tramo indeterminado, cohortes inestables). Las excepciones justificadas se declaran con flags explícitos (`--allow-nonmonotonic`, `--allow-high-iv`).

**Proporción del control por cuenta, no por fila:** con un control persistente la misma cuenta aparece en muchas corridas; contar filas subestima el desvío binomial y falla por ruido.

**`check_ratings.py` vive en crédito:** los ratings son de ese dominio; cobranzas lo usa con `--where grupo=control`. En la skill `credit-scoring-ml`, el enlace `patterns/` pasa a llamarse `checks/` porque ya no contiene solo la lista de patrones.

## 2026-11-23 — Adaptador para ai-mllc

**Decisión:** sumar `adapters/mllc/` con un catálogo de golden rules por dominio (`golden-rules/ml-foundations.md`) y `compose.py`, que los junta y valida en el formato que exige el núcleo de ai-mllc.

**Por qué:** ai-mllc conduce el proceso y bloquea el cierre de una etapa ante una regla bloqueante, pero no trae reglas propias. El toolkit tiene las reglas y los chequeos. Son capas complementarias: el toolkit no se fusiona con ai-mllc ni depende de él.

**Cómo:** cada regla declara fuerza, etapa, mecanismo y estado. Las de mecanismo `check_determinista` nombran el script de `checks/` y su código de salida se traduce a cumple / no cumple. El catálogo absorbe las tres reglas de referencia que siembra ai-mllc. `compose.py` no pisa un catálogo existente sin `--force`, igual que ai-mllc. Se validó contra el parser real de ai-mllc (0.1.0a1).

**Catálogos de dominio:** ver la entrada del 2026-11-26.

## 2026-11-23 — Prioridades A del relevamiento de repos del equipo

**Decisión:** incorporar a `ml-foundations` lo de prioridad alta del relevamiento de tres años de repos, skills y documentación del equipo: el gate "¿hace falta ML?", uso y respaldo del modelo, demora entre predicción y acción, perfil del target, la etapa de dataset (`03b-dataset.md`), selección sin target vs. predictiva, leaderboard, incertidumbre de métricas, diagnóstico antes de tunear, referencia correcta y gate de entradas en monitoreo, y la ficha de impacto. Dos chequeos nuevos (`target_profile.py`, `check_dataset.py`) y tres plantillas (contrato del dataset, leaderboard, ficha de impacto).

**Dos cambios de criterio respecto de la versión anterior:**

- **Entidades vistas en la validación final:** antes se excluían. Ahora se reporta la validación completa y sin entidades vistas, y el árbitro se elige según la población de predicción. Excluir siempre medía la generalización a entidades nuevas pero no el desempeño real. `check_universe.py` suma `--arbiter-overlap` para no fallar por entidades compartidas solo con la validación final.
- **Test como conjunto de selección:** si el test se usa para early stopping, elegir trials, elegir variables o calibrar, se rotula así y su métrica no se reporta como desempeño. La ficha del modelo lo distingue.

**Además:** la penalización por sobreajuste usa `max(0, train − val)` en lugar del valor absoluto, y la regla de promoción aclara que "mejora mayor que cero" no alcanza.

## 2026-11-23 — Separar lo genérico de ML en `ml-foundations`

**Decisión:** crear el dominio `ml-foundations` con las prácticas de ML supervisado que no dependen del dominio (universo y particiones, leakage, features, modelado, población y sesgo, monitoreo, experimentación, trazabilidad, documentación), los chequeos genéricos y plantillas genéricas, más la skill `ml-practices`. `credit-scoring` queda solo con lo específico de crédito y cada archivo apunta al general que aplica.

**Por qué:** más de la mitad de lo que estaba en `credit-scoring` era ML genérico con ejemplos de crédito. Separarlo permite usarlo en cualquier proyecto y evita duplicarlo en cada dominio nuevo.

**Cómo se apilan:** `credit-scoring` se apoya en `ml-foundations`; `collections` en ambos. Las referencias entre dominios usan la forma `<dominio>/knowledge/<archivo>`, y las skills enlazan dominios completos para que esas rutas funcionen igual dentro de la skill.

**Chequeos:** los cuatro scripts pasan a `ml-foundations/checks/`. `check_leakage.py` es el motor genérico; cada dominio aporta su lista de patrones (`credit-scoring/checks/forbidden_columns.example.txt`).

**No se separó en otro repo:** un dominio dentro del toolkit evita que credit-scoring dependa de un repositorio externo y mantiene una sola instalación.

## 2026-11-23 — Ampliación de la metodología y dominio de cobranzas

**Decisión:** ampliar seis archivos de conocimiento de credit-scoring, sumar ratings, experimentación y trazabilidad, crear el dominio `collections`, sumar `shared/knowledge/agent-workflow.md` y dos chequeos nuevos (`check_universe.py`, `check_concentration.py`).

**Por qué:** son prácticas probadas en modelos productivos y complementan la metodología inicial, que era más genérica. Algunas quedaron como reglas explícitas porque son errores frecuentes: margen mínimo para reemplazar un modelo, árbitro intacto, recalibrar después de rebalancear y documentación verificada contra el código.

**Criterio:** el toolkit solo contiene prácticas en términos generales. Ningún código, nombre de tabla, sistema, monto ni persona de una organización.

**Regla central de cobranzas:** el modelo se entrena y se evalúa solo con el grupo de control.

## 2026-11-23 — Instalación en `~/.agents/skills/`

**Decisión:** reemplazar `install-claude.sh` por `install.sh`, que enlaza cada skill en `~/.agents/skills/` y desde ahí en la carpeta de cada herramienta.

**Por qué:** es un patrón probado para compartir skills entre herramientas y encaja con el principio de que el contenido es neutral a la herramienta. Agregar una herramienta nueva es una línea.

## 2026-11-23 — Nombres de dominios

**Decisión:** `collections` en inglés, como `credit-scoring`; `productividad` queda en español porque así lo eligió la usuaria. El contenido de todos los dominios está en español.

## 2026-11-23 — Dominio productividad y cv-con-evidencia

**Decisión:** mover la skill `cv-con-evidencia` (antes suelta en `~/projects/skills/`) a `domains/productividad/`, tal como estaba.

**Por qué:** juntar todas las herramientas en un solo repo versionado. No se separó en `knowledge/`, `checks/` y `templates/` porque ya funcionaba como skill autocontenida; se reorganiza solo si hace falta usarla desde otra herramienta.

**Además:** se descartó la skill vieja `scoring-strategy-crediticio`, que nunca se terminó. `credit-scoring-ml` la reemplaza.

## 2026-11-23 — Estructura inicial

**Decisión:** separar contenido neutral (`domains/`, `shared/`) de adaptadores por herramienta (`adapters/`).

**Por qué:** el conocimiento y los chequeos son lo que perdura; las herramientas y los modelos cambian. Si mañana uso otra herramienta, solo reescribo un adaptador.

**Consecuencia:** el adaptador de Claude usa enlaces simbólicos hacia `domains/` para no duplicar archivos. El de Cursor resume las reglas y referencia los archivos de conocimiento.

## 2026-11-23 — Guardrails en scripts, no solo en texto

**Decisión:** toda regla que no se puede romper tiene un chequeo en `checks/` que sale con código de error.

**Por qué:** un modelo puede ignorar u olvidar una instrucción; un script que falla no. Esto además hace que el toolkit funcione igual con modelos que siguen instrucciones con menos rigor.

## 2026-11-23 — Primer dominio: credit-scoring

**Decisión:** arrancar con scoring de riesgo crediticio (originación de personas, con extensión a PyMEs).

**Por qué:** es el dominio donde más se repite el trabajo y donde los errores metodológicos (leakage, validación aleatoria, mala definición de default) son más caros.
