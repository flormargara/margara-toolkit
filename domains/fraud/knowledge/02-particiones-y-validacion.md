# Universo y particiones en fraude

Aplica todo `ml-foundations/knowledge/01-universo-particiones.md`: validación out-of-time obligatoria, patrón de snapshot, elegibilidad idéntica, cinco chequeos de integridad (`check_universe.py`), árbitro intacto y sampling solo en train. Acá está lo específico de fraude.

## Fecha de corte y horizonte

- La `fecha_corte` es el momento del evento que se scorea: la transacción, el login, la solicitud o el alta del destinatario. En fraude transaccional el corte tiene hora, no solo fecha: las features se calculan con datos estrictamente anteriores al evento.
- El horizonte es el de la curva de llegada de etiquetas (`01-target-y-etiquetas.md`, `label_maturity.py`), no un plazo fijo.
- La madurez se impone en la query: el último evento usable para entrenar es `fecha de extracción de las etiquetas − horizonte`.

## Hueco de madurez

Entre el último evento del train y el primero del test tiene que haber un hueco **igual al horizonte**. Sin ese hueco, el train incluye eventos recientes cuyo fraude todavía no se conoció y quedaron marcados como legítimos: el modelo aprende que el fraude reciente es normal y la validación lo premia, porque el test tiene el mismo problema.

```
|-------- train --------|-- hueco = horizonte --|-- test --|-- hueco --|-- validación final --|
       eventos maduros                                              etiquetas extraídas después
```

Con `check_universe.py --horizon-days <horizonte>` el chequeo 2 (sin solapamiento de horizonte) verifica este hueco y el 3 (horizonte completo) que ninguna partición con target use eventos inmaduros.

## Partición por entidad y por campaña

- **Entidad.** Una misma tarjeta, cuenta, dispositivo o cliente aparece en muchas transacciones. Si cae en train y en test, el modelo memoriza a la entidad (por ejemplo, la tarjeta ya comprometida) y la métrica se infla. Asignar todas las filas de una entidad a una partición, o reportar la validación final en las dos vistas de `ml-foundations` (completa y sin entidades vistas).
- **Campaña.** El fraude llega en olas: un mismo ataque (una lista de tarjetas robadas, un grupo de mulas, una campaña de phishing) genera muchos positivos parecidos en pocos días. Si se parte al azar dentro de un período, la misma campaña queda en train y en test, y el modelo parece detectar un ataque que en realidad memorizó. La partición temporal lo resuelve en gran parte; dentro de train, para la búsqueda de hiperparámetros, usar folds temporales o por grupo (cuenta, dispositivo) y no folds aleatorios.

## Evaluación por período

- El fraude cambia rápido. Reportar las métricas por semana o por mes de la validación, no solo el agregado, y mirar la tendencia: una caída sostenida dentro de la validación anticipa lo que va a pasar en producción.
- Preferir el backtesting (walk-forward) con varios folds hacia adelante. Da una distribución del recall en el punto de operación en lugar de un solo número que depende de qué campañas cayeron en la validación.
- Cada fold respeta el hueco de madurez.

## Feedback de alertas y etiquetas demoradas

Hay dos tipos de etiqueta con demoras distintas:

- **Feedback de alertas:** las alertas que revisaron los analistas tienen su resultado en horas o días. Es la información más reciente, pero solo existe para lo que el sistema alertó (sesgo de selección, ver el archivo de reglas y sesgo de selección cuando esté).
- **Etiquetas demoradas:** los reclamos y contracargos de todo lo que pasó llegan semanas después y cubren también lo que no se alertó.

Dal Pozzolo et al. (IEEE TNNLS, 2018) muestran que conviene tratarlas por separado: un modelo entrenado con el feedback reciente y otro con las etiquetas demoradas, combinados. Como mínimo, no mezclar en un mismo train las semanas recientes con solo feedback de alertas (donde lo no alertado figura como legítimo) y las semanas viejas con etiquetas maduras, sin marcarlo.

## Qué reportar además de lo general

- El horizonte usado, la madurez mínima y la salida de `label_maturity.py`.
- El hueco entre cada par de particiones, en días.
- Métricas por semana o mes de la validación y su tendencia.
- Cantidad de positivos en cada partición y cuántos vienen de cada fuente de etiqueta.
- Las métricas en el punto de operación (recall y monto detectado con una tasa de alertas fija), no solo AUC-ROC (`05-metricas-y-umbrales.md`).
