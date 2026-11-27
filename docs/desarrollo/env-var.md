# Ubicación de las variables

Las variables de ambiente se encuentran en un archivo `.env` en la carpeta raíz. Ese archivo está protegido por el harness y no puede ser leído ni modificado por el agente.

La lista de nombres vive versionada en `docs/env.template` con valores inventados. La mantiene el agente: es el único lugar donde se declaran las variables y para qué sirven.

## Quién las lee

`src/main.py` (composition root) es el único módulo que carga el `.env` y lee las variables: resuelve las dependencias y las inyecta ya construidas en los adapters. El Core ni los adapters leen variables de entorno. La carga se hace con `python-dotenv`.

Los nombres y descripción detallada de las variables previstas están en [infraestructura.md](../implementacion/infraestructura.md).
