# Flujo de trabajo de Git

Utilizamos la skill work-unit-commits de [gentle-pi](https://github.com/Gentleman-Programming/gentle-pi) para asegurar que los commits se traten como unidades de trabajo pequeñas y revisables. 

Vamos a utilizar la siguiente convención de nombre de commit: "[feat | fix | test | docs | refactor | chore] - nombre de feature (si aplica) - descripcion_del_commit" 

Para realizar cambios grandes o nuevas features, vamos a utilizar las skills gentle-ai-branch-pr (para preparar PRs vinculados a issues) o gentle-ai-chained-pr (para dividir cambios demasiado grandes en cadenas de PRs).

Yo voy a ser quien va a dar la directiva exacta de cuándo realizar push a la rama main o master de los cambios (aprobando las correspondientes PRs).

El agente nunca va a trabajar directamente en main o master. Va a crear ramas para cada nueva característica o refactor. Solo tiene permitido hacer push directo hacia sus propias ramas aisladas.