# RED

Actúa como desarrollador senior en Python bajo Arquitectura Hexagonal y TDD estricto. Vamos a comenzar a desarrollar una nueva funcionalidad basada en la especificación SBE (Specification by Example).

Por favor, sigue estrictamente este plan de acción:

1. Utiliza tu herramienta de lectura para leer y asimilar la documentación de arquitectura (`/docs/architecture.md`), el flujo de git (`/docs/git-flow.md`) y el archivo de especificación de la feature ubicado en:
   `/features/NOMBRE_DE_LA_FEATURE.md`.

2. Crea y muévete a una nueva rama aislada para esta tarea (nunca se trabaja directamente en `main` o `master`).

3. Basándote estrictamente en los casos *Given-When-Then* descritos en ese archivo `.md`, escribe los tests unitarios correspondientes utilizando `pytest` dentro de la capa del Dominio o Casos de Uso según corresponda, asegurándote de que fallen inicialmente.

4. Utiliza la skill `work-unit-commits` para hacer un commit atómico del test fallando, siguiendo la convención: 
   `[test] - nombre_de_la_feature - descripcion_del_commit`

Avisame cuando estés listo para la fase GREEN.

# GREEN