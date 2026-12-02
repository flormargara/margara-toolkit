# Deriva y monitoreo en fraude

Aplica todo `ml-foundations/knowledge/06-monitoreo.md`: PSI y CSI, las tres capas, el gate de entradas, la referencia contra la que se compara y la regla de promoción. Acá está lo específico de fraude: el fraudador se adapta, la etiqueta llega tarde y el modelo opera en una franja que las métricas generales casi no miran.

## Qué puede cambiar

| Cambio | Ejemplo | Cómo se ve | Qué hacer primero |
|---|---|---|---|
| Ataque nuevo | Un canal o una maniobra que el modelo no vio | Suben los reclamos de eventos con score bajo | Regla de contención; reentrenar cuando haya etiquetas |
| Adaptación al modelo | Montos justo debajo de un umbral, dispositivos "limpios" | Se acumulan eventos apenas debajo de un corte; cae la confirmación de las alertas | Revisar las variables manipulables y los cortes visibles |
| Cambio en los clientes buenos | Fecha comercial, producto nuevo, migración de la app | Suben las alertas y baja su precisión, sin más reclamos | Ajustar el umbral o separar el segmento |
| Cambio en las reglas o en la acción | Una regla nueva bloquea antes que el modelo | Salto el día del cambio | Cruzar con el registro de cambios antes de buscar otra causa |
| Cambio en la etiqueta | Otro equipo de investigación, otro código de contracargo | Salto en la tasa de fraude o en la curva de llegada | Volver a correr `label_maturity.py` |
| Falla de datos | Un proveedor de dispositivo deja de responder | Faltantes, score concentrado en un valor | Gate de entradas y valor de respaldo |

Antes de declarar deriva, descartar las tres últimas filas: son las más rápidas de verificar.

**Que los datos no cambien no prueba que el modelo siga sirviendo.** Un fraudador que imita a un cliente bueno no mueve la distribución de las variables. Por eso el monitoreo sin etiquetas se completa siempre con señales del resultado, aunque sean parciales.

## Monitoreo en tres velocidades

Las tres capas de `ml-foundations` dicen qué mirar. En fraude, además, hay que organizarlas por cuándo se conoce cada cosa:

| Velocidad | Qué se mira | Qué detecta | Qué no puede decir |
|---|---|---|---|
| **Minutos u horas** | Tasa de alertas y de bloqueo, distribución del score, hit rate de cada regla, latencia, respuestas por respaldo, faltantes | Fallas, ataques masivos, umbral que dejó de servir | Si lo alertado es fraude |
| **Días** | Confirmación de las alertas revisadas, reclamos por score y canal, quejas de clientes buenos, alertas sin revisar | Ataques nuevos, pérdida de precisión | El recall: lo no alertado todavía no maduró |
| **Semanas o meses** | Recall, monto detectado, FP por fraude y FPR con etiquetas maduras | Desempeño real | Lo que pasa hoy |

Cada indicador tiene referencia, umbral, dueño y acción escritos antes del deploy. Sin eso es un tablero, no un monitoreo.

### Minutos u horas

- **Comparar contra la misma hora y día de la semana**, no contra la hora anterior. El volumen y el fraude tienen ciclo diario y semanal, y fechas especiales que conviene cargar en un calendario.
- **Mirar la cola, no solo el PSI del score.** Con deciles, la franja donde se decide queda dentro del último bin. Si las alertas pasan de 0,1% a 0,2% de los eventos, el equipo recibe el doble de casos y el PSI casi no se mueve: aun con un bin propio para esa franja, aporta menos de 0,001. Seguir la tasa de alertas por banda y los cuantiles altos del score (p99, p99,9).
- **Una caída de alertas también es una alarma.** Puede ser una falla de datos o un ataque que aprendió a pasar.
- **Por segmento:** canal, producto, versión de la app, comercio, entidad de destino. Un ataque concentrado se diluye en el total.
- **Cuidado con la cantidad de alarmas.** Con 50 segmentos y 5 indicadores por hora, alguna salta siempre. Pedir persistencia (dos o tres períodos seguidos) y un volumen mínimo, salvo en los topes de pérdida.

### Días

- **Confirmación de las alertas:** fraudes confirmados sobre alertas **cerradas**, por fecha de la alerta. Los casos fáciles se cierran primero, así que comparar cohortes con la misma antigüedad. Si los analistas eligen qué revisar, decirlo: la tasa no representa a todas las alertas.
- **Fraude que se escapó:** reclamos de eventos que el modelo dejó pasar, con su score. Muchos reclamos con score bajo son la mejor señal temprana de un ataque nuevo.
- **Fraude conocido a igual edad.** Para no esperar la madurez, comparar cuánto fraude se conocía a los 14 días de cada cohorte semanal. Nunca comparar una cohorte de 14 días con una madura: la reciente siempre parece mejor.
- **Proyección con la curva de llegada.** Si a los `e` días se conoce una parte `F(e)` del fraude (`label_maturity.py`), el total estimado es `conocido / F(e)`. Sirve como indicador, no como resultado: supone que los reclamos llegan al ritmo de siempre, y un ataque nuevo suele cambiarlo. Con `F(e)` menor que 30% la estimación es demasiado inestable para usarla; es un piso orientativo, ajustarlo con los datos propios.

### Semanas o meses

- `fraud_metrics.py` sobre cohortes maduras, con el umbral que estuvo en producción (`--threshold`) y `--period week` o `month`. Si el umbral cambió, un tramo por umbral.
- La referencia es la validación final de la versión vigente, con su intervalo. Con pocos fraudes por mes, una caída de 10% del recall entra en el ruido: acumular meses antes de concluir.
- Las métricas no cubren lo bloqueado, salvo que haya exploración (`06-reglas-y-sesgo.md`). Si el modelo bloquea más fraude, el recall medido sobre lo que pasó **baja** aunque el sistema mejore.
- Volver a correr `label_maturity.py` cada trimestre, o cuando cambia el proceso de reclamos. Si la curva se corrió, cambia el horizonte y qué cohortes se consideran maduras.

## Qué hacer ante un desvío

De lo más rápido a lo más lento:

1. **Regla de contención.** Frena un ataque concreto en horas. Nace con dueño, tope de impacto sobre clientes buenos y **fecha de vencimiento**. Si nadie la renueva, pasa a modo silencioso.
2. **Mover el umbral.** Sirve cuando el orden se mantiene y cambió el volumen. Lo decide el dueño del riesgo de fraude, con la tabla de `05-metricas-y-umbrales.md`, y queda registrado con su fecha.
3. **Recalibrar.** Cuando la probabilidad se usa en la regla de costo y cambió la tasa de fraude.
4. **Reentrenar.** Cuando el modelo dejó de ordenar bien o apareció un patrón que no vio.
5. **Rediseñar.** Cuando el ataque es de un tipo que el target, las fuentes o el punto de decisión no cubren.

Las reglas de contención cambian qué eventos tienen etiqueta. Registrar cuándo empezó y terminó cada una, para tratarlas en el próximo train.

## Reentrenamiento

- **Frecuencia.** Suele ser mayor que en crédito, pero se mide y no se copia: con backtesting, entrenar en una fecha y ver cómo cae el recall en el punto de operación a 1, 2, 3 y 6 meses. Reentrenar antes de que la caída supere el margen de promoción.
- **El límite lo pone la etiqueta.** Con un horizonte de 60 días, el dato maduro más nuevo tiene 60 días. Reentrenar todas las semanas agrega una semana de eventos, no acerca el modelo al ataque de ayer.
- **Ventana deslizante o acumulada.** La deslizante olvida patrones viejos, que a veces vuelven; la acumulada pesa poco lo reciente. Comparar las dos, y también la acumulada con más peso a lo nuevo, en el mismo backtesting.
- **Conservar los fraudes viejos.** Son pocos. Una opción es ventana corta para los legítimos y larga para los fraudes; cambia la tasa, así que hay que recalibrar.
- **Aprovechar lo reciente sin contaminar.** El feedback de los analistas llega en días, pero solo de lo alertado. Dal Pozzolo et al. (2018) entrenan un modelo con ese feedback y otro con las etiquetas demoradas, y los combinan (`02-particiones-y-validacion.md`). Nunca agregar las semanas sin madurar con lo no alertado como legítimo.
- **Publicar.** Ningún reentrenamiento pasa a producción sin `promotion.py` en el punto de operación y `fraud_metrics.py` (`05-metricas-y-umbrales.md`, "Promoción de un modelo nuevo"). La urgencia de un ataque se resuelve con una regla de contención, no salteando la promoción.
- **Umbral nuevo con cada modelo.** El umbral del anterior no vale para el nuevo: con otra distribución del score, la misma cifra da otra tasa de alertas.

## Ataques que el modelo no conoce

Un modelo supervisado detecta lo que se parece al fraude ya etiquetado. Como complemento:

- **Detección de anomalías** (por ejemplo, isolation forest) sobre entidades o grupos, no solo transacciones sueltas. Su salida va a una cola chica de revisión, no a un bloqueo: raro no es lo mismo que fraude.
- **Agrupar lo que se escapó:** qué comparten los reclamos recientes con score bajo (dispositivo, destino, comercio, horario).
- **Muestra al azar de lo no alertado** para revisión, chica y fija. Con tasas de 0,1% encuentra muy pocos fraudes: sirve para descubrir patrones, no para estimar el recall.
- **Fuentes externas:** alertas de la red, de otras entidades y de prevención.

Medir cada complemento por lo que agrega: fraudes que no detectaron el modelo ni las reglas, por hora de analista.

## Respuesta a incidentes

Escribirla antes de necesitarla:

1. **Disparadores:** pérdida por hora o por día, alertas sobre la capacidad, modelo sin responder.
2. **Quién decide** contener, subir el umbral o apagar el modelo, también de noche y en fin de semana.
3. **Respaldo:** qué reglas quedan si el modelo se apaga y qué versión anterior se puede restaurar. Probarlo.
4. **Registro:** hora de inicio, detección y contención, eventos y monto afectados.
5. **Cierre:** qué señal lo habría detectado antes, qué reglas temporales vencen y cuándo, y cómo se tratan esos eventos en el próximo train. La campaña va entera a una sola partición.

El **tiempo hasta detectar** y el **tiempo hasta contener** son métricas del sistema tan importantes como el recall.

## Qué documentar

- La tabla de indicadores por velocidad, con referencia, umbral, dueño y acción.
- El registro de cambios de modelo, umbral, reglas y proceso de etiquetado, con fecha.
- La curva de caída del backtesting y la frecuencia de reentrenamiento elegida.
- El procedimiento de incidentes y la fecha de su última prueba.

## Errores típicos

- Mirar solo el PSI del score y concluir que todo está estable.
- Leer como mejora la baja de fraude de las últimas semanas, que todavía no maduraron.
- Reentrenar más seguido para alcanzar un ataque que aún no tiene etiquetas.
- Acumular reglas de contención que nadie retira.
- Reentrenar sin volver a elegir el umbral.

## Referencias

- Dal Pozzolo et al., "Credit Card Fraud Detection: A Realistic Modeling and a Novel Learning Strategy", IEEE TNNLS, 2018.
- Pinto et al. (Feedzai), "Automatic Model Monitoring for Data Streams", arXiv 1908.04240, 2019: monitoreo de deriva sin etiquetas.
- Lunghi et al., arXiv 2307.01390, 2023: en qué se distingue el ataque a un sistema de fraude del aprendizaje adversarial clásico.
