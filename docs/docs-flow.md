# Actualización de la documentación del proyecto

Cada vez que se vaya a realizar una nueva feature, la explicación de los casos GIVEN WHEN THEN va a servir como prompt para que el agente realice los tests y, seguido a eso, realice el código necesario. Esta especificación se encuentra en su correspondiente archivo *nombre_feature.md* en la ruta /src/features.

Fixes, tests y refactors no van a generar ni modificar un archivo *nombre_feature.md* de /src/features a menos que modifiquen el proceso del negocio.

Solo yo puedo crear un archivo *nombre_feature.md*, no se le delega ese trabajo al agente. Si es necesario que el agente cree un *nombre_feature.md* en /src/features o modifique uno de estos, debe estar aprobado por mí.