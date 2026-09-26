# Handoff

Antes de hacer nada, utiliza tu herramienta de lectura para leer y asimilar archivos de contexto: /docs/architecture.md, /docs/git-guide.md, /docs/docs-flow.md, /docs/env-var.md, chatwoot.md, conversacion.md y /docs/testing-strategy.md. Lee el archivo `pyproject.toml`.

Lee también el repo hermano `../chatwoot-selfhost` (`README.md`, `STEPS.md`, `compose.yaml`): es la instancia self-hosted de Chatwoot con la que habla el backend. El contrato de esa comunicación, en cambio, vive acá: `docs/chatwoot.md`.

Estás retomando el trabajo de un agente anterior en este proyecto. Antes de hacer cualquier cambio, necesito que reconstruyas el contexto completo:

1. Revisa el estado actual del repositorio:
   - `git log --oneline -20` para ver los últimos commits
   - `git status` para ver cambios sin commitear
   - `git diff` si hay cambios pendientes
   - La rama actual y si está publicada en el remoto

2. Lee el archivo de la feature activa en `/src/features/` (ej. la especificación del Turno).
   - Lee los archivos de test correspondientes en `/tests/unit/core/domain/` e inspecciona el código en `/src/core/domain/`.
   - Ejecuta `pytest -v` en la terminal para comprobar si el proyecto se encuentra actualmente en fase RED (tests fallando), GREEN (tests pasando) u otra.

3. Escribe un resumen conciso (máximo 3 viñetas) indicando:
   - En qué fase del ciclo TDD estamos.
   - Cuál es el test exacto que falla (si aplica).
   - Cuál es el próximo paso lógico a programar.

4. Si hay cambios sin commitear consultame antes de realizar algo.

# RED

Antes de hacer nada, utiliza tu herramienta de lectura para leer y asimilar archivos de contexto: /docs/architecture.md, /docs/git-guide.md, /docs/docs-flow.md, /docs/env-var.md y /docs/testing-strategy.md

Lee también el repo hermano `../chatwoot-selfhost` (`README.md`, `STEPS.md`, `compose.yaml`) y, si la feature toca la mensajería, `docs/chatwoot.md`.

Trabajamos en Python bajo Arquitectura Hexagonal y TDD estricto. Vamos a comenzar a desarrollar una nueva funcionalidad basada en la especificación SBE (Specification by Example).

Sigue estrictamente:

1. Utiliza tu herramienta de lectura para leer y asimilar el archivo de especificación de la feature ubicado en:
   `/features/NOMBRE_FEATURE.feature`.

2. Crea (si es necesario) y muévete a una nueva rama aislada para esta feature (nunca se trabaja directamente en `main` o `master`).

3. Basándote estrictamente en los casos *Given-When-Then* descritos en ese archivo `.feature`, escribe los tests unitarios correspondientes utilizando `pytest` dentro de la capa del Dominio o Casos de Uso según corresponda, asegurándote de que fallen inicialmente.

4. Utiliza la skill `work-unit-commits` para hacer un commit atómico del test fallando, siguiendo la convención: 
   `[test] - nombre_de_la_feature - descripcion_del_commit`

Avisame cuando estés listo para la fase GREEN.