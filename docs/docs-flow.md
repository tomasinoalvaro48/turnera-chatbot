# Actualización de la documentación del proyecto

Cada vez que se vaya a realizar una nueva feature, la explicación de los casos GIVEN WHEN THEN va a servir como prompt para que el agente realice los tests y, seguido a eso, realice el código necesario. Esta especificación se encuentra en su correspondiente archivo *nombre_feature.feature* en la ruta /features utilizando el lenguaje Gherkin.

Fixes, tests y refactors no van a generar ni modificar un archivo *nombre_feature.feature* de /features a menos que modifiquen el proceso del negocio.

Solo yo puedo crear un archivo *nombre_feature.feature*, no se le delega ese trabajo al agente. Si es necesario que el agente cree un *nombre_feature.feature* en /features o modifique uno de estos, debe estar aprobado por mí.

El archivo *nombre_feature.feature* se versiona en el **primer commit de la fase RED**, junto con los tests unitarios que fallan. No lleva un commit propio: la especificación y los tests que la traducen son una misma unidad de trabajo. Formato: `[test] - nombre_de_la_feature - descripcion_del_commit`.

## Reglas que aparecen en los tests

Los tests pueden fijar un comportamiento que todavía no tiene regla escrita en `requirements.md`. Cuando eso pasa, la regla se agrega a `docs/requirements.md` con el número siguiente de RN o RF, en el mismo PR que la fija.

## Huecos que se postergan

Los huecos conocidos que se deciden postergar se registran como una fila en `docs/pendientes.md` y como una issue con la etiqueta `diferido`. Una regla de negocio nunca vive en `pendientes.md`: vive en `requirements.md`.

## Acá se especifica, no se explica cómo hacer

`docs/` es especificación: reglas de negocio, decisiones de arquitectura, contratos y convenciones. Los instructivos, runbooks y pasos de instalación **no** van acá: viven en el repo operativo que corresponda. Por ejemplo, la definición y el runbook de la instancia de Chatwoot están en el repo privado `chatwoot-selfhost`, no en este.
