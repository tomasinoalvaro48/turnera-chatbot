# Ubicación de las variables

Las variables de ambiente se encuentran en un archivo .env en la carpeta raíz. Ese archivo está protegido por el harness y no puede ser leido ni modificado por el agente.

Para que el agente indique qué variables de entorno necesita, existe un archivo .env.example, que documenta los nombres (sin valores).

El harness bloquea la escritura de `.env.example` igual que la de `.env`: el agente propone los nombres y el Dueño los pega. El agente sigue siendo responsable de decir qué variable hace falta, para qué y en qué rebanada.

## Quién las lee

`src/main.py` (composition root) es el único módulo que carga el `.env` y lee las variables: resuelve las dependencias y las inyecta ya construidas en los adapters. El Core nunca lee variables de entorno (regla 12 de architecture.md) y los adapters tampoco: reciben lo que necesitan por constructor. La carga se hace con `python-dotenv`.

Los nombres de las variables previstas, rebanada por rebanada, están en [infraestructura.md](./infraestructura.md).
