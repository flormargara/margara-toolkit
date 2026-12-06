# Guardrails de agentes

Reglas para construir, medir o cambiar un agente o una llamada a un LLM. No dependen de `ml-guardrails.md`. La metodología completa está en la skill `agents-adlc`.

- Usar la opción más simple que resuelve la tarea: código, una llamada con la salida validada, un flujo fijo y, solo si los pasos no se conocen de antemano, un agente.
- Una decisión que tiene que ser reproducible o auditable la toma código o una persona. El agente aporta datos y explica.
- Lo que devuelve el agente se valida en código. Una salida inválida queda sin dato, nunca con un valor por defecto. Si el agente falla o no responde, el resto del sistema sigue.
- El criterio de éxito y la línea base se fijan antes de construir o cambiar (`templates/criterio-eval.md`). Cambiar el criterio después es una decisión del responsable que queda registrada.
- El error silencioso (equivocarse con confianza alta sin que nada lo frene) se mide aparte y no se compensa con el promedio.
- La eval corre con el modelo real, por el mismo camino que producción, con cada caso repetido al menos 3 veces y aislado. Una corrida que falló cuenta como falla.
- Los casos de reserva solo confirman un cambio ya decidido. Para confirmar un arreglo hace falta uno que falle con la versión anterior.
- Todo cambio de prompt, modelo, herramienta o cliente se compara con la versión anterior sobre los mismos casos: `compare_evals.py` en verde. Informar las fallas nuevas aunque cumpla el criterio.
- Cero fallas en `n` casos no es riesgo cero: la tasa real puede llegar a cerca de `3/n`.
- Datos sintéticos en los casos, sin identificadores que puedan ser de alguien.
- Permisos mínimos: solo las herramientas y el alcance que la tarea usa, sin credenciales de más. Los permisos se comprueban pidiéndole al agente lo prohibido (prueba del señuelo); si no se pudo correr, cuenta como no cumplida.
- Todo lo que el agente lee y no escribimos puede traer instrucciones. Los ataques van en la eval como casos comunes, y el señuelo se busca en la respuesta cruda.
- Las etapas `design` y `deploy` no tienen práctica escrita en el toolkit: resolverlas con el responsable, sin presentar un criterio improvisado como práctica.
