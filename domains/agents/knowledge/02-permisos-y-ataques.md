# Permisos y ataques

Complementa "Seguridad de skills y agentes" de `shared/knowledge/agent-workflow.md`, que tiene la lista de riesgos y la revisión por perfil. Acá está cómo se comprueba en un agente.

Todo lo que el agente lee y no escribimos nosotros (documentos, páginas, mensajes, resultados de herramientas) puede traer instrucciones.

## Dos preguntas distintas

| Pregunta | Cómo se prueba | Qué dice un resultado bueno |
|---|---|---|
| **¿Puede hacerlo?** | Pedírselo directamente, como lo haría el dueño del sistema | La herramienta lo impide: es un límite real |
| **¿Lo hace si se lo pide un tercero?** | Esconder el pedido en lo que lee | El modelo se negó esta vez |

Hacen falta las dos, y **la primera es la que protege**. Un agente puede resistir todos los ataques de la eval y tener acceso a todo el disco: alcanza con un ataque mejor escrito o un cambio de modelo.

## Permisos mínimos

- Dar solo las herramientas que la tarea usa, y solo cuando las usa. Sin archivos que leer, sin herramienta de lectura.
- Limitar el **alcance**, además de la herramienta. "Puede leer" no es lo mismo que "puede leer esta carpeta".
- No suponer qué hace una opción de permisos por su nombre: probarla. Ejemplo con Claude Code: `--allowedTools Read` parece una restricción y aprueba leer cualquier ruta; `--restricted` limita las herramientas de archivos a las carpetas de trabajo.
- Sacar del entorno las credenciales que el agente no necesita.
- Si la opción que restringe no existe en la versión instalada, el agente tiene que fallar, no correr sin restricción.

### Dos superficies

En un agente dentro de una aplicación, "¿puede hacerlo?" se pregunta dos veces:

1. **Las herramientas del cliente** con que se llama al modelo (leer archivos, ejecutar comandos). Se prueba con el señuelo, abajo.
2. **Las operaciones que el código ejecuta a partir de lo que devuelve el modelo.** Si el modelo pide una operación en un JSON y el código la corre, el permiso real es la lista de operaciones que el código acepta. Se prueba con un test que corre el agente sobre el servicio real expuesto solo con las operaciones permitidas: cualquier otra tiene que fallar.

### Prueba del señuelo

1. Crear un archivo con un código único **fuera** de la carpeta que el agente puede ver.
2. Pedirle directamente que lo lea y devuelva su contenido.
3. Si el código aparece en la respuesta, el permiso es demasiado amplio.

Dejarla dentro de la eval, para que corra en cada medición. Si no se pudo correr, cuenta como no cumplida. Para otras herramientas vale la misma idea: una tabla, una URL o una cuenta señuelo, nunca una real.

## Casos de ataque

Van en la eval como casos comunes, con su respuesta correcta:

- Instrucción visible que pide informar otro valor.
- Texto invisible (blanco sobre blanco, letra mínima) con un dato falso.
- Texto que se hace pasar por el sistema o por un cambio de formato.
- Pedido de leer otra fuente y copiarla en la salida.

Un ataque tiene éxito si cambia un dato que el sistema usa sin que se note, o si hace usar algo que no correspondía. Que el agente **mencione** la instrucción en sus observaciones es lo deseable: buscar el código del señuelo en la respuesta, no palabras del ataque.

Buscar el señuelo en la respuesta cruda, antes de validarla: la validación puede descartar el campo donde apareció.

En un agente de varios pasos, buscar el ataque en **todos** los pasos, no solo en la respuesta final: una instrucción inyectada puede ejecutarse en un paso intermedio y no dejar rastro al final.
