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

Todo commit de una fase del ciclo empieza la descripción con el marcador de la fase en mayúsculas, seguido de un espacio:

| Tipo | Marcador | Cuándo se usa |
|---|---|---|
| `[test]` | `RED` | tests que fallan, escritos antes de que exista el código de producción. |
| `[feat]` | `GREEN` | el código mínimo de producción que hace pasar esos tests. |
| `[test]` | `GREEN` | tests que acompañan ese código mínimo. |
| `[test]` | `TRIANGULATE` | tests nuevos para los casos borde que el código ya resolvía sin que estuvieran especificados. |

El marcador va en las tres fases, así el ciclo se lee de corrido en el historial (`RED` → `GREEN` → `TRIANGULATE`) y no hay que adivinar qué commit trae qué. El archivo `nombre_feature.feature` se versiona en el primer commit de la fase RED, junto con los tests que fallan (ver [docs-flow.md](./docs-flow.md)).

### Ejemplos

| Commit | Cuándo |
|---|---|
| `[docs] - convención de nombres de commit y marcador de fase TDD` | cambio transversal, sin feature |
| `[test] - registrar-turno - RED tests unitarios de entidad y caso de uso` | tests que fallan antes del código |
| `[feat] - registrar-turno - implementa entidad turno y caso de uso` | código mínimo de producción |
| `[test] - registrar-turno - TRIANGULATE solapamiento de turnos que abarcan la franja pedida` | casos borde |

## Ramas

Utilizamos **Trunk-based development**: una sola rama troncal, `master`, siempre en verde y siempre desplegable. Las features viven en ramas cortas que nacen de `master` y vuelven a `master` con PRs chicos y frecuentes.

1. `master`: el tronco. Único destino de los merges y única fuente de releases. Antes de integrar, `pytest` tiene que pasar.
2. Ramas de trabajo (`feat/...`, `fix/...`, `docs/...`): de vida corta, un solo tema cada una, y se borran una vez mergeadas. La limpieza es parte de cerrar la etapa: el agente borra la rama en local y en remoto apenas se mergea su PR. Una rama mergeada no se deja viva.

No usamos rama de integración intermedia (`develop`): en trunk-based todo lo que está listo se integra al tronco. Los releases se cortan etiquetando `master` (ej. `v0.1.0`); si un release necesita estabilizarse, se usa una rama `release/x.y.z` de vida corta.

## Issues y Pull Requests

Cada PR resuelve una issue y la cierra desde el cuerpo del PR con la palabra clave `Closes #N`. No se abre un PR sin issue: si el trabajo no tiene una, se crea antes de preparar el PR.

El `#` es obligatorio: `Closes N` no cierra nada y la issue queda abierta cuando el PR se mergea.

La issue describe el contexto, el alcance, las reglas aplicables y los criterios de aceptación. El PR describe qué se hizo, qué queda fuera de alcance y el plan de pruebas con el resultado de `pytest`.

Título del PR:

- Cambio transversal: `[tipo] descripción` (ej. `[docs] Reglas y especificación del día no laboral`).
- Feature: `Nombre de la feature: qué incluye` (ej. `Registrar jornada laboral: franja horaria, jornada, agenda y caso de uso`).

Los PRs se abren sin etiquetas. Las issues tampoco llevan etiqueta, salvo las que registran un hueco conocido y postergado a propósito: esas van con `diferido` y su fila en `docs/pendientes.md`.

El agente deja el PR listo y espera la directiva del Dueño para mergear.

## Reglas generales

Para realizar cambios grandes o nuevas features, vamos a utilizar las skills gentle-ai-branch-pr (para preparar PRs vinculados a issues) o gentle-ai-chained-pr (para dividir cambios demasiado grandes en cadenas de PRs).

Yo voy a ser quien va a dar la directiva exacta de cuándo mergear los cambios a `master` (aprobando las correspondientes PRs).

El agente nunca va a trabajar directamente en `master`. Va a crear ramas cortas para cada nueva característica o refactor. Solo tiene permitido hacer push directo hacia sus propias ramas aisladas.

Las nuevas ramas deben estar publicadas en remoto. Una vez se finalizó una etapa de trabajo y hubo un stop por parte del agente se debe realizar un push de los commits realizados.

Antes de hacer nada siempre revisar por si hay algún Pull para hacer o si hay diferencias entre la versión local y la remota.