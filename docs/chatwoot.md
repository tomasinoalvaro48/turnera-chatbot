# Comunicación con Chatwoot

Contrato entre la app y la instancia self-hosted de Chatwoot. Es **especificación**: qué se intercambia y con qué reglas. El runbook de la instancia (compose, proxy, backups, WhatsApp Cloud) vive en el repo privado `chatwoot-selfhost`, no acá.

Versión de la instancia: `v4.17.1-ce`. Los hechos de este documento están verificados contra el código de ese tag.

## Modelo

Se usa un **Agent Bot** de Chatwoot:

- El bot recibe los mensajes entrantes por un **webhook saliente** (`outgoing_url`) que apunta a `POST /webhooks/chatwoot` de esta app.
- La app responde por la **API REST** con el `api_access_token` del bot.
- El **Dueño** es un `User` (agente humano) de Chatwoot: es a quien se le asigna la conversación cuando hay que derivarla (RNF07).

Variables de ambiente: los nombres están en `docs/env.template` y los valores en `.env`; los lee solo `src/main.py`.

| Variable | Para qué |
| --- | --- |
| `CHATWOOT_BASE_URL` | URL de la instancia (local o VPS) |
| `CHATWOOT_ACCOUNT_ID` | cuenta de Chatwoot |
| `CHATWOOT_API_TOKEN` | AccessToken del Agent Bot |
| `CHATWOOT_WEBHOOK_SECRET` | secret del Agent Bot, para verificar la firma |
| `CHATWOOT_ASSIGNEE_USER_ID` | `User#id` del Dueño |

## Entrante: el webhook (RNF01)

`POST /webhooks/chatwoot`, público. Chatwoot lo llama en cada evento; hoy solo se procesan los `message_created` con `message_type: incoming`.

### Payload usado

Del payload de Chatwoot se modelan solo los campos que hacen falta hoy (`src/infrastructure/api/dtos.py`):

| Campo | Uso |
| --- | --- |
| `event` | filtrar `message_created` |
| `message_type` | filtrar `incoming` (se ignoran los salientes del bot) |
| `content` | texto del cliente |
| `conversation.id` | id de la conversación para responder (RNF06) |

### Firma

Cada webhook viene firmado. Verificado contra `v4.17.1` (`lib/webhooks/trigger.rb`):

| Header | Contenido |
| --- | --- |
| `X-Chatwoot-Timestamp` | epoch en segundos |
| `X-Chatwoot-Signature` | `sha256=<hex>` |
| `X-Chatwoot-Delivery` | id de entrega (informativo) |

donde

```
hex = HMAC-SHA256(secret, f"{timestamp}.{cuerpo_crudo}")
```

- `secret` es `CHATWOOT_WEBHOOK_SECRET` (el `secret` del Agent Bot).
- La firma es sobre el **cuerpo crudo** (el string JSON tal como llega), no sobre el objeto parseado.
- La verificación compara en tiempo constante (`hmac.compare_digest`) y rechaza un `X-Chatwoot-Timestamp` fuera de una ventana, para cortar el replay.

### Respuestas y reintentos

- Se responde `202 Accepted` cuando el evento se recibió.
- Chatwoot **reintenta** solo ante `429` o `500` (3 intentos, 3 s de espera; `RETRYABLE_AGENT_BOT_STATUSES` en `lib/webhooks/trigger.rb`).
- Una firma inválida se rechaza con `401`, que no genera reintentos.

## Saliente: la API REST (RNF06, RNF07)

Header de autenticación: `api_access_token`.

| Para qué | Método y ruta | Cuerpo |
| --- | --- | --- |
| Responder al cliente (RNF06) | `POST /api/v1/accounts/{cuenta}/conversations/{id}/messages` | `{"content": "...", "message_type": "outgoing"}` |
| Pasar la conversación al Dueño (RNF07) | `POST /api/v1/accounts/{cuenta}/conversations/{id}/toggle_status` | `{"status": "open"}` |
| Asignar la conversación al Dueño (RNF07) | `POST /api/v1/accounts/{cuenta}/conversations/{id}/assignments` | `{"assignee_id": <user_id>}` |

Las excepciones de `httpx` se traducen a `MensajeriaNoDisponibleError` (regla 11 de [architecture.md](./architecture.md)); el Core nunca ve excepciones de la librería.

## Flujo

```
Cliente (WhatsApp)
      |
      v
Chatwoot --webhook firmado--> POST /webhooks/chatwoot --> (lógica de conversación, S4b)
                                                                |
      +---------------------------------------------------------+
      v
API REST de Chatwoot: messages (RNF06) . toggle_status + assignments (RNF07)
      |
      v
Cliente / Dueño
```

## Pendientes

- **Lógica de conversación (S4b, RNF02/RNF03):** necesita un `.feature` del Dueño. Hasta que exista, el webhook delega en un colaborador que no decide nada.
- **Contrastar el DTO con un payload real:** requiere la instancia arriba (checklist de `chatwoot-selfhost`).
