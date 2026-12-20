# Changelog

Una sección `## X.Y.Z` por versión, la más reciente arriba. La versión es del toolkit entero y vive en `VERSION`; el tag de git es `vX.Y.Z`.

Mientras sea 0.x:

- **Sube el número del medio** si un proyecto que pasaba puede dejar de pasar: un chequeo más exigente, argumentos o salidas que cambian, una regla nueva bloqueante o con versión nueva, algo que se quita o cambia de nombre. La entrada dice qué revisar al actualizar.
- **Sube el último** si nadie tiene que hacer nada: correcciones compatibles, texto, plantillas, chequeos nuevos que ninguna regla exige.

## 0.1.0

Primera versión con número. El contenido es el que ya había; lo nuevo es cómo lo toma un proyecto.

### Agregado

- `scripts/instalar_en_proyecto.py`: deja en un proyecto nuevo una copia de una versión, para usar con ai-mllc o ai-adlc.
- `compose.py --checks-root`: elige la carpeta de los chequeos que nombran las golden rules.
- `check_universe.py --hook`: bloquea el entrenamiento si el universo no está en verde.
- `check_model_card.py`: verifica que la ficha se haya revisado contra el último código; como hook, bloquea el push.

### Al actualizar

Los proyectos anteriores a esta versión siguen como están: leen el toolkit de `~/projects/margara-toolkit` y no se migran.
