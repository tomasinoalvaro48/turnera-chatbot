# Actualización de la documentación del proyecto

Cada vez que se vaya a realizar una nueva feature, la explicación de los casos GIVEN WHEN THEN va a servir como prompt para que el agente realice los tests y, seguido a eso, realice el código necesario. Esta especificación se encuentra en su correspondiente archivo *nombre_feature.feature* dentro de `/features`, en lenguaje Gherkin. Cómo se organiza esa carpeta está más abajo.

Fixes, tests y refactors no van a generar ni modificar un archivo *nombre_feature.feature* de /features a menos que modifiquen el proceso del negocio.

Solo yo puedo crear un archivo *nombre_feature.feature*, no se le delega ese trabajo al agente. Si es necesario que el agente cree un *nombre_feature.feature* en /features o modifique uno de estos, debe estar aprobado por mí.

El archivo *nombre_feature.feature* se versiona en el primer commit de la fase RED, junto con los tests unitarios que fallan. No lleva un commit propio: la especificación y los tests que la traducen son una misma unidad de trabajo. Formato: `[test] - nombre_de_la_feature - descripcion_del_commit`.

## Cómo se organiza /features

Los features viven en `/features`, en una subcarpeta por épica:

```text
/features
    ├── /turnos          # turnos, jornadas y días no laborales
    │     ├── informar-turnos.feature
    │     └── registrar-turno.feature
    └── /conversacion    # la charla por WhatsApp
          ├── pedir-turno.feature
          └── pedir-humano.feature
```

- El nombre del archivo describe la feature y va en kebab-case: `informar-turnos.feature`, no `informar_turnos.feature` ni `InformarTurnos.feature`.
- Una épica agrupa las features que comparten el mismo proceso del negocio. Si una feature todavía no tiene épica, queda en la raíz de `/features` y se mueve cuando aparezca la segunda.
- Agregar una feature a una épica que ya existe no requiere tocar esta sección.

Por qué no planas: a partir de la épica de conversación, un proceso del negocio junta varias features, y una lista plana deja de decir a qué proceso pertenece cada archivo.

## Reglas que aparecen en los tests

Los tests pueden fijar un comportamiento que todavía no tiene regla escrita en `docs/negocio/requerimientos.md`. Cuando eso pasa, la regla se agrega a `docs/negocio/requerimientos.md` con el número siguiente de RN o RF, en el mismo PR que la fija.

## Huecos que se postergan

Los huecos conocidos que se deciden postergar se registran como una fila en `docs/pendientes.md` y como una issue con la etiqueta `diferido`. Una regla de negocio nunca vive en `pendientes.md`: vive en `docs/negocio/requerimientos.md`.

Registrar un hueco no lo cierra: el PR que solo agrega la fila referencia la issue (por ejemplo, `Registra el hueco #N`) y no usa `Closes`, porque la issue `diferido` sigue abierta hasta que el hueco se implemente. La cierra el PR que lo implementa, que además borra la fila en el mismo cambio.

## Acá se especifica, no se explica cómo hacer

`docs/` es especificación: reglas de negocio, decisiones de arquitectura, contratos y convenciones. Los instructivos, runbooks y pasos de instalación no van acá: viven en el repo operativo que corresponda. Por ejemplo, la definición y el runbook de la instancia de Chatwoot están en el repo privado `chatwoot-selfhost`, no en este.
