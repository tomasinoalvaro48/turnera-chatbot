# Descripción de la Arquitectura

El proyecto se desarrolla en Python. Esto permite facilidad de comprensión, velocidad de desarrollo y facilita el uso de las APIs. 

Vamos a realizar el flujo usando TDD y SBE. La idea es utilizar un agente local usando un agente de IA con [pi](https://pi.dev/) para administrar el agente mediante la terminal. Integraremos el harness de [gentle-pi](https://github.com/Gentleman-Programming/gentle-pi) para cumplir con el flujo de TDD y SBE. Las pruebas correspondientes al desarrollo TDD se van a relaizar usando *pytest*.

Se utiliza una *Arquitectura Hexagonal*. Se elige esta arquitectura porque frecuentemente se elige cambiar de tecnologías utilizadas en este tipo de proyectos. Esta nos va a permitir tener mayor control y escalabilidad a la hora de manejar las tecnologías usadas para la persistencia de datos, el envío/recepción de mensajes y los cambios en los valores de los datos básicos del dominio del proyecto (configuraciones hechas por el Dueño). 

Así contamos con los Puertos (Ports) que se encargan de distintas tareas:
1. *messaging_port.py*: integración con la capa de mensajería (Chatwoot). Todavía no existe: se crea en la rebanada S4a (ver [infraestructura.md](./infraestructura.md)).
2. *calendar_port.py*: integración con la capa de persistencia de datos de los turnos en calendario (Google Calendar).
3. *agenda_port.py*: integración con la capa de persistencia de la configuración del negocio (Google Sheets). Antes figuraba como *config_port.py*.
4. *clock_port.py*: el reloj del sistema, para que el Core no dependa de la hora real ni lea el reloj por su cuenta.

```
/proyecto-turnos
    ├── /docs
    |     ├── architecture.md        # Explicación de la arquitectura
    |     ├── git-guide.md           # Explicación del flujo de trabajo de git
    |     └── requirements.md        # Listado inicial de requerimientos
    |
    ├── /src
    │     ├── /core
    │     │     ├── /domain          # Entidades puras (Turno, Cliente)
    │     │     ├── /ports           # Interfaces (Protocolos)
    │     │     └── /use_cases       # Lógica de negocio
    │     ├── /infrastructure
    │     │     ├── /adapters        # Clientes externos (Google Calendar, Sheets, Chatwoot)
    │     │     └── /api             # FastAPI (Controlador de Webhooks)
    │     └── main.py                # Arranque de la aplicación
    |
    └── .env
```

Las reglas son: 
1. El Core (Dominio) debe contener solo las reglas de negocio, no debe contener lógica de FastAPI, Google Calendar o WhatsApp. 
2. Las flechas de dependencia siempre apuntan hacia el Core. `infrastructure` puede importar de `core`, pero `core` nunca puede importar de `infrastructure` ni de `api`. Si el Core necesita algo externo, lo pide a través de un Port (interfaz), nunca importando el adapter directo.
3. Cada `port` es una interfaz/Protocol abstracta (ej. `CalendarPort`, `NotificationPort`) que declara *qué* se necesita, no *cómo* se hace. Los `use_cases` dependen del Port, nunca de la clase concreta de Google Calendar o Chatwoot.
4. Un adapter por integración externa: cada servicio externo (Google Calendar, Sheets, Chatwoot/WhatsApp) tiene su propio adapter en `infrastructure/adapters`, que implementa el Port correspondiente. Si mañana cambias de Google Calendar a Calendly, solo se reescribe el adapter — el Core no se toca.
5. `Turno` y `Cliente` son clases/dataclasses puras (o Pydantic sin dependencias de infraestructura). No tienen métodos como `.save()` ni saben nada de Google Sheets, bases de datos, o serialización HTTP.
6. Un caso de uso como `AgendarTurno` coordina entidades y Ports (ej. "verificar disponibilidad → crear evento → notificar cliente"), pero no contiene código de requests HTTP, parsing de JSON de terceros, ni queries.
7. Los endpoints/webhooks solo traducen HTTP ↔ llamadas a `use_cases`. No deben contener lógica de negocio (ej. validar si un turno se solapa con otro va en el Core, no en el controller).
8. En `main.py` es el único lugar donde se "conectan" los adapters concretos con los Ports que esperan los use_cases (composition root). Ningún otro módulo debe instanciar un adapter concreto directamente.
9. Los DTOs de entrada/salida de FastAPI no son las entidades del dominio. Define modelos Pydantic específicos para la API (`TurnoRequestDTO`, `TurnoResponseDTO`) y mapea explícitamente hacia/desde las entidades del Core. Evita que un cambio en el schema de la API rompa el dominio, y viceversa.
10. Los `use_cases` deben poder testearse con mocks/fakes de los Ports (sin llamar a Google Calendar ni Chatwoto real). Si un test de lógica de negocio necesita mockear `requests` o `httpx`, es señal de que algo se filtró al Core.
11. Si un adapter externo falla (ej. Google Calendar API caída), el adapter traduce esa excepción externa a una excepción/resultado propio del dominio (ej. `CalendarUnavailableError`), en vez de dejar que excepciones específicas de la librería externa se propaguen hasta el use_case o el controller.
12. Las variables de configuración y secretos solo se encuentran en `infrastructure`/`.env`. El Core nunca lee variables de entorno directamente ni conoce credenciales; si un adapter necesita una API key, se la inyectan al construirlo en `main.py`.

Este trabajo dará como resultado las distintas *pull requests* que van a ser revisadas y validadas (ver [git-guide.md](./git-guide.md)).

La capa `infrastructure` (adapters, API y composition root), su configuración y su política de pruebas se detallan en [infraestructura.md](./infraestructura.md).
