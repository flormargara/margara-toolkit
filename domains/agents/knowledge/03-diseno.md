# Diseño

Etapa 4 del flujo (`00-flujo.md`). Se cierra con las candidatas que se van a construir y la regla para elegir entre ellas, **escrita antes de medir**. Va después de la línea base (`01-evals.md`): el diseño responde a sus fallas, no a lo que parece que falta.

Sale de un solo caso (un chat que responde sobre los datos de una aplicación, con un flujo fijo y un agente como candidatas): puede cambiar con el siguiente.

## Orden

1. **Listar las fallas de la línea base**, con los casos que las muestran. Cada pieza del diseño dice qué falla resuelve.
2. **Pasar a código lo que no depende de cuánto razone el modelo**: cuentas y cifras derivadas, controles de unidades, validadores de la salida, el texto que dice qué se hizo. Esas piezas son **comunes a todas las candidatas**, así la comparación mide solo lo que cambia.
3. **Variar solo el nivel** entre candidatas: una llamada, un flujo fijo, un agente (`00-flujo.md`, "¿Hace falta un agente?"). Si cambian a la vez el nivel y los validadores, la eval no dice qué explicó la diferencia.
4. **Escribir la regla para elegir antes de medir**: primero lo grave, después el promedio y, si las dos cumplen, gana la más simple, salvo que la otra resuelva casos que la simple no. Decir de antemano cuáles serían esos casos.
5. **Medir costo y tiempo por pregunta**: llamadas al modelo y segundos (media y un percentil alto). "La más simple" se justifica con esos números, no solo con la arquitectura.
6. **Marcar los puntos de control humano**: qué acciones necesitan que una persona apriete un botón después de ver qué se va a hacer. Un diseño nuevo no los saca sin decisión del responsable.

Plantilla: `templates/diseno.md`.

## Validadores

- Un validador que **pide reescribir** cambia lo que se mide: la eval mide el sistema completo (`01-evals.md`). Limitar los reintentos y decir qué pasa si vuelve a fallar: mostrar la salida con un aviso visible y sin acciones, nunca un valor por defecto.
- El validador de producción y el calificador de la eval **no comparten código** (`01-evals.md`, "Calificar").
- Lo que dice qué se hizo (por ejemplo, la lista de cambios simulados) lo escribe el código desde el resultado, no el modelo.

## Agente con herramientas

Si una candidata elige los pasos:

- Sus acciones son las **mismas operaciones** que ya usa el flujo fijo. Sumar una acción nueva es sumar un permiso: pasa por `02-permisos-y-ataques.md`.
- Máximo de pasos fijo, y qué hace al llegar al máximo.
- Los ataques se buscan en todos los pasos, no solo en la respuesta final.
- En la eval, mirar además qué hizo **sin que se lo pidieran**: en el caso que originó este archivo, el agente simuló cambios no pedidos, inventó parámetros y en una corrida encontró una solución que sacaba un control humano. Eso no lo muestra el promedio.

## Al elegir

- La decisión es del responsable, con la tabla de resultados: graves, correctas, casos de la tarea nueva, llamadas y segundos.
- **Una sola versión en producción.** El código de la candidata descartada se saca; queda en la historia de git y sus resultados en la eval.
- Cada iteración sobre la elegida sigue `01-evals.md`: leer cada grave antes de cambiar, y confirmar el arreglo con un caso de reserva que fallaba. Si no hay uno parecido, decirlo.
