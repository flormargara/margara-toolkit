# margara-toolkit

Herramientas personales para trabajar con agentes de IA: conocimiento de dominio, chequeos automáticos y plantillas, independientes de la herramienta (Claude Code, Cursor u otra) y del modelo.

## Principio de diseño

- **El contenido es neutral.** `domains/` y `shared/` contienen Markdown y scripts de Python. Ningún archivo ahí depende de una herramienta.
- **Los adaptadores son delgados.** `adapters/` solo envuelve ese contenido en el formato que cada herramienta espera (skill, regla, hook).
- **Lo crítico se verifica con scripts, no con texto.** Si una regla no se puede romper nunca, tiene un chequeo en `checks/` que falla con error. Así funciona igual con cualquier modelo.

## Estructura

```
domains/<dominio>/
  knowledge/    buenas prácticas y criterios (Markdown)
  checks/       scripts que verifican y fallan con error
  templates/    plantillas de entregables
shared/         lo transversal a varios dominios
adapters/
  claude/       skills, reglas, subagentes y ejemplo de hooks para Claude Code
  cursor/       reglas .mdc para Cursor
  mllc/         catálogo de golden rules para ai-mllc
  AGENTS.md     punto de entrada común para cualquier herramienta
scripts/        instalación y utilidades del propio toolkit
tests/          tests de los chequeos (unittest, datos sintéticos)
docs/           decisiones y su porqué
```

## Índice

| Dominio | Pieza | Qué hace | Cuándo usarla |
|---|---|---|---|
| ml-foundations | `knowledge/` | Prácticas de ML supervisado con datos en el tiempo, en 11 etapas: ¿hace falta ML? y problem framing, universo y particiones, leakage, features, dataset, modelado, población y sesgo, monitoreo, experimentación e impacto, trazabilidad y documentación | En cualquier proyecto de modelado |
| ml-foundations | `checks/target_profile.py` | Perfil del target por período: volumen, tasa, tendencia, saltos de régimen y veredicto viable / parcial / descartado | Antes de definir cortes y particiones |
| ml-foundations | `checks/check_universe.py` | Integridad temporal del universo: orden, horizonte, madurez, entidades repetidas, duplicados | Antes de entrenar; como hook, bloquea el entrenamiento si no está en verde |
| ml-foundations | `checks/check_dataset.py` | Gate del dataset: duplicados de grano, filas y target preservados contra el universo, superposición temporal, faltantes, esquema idéntico entre train, validación y scoring | Antes de modelar |
| ml-foundations | `checks/check_leakage.py` | Detecta columnas prohibidas en código o listas de features (la lista de patrones la pone cada dominio) | Hook después de editar código, y antes de reportar métricas |
| ml-foundations | `checks/check_concentration.py` | Concentración de la importancia (top-1, top-3, número efectivo de variables) | Al aceptar un modelo |
| ml-foundations | `checks/psi.py` | PSI/CSI entre dos muestras | Validación y monitoreo |
| ml-foundations | `checks/check_traceability.py` | Cobertura de cada salto de la cadena predicción → resultado, por período y segmento: claves vacías, repetidas o con otro formato | Antes de armar el universo y como indicador en producción |
| ml-foundations | `checks/check_inputs.py` | Gate de entradas contra un contrato por tabla: esquema y tipos, volumen contra la partición anterior, frescura | Antes de cada corrida; con error, no se publica |
| ml-foundations | `checks/promotion.py` | Regla de promoción: champion, recalibrado o challenger, con margen mínimo, intervalo bootstrap pareado de la diferencia de la métrica principal (`--metric auc`, `ks`, `pr_auc` o un punto de operación: `recall_at_alert_rate`, `recall_at_fpr`), error de calibración y, opcional, tolerancia para la métrica secundaria | Antes de reemplazar el modelo vigente |
| ml-foundations | `checks/check_feature_names.py` | Nombres de features contra el estándar `FUENTE_DOMINIO_OPERACION_DESCRIPCION_VENTANA`; devuelve el tipo de cada una por su operación | Al cerrar la lista de features |
| ml-foundations | `checks/check_model_card.py` | Compara el `doc-anchor` de la ficha con los commits que tocaron el código | Al cerrar el modelo; como hook, antes de `git push` o de abrir un PR |
| ml-foundations | `templates/` | Ficha del modelo y checklist de validación genéricas; discovery, backlog y handoff de features, contrato del dataset, spec del modelado, leaderboard y ficha de impacto | Durante el modelado, al cerrar el modelo y antes del despliegue |
| adapters | `mllc/` | Genera el catálogo de golden rules de ai-mllc desde los dominios del toolkit (`compose.py`) y explica cómo usar las skills del toolkit como soporte | En proyectos que usan ai-mllc |
| credit-scoring | `knowledge/` | Lo específico de scores de riesgo: default y roll rate, ventana de desempeño, WoE/IV, PD y puntos, punto de corte, reject inference, ratings, equidad, bandas de prueba y límites, trazabilidad evaluación → desempeño | Al construir o monitorear un score |
| credit-scoring | `checks/forbidden_columns.example.txt` | Patrones de leakage de crédito y cobranzas | Al armar el `forbidden_columns.txt` de un proyecto de crédito |
| credit-scoring | `checks/roll_rate.py` | Matriz de transición y peor tramo → default; con `--bad-from` verifica la definición de malo propuesta | Al definir el evento de default |
| credit-scoring | `checks/check_woe_bins.py` | Tabla de binning: bins sin una clase, tamaño y malos mínimos, monotonía del WoE, IV fuera de rango | Antes de la regresión logística sobre WoE |
| credit-scoring | `checks/check_ratings.py` | Escala de ratings: monotonía, tamaño mínimo, calibración por rating, cortes sin superposición, separación y estabilidad por cohorte | Al verificar los cortes en OOT y en el monitoreo |
| credit-scoring | `templates/` | Ficha y checklist de crédito (extienden las genéricas) | Antes de dar un score por terminado |
| collections | `knowledge/` | Modelos de cobranzas: problem framing, entrenamiento solo con grupo de control, target de pase de tramo y autocura, leakage propio, métricas de impacto y costo | Al construir o revisar un modelo de mora o cobranzas |
| collections | `checks/check_training_population.py` | Entrenamiento y evaluación solo con control desde el inicio del modelo; autocura solo sin gestión | Antes de entrenar o reentrenar |
| collections | `checks/check_control_group.py` | Control persistente, proporción por rating y tamaño suficiente para reentrenar | Al diseñar el piloto y en cada reentrenamiento |
| collections | `templates/problem-framing.md` | Problem framing para acordar con cobranzas | Al empezar un modelo de cobranzas |
| fraud | `knowledge/` | Lo específico de modelos de fraude: tipos de fraude y problem framing, fuentes y madurez de las etiquetas, particiones con hueco de madurez, leakage propio, features al momento del evento, métricas en el punto de operación, umbrales y costo, reglas y sesgo de selección, deriva y monitoreo, regulación (Argentina, Brasil, México, Colombia) y equidad | Al construir o revisar un modelo de fraude |
| fraud | `checks/forbidden_columns.example.txt` | Patrones de leakage de fraude | Al armar el `forbidden_columns.txt` de un proyecto de fraude |
| fraud | `checks/check_label_sources.py` | Composición del target por fuente: positivos permitidos y sin confirmar, indeterminados como legítimos, bloqueados con target y regla de propagación | Al armar el target |
| fraud | `checks/label_maturity.py` | Curva de llegada de etiquetas por canal, horizonte sugerido y madurez de las cohortes del train | Antes de fijar el horizonte y de entrenar |
| fraud | `checks/fraud_metrics.py` | Recall, monto detectado, FP por fraude, FPR, precisión top-k y costo por período, con un umbral fijado en otro conjunto; verifica la capacidad de revisión y el FPR máximo | Al evaluar un modelo, comparar con las reglas vigentes y elegir el umbral |
| fraud | `checks/check_point_in_time.py` | Recalcula las features de velocidad, novedad y riesgo desde el log de eventos, las compara con el dataset y dice qué error explica cada diferencia | Antes de entrenar y al comparar producción con entrenamiento |
| fraud | `checks/check_exploration.py` | Registro de la exploración de lo bloqueado: completo, dentro de los topes y con la propensión que de verdad se usó | Mientras corre una exploración y antes de usar sus datos |
| fraud | `templates/model-card.md`, `templates/checklist-validacion.md` | Ficha del modelo y checklist, con todos los puntos genéricos más los de fraude | Al cerrar un modelo de fraude |
| fraud | `templates/inventario-reglas.md` | Una fila por regla vigente: dueño, acción, precisión, aporte frente al modelo y decisión | Al relevar las reglas y en cada revisión |
| fraud | `templates/problem-framing.md` | Problem framing para acordar con prevención de fraude | Al empezar un modelo de fraude |
| agents | `knowledge/` | Ciclo de vida de agentes (ADLC): si hace falta un agente y qué no decide, evals (criterio, error silencioso, desarrollo y reserva, comparación de versiones), permisos y ataques, diseño y despliegue | Al construir, medir o cambiar un agente o una llamada a un LLM |
| agents | `checks/compare_evals.py` | Compara dos corridas de una eval sobre los mismos casos: errores graves, casos rotos o faltantes y empeoramiento del promedio contra el azar. Si quedan filas por revisar, no compara y sale con 3 | Antes de cambiar un prompt, un modelo o una herramienta |
| agents | `templates/ficha-agente.md`, `templates/criterio-eval.md` | Ficha del agente y criterio de éxito de su eval | Al definir el agente y antes de la primera corrida |
| agents | `templates/diseno.md`, `templates/despliegue.md` | Candidatas y regla para elegir; puerta, registro de uso, señales y vuelta atrás | Antes de construir las candidatas y antes de mergear la elegida |
| agents | `adapters/claude/rules/agents-guardrails.md`, `adapters/cursor/rules/agents.mdc` | Reglas de agentes para dejar en el proyecto, en Claude Code y en Cursor | En cualquier proyecto con agentes o llamadas a un LLM |
| shared | `knowledge/agent-workflow.md` | Memoria del proyecto en archivos, criterios de cierre, revisión en dos niveles, diagnóstico con cadena de evidencia, cómo escribir skills, `AGENTS.md` para librerías, seguridad y revisión adversarial de skills |
| toolkit | `scripts/diagramas_mllc.py` | Diagramas del ciclo de ai-mllc con las piezas del toolkit por etapa: PNG por variante (ML, crédito, fraude, cobranzas) en `docs/img/` y la página interactiva `docs/ciclo-mllc.html`, con las golden rules desplegables y los dominios que se prenden y apagan | Después de cambiar un catálogo de golden rules, un chequeo o una plantilla |
| toolkit | `scripts/instalar_en_proyecto.py` | Copia una versión fija del toolkit en un proyecto nuevo con ai-mllc o ai-adlc; la actualiza y verifica que nadie la haya tocado | Al empezar un proyecto y al cambiar de versión |
| toolkit | `scripts/lint_skills.py` | Catálogo de skills (frontmatter, enlaces) y referencias entre archivos: rutas que no existen y rutas absolutas | Antes de commitear cambios en skills o conocimiento |

Los dominios se apilan: `credit-scoring` se apoya en `ml-foundations`, y `collections` en ambos. `fraud` se apoya solo en `ml-foundations`. `agents` es independiente: usa solo `shared/`. Cada archivo de un dominio específico empieza diciendo qué archivo general aplica.

Skills en `adapters/claude/skills/`: `ml-practices`, `credit-scoring-ml`, `collections-ml`, `fraud-ml` y `agents-adlc`. Todas apuntan con enlaces simbólicos al contenido de `domains/` y `shared/`, así cada archivo existe una sola vez.

## Instalación

```bash
./scripts/install.sh
```

- Enlaza cada skill del catálogo en `~/.agents/skills/` (ubicación común que algunas herramientas leen directamente).
- Desde ahí, enlaza cada skill en la carpeta de cada herramienta que lo necesita (hoy `~/.claude/skills/`). Agregar otra herramienta es agregar una línea en `TOOL_DIRS`.
- Nunca pisa carpetas reales. `./scripts/install.sh --uninstall` quita solo los enlaces que apuntan a este repo.

Estas skills globales siguen a la carpeta del toolkit: sirven para explorar y para los proyectos anteriores a la versión 0.1.0. Un proyecto nuevo usa una copia fija (ver "Versiones").

Los hooks no se instalan solos: copiar el bloque que corresponda de `adapters/claude/settings.example.json` (o `settings.fraud.example.json`, en fraude) al `settings.json` del proyecto donde se quieran. Los que bloquean el entrenamiento y el cierre están en `settings.gates.example.json`.

## Versiones

El toolkit entero tiene una versión (`VERSION`, tag `vX.Y.Z`) y sus cambios están en `CHANGELOG.md`, que dice cuándo sube cada número. Lo consumen ai-mllc (o `galgo-mllc`) y ai-adlc, y cada proyecto nuevo se queda con su copia de una versión:

```bash
python3 scripts/instalar_en_proyecto.py <proyecto> --proceso mllc --dominio credit-scoring
python3 scripts/instalar_en_proyecto.py <proyecto> --proceso adlc
```

- **Con ai-mllc:** el orden con su bootstrap está en `adapters/mllc/README.md`.
- **Con ai-adlc:** se corre antes o después de su `instalar.py`. Deja `ADLC_CRITERIO` en `.claude/settings.json`, que vale dentro de Claude Code; para correr el motor desde otra terminal hay que exportarla, o usa la skill global.
- **Qué commitear:** todo lo que deja en `.claude/`. Así el proyecto anda en otra máquina y en CI.
- **Actualizar:** leer `CHANGELOG.md`, y en una rama del proyecto volver a correr el script (con `--version X.Y.Z` para una en particular) y los chequeos. Si el proyecto editó algo de lo instalado, por ejemplo una golden rule, lo lista y no escribe nada hasta que se use `--pisar`; después hay que rehacer esas ediciones.
- **Verificar:** `--verificar` dice qué versión tiene el proyecto y si alguien tocó la copia.
- **Hooks:** en un proyecto con copia, la ruta del ejemplo pasa a ser `$CLAUDE_PROJECT_DIR/.claude/margara-toolkit/domains/...`.
- **Proyectos anteriores:** no se migran, y el script no instala en ellos. Siguen leyendo `~/projects/margara-toolkit`, así que esa carpeta no se mueve.

Para publicar una versión: subir `VERSION`, escribir su entrada en `CHANGELOG.md`, mergear y poner el tag `vX.Y.Z` sobre `main`.

## Tests

```bash
python3 -m unittest discover -s tests
```

Cada chequeo tiene al menos un caso que pasa y uno que falla, con datos sintéticos generados dentro del test. `tests/test_toolkit.py` corre además `scripts/lint_skills.py` sobre el repo, así una referencia rota hace fallar los tests. Solo usan la biblioteca estándar, como los chequeos. Un chequeo nuevo entra con sus tests.

## Uso en un proyecto

- **Claude Code:** las skills quedan disponibles en todos los proyectos tras instalarlas. Las reglas de `adapters/claude/rules/` se copian a `.claude/rules/` del proyecto: `ml-guardrails.md` en cualquier proyecto de ML, y además `credit-scoring-guardrails.md` en uno de crédito o `fraud-guardrails.md` en uno de fraude. En un proyecto con agentes o llamadas a un LLM, `agents-guardrails.md` (no necesita la de ML).
- **Cursor:** copiar a `.cursor/rules/` del proyecto `ml-foundations.mdc` y, si es de crédito, también `credit-scoring.mdc`; si es de fraude, `fraud.mdc`. En un proyecto con agentes, `agents.mdc`.
- **Otras herramientas:** apuntar a `adapters/AGENTS.md` o copiarlo como `AGENTS.md` del proyecto.
- **ai-mllc:** generar el catálogo de golden rules con `python3 adapters/mllc/compose.py ml-foundations --out <carpeta de configuración>/mllc-golden-rules.md` (ver `adapters/mllc/README.md`).

## Cómo crece este repo

1. Una herramienta nace dentro de un proyecto concreto y se prueba con datos reales.
2. Si funciona y sirve más allá de ese proyecto, se mueve acá.
3. Un dominio nuevo se crea recién cuando hay dos o tres piezas reales que lo justifican.
4. Lo que se repite entre dominios sube a `shared/`.
5. Si lo usa un equipo, se empaqueta como plugin.

Cada herramienta nueva suma una fila al índice y, si la decisión no es obvia, una entrada en `docs/decisiones.md`.
