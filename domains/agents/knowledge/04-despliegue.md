# Despliegue

Etapa 7 del flujo (`00-flujo.md`). Se cierra cuando la versión elegida pasó la puerta, hay registro de uso y está escrito cuándo se vuelve a medir y cómo se vuelve atrás.

Sale de un solo caso (un chat que responde sobre los datos de una aplicación, usado por pocas personas): todavía no se probó una salida gradual con tráfico real ni alertas fuera de la aplicación. Puede cambiar con el siguiente.

## Puerta

- **No se mergea una versión que no cumple el criterio** (`templates/criterio-eval.md`). Se itera hasta cumplirlo o el responsable cambia el criterio y queda registrado.
- **Una sola versión en producción** (`03-diseno.md`, "Al elegir").
- La ficha (`templates/ficha-agente.md`) dice qué versión está en producción: modelo, prompt, cliente y la corrida de la eval que la aprobó.

## Registro de uso

Sin registro de uso no hay casos reales para la próxima eval ni forma de ver cómo se usa.

- Por consulta: la entrada, lo que el código ejecutó, la salida, errores y avisos, segundos y la **huella del prompt** (un hash de los prompts que identifica la versión).
- **Puede tener datos personales**, aunque el agente no los pida: lo que escribe el usuario. Si el responsable decide guardarlos, van con la misma protección que los datos de negocio que ya los tienen: misma base, mismo acceso, sin copias a repositorios, datos de demo ni sincronizaciones.
- **Retención y acceso** los decide el responsable. Si no están decididos, anotarlo como pendiente en la ficha.
- Un caso de la eval que sale del registro **se reescribe sintético** antes de entrar al repo (`01-evals.md`, "Casos").

## Señales

Qué mirar en el registro, por versión (huella del prompt):

| Señal | Qué puede indicar |
|---|---|
| Avisos del validador (salida que no pasó después de reintentar) | El modelo o los datos cambiaron; casos nuevos para la eval |
| Consultas que el agente no supo resolver (`ninguno` o equivalente) | Tareas que no cubre; casos nuevos |
| Errores y consultas sin respuesta | Falla del cliente, del modelo o del código |
| Segundos por consulta (media y percentil alto) | Cambio de modelo o de cliente, más pasos de los esperados |

## Volver a medir

La regla "todo cambio de prompt, modelo, herramienta o cliente vuelve a pasar por la eval" depende de que alguien la corra: la eval con el modelo real no va en CI (`01-evals.md`, "Corrida").

- **Huella del prompt** guardada en cada corrida de la eval y en el registro de uso. Si la de producción no coincide con la de la última corrida aprobada, la versión en producción no se midió.
- Hacerla cumplir con una de estas, escrita en la ficha: un chequeo en el PR que compare la huella con la de la última corrida, o una persona responsable de correrla antes de mergear. Un test que solo verifica que exista la huella no alcanza.
- Volver a correr también cuando cambia el modelo por detrás (otra versión con el mismo nombre) o el cliente (línea de comandos o API, que se miden por separado).

## Volver atrás

- La versión anterior es un commit: volver atrás es revertir el código, el prompt y la configuración del modelo juntos.
- Si el agente puede quedar fuera de servicio, el resto del sistema sigue (`00-flujo.md`, "Qué decide y qué no").
- Decir en la ficha quién decide volver atrás y con qué señal.

Plantilla: `templates/despliegue.md`.
