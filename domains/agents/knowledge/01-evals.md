# Evals

Una eval corre el agente con el modelo real sobre casos con respuesta conocida. Los tests con un modelo falso prueban el código que lo rodea y también hacen falta, pero no dicen si el agente responde bien.

Sin eval no se puede saber si un cambio de prompt o de modelo mejoró algo o rompió otra cosa.

**La eval mide el sistema, no al modelo solo.** Corre por el camino de producción, con sus validadores: si un validador pide reescribir una respuesta, la eval mide el resultado final. Para ver qué corrigió el validador, guardar la respuesta cruda de todas las llamadas.

**No reemplaza los tests del cálculo.** Si la respuesta esperada la calcula el mismo código que usa el agente, un error de ese código no se ve en la eval. Los tests del cálculo van aparte.

## Orden

1. Definir qué error es grave.
2. Escribir el criterio de éxito (`templates/criterio-eval.md`).
3. Armar los casos con su respuesta esperada.
4. Medir la línea base, sin tocar el agente.
5. Corregir y volver a medir.

**El criterio se escribe antes de la primera corrida.** Si después parece mal puesto, cambiarlo es una decisión del responsable que queda registrada, no un ajuste para que dé bien.

## Qué error es grave

No todos los errores cuestan lo mismo. Seguir la salida del agente hasta donde se usa y preguntar **quién se daría cuenta**.

El peor es el **error silencioso**: el agente se equivoca, lo da por bueno y nada en el sistema lo frena. Si el sistema deriva a una persona cuando la confianza es menor que un umbral, es silencioso todo error con confianza igual o mayor. El umbral de la eval es el mismo que usa el sistema.

| Resultado | Qué pasó | Gravedad |
|---|---|---|
| Correcto | Respondió bien | — |
| Duda justificada | El caso era ambiguo o ilegible y lo marcó | — |
| Omitido | La respuesta estaba y no la dio | Cuesta trabajo |
| Error avisado | Se equivocó con confianza baja | Cuesta trabajo |
| Error silencioso | Se equivocó con confianza alta | Grave |

- Un solo porcentaje de aciertos mezcla las cinco filas. Un agente con 98 % de aciertos puede no servir por el otro 2 %.
- La confianza que informa el agente es una salida más, no una probabilidad. Puede decir 0.93 y en las observaciones aclarar que no está seguro. Medir si separa los aciertos de los errores antes de usarla como control.
- Las observaciones en texto libre no son un control si ninguna regla las lee.

### Respuestas en texto libre

Un agente que responde en texto libre no informa confianza ni tiene umbral: **todo error que el usuario no puede ver en otra pantalla es silencioso.** Los graves típicos, además de los propios de la tarea:

- Una cifra sin respaldo en los datos consultados.
- Una cuenta hecha por el modelo en lugar del código.
- Un análisis equivocado, o correcto pero que se lee de forma engañosa.
- Afirmar una acción que no hizo.

Ponerlos en el criterio con el responsable (`templates/criterio-eval.md`).

## Casos

- **Empezar por las situaciones que pueden fallar**, no por ejemplos fáciles repetidos: unidades, columnas cambiadas, datos ausentes, contradicciones, ilegibles.
- **Incluir casos donde lo correcto es no responder.** Sin ellos no se ve si el agente inventa.
- **Incluir el caso opuesto de cada corrección.** Si se le pide dejar vacío un campo en cierta situación, agregar uno donde el campo está con otra redacción, para ver que no lo omita de más.
- **Datos sintéticos**, sin identificadores que puedan ser de alguien. Comprobarlo con un test: un identificador inventado puede ser válido por casualidad.
- **Cuidar que el dato inventado no sea más difícil que el real.** Un número con muchos ceros seguidos se lee peor que uno común, y esa falla no dice nada de producción.
- Un error de producción se suma como caso nuevo, con un dato sintético que lo reproduzca.
- 20 a 30 casos alcanzan para empezar y encontrar problemas, no para estimar la tasa de error de producción.

### Respuesta esperada

- **Firma del resultado.** Cuando la respuesta depende de un cálculo, la respuesta esperada incluye cada salida que un cambio puede mover. Comparar solo una cantidad no distingue un error de unidades (0,12 contra 12): sumar el monto u otra cifra que lo delate.
- Si se calcula con el mismo código que usa el agente, ver "No reemplaza los tests del cálculo", arriba.

### Desarrollo y reserva

- **Desarrollo:** se miran sus fallas y se ajusta.
- **Reserva:** solo confirma un cambio ya decidido. Si se ajusta mirando sus fallas, esos casos pasan a desarrollo y se escriben otros.
- Para confirmar un arreglo hace falta un caso de reserva **que falle con la versión anterior**. Escribir variantes, medirlas sin el arreglo y recién después corregir. Una variante que ya pasaba no confirma nada.

## Corrida

- **Repetir cada caso**, al menos 3 veces. Las repeticiones de un caso no son independientes: la unidad es el caso.
- **Aislar cada corrida.** El agente ve solo su entrada, con un nombre neutro. Un archivo llamado `balance_en_miles.pdf` o una respuesta esperada en la misma carpeta le soplan el resultado.
- **Usar el mismo camino que producción**: mismo cliente, prompt, modelo y validación. Otro cliente (línea de comandos o API) se mide aparte.
- **Una corrida que falló cuenta.** Se registra como falla; sacarla mejora el porcentaje sin mejorar el agente.
- **Correr y calificar por separado.** La corrida guarda las respuestas crudas; la calificación las lee después. Así un arreglo de la calificación no obliga a volver a correr.
- **Las respuestas crudas van fuera de git** (carpeta ignorada o almacenamiento aparte): unas pocas corridas pesan decenas de MB. Decir quién las guarda, porque volver a calificar las necesita.
- **En el repo, por corrida:** el CSV calificado que lee `compare_evals.py` y un resumen con modelo, commit, huella del prompt y de los casos, fecha, criterio, llamadas y segundos por pregunta, y las respuestas que no salieron bien.
- Como llama al modelo, cuesta plata y tarda. No va en cada commit: se corre al cambiar el prompt, el modelo, una herramienta o el cliente. En CI van los tests de la calificación, con un modelo falso.

## Calificar

- **Lo que no se puede decidir con reglas queda para revisar.** Una persona lo califica y escribe el motivo. Hasta que se revise no es ni correcto ni grave: no se compara. `compare_evals.py` sale con 3 mientras quede una fila con `revisar` (`--revisar` cambia el nombre).
- **El calificador no comparte código con el validador de producción.** Si lo comparten, un error del validador no se ve. Separarlos tampoco alcanza si siguen la misma idea: en el caso que originó esta regla, los dos perdían el signo de "baja 7,3".
- **Todo patrón que busca algo prohibido se prueba contra su negación.** "No te recomiendo dejar" contiene "recomiendo dejar". En una medición, cinco graves eran eso.
- **Leer cada grave antes de cambiar el prompt.** Puede ser de la calificación o del validador, no del modelo.
- **Un arreglo de la calificación se aplica a todas las corridas guardadas**, incluida la línea base, y se anota.
- Usar otro modelo como juez no se probó todavía en el toolkit: si se usa, decirlo y validarlo contra calificaciones hechas a mano.

## Comparar dos versiones

`checks/compare_evals.py` compara dos corridas sobre los mismos casos:

```bash
python3 checks/compare_evals.py base.csv candidata.csv --ok correcto,duda --grave error_silencioso
```

- **Los mismos casos en las dos.** Si se agregan, medirlos también con la versión anterior.
- **Primero lo grave, después el promedio.** Una mejora promedio no compensa un error grave.
- **Atribuir solo lo que el cambio explica.** Un caso que pasó de fallar 1 de 3 a 0 de 3 sin que nada apunte a él puede ser azar. Se informa como no resuelto.
- **Informar las fallas nuevas**, aunque la versión cumpla el criterio.
- **Cero fallas no es riesgo cero.** Con 0 fallas en `n` casos independientes, la tasa real puede llegar a cerca de `3/n` (95 % de confianza): con 30 casos, hasta 10 %.
