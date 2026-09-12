# Flujo de trabajo de Git

Utilizamos la skill work-unit-commits de [gentle-pi](https://github.com/Gentleman-Programming/gentle-pi) para asegurar que los commits se traten como unidades de trabajo pequeñas y revisables. 

## Convención de nombres de commit

```
[tipo] - nombre de la feature (si aplica) - descripción del commit
```

- **tipo**: `feat`, `fix`, `test`, `docs`, `refactor` o `chore`.
- **nombre de la feature**: el nombre de la feature en curso cuando aplica (ej. `registrar-turno`). Se omite en cambios transversales al proyecto.
- **descripción**: en español, escrita como una frase legible. **Sin guiones bajos ni guiones medios**: `agrega validación de solapamiento`, no `agrega_validacion_de_solapamiento`.

### Marcador de fase TDD

Todo commit de tipo `[test]` empieza la descripción con el marcador de la fase en mayúsculas, seguido de un espacio:

| Marcador | Cuándo se usa |
|---|---|
| `RED` | tests que fallan, escritos antes de que exista el código de producción. |
| `GREEN` | tests que acompañan el código mínimo que los hace pasar. |
| `TRIANGULATE` | tests nuevos para los casos borde que el código ya resolvía sin que estuvieran especificados. |

Los marcadores de fase aplican a los commits de tipo `[test]`. El commit de la fase GREEN que trae el código mínimo de producción es de tipo `[feat]` y **no** lleva marcador: así las herramientas que leen `feat` (changelogs, releases) no pierden la feature. El archivo `nombre_feature.feature` se versiona en el primer commit de tipo `[test]` (ver [docs-flow.md](./docs-flow.md)).

### Ejemplos

| Commit | Cuándo |
|---|---|
| `[docs] - convención de nombres de commit y marcador de fase TDD` | cambio transversal, sin feature |
| `[test] - registrar-turno - RED tests unitarios de entidad y caso de uso` | tests que fallan antes del código |
| `[feat] - registrar-turno - implementa entidad turno y caso de uso` | código mínimo de producción |
| `[test] - registrar-turno - TRIANGULATE solapamiento de turnos que abarcan la franja pedida` | casos borde |

## Ramas

Utilizaremos Git Flow, donde tenemos dos ramas "permanentes":

1. main: solo código en producción.
2. release: cuando tenemos suficientes features acumuladas para lanzar.
3. develop: rama de integración, donde nacen las features y se acumulan cambios antes de un release.

Las features nacen de develop, no de main. 

*feat/nombre_feature* nace de develop y vuelve a develop. Cada feature nueva:
``` Bash
git checkout develop
git pull
git checkout -b feat/registrar-turno
```

Cuando termina, se mergea a develop (vía PR):
``` Bash
git checkout develop
git merge --no-ff feat/registrar-turno
```

*release/x.y.z* nace de develop (cuando tenemos suficientes features acumuladas para lanzar) y vuelve a main y develop. Si se tiene que modificar algo, acá solo se hacen ajustes finales, bugfixes menores, actualización de versión (no features nuevas).

``` Bash
git checkout develop
git checkout -b release/1.2.0
# ajustes finales...
git checkout main
git merge --no-ff release/1.2.0
git tag v1.2.0
git checkout develop
git merge --no-ff release/1.2.0
```

## Reglas generales

Para realizar cambios grandes o nuevas features, vamos a utilizar las skills gentle-ai-branch-pr (para preparar PRs vinculados a issues) o gentle-ai-chained-pr (para dividir cambios demasiado grandes en cadenas de PRs).

Yo voy a ser quien va a dar la directiva exacta de cuándo realizar push a la rama main o master de los cambios (aprobando las correspondientes PRs).

El agente nunca va a trabajar directamente en main o master. Va a crear ramas para cada nueva característica o refactor. Solo tiene permitido hacer push directo hacia sus propias ramas aisladas.

Las nuevas ramas deben estar publicadas en remoto. Una vez se finalizó una etapa de trabajo y hubo un stop por parte del agente se debe realizar un push de los commits realizados.