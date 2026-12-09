---
name: agents-adlc
description: Metodología para construir, evaluar y endurecer agentes de IA y llamadas a un LLM dentro de una aplicación (ADLC, ciclo de vida de agentes). Usar al decidir si hace falta un agente, definir qué puede y qué no puede decidir, armar evals de un prompt o un agente (criterio de éxito, errores silenciosos, casos de desarrollo y reserva, línea base, repeticiones), comparar dos versiones de un prompt o de un modelo, probar permisos de herramientas, prompt injection o instrucciones escondidas en documentos, o completar la ficha de un agente. No es para modelos de ML supervisado (ml-practices) ni para la sintaxis de una API o un SDK.
---

# Agentes (ADLC)

Lo que distingue a un agente de un modelo de ML: **no da siempre el mismo resultado, puede ejecutar acciones y cambia sin reentrenar**.

## Flujo

Seguir `references/00-flujo.md`. Al empezar una etapa, leer su archivo; no cargar todos de entrada.

| Etapa | Leer |
|---|---|
| Si hace falta un agente, qué decide y qué no | `references/00-flujo.md`, `templates/ficha-agente.md` |
| Criterio, casos, línea base, calificación y comparación de versiones | `references/01-evals.md`, `templates/criterio-eval.md` |
| Candidatas, lo común en código y regla para elegir | `references/03-diseno.md`, `templates/diseno.md` |
| Permisos, ataques y prueba del señuelo | `references/02-permisos-y-ataques.md`, `shared/agent-workflow.md` ("Seguridad de skills y agentes") |
| Puerta, registro de uso, señales y vuelta atrás | `references/04-despliegue.md`, `templates/despliegue.md` |

Diseño y despliegue salen de un solo caso: lo que no cubren (salida gradual con tráfico real, alertas fuera de la aplicación) se resuelve con el responsable.

Si el agente ya existe, hacer primero un discovery corto (`references/00-flujo.md`, "Agente que ya existe") y después medir la línea base, antes de proponer cambios.

## Reglas que no se negocian

1. Se elige la opción más simple que resuelve la tarea: código, una llamada, un flujo fijo, un agente.
2. Una decisión que tiene que ser reproducible o auditable no la toma el agente.
3. Lo que devuelve el agente se valida en código; lo inválido queda sin dato.
4. El criterio de éxito se escribe antes de la primera corrida. Cambiarlo es una decisión del responsable.
5. El error silencioso se mide aparte y no se compensa con el promedio.
6. Todo cambio de prompt, modelo, herramienta o cliente vuelve a pasar por la eval.
7. Un arreglo se confirma con un caso de reserva que fallaba con la versión anterior.
8. Una corrida que falló cuenta como falla.
9. Que el modelo se niegue no es un permiso: el límite se comprueba pidiéndole directamente lo prohibido.
10. Los casos son sintéticos, sin identificadores que puedan ser de alguien.

## Chequeo

Comparar dos corridas de una eval, desde dos CSV con `caso`, `repeticion`, `resultado` y, si hay varias salidas por corrida, `campo`:

`python3 checks/compare_evals.py base.csv candidata.csv --ok correcto,duda --grave error_silencioso`

Falla si hay errores graves, si faltan casos o repeticiones, si un caso que pasaba siempre ahora falla siempre o si el promedio empeoró más de lo que explica el azar.
