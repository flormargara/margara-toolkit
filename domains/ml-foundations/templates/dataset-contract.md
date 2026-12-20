# Contrato del dataset — [proyecto] v[versión del dataset]

<!-- doc-anchor: repo=<repo> rama=<rama> commit=<sha corto> revisado=<AAAA-MM-DD> -->

| Campo | Valor |
|---|---|
| Versión del dataset | |
| Fecha | |
| Receta (archivo y commit) | |
| Universos de entrada (train, validación, scoring) | |

## Columnas

| Columna | Tipo | Rol (clave / target / feature / auxiliar) | Bloque de origen |
|---|---|---|---|
| | | | |

## Particiones

| Partición | Fechas de corte | Filas | Eventos / media del target | Ubicación | Cómo cargarla |
|---|---|---|---|---|---|
| Train | | | | | |
| Validación | | | | | |
| Scoring | | | — | | |

## Materialización publicada

Si las tablas de origen se reescriben, volver a correr la receta no reproduce los mismos datos: la matriz se publica junto con el modelo y el contrato nombra el archivo exacto. Sin esto, "reproducibilidad lógica" con exports solo locales no alcanza.

- URI que lee `dataset.path` en la config de entrenamiento (o `pendiente`, con su motivo):

## Features pendientes de la librería

Features que se calculan en producción y todavía no están en `features/` de la librería. Si ya están en un grupo del feature store, basta con nombrar el grupo.

| Feature o grupo | Dónde se calcula hoy |
|---|---|
| | |

## Sampling

- Estrategia (o "se evaluó y no se sampleó"):
- Qué se sampleó y qué no:
- Fracción y semilla o hash:
- Validación y scoring completos: sí

## Gate (`check_dataset.py`)

| Chequeo | Veredicto | Valor |
|---|---|---|
| Sin duplicados de grano | | |
| Filas preservadas | | |
| Target preservado | | |
| Sin superposición temporal | | |
| Faltantes esperados | | |
| Esquema idéntico | | |

## Nota de paridad

La receta que construyó estas filas es la que reconstruye las filas de scoring en inferencia. Cualquier cambio en la receta genera una versión nueva del dataset y un leaderboard nuevo.
