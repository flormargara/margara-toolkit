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
| 2. `context` | Fuentes, herramientas, permisos y casos reales | `templates/ficha-agente.md` |
| 3. `evals` | Criterio de éxito, casos y línea base, **antes de construir o cambiar** | `01-evals.md`, `templates/criterio-eval.md` |
| 4. `design` | Arquitectura, herramientas y puntos de control humano | Sin escribir |
| 5. `build` | Versión elegida por sus resultados en las evals | `01-evals.md`, "Comparar dos versiones" |
| 6. `harden` | Permisos mínimos comprobados y ataques resistidos | `02-permisos-y-ataques.md` |
| 7. `deploy` | Salida gradual, trazas, alertas y vuelta atrás | Sin escribir |

Las etapas 4 y 7 se escriben cuando haya un caso real que las pruebe. Al llegar a una, decirlo y resolverla con el responsable, sin presentar un criterio improvisado como práctica del toolkit.

Si el agente ya existe, empezar por la 3: la línea base dice qué conviene arreglar.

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
