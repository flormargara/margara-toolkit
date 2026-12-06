# Regulación y equidad en fraude

Este archivo traduce las normas a decisiones de un modelo de fraude: qué se puede usar, qué hay que registrar, qué le pasa a la etiqueta y cómo medir si el sistema castiga más a unos clientes buenos que a otros.

**No es asesoramiento legal.** La interpretación la valida legales o cumplimiento de cada entidad. Última revisión de las normas: **2026-12-02** (Colombia: **2026-12-06**). Pasados seis meses, o si cambió una norma citada, volver a leerla antes de usarla.

## Cómo usarlo

1. En el problem framing, listar las normas que aplican por país, tipo de entidad, canal y producto, con la fecha en que se leyó cada una.
2. Para cada una, escribir qué cambia en el modelo (tabla de abajo) y quién lo validó.
3. Marcar lo que no se pudo verificar. Una norma conocida por un resumen no alcanza para una decisión de diseño.

La columna "Lectura" dice de dónde sale cada fila: **oficial** (texto oficial leído), **transcripción** (texto reproducido por un sitio no oficial), **parcial** (parte del texto oficial; el resto, por un resumen) o **secundaria** (resumen o comentario).

## Qué cambia en el modelo

| Tema | Exigencia habitual | Qué hacer |
|---|---|---|
| Score externo | No decidir solo con él y conservar evidencia de su uso | Es una feature o una regla más. Registrar valor, versión y en qué proceso se usó |
| Uso de los datos compartidos | Solo para prevenir fraude | No reutilizar el score ni las marcas de fraude en crédito, marketing o cobranzas sin validarlo con legales |
| Decisión automatizada | Derecho a pedir revisión, a oponerse o a recibir una explicación, según el país | Guardar las razones de cada bloqueo y tener una revisión humana que pueda revertirlo |
| Criterios de decisión | Objetivos y de aplicación general | Umbrales y excepciones escritos y aprobados. Nada de listas informales |
| Reintegro rápido al cliente | Se devuelve la plata antes de investigar | **Un reintegro no confirma un fraude.** La etiqueta sale de la investigación o del reclamo maduro |
| Plazo para reclamar | Días o meses, según el canal | Es un techo para la demora de la etiqueta. El horizonte sale de la curva (`01-target-y-etiquetas.md`) |
| Quién paga | Cambia por canal y por norma | Entra en la matriz de costos (`05-metricas-y-umbrales.md`) |
| Conservación de registros | Años, según la norma | Definir la retención del log de decisiones antes del deploy |
| Revisión del modelo | Periódica, a veces independiente | Agendarla con su responsable; la evidencia es la ficha y las salidas de los chequeos |

## Argentina

| Norma | Qué dice, para un modelo de fraude | Lectura |
|---|---|---|
| **Com. "A" 8471** (27/08/2026), gestión del riesgo de fraude | Programa antifraude documentado, con monitoreo apoyado en tecnología y revisión al menos anual (6.5.1). Función de fraude a cargo de una unidad o persona, o de riesgo operacional (6.5.2). Base única de denuncias y respuestas, trazable, con los montos reconocidos (6.5.2.9). Avisar a la SEFyC toda modalidad nueva (6.5.2.8). Informe al Directorio al menos trimestral, con métricas e incidentes (6.2.2.7). Rige para entidades financieras desde el 01/12/2026. Los PSPCP la implementan por etapas hasta la vigencia plena del 01/09/2027; los demás PSP tienen exigencias propias desde el 01/01/2027 | Oficial |
| **Com. "A" 8473** (03/09/2026), score de riesgo de fraude | Los administradores de transferencias inmediatas arman un score por CUIL/CUIT de personas humanas. Las entidades financieras y los PSPCP lo usan en altas, monitoreo de transferencias (ordenantes y receptores) y revisión del padrón (5). Las decisiones no se fundan exclusivamente en él (6.3) y siguen criterios objetivos, razonables y generales (6.1). Se conserva evidencia del uso (7.2), con auditoría interna al menos anual (8). Solo se usa para las finalidades de la norma (9). El plazo de las entidades corre desde que reciben la documentación técnica del score: 60 días para altas y padrón, 90 para monitoreo | Oficial |
| **Com. "A" 8298** (07/08/2025), totalizadores de cuentas | Registro de la cantidad de CBU y CVU por CUIL/CUIT, y altas y bajas diarias de los últimos 12 meses, por archivo diario y API (2). Se usa para un análisis reforzado de clientes con más cuentas de las que su actividad justifica, en altas y en monitoreo (3) | Oficial |
| **Com. "B" 13117** (10/02/2026), Central de Prevención de Fraude | Es obligatorio reportar a la Central todos los eventos de fraude de los clientes y consultarla en transferencias y altas | Oficial |
| **Com. "A" 7996** (30/04/2024), transferencias pull | El cliente tiene 60 días para desconocer el débito. La entidad debitada reintegra en 3 días hábiles y contracarga a la originante. El proveedor de la cuenta que recibió los fondos responde por las acreditaciones fraudulentas (1.e). La "A" 8030 cambió otros puntos, no este | Oficial |
| **Ley 25.065**, tarjetas de crédito | 30 días desde que se recibe el resumen para impugnarlo (26). El emisor acusa recibo en 7 días y corrige o explica en los 15 siguientes; 60 si la operación es en el exterior (27) | Oficial |
| **Ley 25.326**, datos personales | Datos pertinentes y no excesivos para el fin (4). Límites estrictos para datos sensibles (7). El artículo 20, sobre decisiones basadas solo en tratamiento automatizado, habla literalmente de decisiones judiciales y actos administrativos: si alcanza a una entidad privada lo tiene que responder legales | Oficial |

Consecuencias para el diseño:

- **Features con fecha.** El score, los totalizadores y la Central cambian todos los días o todos los meses. Guardar cada archivo recibido y cada respuesta de la API: sin esa historia no se pueden reconstruir al momento del evento (`03-leakage.md`).
- **La Central es fuente y feature a la vez.** Los fraudes propios reportados ahí vuelven en la consulta. Usar solo lo informado antes del evento.
- **La base de denuncias de la "A" 8471 es la mejor candidata a fuente de etiquetas.** Acordar desde el inicio que guarde las fechas del evento, de la denuncia y del cierre, además del resultado.
- **Lo que la norma exige informar al Directorio** se puede armar con el monitoreo de `07-deriva-y-monitoreo.md`.

## Brasil

| Norma | Qué dice, para un modelo de fraude | Lectura |
|---|---|---|
| **Resolução Conjunta n.º 6** (23/05/2023) | Las instituciones autorizadas comparten indicios de fraude en un sistema electrónico: quién, qué indicios, qué institución y cuenta de destino (2). Requiere consentimiento previo y general del cliente, destacado en el contrato (2, §3 y §4). Cada institución responde por el uso de lo que consulta (6) | Transcripción |
| **Resolução BCB n.º 343** (04/10/2023) | El indicio se registra dentro de las 24 horas de identificado, y lo mismo para corregirlo o borrarlo (4) | Transcripción |
| **Resolução BCB n.º 493** (28/08/2025), MED de Pix | Permite rastrear, bloquear y devolver fondos más allá de la primera cuenta. La inicia la institución del pagador ante una sospecha fundada, tras el reclamo del usuario (78-N). Obligatoria desde el 02/02/2026 (121). Los plazos operativos están en el manual del DICT, que no se leyó | Transcripción |
| **LGPD**, Ley 13.709/2018 | Derecho a pedir la revisión de decisiones tomadas únicamente con tratamiento automatizado, y a recibir información clara sobre sus criterios, con resguardo del secreto comercial (20). Los datos sensibles se pueden tratar sin consentimiento para prevenir fraude en procesos de identificación y autenticación (11, II, g); si eso alcanza a un modelo transaccional es una pregunta para legales | Oficial |

Consecuencias:

- **Un indicio no es un fraude confirmado.** Se registra en 24 horas, antes de investigar. Entra como señal, no como positivo.
- **Un bloqueo del MED puede alcanzar cuentas intermedias de buena fe.** No marcar como mula a toda cuenta de la cadena.
- Las correcciones y bajas llegan después: guardar la versión de cada registro que se conocía al decidir.

## México

| Norma | Qué dice, para un modelo de fraude | Lectura |
|---|---|---|
| **Resolución CNBV** (DOF 14/06/2024), instituciones de crédito | Plan de Gestión para la Prevención del Fraude, que se entrega cada enero (164 Bis 1). Sistemas que detecten operaciones anómalas o fuera del Monto Transaccional del Usuario (MTU), y modelos o monitoreo con revisión periódica de sus parámetros (Anexo 12-E). Factor adicional cuando se supera el MTU (287 Bis 1). En los casos previstos, abono dentro de las 48 horas del reclamo (310, 313). Registros de operaciones no reconocidas por al menos cinco años (316 Bis 14). Evaluación de efectividad al menos cada dos años (160) | Parcial: articulado y primera parte del Anexo 12-E |
| **Resolución modificatoria** (firmada 12/06/2025) | Ajusta la autenticación para cambiar el MTU, las alertas y el reporte de reclamaciones. No cambia las fechas de la anterior | Oficial |
| **LFPDPPP** (20/03/2025, reformada 14/11/2025) | Derecho a oponerse a un tratamiento automatizado que, sin intervención humana, evalúe o prediga aspectos como la situación económica, la fiabilidad o el comportamiento, si afecta de manera significativa. No procede cuando el tratamiento es necesario para cumplir una obligación legal del responsable (26) | Oficial, solo el artículo 26 |

Consecuencias:

- **El MTU es una regla obligatoria y una feature.** Guardar el valor vigente al momento del evento y si lo fijó el usuario o lo estimó la institución: no significan lo mismo.
- **El factor adicional cambia la muestra.** Lo que se abandona ahí queda sin etiqueta (`06-reglas-y-sesgo.md`).
- **El abono de 48 horas no es una etiqueta.** Esperar el cierre del reclamo.
- Si la excepción del artículo 26 cubre a todo el modelo o solo a lo que la CNBV exige es una pregunta para legales. Mientras tanto, prever revisión humana.

## Colombia

| Norma | Qué dice, para un modelo de fraude | Lectura |
|---|---|---|
| **Ley Estatutaria 2573** (19/05/2026), suplantación de identidad | Medidas de seguridad suficientes y razonables para verificar la identidad, y respuesta al reclamo en 10 días hábiles (5). Ante la denuncia se suspende el cobro de inmediato (8) y hasta que haya decisión judicial (9). La entidad verifica el caso, pero no puede concluir por su cuenta que no hubo suplantación (10). Rige a los seis meses de promulgada (13), alrededor del 20/11/2026. Varios incisos son condicionalmente constitucionales y no se leyeron los fallos | Oficial (compilación de MinTIC) |
| **Decreto 587** (2016), reversión del pago | El consumidor víctima de fraude en comercio electrónico tiene 5 días hábiles desde que se entera para pedir la reversión, y los participantes 15 días hábiles para hacerla efectiva. No cubre compras presenciales. No menciona transferencias | Secundaria |
| **Circular Básica Jurídica de la SFC**, Parte I, Título II, Capítulo I (modificado el 22/08/2022), canales y seguridad | Los establecimientos de crédito elaboran el perfil de las costumbres transaccionales de cada cliente y definen cómo confirmar a tiempo las operaciones que no corresponden a sus hábitos (2.3.3.1.13); las demás entidades vigiladas pueden hacerlo. Autenticación fuerte en las operaciones de mayor riesgo de fraude o suplantación, según un análisis documentado que considera el perfil transaccional, el monto, el producto y el canal (2.3.3.1.27). Bloqueo de canales o instrumentos cuando la situación lo amerite (2.3.3.1.12). Registro de cada operación con fecha, hora, dispositivo, IP o número de origen, cuentas y número de operación, conservado al menos 2 años, o hasta que se resuelva el reclamo o el proceso que soporte (2.3.3.2.1) | Oficial |
| **Carta Circular 77 de la SFC** (18/11/2026), protocolo de la Ley 2573 | No crea obligaciones nuevas. Recuerda las instrucciones de la Circular Básica Jurídica sobre quejas y reclamos, atención al consumidor, biometría y autenticación fuerte, y conocimiento del cliente, y las reúne en un anexo con el protocolo. Sigue el reporte por SmartSupervision. El anexo no se leyó | Oficial, sin el anexo |
| **Concepto SFC 2026124048-004** (21/07/2026), aplicación de la Ley 2573 | Desde que la entidad es informada suspende el cobro, con intereses y gastos de cobranza. La persona tiene 20 días hábiles para denunciar ante la Fiscalía; si no lo hace, el cobro se reactiva. Para la Corte (C-413/2025), la entidad también denuncia en ese plazo. Si la entidad encuentra elementos que evidencian la suplantación, libera a la persona de denunciar y la exonera del cobro | Oficial |
| **Circular Reglamentaria Externa DSP-465 del BanRep** (20/11/2026), Bre-B | Reemplaza todas las versiones anteriores. Los participantes deben tener reglas para prevenir y controlar el fraude (4.1, d). Deben bloquear la llave cuando sus sistemas de gestión de riesgos identifican fraude o suplantación (3.4.4, a), a más tardar desde el 31/03/2027; ante otros riesgos el bloqueo es opcional, y la permanencia la evalúa cada participante. Devolución por fraude (Anexo 4, 4): la inicia el participante que identifica el fraude, la investigación dura hasta 10 días calendario y, si se confirma, el receptor devuelve en 2 días hábiles con cargo a los fondos que haya; si faltan, el participante puede cubrirlos a su cargo. La devolución que pide el cliente es voluntaria para el receptor (30 días para pedirla, 5 para responder). Los procedimientos de devolución se implementan según el cronograma que fije el BanRep | Oficial |
| **Circular Externa 002 de la SIC** (21/08/2024), datos personales en IA | Ponderar idoneidad, necesidad, razonabilidad y proporcionalidad. Estudio de impacto de privacidad documentado, antes de diseñar, si es probable un riesgo alto. Datos veraces, completos y actualizados. Que un dato sea accesible en internet no lo hace público. Se dirige a los vigilados por la SIC como autoridad de datos personales | Oficial |

Consecuencias:

- **Originación: los casos negados no se pueden cerrar solos.** Si la entidad cree que no hubo suplantación pero no hay decisión judicial, el caso es indeterminado, no legítimo. Puede quedar así años: reportar ese volumen.
- **El costo de un falso negativo en originación es mayor** que el capital prestado: suma el cobro suspendido y la carga de probar que la verificación fue adecuada. Guardar la evidencia de identidad de cada alta.
- **Que no haya denuncia no confirma que el caso sea legítimo.** A los 20 días hábiles sin denuncia el cobro se reactiva, pero la entidad sigue sin poder concluir que no hubo suplantación. Esa reactivación no es una etiqueta.
- **En un establecimiento de crédito, el perfil transaccional es obligatorio.** Un modelo que lo reemplace o lo complemente tiene que conservar la confirmación de las operaciones fuera de hábito, y su análisis de riesgo (qué operaciones piden autenticación fuerte) queda documentado y a disposición de la SFC.
- **El registro de operaciones de la norma alcanza para las features de dispositivo y origen**, y se conserva 2 años o más si hay reclamo. Para entrenar con historia más larga, verificar que la entidad la guarde.
- **En Bre-B, desde el 31/03/2027 el modelo bloquea llaves.** Si el score identifica fraude, el bloqueo es obligatorio: esos eventos quedan sin resultado observado y entran en el tratamiento de lo bloqueado (`06-reglas-y-sesgo.md`). Registrar qué llave bloqueó el modelo y cuándo se reactivó.
- **En Bre-B, una devolución por fraude madura en unos 12 días** (10 calendario de investigación y 2 hábiles para devolver), pero el procedimiento depende del cronograma del BanRep. Hasta que esté vigente, la etiqueta sale de los procesos de reclamo de cada entidad: medir su curva de llegada (`label_maturity.py`).
- **Pendiente de verificar:** el anexo de la Carta Circular 77 (el protocolo propiamente dicho) y el protocolo que la SIC debía dictar para quienes no vigila la SFC. Antes de un proyecto en Colombia hay que conseguirlos.

## Otros países

No se relevaron. Empezar por las mismas preguntas: quién paga, cuánto tiempo hay para reclamar, qué hay que reportar y consultar, qué derechos da una decisión automatizada y cuánto se guardan los registros.

## Equidad

En fraude el daño más frecuente lo sufre un cliente bueno al que se bloquea, se demora o se le pide otra verificación. Por eso la métrica central es el **FPR por grupo, en el punto de operación**: qué parte de los legítimos de cada grupo recibe una intervención.

### Qué medir

1. **Grupos.** Los que la norma protege, si hay datos que se puedan usar para auditar, y además los que suelen quedar afuera sin que nadie lo decida: clientes nuevos, personas mayores, migrantes, zonas, teléfonos viejos, quienes operan poco.
2. **Por acción.** Bloqueo, demora, step-up y revisión por separado. No cuestan lo mismo.
3. **FPR y su razón contra el total**, con intervalo y cantidad de legítimos de cada grupo. Con una tasa de alertas de 0,1%, un grupo de 2.000 clientes tiene unas 2 alertas: no se puede concluir nada. Juntar períodos o agrupar.
4. **Recall por grupo.** Un grupo con FPR bajo y recall bajo está menos protegido.
5. **Después de la alerta.** Cuánto tarda en resolverse y qué parte se revierte, por grupo.

Se puede calcular corriendo `fraud_metrics.py` sobre las filas de cada grupo, siempre con **el mismo `--threshold`**. Dejar que el umbral se recalcule en cada grupo borra la diferencia que se busca.

### Cómo leerlo

- **Distinta tasa de fraude no justifica sola un FPR distinto.** Si un grupo tiene más fraude, a igual umbral suele tener más falsos positivos: eso explica la diferencia, no decide si es aceptable. Lo decide el dueño del riesgo con cumplimiento, por escrito.
- **No todo se iguala a la vez.** Con tasas de fraude distintas, en general no se puede tener el mismo FPR, el mismo recall y la misma precisión en todos los grupos. Elegir qué se prioriza antes de mirar resultados.
- **La etiqueta puede traer el sesgo.** Si a un grupo se lo revisa más, se le encuentra más fraude. Revisar la tasa de revisión por grupo antes de culpar o absolver al modelo.
- **Lo bloqueado no está en la cuenta.** El FPR medido sobre lo que pasó no incluye a los clientes buenos bloqueados. Con exploración se estima; sin ella, decirlo (`06-reglas-y-sesgo.md`).

### Qué hacer si hay diferencia

De menor a mayor intervención:

1. Buscar la variable que la genera. Suele ser un proxy: zona, nacionalidad del documento, modelo de teléfono, antigüedad.
2. Cambiar la acción: step-up en lugar de bloqueo para el tramo donde se concentran los falsos positivos.
3. Reemplazar o sacar la variable y medir cuánto recall cuesta.
4. Mejorar los datos del grupo: un cliente nuevo tiene poca historia, y otra fuente de identidad puede reemplazarla.

Usar umbrales distintos por grupo protegido puede ser ilegal en sí mismo. No hacerlo sin el visto bueno de legales.

### Variables sensibles

- Fuera del modelo, aunque mejoren la métrica. Para auditar, en una tabla aparte, con acceso restringido y base legal.
- **Biometría y comportamiento** (rostro, voz, forma de tipear): verificar si la norma local los trata como sensibles, qué consentimiento piden, y la tasa de rechazo por grupo del proveedor.

## Explicar un bloqueo

- Guardar, con cada decisión, las reglas que dispararon y las variables que más empujaron el score.
- Son dos explicaciones: una **interna**, completa, para el analista y la auditoría; y otra **para el cliente**, comprensible y sin detalles que enseñen a evadir el control ("operación inusual para tu cuenta desde un dispositivo nuevo").
- El cliente tiene que tener una vía para revertirlo con una persona que pueda decidir, y un plazo.
- Las reversiones son etiquetas: un bloqueo revertido con evidencia es un legítimo confirmado.

## Qué documentar

- Normas aplicables, fecha de lectura, quién las validó y qué quedó sin verificar.
- Qué datos externos se usan, con qué finalidad, y dónde queda la evidencia de su uso.
- FPR y recall por grupo y por acción, con intervalos, y la decisión tomada sobre las diferencias.
- Retención del registro de decisiones.
- Procedimiento de revisión humana y su tiempo de respuesta.

## Errores típicos

- Copiar una norma de otro proyecto sin mirar si sigue vigente.
- Usar el score de fraude del sistema de pagos para decidir un crédito.
- Tomar el reintegro al cliente como confirmación de fraude.
- Medir la paridad con un umbral distinto por grupo.
- Concluir que no hay diferencias cuando el grupo tiene tres alertas.

## Fuentes

Consultadas el 2026-12-02.

- **Argentina:** BCRA, Com. [A 8471](https://www.bcra.gob.ar/archivos/Pdfs/comytexord/A8471.pdf), [A 8473](https://www.bcra.gob.ar/archivos/Pdfs/comytexord/A8473.pdf), [A 8298](https://www.bcra.gob.ar/archivos/Pdfs/comytexord/A8298.pdf), [B 13117](https://www.bcra.gob.ar/archivos/Pdfs/comytexord/B13117.pdf), [A 7996](https://www.bcra.gob.ar/archivos/Pdfs/comytexord/A7996.pdf) y [A 8030](https://www.bcra.gob.ar/archivos/Pdfs/comytexord/A8030.pdf); Infoleg, [Ley 25.065](https://servicios.infoleg.gob.ar/infolegInternet/anexos/55000-59999/55556/texact.htm) y [Ley 25.326](https://servicios.infoleg.gob.ar/infolegInternet/anexos/60000-64999/64790/texact.htm).
- **Brasil:** [Resolução Conjunta 6](https://www.legisweb.com.br/legislacao/?id=445771), [Resolução BCB 343](https://legismap.com.br/leis-e-normas/resolucao-bcb-n-343-de-04-10-2023), [Resolução BCB 493](https://www.normasbrasil.com.br/norma/resolucao-493-2025_482817.html) y [LGPD compilada](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/L13709compilado.htm).
- **México:** [resolución de 2024](https://sidof.segob.gob.mx/notas/docFuente/5730493), [modificatoria de 2025](https://dof.gob.mx/nota_detalle_popup.php?codigo=5760800) y [LFPDPPP](https://dgesui.ses.sep.gob.mx/sites/default/files/2026-01/LFPDPPP.pdf).
- **Colombia:** [Ley 2573](https://normograma.mintic.gov.co/mintic/compilacion/docs/ley_2573_2026.htm), [Decreto 587](https://actualicese.com/archivo/decreto-587-de-11-04-2016/) y [Circular 002 de la SIC](https://www.cerlatam.com/wp-content//uploads/2024/08/Circular-Externa-No.-002-del-21-de-agosto-de-2024.pdf).
