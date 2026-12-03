# Ficha del modelo — [nombre] v[versión]

<!-- doc-anchor: repo=<repo> rama=<rama> commit=<sha corto> revisado=<AAAA-MM-DD> -->

> Versión de fraude de la plantilla genérica de `ml-foundations/templates/`. Incluye todos sus puntos más los específicos de fraude.

| Campo | Valor |
|---|---|
| Dueño | |
| Desarrollado por | |
| Fecha | |
| Estado | Desarrollo / Validación / Producción / Retirado |
| Versión de datos | |
| Repositorio, commit y tag de imagen | |
| Próxima revisión | |

## 1. Propósito y uso
- Decisión que apoya:
- Tipo de fraude:
- Acciones posibles (aprobar / step-up / revisar / demorar / bloquear):
- Quién paga cada fraude, por canal:
- Población objetivo:
- Momento de la predicción:
- Demora entre la predicción y la acción:
- Población excluida (con volumen):
- Uso permitido:
- Usos no permitidos:

### Consumo y respaldo
- Quién consume la salida y qué sistema o proceso la toma:
- Modo de entrega (batch, API, tabla, archivo), frecuencia y SLA:
- Medio de envío y qué pasa si falla (reintento, reenvío, aviso):
- Si el modelo falla o no está disponible: respaldo (regla, versión anterior, no decidir) y si el sistema falla abierto o cerrado:
- Responsable de mantenimiento por tramo (datos, pipeline, integración, monitoreo):
- En tiempo real: latencia p50 y p99, throughput, disponibilidad, frescura de las features online:

## 2. Target
- Evento o valor que se predice:
- Grano:
- Horizonte (y cómo se garantiza la madurez):
- Tipo (binario / continuo / conteo):
- Fuentes de etiqueta y jerarquía (con volumen de cada una):
- Regla de propagación:
- Friendly fraud e indeterminados (tratamiento y volumen):
- Frontera con el impago (si el producto da crédito):
- Veredicto de `check_label_sources.py` y proporción de positivos sin confirmar:
- Veredicto de `label_maturity.py` y horizonte por canal:

### Qué se sabe de cada evento

| Zona | Eventos | Monto | Target |
|---|---|---|---|
| Pasó y maduró | | | 0 o 1 |
| Alertado y revisado, con cierre | | | 0 o 1 |
| Step-up abandonado o fallido | | | vacío |
| Bloqueado, con confirmación | | | 0 o 1 |
| Bloqueado, sin más información | | | vacío |

## 3. Datos y particiones

| Partición | Período | N | Eventos / media del target | Uso |
|---|---|---|---|---|
| Train | | | | Entrenamiento |
| Test | | | | Selección (early stopping, trials, variables, calibración) o evaluación |
| Validación final | | | | Árbitro |

Perfil del target por período y veredicto de `target_profile.py`:

Esquema de validación (árbitro, vista del árbitro —completa o sin entidades vistas— y búsqueda dentro de train):

Hueco de madurez entre particiones (días):

Veredicto de `check_universe.py`:

Versión del dataset y veredicto de `check_dataset.py` (ver contrato del dataset):

Tablas de las que depende el modelo (para el gate de entradas):

Fuentes de datos y cobertura de trazabilidad:

Población de entrenamiento vs. de predicción (AUC adversarial y cómo se corrigió):

## 4. Variables

Embudo de selección:

| Paso | Variables que quedan |
|---|---|
| Candidatas | |
| Filtro manual de leakage | |
| Nulos / población mínima | |
| Varianza | |
| Estabilidad por período | |
| Correlación | |
| Selección multivariada | |
| Finales | |

| Variable | Descripción | Fuente | Disponible al predecir | Dirección esperada | Participación en la importancia |
|---|---|---|---|---|---|
| | | | | | |

Concentración de importancia (top-1, top-3, número efectivo):

Spec de features (ventana, demora y filtro; enlace) y veredicto de `check_point_in_time.py`:

Features fuera de ese chequeo y cómo se verificaron:

Latencia, atraso y valor ante falla por grupo (del evento / en línea / batch):

Scores y listas externas, con su versión:

## 5. Modelo
- Métrica principal y criterio de "suficientemente bueno":
- Baselines (ingenuo, regla, sin tunear) y comparación:
- Tipo de modelo y motivo:
- Experimentos relevantes (ver registro de experimentos):
- Rebalanceo y recalibración:
- Calibración:

## 6. Desempeño

Si el test se usó para elegir, su métrica es optimista: no leerla como desempeño.

| Métrica | Train | Test (selección / evaluación) | Validación final completa (IC 95%) | Validación final sin entidades vistas (IC 95%) |
|---|---|---|---|---|
| | | | | |
| PSI de la predicción vs. desarrollo | — | | | |

Leaderboard (enlace) y líder elegido:

### En el punto de operación

Tasa de alertas o FPR fijado, y conjunto donde se eligió el umbral:

| Sistema | Alertas por día (pico) | Recall (IC 95%) | Monto detectado | FP por fraude | FPR | Costo o ahorro |
|---|---|---|---|---|---|---|
| Reglas vigentes | | | | | | |
| Modelo | | | | | | |
| Modelo + reglas | | | | | | |

Cantidad de fraudes detrás del recall:

Qué parte bloqueada no cubren estas métricas (volumen y monto):

Desempeño por período y por segmento:

Paridad de FPR:

| Grupo o segmento | Legítimos | FPR | Razón contra el total |
|---|---|---|---|
| | | | |

## 7. Umbral de decisión
Tabla de opciones entregada y umbral elegido por:

| Banda | Umbral | Acción | Alertas por día | Precisión | Costo para el cliente bueno |
|---|---|---|---|---|---|
| | | | | | |

Capacidad de revisión y qué pasa con las alertas que la superan:

### Convivencia con las reglas
- El modelo corre antes / después de las reglas:
- Reglas duras que no se exploran ni se reemplazan:
- Reglas que el modelo reemplaza y plan de retiro (enlace al inventario de reglas):
- Qué se registra de toda decisión:

## 8. Limitaciones y riesgos
- Sesgo por lo bloqueado y lo no revisado:
- Variables que el fraudador puede manipular:
- Tipos de fraude o canales no cubiertos:
- Otros:

## 9. Experimento, monitoreo y promoción

Grupo de control (proporción, persistencia, exclusiones, qué recibe):

Exploración (sí / no y quién lo decidió). Si se hace: función de propensión, topes por evento y por día, exclusiones, pérdida esperada y observada, y veredicto de `check_exploration.py`:

Métrica de impacto y ficha de impacto (enlace):

Tabla de salida (nombre y columnas: identificador, fecha de predicción, modelo, versión, score, banda o decisión, variante de experimento, partición):

Calendario de pipelines (entrenamiento, inferencia, monitoreo) y demora del ground truth:

Referencia del monitoreo: métrica de la validación final de esta versión y artefactos del modelo vigente.

| Capa | Métrica | Frecuencia | Umbral de alerta | Responsable | Acción |
|---|---|---|---|---|---|
| Negocio | Pérdida por fraude, FP por fraude, alertas por día contra la capacidad | | | | |
| Tiempo real | Tasa de alertas, distribución del score, hit rate de las reglas | | | | |
| Días | Confirmación de las revisiones, reclamos | | | | |
| Modelo | Métrica principal vs. validación final de la versión | Por cohorte madura | −10% alerta, −20% crítico, con IC que excluya la referencia | | |
| Modelo | PSI de la predicción | | > 0.25 | | |
| Datos | Gate de entradas: esquema, volumen, frescura | Cada corrida | Falla cerrada | | |

Frecuencia de reentrenamiento, ventana y caída medida en backtesting:

Respuesta a incidentes (enlace, quién decide, última prueba del respaldo):

Regla de promoción (margen mínimo para reemplazar al vigente):

## 10. Regulación

| Norma | Fecha de lectura | Texto oficial (sí / no) | Qué cambia en el modelo | Validó |
|---|---|---|---|---|
| | | | | |

Variables sensibles excluidas y proxies revisados:

Explicación y revisión humana de un bloqueo:

Retención del registro de decisiones:

## 11. Historial de cambios

| Versión | Fecha | Cambio | Motivo | Aprobado por |
|---|---|---|---|---|
| | | | | |
