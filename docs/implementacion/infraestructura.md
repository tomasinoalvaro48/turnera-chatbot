# Infraestructura

Cómo se conecta el Core con el mundo exterior: adapters, API, composition root, secretos y política de pruebas. Es la guía del hito de infraestructura y el orden de las rebanadas está al final.

## Capas y ubicación

- `src/core/` — dominio, puertos y casos de uso. **No cambia** en este hito y sigue con TDD y SBE.
- `src/infrastructure/adapters/` — un archivo por integración externa, implementando el Port que le corresponde.
- `src/infrastructure/api/` — FastAPI: DTOs (Pydantic) y controladores.
- `src/main.py` — composition root: el único lugar que lee configuración y construye adapters concretos (regla 8 de [arquitectura.md](../desarrollo/arquitectura.md)).

Siguen valiendo las reglas ya escritas: el Core no importa infraestructura, los adapters traducen las excepciones externas (regla 11), los DTOs de la API no son entidades del dominio (regla 9) y el Core nunca lee variables de entorno (regla 12).

## Puertos y adapters

| Port (Core) | Adapter | Rebanada |
| --- | --- | --- |
| `ClockPort` | `system_clock.py`: reloj del sistema en la zona de `TIMEZONE` | S1 |
| `AgendaPort` | `in_memory_agenda.py` (desarrollo) → `google_sheets.py` | S1 → S3 |
| `CalendarPort` | `in_memory_calendar.py` (desarrollo) → `google_calendar.py` | S1 → S2 |
| `MessagingPort` | `chatwoot.py` (con `httpx`) | S4a |
| `ConversacionPort` | `in_memory_conversacion.py` (desarrollo) → por decidir | S4b |
| `InterpretadorDeMensajes` | `interpretador_de_reglas.py` (reglas) → adapter del LLM | S4b |

Los adapters `in_memory_*` existen para poder levantar y probar la app sin credenciales ni red, y quedan para el desarrollo local después.

`ConversacionPort` e `InterpretadorDeMensajes` son los puertos de la conversación (RNF02 y RNF03):
el primero guarda el paso de la charla, el segundo traduce el texto del cliente, y los dos viven en
el Core con su adapter concreto inyectado desde `main.py` (docs/implementacion/conversacion.md).

### Nombres alineados

[arquitectura.md](../desarrollo/arquitectura.md) nombraba `config_port.py` y `messaging_port.py`; el código tiene `agenda_port.py` y `clock_port.py`. Se adopta el nombre del código: **`AgendaPort` es el puerto de la configuración del negocio** (Google Sheets), y `ClockPort` es el reloj.

Convención de nombres: los módulos de Core van en español (`franja_horaria.py`, `registrar_turno.py`); los puertos y los adapters llevan el nombre de la integración en inglés (`calendar_port.py`, `chatwoot.py`, `system_clock.py`).

## Configuración y secretos

- Las variables viven en `.env`, que no se versiona (ya está en `.gitignore`). `docs/env.template` documenta **nombres**, nunca valores, y lo mantiene el agente (ver [env-var.md](../desarrollo/env-var.md)).
- **El único que lee `.env` es `src/main.py`**: carga el archivo, resuelve las dependencias y las inyecta ya construidas. Ningún adapter lee el ambiente por su cuenta y el Core no sabe que existen variables de entorno.
- La carga se hace con `python-dotenv` (`load_dotenv()` en `main.py`), que es la forma estándar (12-factor) y la que `uvicorn` espera.
- Si falta alguna variable de Chatwoot, la app arranca igual con una mensajería que falla recién al usarse (`MensajeriaSinConfigurar` en `main.py`): el desarrollo local y los tests no dependen del token.
- Orden de integración acordado: **Chatwoot → Google Calendar → Google Sheets**.
- Chatwoot es **self-hosted** (la API de Cloud requiere plan pago), con la imagen Community pineada. La definición de la instancia y su runbook viven en su repo propio, `chatwoot-selfhost`: no son parte de esta documentación. `CHATWOOT_BASE_URL` apunta a esa instancia.

Variables previstas (se agregan a `docs/env.template` cuando llega cada rebanada):

| Variable | Rebanada | Para qué |
| --- | --- | --- |
| `TIMEZONE` | ya existe | zona del negocio para el reloj y los `datetime` tz-aware |
| `CHATWOOT_BASE_URL`, `CHATWOOT_ACCOUNT_ID`, `CHATWOOT_API_TOKEN` | S4a | API REST de Chatwoot (RNF06, RNF07) |
| `CHATWOOT_WEBHOOK_SECRET` | S4c | verificar la firma de los webhooks entrantes (RNF01); contrato en [chatwoot.md](./chatwoot.md) |
| `CHATWOOT_ASSIGNEE_USER_ID` | S4c | asignar al Dueño la conversación derivada (RNF07) |
| `GOOGLE_SERVICE_ACCOUNT_JSON`, `GOOGLE_CALENDAR_ID` | S2 | service account y calendario del negocio (RNF04, RNF05) |
| `GOOGLE_SHEETS_ID` | S3 | planilla de configuración (RNF10) |
| `LOG_LEVEL` | transversal | nivel de los logs de consola (por defecto `INFO`) |

## Observabilidad

Los logs de consola se configuran **solo en `src/main.py`** (`configurar_logs`, con
`logging.basicConfig`): el nivel sale de `LOG_LEVEL` y por defecto es `INFO`. Los demás módulos piden
su `logger` y nada más; no arman handlers ni formato.

Sirven para verificar la integración a mano contra la instancia de `chatwoot-selfhost`: al arrancar
se registra la zona horaria, los adapters en memoria y si Chatwoot quedó configurado; en el webhook,
cada mensaje entrante, cada firma rechazada y cada payload inválido; y en el adapter de Chatwoot,
cada llamada saliente con su código de respuesta.

- **Nunca se registra el token ni el secret del webhook**, y el rechazo por firma no registra el
  cuerpo crudo.
- El texto del cliente es dato personal: las líneas que lo incluyen bajan a `DEBUG` o se retiran
  cuando la instancia atienda clientes reales.

## API

`POST /webhooks/chatwoot` es el punto de entrada del sistema (RNF01). En S1 llega el **transporte**: DTOs del payload, validación y códigos de respuesta. En S4c se agrega la verificación de la firma del Agent Bot (`X-Chatwoot-Signature`); el contrato está en [chatwoot.md](./chatwoot.md).

La lógica de conversación (RNF02, RNF03: intención y contexto de la charla) es Core y está en curso
con la especificación del Dueño: el endpoint delega en `ProcesadorDeConversacion`, que traduce el DTO
a la llamada de `PedirTurno` y responde `202`. El vocabulario del intérprete de reglas crece con
cada `.feature` de `/features/conversacion` (docs/implementacion/conversacion.md).

`GET /health` existe para verificar el arranque y el wiring.

Los DTOs de la API viven en `dtos.py` y se mapean explícitamente contra el Core (regla 9). El payload del webhook se modela con los campos que hacen falta hoy y se contrasta contra un payload real de Chatwoot en S4a.

## Política de pruebas

- **API (integración, Fase 2 de [testing.md](../desarrollo/testing.md)):** se mockea el caso de uso o el colaborador inyectado y se prueba el mapeo DTO ↔ Core y los códigos de respuesta (payload inválido, evento aceptado) con el `TestClient` de FastAPI.
- **Adapters (excluidos):** no se prueban contra servicios reales. La traducción de excepciones de la regla 11 sí se prueba, con un cliente falso inyectado.
- **Core:** sin cambios; TDD y SBE como hasta ahora.

## Dependencias

Runtime, declaradas en `pyproject.toml`: `tzdata` (ya estaba), `fastapi`, `uvicorn`, `pydantic`, `python-dotenv`. Después: `httpx` para Chatwoot (S4a) y `google-api-python-client` + `google-auth` (S2/S3).

Dev: `pytest` (ya estaba) más `httpx`, que es lo que necesita el `TestClient` de FastAPI.

Las versiones nuevas se declaran fijadas (`==`), como `tzdata` y `pytest`: el entorno de desarrollo y el de despliegue tienen que resolver exactamente lo mismo.

## Rebanadas

| # | Rebanada | Estado |
| --- | --- | --- |
| S0 | Este documento y la alineación de `arquitectura.md` y `env-var.md` | mergeado (PR #23) |
| S1 | `main.py`, API (webhook y health), `ClockPort`, adapters en memoria y tests de integración | mergeado (PR #27) |
| S4a | `MessagingPort` y adapter de Chatwoot (responder por RNF06 y derivar a humano por RNF07) | mergeado (PR #29) |
| S2 | Adapter de Google Calendar (`CalendarPort`) | siguiente |
| S3 | Adapter de Google Sheets (`AgendaPort`) | necesita el formato de la planilla (Dueño) |
| S4b | Intención y contexto de la conversación (RNF02, RNF03) | en curso: `PedirTurno` con el intérprete de reglas |
| S4c | Verificación de la firma del webhook (RNF01) y asignación al Dueño (RNF07) | en curso |
