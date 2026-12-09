# Flujo de un agente (ADLC)

ADLC es el ciclo de vida de un agente: desde decidir si hace falta hasta operarlo. Vale también para una llamada al modelo dentro de un flujo fijo, que es lo más común y lo más fácil de controlar.

Se diferencia del ciclo de un modelo de ML en tres cosas:

- **No da siempre el mismo resultado.** Cada caso se corre varias veces.
- **Puede ejecutar acciones.** Hay que controlar lo que puede hacer, además de lo que responde.
- **Cambia sin reentrenar.** El prompt, el modelo, una herramienta o el cliente que lo llama son versiones nuevas, y cada una se vuelve a medir.

## Etapas

Cada etapa se cierra con una decisión explícita del responsable (`shared/knowledge/agent-workflow.md`, "Criterios de cierre").

| Etapa | Qué se cierra | Dónde está |
|---|---|---|
| 1. `intake` | Qué tarea resuelve, si hace falta un agente y qué no puede hacer nunca | Este archivo y `templates/ficha-agente.md` |
| 2. `context` | Fuentes, herramientas, permisos y casos reales (con un agente que ya existe, el discovery) | `templates/ficha-agente.md`, "Agente que ya existe" en este archivo |
| 3. `evals` | Criterio de éxito, casos y línea base, **antes de construir o cambiar** | `01-evals.md`, `templates/criterio-eval.md` |
| 4. `design` | Candidatas, lo común en código, puntos de control humano y regla para elegir | `03-diseno.md`, `templates/diseno.md` |
| 5. `build` | Versión elegida por sus resultados en las evals | `01-evals.md`, "Comparar dos versiones" |
| 6. `harden` | Permisos mínimos comprobados y ataques resistidos | `02-permisos-y-ataques.md` |
| 7. `deploy` | Puerta, registro de uso, señales, cuándo volver a medir y vuelta atrás | `04-despliegue.md`, `templates/despliegue.md` |

Las etapas 4 y 7 salen de un solo caso. Lo que no cubren (salida gradual con tráfico real, alertas fuera de la aplicación) se resuelve con el responsable, sin presentar un criterio improvisado como práctica del toolkit.

Si el agente ya existe, hacer primero un discovery corto (abajo) y después medir la línea base: dice qué conviene arreglar.

## Agente que ya existe

Antes de la línea base, relevar qué hace hoy y cómo se usa. Sin eso, los casos salen de las hipótesis de quien arma la eval.

- **Historia de commits del agente.** Cada arreglo es una falla real que ya pasó: sale un caso de cada una.
- **Decisiones registradas** (ADR, notas de diseño) y **la pantalla o el punto donde se usa**: sugerencias, enlaces, qué ve el usuario de cada salida.
- **Una entrevista con el responsable, con preguntas abiertas.** Las opciones cerradas empujan las hipótesis del que pregunta.
- **Registro de uso.** Si no hay, los casos son sintéticos: decirlo en la ficha y anotar el registro de uso como requisito para el despliegue.
- **Qué hace hoy y qué tiene que hacer.** La tarea puede cambiar en el discovery (por ejemplo, de explicar a proponer). La ficha los separa, y los casos de la tarea nueva se miden también sobre la versión actual: el nivel (flujo fijo o agente) lo decide la eval.
- **Origen de los datos de prueba.** Una base "de demo" puede tener datos reales de personas. Revisarla antes de usarla como respuesta conocida, igual que cualquier material recibido (`shared/knowledge/agent-workflow.md`, "Recibir material de otra persona").

Sale de un solo caso (un chat sobre datos de una aplicación): puede cambiar con el siguiente.

## ¿Hace falta un agente?

Elegir la opción más simple que resuelve la tarea:

1. **Código.** Si la regla se puede escribir, se escribe. Es reproducible y se puede auditar.
2. **Una llamada al modelo** con la salida validada por código: leer un documento, clasificar un texto, redactar una explicación.
3. **Un flujo fijo** con varias llamadas, donde el código decide los pasos.
4. **Un agente**, que elige los pasos y las herramientas. Solo si los pasos no se conocen de antemano.

Que sea simple no es un defecto. Subir de nivel se justifica con casos que el nivel anterior no resuelve en las evals.

## Qué decide y qué no

- Escribir qué hace el sistema con cada salida del agente: la muestra, la usa como dato o ejecuta algo. De ahí sale qué error es grave.
- Si la decisión tiene que ser reproducible o auditable (dar un crédito, bloquear una cuenta), la toma código o una persona. El agente aporta datos y explica.
- Lo que el agente devuelve se valida en código: formato, rango y coherencia con otras fuentes. Una salida inválida queda sin dato, nunca con un valor por defecto.
- Definir qué pasa si el agente falla o no responde. El resto del sistema tiene que seguir.
