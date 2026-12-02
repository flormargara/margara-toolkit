# Leakage en fraude

Aplica todo `ml-foundations/knowledge/02-leakage.md`. Acá están las fuentes de leakage propias de fraude y la lista de patrones del dominio.

## Señales de alarma propias

- Un recall en el punto de operación muy por encima del de las reglas vigentes, explicado por pocas variables (`check_concentration.py`).
- Una variable de "riesgo" de una entidad (terminal, comercio, dispositivo, destinatario) que domina el modelo: suele usar etiquetas que en el momento de decidir todavía no existían.
- Variables con nombres de resultado o de proceso: `contracargo`, `desconoc`, `reclamo`, `bloquead`, `revision`, `analista`, `regla`.
- Gran diferencia entre la validación y el shadow mode en producción.

Un AUC-ROC alto, por sí solo, no es señal de leakage en fraude transaccional (`00-flujo.md`).

## Fuentes típicas en fraude

| Fuente | Ejemplo | Cómo evitarla |
|---|---|---|
| Features que usan etiquetas no maduras | "Tasa de fraude del comercio en los últimos 7 días" calculada con todas las etiquetas que se conocen hoy | Calcularla con una demora d: solo eventos anteriores a `corte − d` y solo etiquetas conocidas a la fecha de corte |
| Estado de la cuenta después del evento | Tarjeta bloqueada, reemitida o cuenta cerrada | Usar el estado vigente al momento del evento, nunca la foto actual |
| Resultado de la revisión | Resultado del analista, caso abierto, motivo de cierre | Excluir: es consecuencia de la decisión y parte del target |
| Decisión de las reglas o del modelo vigente | "Regla X disparó", score del modelo vigente | Excluir si se quiere predecir el fraude y no reproducir la política. Si se usan a propósito, documentarlo y evaluar contra las reglas |
| Flags de contracargo o reclamo | `tiene_contracargo`, `fecha_reclamo` | Son el target; solo los de eventos anteriores, con su fecha |
| Ventanas de velocidad mal cortadas | "Cantidad de transacciones en la última hora" que incluye la actual o posteriores | Ventana estrictamente anterior al evento: `[corte − v, corte)` |
| Scores y listas externas en la versión de hoy | Score de fraude del BCRA (Com. "A" 8473) o consulta a la Central de Prevención de Fraude tomados de la versión actual | Usar la versión vigente al momento del evento; guardar la versión consultada en cada decisión |
| Campaña en train y test | El mismo ataque partido al azar | Partición temporal y por entidad (`02-particiones-y-validacion.md`) |
| Datos enriquecidos después | Dirección o teléfono corregidos al investigar el caso | Usar el dato tal como estaba al momento del evento |

## Features de riesgo con demora

Las features que agregan etiquetas sobre una entidad (fraude por comercio, por terminal, por dispositivo, por destinatario, proporción de vecinos con fraude en el grafo) son las más útiles y las más peligrosas.

- Fijar una **demora d** por feature: solo entran eventos anteriores a `corte − d`, y de esos solo las etiquetas que ya se conocían a la fecha de corte. El handbook de Le Borgne et al. (ULB y Worldline, 2022) usa d = 7 días para el riesgo de la terminal.
- Elegir d con la curva de llegada (`label_maturity.py`): con d chico la feature ve poco fraude; con d grande llega tarde a una campaña nueva. En los dos casos es honesta, que es lo que importa.
- Las features de volumen (cantidad y monto por entidad) no usan etiquetas y no necesitan demora, solo la ventana estrictamente anterior.
- Documentar d para cada feature en el diccionario de variables.

## Lista de patrones

`domains/fraud/checks/forbidden_columns.example.txt` tiene los patrones de fraude. Para un proyecto, combinarla con la lista genérica de `ml-foundations/checks/forbidden_columns.example.txt` en un `forbidden_columns.txt` en la raíz del proyecto y ajustarla a los nombres reales de las columnas.

Los patrones detectan nombres, no el cálculo: una feature de riesgo sin demora con un nombre inocente (`riesgo_comercio_7d`) no la detecta `check_leakage.py`. Para esas está `check_point_in_time.py`, que recalcula las features desde el log de eventos (`04-features.md`), además de la revisión manual de las 10 variables más importantes y el diccionario de variables con su demora d.
