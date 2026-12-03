# Reglas y sesgo de selección en fraude

Aplica todo `ml-foundations/knowledge/05-poblacion-y-sesgo.md`. Acá está lo específico de fraude: cómo convive el modelo con las reglas, qué hacer con lo bloqueado y lo no revisado, y cómo explorar sin perder el control del costo.

## El problema

Lo que se bloquea nunca muestra si era fraude. Lakkaraju et al. (KDD 2017) lo llaman *selective labels*: la decisión vigente determina qué etiquetas existen. En fraude tiene tres efectos:

1. **El modelo no aprende lo que las reglas ya frenan.** Si se entrena solo con lo que pasó y después se retiran las reglas, ese fraude vuelve y el modelo nunca lo vio.
2. **La medición queda sesgada.** El recall, la precisión y el FPR se calculan sobre lo que pasó. Pombal et al. (Feedzai, 2022) muestran que, con etiquetas que dependen de lo que el sistema alertó, el FPR real en producción puede ser mucho mayor que el medido.
3. **Se retroalimenta.** Si lo alertado se marca como fraude sin confirmar, el próximo modelo aprende a repetir al anterior.

## Qué etiqueta tiene cada evento

Separar el universo en zonas antes de armar el target y reportar el volumen y el monto de cada una:

| Zona | Qué se sabe | Target |
|---|---|---|
| Pasó y maduró | Si hubo reclamo o contracargo | 0 o 1 |
| Pasó, sin madurar | Todavía nada | Vacío |
| Alertado y revisado, con cierre | Lo que concluyó la revisión | 0 o 1, con su fuente |
| Alertado y no revisado, pero pasó | Lo mismo que cualquier evento que pasó | 0 o 1 al madurar |
| Step-up superado, y pasó | Lo mismo que cualquier evento que pasó | 0 o 1 al madurar |
| Step-up abandonado o fallido | Nada: puede ser un fraudador o un cliente molesto | Vacío |
| Bloqueado, con confirmación posterior | El cliente confirmó o negó la operación | 0 o 1, con su fuente |
| Bloqueado, sin más información | Nada | **Vacío**, nunca 0 ni 1 |

- "El cliente no reclamó el bloqueo" no prueba que fuera fraude.
- Si se prueba una etiqueta inferida para lo bloqueado, es un experimento más: se compara contra no usarla y se evalúa solo con etiquetas reales.

## Convivencia con las reglas

- **Scorear antes de las reglas.** El modelo se ejecuta y se registra para todos los eventos, aunque una regla ya haya decidido. Sin eso no se puede comparar el modelo con las reglas ni retirar ninguna.
- **Registrar todas las reglas que disparan**, no solo la primera. Si el motor corta en la primera, el solapamiento no se puede medir: evaluarlas todas en modo silencioso.
- **Separar las reglas duras de las de riesgo.** Las duras (listas de sanciones, obligaciones legales, cuenta denunciada) no compiten con el modelo y no se exploran. Las de riesgo son las que el modelo puede reemplazar.

### Inventario y retiro

La plantilla es `templates/inventario-reglas.md`. Por cada regla: dueño, fecha de alta, lógica, hit rate, precisión, monto detectado y solapamiento con el modelo y con otras reglas.

- La medida que importa es la **incremental**: qué fraude detecta esta regla que no detectan el modelo ni las demás, y a cuántos clientes buenos molesta para eso.
- La precisión de una regla que bloquea no se puede medir con lo que bloqueó, salvo con confirmaciones o exploración.
- **Para retirar una regla:** pasarla a modo silencioso en una parte del tráfico, con tope de monto, esperar la madurez y comparar. Apagarla de golpe quita la protección y no deja control.
- Una regla sin dueño ni fecha de revisión es candidata a revisarse primero.

## Comparar un modelo nuevo con el vigente

El vigente decidió qué etiquetas existen, así que la comparación directa no es neutral:

- Donde el vigente bloqueó no hay resultado. El fraude que los dos detectan no se cuenta, y el nuevo solo puede sumar en lo que el vigente dejó pasar.
- Presentar la comparación **sobre lo que pasó** y decirlo así: cuánto fraude del que se escapó detecta el nuevo, y con qué tasa de alertas.
- Informar aparte cuánto de lo bloqueado por el vigente el nuevo dejaría pasar. Ese volumen es el riesgo del cambio y la comparación no lo mide.
- Para medir todo hace falta exploración.

## Exploración con propensión

Consiste en dejar pasar al azar una parte chica de lo que se bloquearía y ver qué resulta. Es la única evidencia directa sobre esa zona. Manapat (Stripe, PyData Seattle 2015) recomienda tener el plan antes de poner en producción el primer modelo.

### Diseño

1. **Propensión.** A cada evento que se bloquearía se le asigna una probabilidad de pasar `p`, que baja con el score: por ejemplo, 10% cerca del umbral y 1% en la zona más alta. Lo que la política no bloquea tiene `p = 1`.
2. **Sorteo.** Se compara `p` con un número al azar, en el momento de la decisión. Nadie elige los casos.
3. **Registro.** `p` se guarda para **todo** evento, también los que finalmente se bloquearon. No se puede reconstruir después.
4. **Topes.** Monto máximo por evento, y cantidad y monto por día. Los aprueba el dueño del riesgo de fraude, junto con la pérdida esperada.
5. **Exclusiones.** Las reglas duras y lo que supera el tope de monto tienen `p = 0`. Esa zona queda sin medir y hay que decirlo: ninguna ponderación la recupera.
6. **Tope diario agotado.** Desde ese momento `p` pasa a 0 y los eventos se marcan como excluidos. Si se bloquean conservando la `p` original, el registro es falso. Conviene elegir `p` para que el tope casi nunca se toque: los eventos de la noche quedarían sin explorar.
7. **Costo a la vista.** La pérdida esperada es la suma de `p × tasa de fraude × monto × parte que pierde la entidad` sobre lo bloqueable. Se presupuesta como el costo de medir.

Si el fraude lo paga el cliente y no la entidad, explorar traslada el costo a un tercero. En ese caso, garantizar el reintegro o no explorar ese canal. Revisarlo con legales antes de empezar.

### Cómo se usa

Cada evento que pasó pesa `1/p`. Con esos pesos, sobre lo que tiene `p > 0`:

- **Fraude que se habría producido sin el sistema** = suma de `fraude / p` entre los eventos que pasaron.
- **Precisión de lo que se bloquea** = suma de `fraude / p` sobre suma de `1 / p`, entre los explorados.
- **Recall y FPR de un modelo nuevo**, también en la zona que hoy se bloquea: las mismas fórmulas de `05-metricas-y-umbrales.md` con cada caso pesado por `1/p`.

Cuidados:

- **Varianza.** Un caso con `p = 0,001` pesa 1.000. Poner un piso a `p` y reportar el tamaño efectivo de la muestra. El intervalo se calcula remuestreando casos con sus pesos, no con la fórmula binomial.
- **Madurez.** Los explorados esperan el mismo horizonte que cualquier evento.
- **Entrenamiento.** Los explorados entran al train con su etiqueta. Si se los pondera por `1/p`, limitar el peso máximo y compararlo contra no ponderar.
- **Intervención durante la exploración.** Si un analista frena un caso que el sorteo dejó pasar, ese caso ya no sirve como observación. Registrarlo, y que no sea lo habitual.

### Comprobarlo: `check_exploration.py`

```
python3 checks/check_exploration.py decisiones.csv --max-amount 50000 --max-daily-count 30 --max-daily-amount 400000
```

Verifica que el registro esté completo, que se respeten los topes y que la proporción que pasó coincida con la propensión registrada, en total, por banda de score y por mitad de monto. Lo último detecta una propensión mal guardada y también casos elegidos a mano. No calcula las métricas ponderadas.

Con muy pocos casos el chequeo pasa casi siempre: la falta de evidencia no es evidencia de que el sorteo esté bien. Correrlo sobre varias semanas acumuladas.

### Si se decide no explorar

Es una decisión válida del dueño del riesgo. Entonces:

- Registrar que el recall y el FPR medidos no cubren lo bloqueado, y qué volumen y monto representa.
- Usar lo que haya: confirmaciones del cliente después del bloqueo, revisiones con cierre, reglas en modo silencioso.
- No presentar como "fraude evitado" el monto total bloqueado: incluye clientes buenos. Decir "monto bloqueado".

## Qué documentar

- Volumen y monto por zona de la tabla de etiquetas.
- Inventario de reglas con su aporte incremental.
- Si hay exploración: función de propensión, topes, exclusiones, aprobación, pérdida esperada y observada, y la salida de `check_exploration.py`.
- Para qué población valen las métricas reportadas.

## Errores típicos

- Marcar lo bloqueado como fraude y después medir el recall: el sistema se evalúa a sí mismo.
- Marcar lo bloqueado como legítimo porque no hubo contracargo.
- Guardar la propensión solo de los casos que pasaron.
- Elegir "a criterio" qué casos dejar pasar y llamarlo exploración.
- Retirar las reglas porque el modelo las iguala en una muestra de la que ellas ya sacaron su fraude.
