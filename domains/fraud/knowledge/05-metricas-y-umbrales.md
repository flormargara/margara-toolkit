# Métricas y umbrales en fraude

Aplica todo `ml-foundations/knowledge/04-modelado.md`: spec, baselines, ablaciones, incertidumbre, calibración y desbalance. Acá está lo específico de fraude.

El modelo actúa sobre una franja muy chica, por ejemplo el 0,1% de las transacciones. **Se lo mide en esa franja**, con el umbral que se usaría en producción. `checks/fraud_metrics.py` calcula las métricas de este archivo por período.

## Por qué no alcanza el AUC-ROC

Con una tasa de fraude de 0,1%, un FPR de 1% parece bajo y son unos 10 clientes buenos alertados por cada fraude que existe. El AUC-ROC resume toda la curva, y casi toda está en zonas donde nunca se va a operar. Dos modelos con el mismo AUC pueden detectar cantidades muy distintas de fraude con 0,1% de alertas. Reportarlo como diagnóstico, nunca como la métrica que decide.

## Métricas

Elegir una principal en la spec, antes del primer experimento. Las demás son de diagnóstico.

| Métrica | Qué responde | Cuándo es la principal |
|---|---|---|
| Recall con una tasa de alertas fija | Qué parte de los fraudes se detecta con el volumen que se puede accionar | Hay un tope de alertas o de intervenciones |
| Monto detectado con una tasa de alertas fija | Qué parte de la plata se detecta | La pérdida se concentra en pocos casos grandes |
| Recall con un FPR fijo | Qué parte se detecta con una fricción dada sobre clientes buenos | La acción es automática (bloqueo, step-up) |
| Precisión en el top-k diario, por entidad | Cuántos de los k casos que revisa el equipo son fraude | Revisión manual con capacidad fija |
| Costo o ahorro | Cuánta plata ahorra el sistema, neto de revisión y fricción | Los costos están acordados |
| FP por fraude detectado | Cuántos clientes buenos se molestan por cada fraude | Diagnóstico; es como lo lee el negocio |
| PR-AUC | Desempeño general en la clase rara | Diagnóstico, o búsqueda cuando el punto de operación no está definido |

- **Recall y monto, siempre juntos.** Un modelo puede detectar muchos fraudes chicos y dejar pasar los grandes, o al revés.
- **La PR-AUC y la precisión dependen de la tasa de fraude.** No compararlas entre períodos, canales o muestras con tasas distintas, ni medirlas sobre una muestra con negativos submuestreados.
- **Contar por entidad.** Una tarjeta con 20 transacciones fraudulentas es un caso para el analista. Usar `--entity-col` en el top-k.
- **Incertidumbre.** El recall se apoya solo en los fraudes: con 50 positivos y un recall de 60%, el intervalo de 95% va aproximadamente de 46% a 72%. Si hay campañas, los fraudes no son independientes y el intervalo real es más ancho; remuestrear por entidad o por semana.

## Umbral

1. **El umbral se elige con un conjunto y se mide en otro.** Se fija en el test de selección (`--reference`) y se aplica sin cambios a la validación final. Elegirlo en la misma validación da un resultado optimista.
2. **Un umbral fijo no da una tasa de alertas fija.** Cuando cambia la distribución del score, cambian las alertas y el FPR. Por eso `fraud_metrics.py` mide cada período con el mismo umbral, y falla si alguno supera la capacidad (`--review-capacity`) o el FPR máximo.
3. **La capacidad se mira por día.** El promedio del período puede entrar y el día pico no. Definir qué pasa con las alertas que no se llegan a revisar.
4. **Lo decide el dueño del riesgo de fraude**, con una tabla de umbrales posibles: alertas por día, recall, monto detectado, FP por fraude y costo.

### Bandas de acción

Casi nunca hay un solo umbral. Cada banda tiene su acción, y cuanto más fuerte es la acción, más precisión se le exige:

| Banda | Acción | Qué la limita |
|---|---|---|
| Muy alta | Bloquear | Precisión mínima y costo de bloquear a un cliente bueno |
| Alta | Revisión manual o demora | Capacidad del equipo |
| Media | Step-up (otro factor de autenticación) | Abandono de clientes buenos |
| Baja | Aprobar | Fraude tolerado |

- Medir cada banda por separado y el acumulado de las que intervienen.
- Una acción no evita el fraude por completo: el step-up se puede superar y la revisión puede llegar tarde. Medir su efectividad y no suponer 100%.

## Costo por ejemplo

El costo de un fraude no detectado depende del monto, así que el umbral óptimo también. Una matriz de costos básica:

| | Se alerta | No se alerta |
|---|---|---|
| **Fraude** | Costo de revisión | Monto × parte que pierde la entidad |
| **Legítimo** | Costo de revisión + costo de fricción | 0 |

- Con una probabilidad `p` **calibrada**, conviene alertar si `p × monto × pérdida > costo de revisión + (1 − p) × costo de fricción`. Es un umbral por transacción. Si el score no está calibrado, esta regla no vale.
- La **parte que pierde la entidad** depende de quién paga (cliente, emisor, receptor, comercio), por canal. Sale del problem framing.
- El **costo de fricción** es el más difícil: venta perdida, llamado al centro de atención, cliente que se va. Si no hay un número acordado, reportar el resultado con dos o tres valores y ver si cambia la decisión.
- `fraud_metrics.py` con `--review-cost`, `--fp-cost` y `--loss-rate` calcula esta matriz y el ahorro contra no alertar nada. Supone que toda alerta de fraude evita la pérdida completa: es una cota superior.
- Correa Bahnsen (2015) muestra que el orden de los modelos cambia al evaluarlos por ahorro en lugar de F1. Si el costo es la métrica que importa, se usa para elegir el modelo y no solo para el informe final.

## Baseline: las reglas vigentes

El baseline "regla" de `ml-foundations` acá es el sistema de reglas que opera hoy. Comparar **en el mismo punto de operación**:

1. Medir las reglas usando su flag 0/1 como score: `fraud_metrics.py val.csv --score-col regla_vigente --threshold 1`.
2. Medir el modelo con la tasa de alertas de las reglas (`--alert-rate`).
3. Medir modelo + reglas juntos, también con esa tasa de alertas: suele ser lo que se despliega.

Cuidado con la ventaja de las reglas: si lo que bloquearon quedó como positivo sin confirmar, su precisión está inflada. Y lo bloqueado sin etiqueta deja el target vacío, no en 0.

## Desbalance: solo lo que difiere

- Si se submuestrean los legítimos, es solo en train. La validación va completa: la precisión, la tasa de alertas y la PR-AUC dependen de la tasa real.
- Si se usa `p` en la regla de costo, corregir las probabilidades por el submuestreo y verificar la calibración en la cola alta, donde se decide, no solo por decil.

## Promoción de un modelo nuevo

Aplica `ml-foundations/knowledge/06-monitoreo.md`, "Eventos raros: decidir en el punto de operación". En fraude la promoción no se decide por AUC ni KS:

- **Capacidad de revisión fija:** `promotion.py cohorte.csv --champion <col> --challenger <col> --metric recall_at_alert_rate --alert-rate <tasa>`.
- **Acción automática con un límite de fricción:** lo mismo con `--metric recall_at_fpr --fpr <tasa>`.

La tasa es la de la spec y se fija antes de comparar. Con estas métricas hacen falta a la vez el margen mínimo y el intervalo de la diferencia.

- **Qué no mira:** `promotion.py` cuenta fraudes, no plata, y elige el corte de cada modelo sobre la misma cohorte. Antes de reemplazar al vigente, correr `fraud_metrics.py` para los dos, con el umbral fijado en otro conjunto, y verificar que el challenger no pierda monto detectado ni supere la capacidad.
- **Filas sin target:** `promotion.py` las descarta. Si son muchas, la tasa de alertas de la cohorte no es la de producción.
- **Cohorte:** madura según `label_maturity.py`. Lo que bloqueó el champion no tiene resultado, y eso sesga la comparación (`06-reglas-y-sesgo.md`, "Comparar un modelo nuevo con el vigente").

## Qué reportar

- Umbral, cómo se eligió y en qué conjunto.
- Por semana o mes: alertas por día y pico, recall, monto detectado, FP por fraude y FPR.
- Intervalo del recall y cantidad de fraudes.
- Las reglas vigentes, el modelo y la combinación, en el mismo punto de operación.
- Métricas por canal y segmento. La paridad de FPR entre grupos se revisa con `08-regulacion-y-equidad.md`.
- Cantidad de filas sin target y cómo se trataron.

## Errores típicos

- Elegir el umbral en la validación final.
- Contar lo inmaduro o lo bloqueado como legítimo: infla el FPR y baja la precisión de lo que el modelo hace bien.
- Comparar modelos con tasas de alertas distintas.
- Reportar el recall sin la cantidad de fraudes detrás.
