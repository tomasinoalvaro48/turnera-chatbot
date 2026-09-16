# Ubicación de las variables

Las variables de ambiente se encuentran en un archivo `.env` en la carpeta raíz. Ese archivo está protegido por el harness y no puede ser leído ni modificado por el agente.

La lista de nombres vive versionada en `env.template` (raíz del repo), que documenta **nombres, nunca valores**. La mantiene el agente: es el único lugar donde se declaran las variables y para qué rebanada nace cada una.

El harness bloquea toda ruta `.env*` (por eso la plantilla no se llama `.env.example` ni `.env.template`): el agente no puede escribir ni el `.env` real ni ninguna variante con ese prefijo. El agente sigue siendo responsable de decir qué variable hace falta, para qué y en qué rebanada; el Dueño pega los valores en `.env`.

## Quién las lee

`src/main.py` (composition root) es el único módulo que carga el `.env` y lee las variables: resuelve las dependencias y las inyecta ya construidas en los adapters. El Core nunca lee variables de entorno (regla 12 de architecture.md) y los adapters tampoco: reciben lo que necesitan por constructor. La carga se hace con `python-dotenv`.

Los nombres de las variables previstas, rebanada por rebanada, están en [infraestructura.md](./infraestructura.md).
