# Inventario de reglas de fraude — [sistema o canal]

Completar con prevención de fraude antes de construir el modelo y mantenerlo después. Ver `knowledge/06-reglas-y-sesgo.md`, "Convivencia con las reglas".

| Campo | Valor |
|---|---|
| Sistema, canal y producto | |
| Período medido (con etiquetas maduras) | |
| Eventos del período | |
| Dueño del inventario | |
| Última actualización y próxima revisión | |

## Cómo se ejecutan
- Orden de ejecución, y si el motor corta en la primera que dispara:
- Se registran todas las reglas que disparan (sí / no; desde cuándo):
- El modelo corre antes / después de las reglas:
- Se puede poner una regla en modo silencioso (sí / no, cómo):
- Quién puede crear, cambiar o apagar una regla, y dónde queda registrado:

## Reglas

Una fila por regla, también las revisiones manuales y las listas. Lo que no se sabe se escribe como "desconocido", no se deja vacío.

| Id | Qué busca (lógica en una frase) | Tipo | Acción | Dueño | Alta | Último cambio | Estado | Revisión o vencimiento |
|---|---|---|---|---|---|---|---|---|
| | | dura / de riesgo / de contención | bloquear / demorar / step-up / revisar | | | | activa / silenciosa / retirada | |

- **Dura:** obligación legal, lista de sanciones, cuenta denunciada. No compite con el modelo y no se explora.
- **De riesgo:** el modelo la puede reemplazar.
- **De contención:** frena un ataque concreto. Siempre con fecha de vencimiento.

## Desempeño

| Id | Disparos por día | Hit rate (% de eventos) | Con resultado conocido | Precisión | Cómo se midió | Monto de fraude detectado | Clientes buenos afectados |
|---|---|---|---|---|---|---|---|
| | | | | | silenciosa / exploración / confirmaciones / no se puede | | |

La precisión se calcula solo sobre los disparos con resultado conocido. Si la regla bloquea y no hay confirmaciones ni exploración, escribir "no se puede medir": el bloqueo sin reclamo no prueba fraude.

## Aporte frente al modelo

Medir con la misma muestra y el umbral de producción del modelo.

| Id | Disparos que el modelo también alerta | Disparos que otra regla también cubre | Fraudes que solo detecta esta regla | Monto | Clientes buenos que solo afecta esta regla |
|---|---|---|---|---|---|
| | | | | | |

## Decisiones

| Id | Decisión | Motivo | Plan | Quién decidió | Fecha |
|---|---|---|---|---|---|
| | mantener / ajustar / pasar a silenciosa / retirar | | | | |

Para retirar una regla: modo silencioso en una parte del tráfico con tope de monto, esperar la madurez, comparar y recién ahí apagarla.

## Alertas del inventario
- Reglas sin dueño:
- Reglas sin fecha de revisión, o vencidas y todavía activas:
- Reglas que no dispararon en el período:
- Reglas cuya lógica nadie puede explicar:
- Reglas que usan un atributo sensible o un proxy (zona, nacionalidad, edad):
- Volumen y monto bloqueado sin resultado conocido:
