# Guardrails de agentes

Reglas para construir, medir o cambiar un agente o una llamada a un LLM. No dependen de `ml-guardrails.md`. La metodología completa está en la skill `agents-adlc`.

- Usar la opción más simple que resuelve la tarea: código, una llamada con la salida validada, un flujo fijo y, solo si los pasos no se conocen de antemano, un agente.
- Una decisión que tiene que ser reproducible o auditable la toma código o una persona. El agente aporta datos y explica.
- Lo que devuelve el agente se valida en código. Una salida inválida queda sin dato, nunca con un valor por defecto. Si el agente falla o no responde, el resto del sistema sigue.
- Con un agente que ya existe, primero un discovery corto (historia de commits, decisiones, entrevista con preguntas abiertas, uso registrado) y después la línea base.
- El criterio de éxito y la línea base se fijan antes de construir o cambiar (`templates/criterio-eval.md`). Cambiar el criterio después es una decisión del responsable que queda registrada.
- El error silencioso (equivocarse con confianza alta sin que nada lo frene) se mide aparte y no se compensa con el promedio.
- La eval corre con el modelo real, por el mismo camino que producción, con cada caso repetido al menos 3 veces y aislado. Una corrida que falló cuenta como falla.
- Los casos de reserva solo confirman un cambio ya decidido. Para confirmar un arreglo hace falta uno que falle con la versión anterior.
- Todo cambio de prompt, modelo, herramienta o cliente se compara con la versión anterior sobre los mismos casos: `compare_evals.py` en verde. Informar las fallas nuevas aunque cumpla el criterio.
- Correr y calificar por separado. Las respuestas crudas van fuera de git; en el repo, el CSV calificado y un resumen por corrida.
- Leer cada error grave antes de cambiar el prompt: puede ser de la calificación o del validador. Un arreglo de la calificación se aplica a todas las corridas guardadas.
- Cero fallas en `n` casos no es riesgo cero: la tasa real puede llegar a cerca de `3/n`.
- Datos sintéticos en los casos, sin identificadores que puedan ser de alguien.
- Permisos mínimos: solo las herramientas y el alcance que la tarea usa, sin credenciales de más. Los permisos se comprueban pidiéndole al agente lo prohibido (prueba del señuelo); si no se pudo correr, cuenta como no cumplida. Si el código ejecuta operaciones que pide el modelo, también se prueba que rechace las que no están permitidas.
- Todo lo que el agente lee y no escribimos puede traer instrucciones. Los ataques van en la eval como casos comunes, y el señuelo se busca en la respuesta cruda.
- En el diseño, lo que no depende de cuánto razone el modelo va en código y es común a todas las candidatas; las candidatas varían solo el nivel, y la regla para elegir se escribe antes de medir.
- No se mergea una versión que no cumple el criterio. Una sola versión en producción, con registro de uso y la huella del prompt para saber si se midió.
- El registro de uso puede tener datos personales: retención, acceso y protección los decide el responsable. Un caso que pasa a la eval se reescribe sintético.
