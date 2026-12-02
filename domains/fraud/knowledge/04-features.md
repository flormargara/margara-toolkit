# Features de fraude

Aplica todo `ml-foundations/knowledge/03-features.md` (ideación, fabricabilidad, nombres, estabilidad, selección) y `ml-foundations/knowledge/03b-dataset.md`. Acá está lo específico de fraude: qué familias de features usar, cómo calcularlas con lo que se sabía en el momento del evento y cómo verificar que producción calcula lo mismo.

## Familias

Una feature de fraude casi siempre compara el evento con una historia: la de la cuenta, la del dispositivo, la del destinatario o la de quienes se les parecen.

| Familia | Qué captura | Ejemplos | Usa etiquetas |
|---|---|---|---|
| Velocidad | Muchos eventos en poco tiempo | Cantidad y monto por cuenta, tarjeta, dispositivo, IP o destinatario en 10 minutos, 1 hora, 24 horas, 7 días | No |
| Perfil propio | Desvío de lo habitual | Monto sobre el promedio de 30 días de la cuenta; hora fuera del rango usual | No |
| Novedad | Primera vez | Dispositivo, destinatario, país o comercio nuevo para la cuenta; antigüedad de la cuenta | No |
| Dispositivo y sesión | Quién está operando | Cambio de credenciales en las últimas 24 horas, atributos distintos de los dispositivos conocidos, cuentas por dispositivo | No |
| Destino | Cuenta receptora sospechosa | Antigüedad de la cuenta destino, remitentes distintos en 24 horas, tiempo entre recibir y sacar los fondos | No |
| Riesgo de la entidad | Fraude previo | Tasa de fraude del comercio, la terminal, el dispositivo o el destinatario | **Sí, con demora** |
| Grafo | Conexiones | Cuentas que comparten dispositivo, teléfono o email; proporción de vecinos con fraude | Solo la última |

Qué familia pesa más depende del tipo de fraude (`00-flujo.md`). Como punto de partida:

| Tipo | Empezar por |
|---|---|
| Originación | Datos de identidad compartidos con otras solicitudes, velocidad por dispositivo, teléfono y domicilio |
| Transaccional | Velocidad, perfil propio, novedad, riesgo del comercio |
| Toma de cuenta | Dispositivo y sesión, cambios de credenciales, novedad del destinatario |
| First-party | Uso de la línea después del alta o de un aumento, datos compartidos con otros casos |
| Mulas | Destino y grafo: entradas de muchos remitentes y salida rápida |

## Cálculo con lo que se sabía en el momento del evento

El corte de cada fila es la hora de su evento. Con `c` = corte, `v` = ventana y `d` = demora:

- **Features de volumen, perfil y novedad:** eventos de la entidad en `[c − v, c)`. El evento actual queda afuera.
- **Features de riesgo:** eventos en `[c − d − v, c − d)`, y de sus etiquetas solo las conocidas antes de `c`. Cómo elegir `d`: `03-leakage.md`, "Features de riesgo con demora".

Puntos donde se suele romper:

- **El evento actual dentro de la ventana.** Su monto se conoce al decidir, así que en una feature de volumen no es leakage del target. Igual va afuera: si el entrenamiento lo incluye y producción no (porque el contador se actualiza después de responder), el modelo recibe otra variable. El monto actual entra como su propia feature.
- **Agregados diarios.** Unir por fecha con una tabla diaria trae todo el día del evento, también lo que pasó después. Usar el cierre del día anterior o calcular por hora exacta.
- **Eventos simultáneos.** Dos eventos con la misma marca de tiempo no se ven entre sí, salvo que exista un orden confiable.
- **Zona horaria.** El log, las etiquetas y producción tienen que usar la misma.
- **Fecha de la etiqueta.** Es la fecha en que la entidad la conoció, no la del evento ni la que declara el cliente.
- **Eventos bloqueados.** Decidir si los intentos rechazados cuentan en la velocidad. Suelen ser muy informativos, pero entonces la feature depende de las reglas vigentes y cambia cuando cambian las reglas. Conviene separarlos: `intentos` y `aprobados`.
- **Entidad faltante.** Un dispositivo o IP vacío no es una entidad: agrupar los vacíos crea una "entidad" con miles de eventos.
- **Entidades compartidas.** Una IP de una red móvil o una cuenta recaudadora tienen mucha velocidad legítima. Identificarlas antes de usarlas como señal de riesgo.

### Comprobarlo: `check_point_in_time.py`

Los nombres no alcanzan para detectar estos errores (`03-leakage.md`). El chequeo recalcula cada feature desde el log de eventos y la compara con el dataset. Si difiere, dice qué error lo explica.

```
python3 checks/check_point_in_time.py --log log.csv --dataset dataset.csv --spec features.csv
```

La spec declara cada feature. Sirve también como diccionario de ventanas y demoras:

```
feature,op,entidad,ventana,valor,demora,filtro,vacio
cnt_tx_cuenta_24h,cnt,cuenta,24H,,,,
monto_prom_cuenta_30d,avg,cuenta,30D,monto,,,
dispositivo_nuevo,new,cuenta+dispositivo,90D,,,,
remitentes_destino_24h,distinct,destino,24H,cuenta,,,
cambios_clave_7d,cnt,cuenta,7D,,,tipo=cambio_clave,
riesgo_comercio_30d,fraud_rate,comercio,30D,,7D,,
```

- **Muestrear el dataset, nunca el log.** Un log con eventos de menos da ventanas de menos. Alcanza con el log completo de las entidades de la muestra, y la muestra tiene que incluir fraudes y entidades con fraude previo.
- **Una fila alcanza para fallar.** Las etiquetas que todavía no se conocían cambian pocas filas, porque el fraude es raro. Por eso las diferencias explicadas por un error conocido siempre fallan, y `--max-mismatch` solo tolera las que no tienen explicación.
- **Mirar la columna "distinguen".** Es la cantidad de filas donde el cálculo correcto y el incorrecto dan distinto. Si es 0, el verde no prueba nada y el chequeo lo avisa.
- **Qué no cubre:** features de grafo de más de un salto, desvíos y cocientes entre features (verificar sus componentes), secuencias y scores externos. Para esas, mostrar el código y recalcular a mano una muestra de casos.

## Paridad entre producción y entrenamiento

En fraude transaccional las features se calculan dos veces: en batch para entrenar y en línea para decidir. Cualquier diferencia entre las dos es un error que la validación offline no ve.

1. **Preferir registrar a recalcular.** Guardar el vector de features que usó cada decisión, con su hora. Es el dataset más fiel para el próximo entrenamiento.
2. **Una sola definición** de cada feature, usada por los dos caminos. Si no se puede, la spec de arriba es el contrato común.
3. **Shadow mode antes de decidir.** Comparar, evento por evento, las features registradas en línea con las recalculadas en batch. `check_point_in_time.py` sirve para esto: el dataset es el registro de producción.
4. **Frescura.** Si el contador en línea se actualiza con 5 minutos de atraso, la feature de "últimos 10 minutos" en producción no es la del entrenamiento. Simular ese atraso al entrenar o elegir ventanas más largas.
5. **Features nuevas.** Una feature que no existía en producción no tiene historia registrada: se reconstruye desde el log y se marca desde qué fecha es observada y no reconstruida.

## Latencia

El problem framing fija cuántos milisegundos hay. Eso separa las features en tres grupos:

| Grupo | Cuándo se calcula | Ejemplos |
|---|---|---|
| Del evento | En la decisión, sin consultar nada | Monto, canal, hora, tipo de comercio |
| En línea | Contadores que se actualizan con cada evento | Velocidad en ventanas cortas, novedad |
| Batch | Precalculadas, se leen en la decisión | Perfil de 30 días, riesgo del comercio, grafo |

- Registrar para cada feature su grupo, su latencia y qué valor toma si la fuente no responde. Ese valor tiene que existir también en el entrenamiento.
- Una feature que no entra en la latencia puede servir para una segunda decisión (revisión manual, demora del acreditado), no para la primera.

## Grafo: de lo simple a lo complejo

1. **Conteos de conexiones:** cuentas por dispositivo, por teléfono, por email; remitentes y destinatarios distintos.
2. **Riesgo de los vecinos:** proporción de cuentas conectadas con fraude, con la misma demora `d` que cualquier feature de riesgo.
3. **Componentes:** tamaño y antigüedad del grupo conectado, sin las entidades compartidas por miles de clientes.
4. **Embeddings o redes sobre grafos:** solo si 1 a 3 ya están y el modelo mejora en el punto de operación. Hay trabajos con datos bancarios (Johannessen y Jullum, 2023, en DNB), pero suman costo de cálculo, latencia y explicación.

El grafo también es point-in-time: se usan las conexiones que existían antes de `c`. Un grafo armado con toda la historia conecta cuentas por eventos posteriores.

## Variables que requieren cuidado especial

- **Manipulables.** El fraudador controla la huella del dispositivo, la IP, el email y los datos que declara. Preferir combinaciones difíciles de falsear juntas y vigilar la estabilidad de las que dominan el modelo.
- **Score del modelo vigente y reglas disparadas.** Reproducen la política. Afuera, salvo decisión documentada (`03-leakage.md`).
- **Scores y listas externas.** En la versión vigente al momento del evento, con la versión registrada.
- **Ubicación, nacionalidad, edad.** Pueden ser proxies de un grupo protegido: revisar la paridad de FPR antes de incluirlas.
- **Identificadores.** El id de cuenta, dispositivo o comercio no entra como feature: el modelo memoriza a la entidad. Entra su comportamiento.

## Qué documentar

- La spec de features con ventana, demora y filtro, y la salida de `check_point_in_time.py`.
- Qué features quedaron fuera del chequeo y cómo se verificaron.
- Grupo de latencia, atraso y valor ante falla de cada feature.
- Si los intentos bloqueados cuentan en la velocidad.

## Errores típicos

- Ventanas que incluyen el día entero del evento.
- Tasa de fraude del comercio con las etiquetas que se conocen hoy.
- Probar el cálculo con una muestra sin fraudes: el error no aparece.
- Muchas ventanas casi iguales de la misma feature (1, 2, 3, 5 y 7 días) sin revisar la redundancia.
- Empezar por redes sobre grafos sin haber contado cuántas cuentas comparten un dispositivo.
