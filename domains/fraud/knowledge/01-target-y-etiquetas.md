# Target y etiquetas en fraude

En fraude el problema no es elegir un tramo de atraso: es **saber qué está etiquetado, por quién y cuándo**. Casi todas las etiquetas llegan tarde, vienen de fuentes con distinta confiabilidad y solo existen donde alguien miró. Un buen modelo sobre etiquetas inmaduras aprende que el fraude reciente es legítimo.

Aplica lo general de `ml-foundations/knowledge/01-universo-particiones.md` (target, grano y horizonte; perfil del target con `target_profile.py`). Acá está lo propio de fraude.

## Componentes que hay que fijar por escrito

1. **Fuentes de etiqueta y jerarquía.** Qué cuenta como positivo y con qué prioridad cuando dos fuentes no coinciden. Una jerarquía típica, de más a menos confiable:

   | Fuente | Confiabilidad | Comentario |
   |---|---|---|
   | Investigación cerrada como fraude | Alta | Llega tarde; cubre solo lo investigado |
   | Contracargo con código de fraude aceptado | Alta | Solo tarjetas; los plazos de la red fijan la demora |
   | Desconocimiento o reclamo del cliente | Media | Incluye friendly fraud (abajo) |
   | Alerta temprana de la red o reporte de otra entidad | Media | Llega rápido; parte no se confirma |
   | Sospecha del analista sin cierre | Baja | Solo existe donde el sistema alertó |

   Decidir si las sospechas sin cierre entran como positivo, como indeterminado o quedan afuera, y reportar su volumen. Usarlas como positivo hace que el modelo aprenda a reproducir lo que el sistema ya alertaba.

2. **Unidad del target.** Transacción, sesión, cuenta, tarjeta o solicitud, según el tipo de fraude (`00-flujo.md`). Si el modelo decide por transacción pero la etiqueta llega por cuenta, documentar cómo se baja.

3. **Propagación.** Desde cuándo una tarjeta o cuenta comprometida es fraude. Si el cliente desconoce tres transacciones, ¿son fraude solo esas tres o todo lo posterior al primer evento fraudulento hasta el bloqueo? Fijar la regla (por ejemplo, "todas las transacciones desde el primer desconocimiento hasta el bloqueo de la tarjeta") y aplicarla igual en todas las particiones.

4. **Horizonte, medido con la curva de llegada.** El horizonte no es una convención: es el plazo en que se conoce casi todo el fraude que se va a conocer. Ver abajo.

5. **Indeterminados.** Reclamos abiertos, investigaciones sin cerrar, sospechas sin confirmar, contracargos en disputa. Excluirlos del entrenamiento y reportar su volumen, o asignarlos con un criterio documentado. Nunca tratarlos como legítimos en silencio.

6. **Exclusiones.** Transacciones de prueba, internas, reversadas por error operativo, y las de canales o productos fuera del alcance. Documentar cada exclusión con su volumen.

## Curva de llegada de etiquetas

Para cada canal, con `fecha_evento` y `fecha_etiqueta` de los positivos ya conocidos, medir qué porcentaje del fraude finalmente conocido se sabía a los d días del evento. `checks/label_maturity.py` la calcula por canal y por cohorte.

- El **horizonte** del target es el día en que la curva llega a la madurez acordada (por ejemplo, 95%). Ese número es el `--horizon-days` de `check_universe.py`.
- Los plazos legales y de las redes ponen un techo a la demora, pero no la reemplazan: en tarjetas, los contracargos por fraude de Visa tienen 120 días y Mastercard bajó algunos códigos a 90; en Argentina, la Ley 25.065 da 30 días desde que se recibe el resumen para impugnarlo, y la Com. "A" 7996 da 60 días para desconocer una transferencia pull. Que un plazo sea de 60 días no dice que la mayoría de los reclamos llegue antes. Los plazos de cada país están en `08-regulacion-y-equidad.md`.
- La curva se mide sobre cohortes viejas, que ya tuvieron tiempo de madurar. Medirla sobre cohortes recientes la sesga hacia demoras cortas.
- Una curva que cambia mucho entre cohortes indica un cambio de proceso (otro equipo de investigación, otra red, otra regla de carga) y hay que entenderlo antes de fijar el horizonte.
- Con `--train-until` (último día de eventos del train) y `--extracted` (fecha de extracción de las etiquetas), `label_maturity.py` además verifica que ninguna cohorte mensual del train quede por debajo de la madurez mínima. Falla también si hay etiquetas con fecha anterior al evento, que indican un error de carga.

## Friendly fraud

El cliente desconoce una operación que hizo él (o un familiar), para recuperar el dinero. Para el modelo es un falso positivo de la etiqueta: aprende patrones de clientes legítimos que reclaman.

- Separar en lo posible los desconocimientos que terminaron con la operación probada como del cliente (evidencia de autenticación fuerte, entrega confirmada) y excluirlos de los positivos.
- Si no se pueden separar, reportar qué proporción de los positivos viene de desconocimientos sin investigación.

## Frontera con el impago (first-party fraud)

Si el producto da crédito, una parte de lo que se pierde es fraude de primera parte: el titular nunca tuvo intención de pagar. Un modelo de crédito responde si el cliente puede pagar; uno de fraude, si quiso hacerlo. Mezclarlos daña a los dos.

Criterio de trabajo de este dominio, que hay que acordar con el dueño del modelo de riesgo crediticio:

- **Señales de first-party:** impago desde la primera cuota sin ningún pago, sin contacto efectivo en cobranzas, uso intensivo de la línea poco después del alta o de un aumento (bust-out), datos de identidad que comparten dispositivo, teléfono o domicilio con otros casos de fraude.
- **Señales de impago por incapacidad:** pagó alguna cuota, alterna atrasos y curas, hay contacto y promesas de pago, el atraso coincide con un evento conocido (pérdida de ingresos).
- **Regla:** cada caso va a un solo target. Lo que se etiqueta como first-party fraud se excluye del target de default y viceversa, y los casos que no se pueden separar quedan como indeterminados en los dos.
- Las señales de arriba son una hipótesis de trabajo, no un estándar: casi no hay fuentes públicas que la validen. Revisar una muestra con el equipo de prevención antes de usarla.

## Chequeos obligatorios

- `label_maturity.py` en verde, con la madurez mínima acordada.
- Volumen y tasa de positivos por cohorte y canal (`target_profile.py`). Un salto en la tasa suele ser un cambio en la carga de etiquetas, no en el fraude.
- `check_label_sources.py` en verde: composición de los positivos por fuente, cuántos están sin confirmar, ningún indeterminado como legítimo, lo bloqueado sin resultado sin target y la regla de propagación aplicada. Cada fuente se declara como confirmada, sin confirmar, legítima o neutra; esa declaración es la jerarquía acordada. El máximo de positivos sin confirmar (`--max-unconfirmed`) se acuerda con prevención: no hay un valor general.
- Cantidad absoluta de positivos en cada partición. Con pocas decenas de fraudes en la validación, el recall en el punto de operación varía mucho: reportar su intervalo.

## Errores típicos

- Tomar el reintegro al cliente como confirmación de fraude. Varias normas obligan a devolver la plata en días, antes de investigar (`08-regulacion-y-equidad.md`).
- Tomar como etiqueta un flag "es fraude" de la foto actual, sin la fecha en que se marcó.
- Usar las alertas del sistema vigente como positivos: el modelo aprende a imitar las reglas.
- Fijar el horizonte por el plazo legal en lugar de medir la curva.
- Etiquetar solo la transacción desconocida cuando la cuenta ya estaba comprometida desde antes.
