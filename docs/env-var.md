# Ubicación de las variables

Las variables de ambiente se encuentran en un archivo .env en la carpeta raíz. Ese archivo está protegido por el harness y no puede ser leido ni modificado por el agente.

Para que el agente indique qué variables de entorno necesita, se crea un archivo .env.example, el cual no está protegido y puede ser modificado por el agente para indicar las variables de entorno que necesita en el archivo .env para el funcionamiento del proyecto.

## Quién las lee

`src/main.py` (composition root) es el único módulo que carga el `.env` y lee las variables: resuelve las dependencias y las inyecta ya construidas en los adapters. El Core nunca lee variables de entorno (regla 12 de architecture.md) y los adapters tampoco: reciben lo que necesitan por constructor. La carga se hace con `python-dotenv`.

Los nombres de las variables previstas, rebanada por rebanada, están en [infraestructura.md](./infraestructura.md).
