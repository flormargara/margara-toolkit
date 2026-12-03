# Problem framing — [modelo de fraude] v[versión]

Completar y aprobar con prevención de fraude antes de construir el universo. Ver `knowledge/00-flujo.md` y `knowledge/01-target-y-etiquetas.md`.

## Tipo de fraude y decisión
- Tipo de fraude (originación / transaccional / ATO / first-party / mulas):
- Qué decide el modelo:
- Punto de decisión (evento que se scorea):
- Latencia máxima de respuesta (ms):
- Quién usa la salida y en qué sistema:
- Qué pasa si el modelo no responde a tiempo (abierto / cerrado / regla de respaldo):

## Universo
- Canales y productos incluidos (juntos o separados):
- Unidad del target (transacción / sesión / cuenta / tarjeta / solicitud):
- Exclusiones (con motivo y volumen):

## Target y etiquetas
- Fuentes de etiqueta y jerarquía:

| Fuente | Cuenta como | Demora típica | Volumen |
|---|---|---|---|
| Investigación cerrada | positivo / indeterminado / excluida | | |
| Contracargo con código de fraude | | | |
| Desconocimiento o reclamo del cliente | | | |
| Alerta de la red o de otra entidad | | | |
| Sospecha sin cierre | | | |

- Regla de propagación (desde cuándo una cuenta o tarjeta comprometida es fraude):
- Tratamiento del friendly fraud:
- Indeterminados y su volumen:
- Frontera con el impago (si el producto da crédito), acordada con el dueño del modelo de riesgo:
- Máximo de positivos sin confirmar (`check_label_sources.py`):
- Madurez mínima y horizonte por canal (`label_maturity.py`):

## Acciones por banda

| Banda de score | Acción (aprobar / step-up / revisar / demorar / bloquear) | Volumen esperado | Costo para el cliente bueno |
|---|---|---|---|
| | | | |
| | | | |
| | | | |

## Capacidad y costo
- Capacidad de revisión manual (alertas por día):
- Tasa de alertas o de bloqueo objetivo:
- Quién paga cada fraude (cliente / emisor / receptor / comercio / red), por canal:
- Costo de un fraude no detectado:
- Costo de bloquear o molestar a un cliente bueno:
- Fricción aceptable (clientes buenos afectados por fraude evitado):

## Reglas vigentes
- Inventario de reglas y revisiones que deciden hoy (enlace a `inventario-reglas.md` completo):
- Qué se registra de lo bloqueado (score, reglas, acción):
- El modelo convive con las reglas / las reemplaza / se evalúa contra ellas:

## Métricas
- Métrica principal en el punto de operación (recall / monto detectado con tasa de alertas o FPR fijos):
- Meta frente a las reglas vigentes:
- Métricas secundarias (PR-AUC, FP por fraude, precisión top-k, costo):
- Paridad de FPR por grupo y segmento:

## Exploración y monitoreo
- Exploración con propensión (sí / no; tope de monto y de volumen):
- Monitoreo en tiempo real, en días y con etiquetas maduras:
- Frecuencia de reentrenamiento:

## Regulación
- Normas aplicables (país, canal, tipo de entidad), fecha de lectura y quién las validó:
- Normas sin verificar o conocidas solo por un resumen:
- Plazo del cliente para reclamar y plazo de reintegro, por canal:
- Revisión humana de un bloqueo (quién, en cuánto tiempo):
- Uso de scores o listas externas (por ejemplo, el score de la Com. "A" 8473 del BCRA) y cómo se registra:

## Aprobación

| Rol | Nombre | Fecha |
|---|---|---|
| Prevención de fraude | | |
| Riesgo operacional | | |
| Data Science | | |
