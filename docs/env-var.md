# Ubicación de las variables

Las variables de ambiente se encuentran en un archivo .env en la carpeta raíz. Ese archivo está protegido por el harness y no puede ser leido ni modificado por el agente.

Para que el agente indique qué variables de entorno necesita, se crea un archivo .env.example, el cual no está protegido y puede ser modificado por el agente para indicar las variables de entorno que necesita en el archivo .env para el funcionamiento del proyecto.