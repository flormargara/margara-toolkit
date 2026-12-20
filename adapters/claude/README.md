# Adaptador para Claude Code

| Pieza | Dónde va | Cómo |
|---|---|---|
| `skills/ml-practices/` | `~/.agents/skills/` y `~/.claude/skills/` (global) | `./scripts/install.sh` |
| `skills/credit-scoring-ml/` | Igual | `./scripts/install.sh` |
| `skills/collections-ml/` | Igual | `./scripts/install.sh` |
| `skills/fraud-ml/` | Igual | `./scripts/install.sh` |
| `rules/ml-guardrails.md` | `.claude/rules/` de cualquier proyecto de ML | Copiar al proyecto |
| `rules/credit-scoring-guardrails.md` | `.claude/rules/` de un proyecto de crédito, junto con la anterior | Copiar al proyecto |
| `rules/fraud-guardrails.md` | `.claude/rules/` de un proyecto de fraude, junto con `ml-guardrails.md` | Copiar al proyecto |
| `settings.example.json` | `.claude/settings.json` del proyecto | Copiar el bloque `hooks` y ajustar los `--include` |
| `settings.fraud.example.json` | Igual, en un proyecto de fraude, en lugar del anterior | Copiar el bloque `hooks` y ajustar los `--include` |
| `settings.gates.example.json` | Igual, además de cualquiera de las anteriores | Sumar el bloque `PreToolUse` y ajustar rutas, fechas y comando de entrenamiento |

## Las skills

Cada carpeta de `skills/` contiene solo su `SKILL.md`. El resto son enlaces simbólicos a `domains/` y `shared/`, así el contenido existe una sola vez. Los enlaces a dominios completos mantienen la misma ruta que usan los archivos de conocimiento para citarse entre sí (por ejemplo, `ml-foundations/knowledge/01-universo-particiones.md`).

| Skill | Enlaces |
|---|---|
| `ml-practices` | `ml-foundations/` → dominio genérico de ML; `shared/` → flujo de trabajo con agentes |
| `credit-scoring-ml` | `references/` → conocimiento de crédito; `templates/`; `checks/` → chequeos y lista de leakage de crédito; `ml-foundations/`; `shared/` |
| `collections-ml` | `references/` → conocimiento de cobranzas; `templates/`; `checks/` → chequeos de cobranzas; `credit-scoring/` → dominio de crédito; `ml-foundations/` |
| `fraud-ml` | `references/` → conocimiento de fraude; `templates/`; `checks/` → chequeos y lista de leakage de fraude; `ml-foundations/` |

## El hook de leakage

Después de cada edición de código, escanea el archivo editado en busca de columnas prohibidas. Si encuentra alguna, sale con código 2 y Claude recibe el mensaje para corregir o justificar.

- **`--include`:** limita el escaneo a las carpetas de features y modelado. Ajustar a la estructura real de cada proyecto. Sin `--include` escanea todo `.py`, `.sql` e `.ipynb`.
- **Patrones:** usa `forbidden_columns.txt` de la raíz del proyecto. Crearlo combinando `domains/ml-foundations/checks/forbidden_columns.example.txt` con la lista del dominio (por ejemplo `domains/credit-scoring/checks/forbidden_columns.example.txt`) y adaptándolo a los nombres reales de columnas. Si no existe, usa la lista genérica.
- **Fraude:** `settings.fraud.example.json` tiene dos hooks: el general, con los patrones del proyecto, y otro con la lista de fraude del toolkit. Así la lista de fraude se aplica aunque el proyecto no tenga todavía su `forbidden_columns.txt`. Cuando la haya incorporado y ajustado ahí, quitar el segundo.
- **Usos legítimos:** el código que construye el target sí usa columnas de resultado. Marcar esas líneas con el comentario `leakage-ok`, o dejar esa carpeta fuera de `--include`.

## Los hooks que bloquean

`settings.gates.example.json` tiene dos, que corren antes de cada comando de terminal. Son independientes: se puede usar uno solo.

**Entrenamiento (`check_universe.py --hook`).** Si el comando entrena, corre los chequeos del universo en ese momento y lo bloquea si alguno falla o si no puede leer el archivo.

- **`--training-cmd`:** expresión regular de los comandos que entrenan, repetible. Cada proyecto pone la suya: `'python3? .*src/train'`, `'papermill .*entrenamiento'`, `'make train'`.
- **El resto de los argumentos** son los de siempre. Al cambiar el corte de datos o el horizonte, actualizarlos también acá.
- **Universo grande:** el chequeo corre en cada entrenamiento. Si supera el tiempo límite del hook, Claude Code deja pasar el comando; en ese caso, subir `timeout`.

**Cierre (`check_model_card.py --hook`).** Antes de `git push` o `gh pr create`, compara el `doc-anchor` de la ficha con los commits que tocaron el código y bloquea si hay alguno posterior.

- **`--code`:** las carpetas que describe la ficha, repetible. `--closing-cmd` cambia qué comandos cuentan como cierre.
- **Cuándo sumarlo:** cuando el modelo ya tiene ficha. Sin ficha, bloquea todos los push.
- **Commit y push van en comandos separados:** si van juntos y hay código sin commitear, bloquea, porque ese commit todavía no existe.
- **Qué no mira:** si el contenido de la ficha es correcto. Verifica que se haya declarado revisada.

Los dos ven solo los comandos que corre Claude. No cubren lo que se lanza a mano, desde un notebook abierto o desde un pipeline: ahí el chequeo va como paso previo del propio proceso.

## Pendiente

- Subagente revisor de modelos: se agrega si el uso muestra que hace falta.
