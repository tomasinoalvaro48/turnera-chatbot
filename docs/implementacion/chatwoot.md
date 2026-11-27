# Comunicación con Chatwoot

Versión de la instancia de Chatwoot: `v4.17.1-ce`.

## Modelo

Se usa un *Agent Bot* de Chatwoot:

- El bot recibe los mensajes entrantes por un webhook (`outgoing_url`) que apunta a `POST /webhooks/chatwoot` de esta app.
- La app responde a la instancia de Chatwoot por la API REST con el `api_access_token` del bot.
- El Dueño es un `User` (agente humano) de Chatwoot: es a quien se le asigna la conversación cuando hay que derivarla (RNF07).

Variables de ambiente de conexión con Chatwoot: ver [env-var.md](../desarrollo/env-var.md).

### Payload de Chatwoot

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
- La firma es sobre el cuerpo crudo (el string JSON tal como llega), no sobre el objeto parseado.
- La verificación compara en tiempo constante (`hmac.compare_digest`) y rechaza un `X-Chatwoot-Timestamp` fuera de una ventana.

### Respuestas y reintentos

- Se responde `202 Accepted` cuando el evento se recibió.
- Chatwoot reintenta solo ante `429` o `500` (3 intentos, 3s de espera).
- Una firma inválida se rechaza con `401`, que no genera reintentos.

## API REST

Header de autenticación: `api_access_token`.

| Para qué | Método y ruta | Cuerpo |
| --- | --- | --- |
| Responder al cliente (RNF06) | `POST /api/v1/accounts/{cuenta}/conversations/{id}/messages` | `{"content": "...", "message_type": "outgoing"}` |
| Pasar la conversación al Dueño (RNF07) | `POST /api/v1/accounts/{cuenta}/conversations/{id}/toggle_status` | `{"status": "open"}` |
| Asignar la conversación al Dueño (RNF07) | `POST /api/v1/accounts/{cuenta}/conversations/{id}/assignments` | `{"assignee_id": <user_id>}` |

Las excepciones de `httpx` se traducen a `MensajeriaNoDisponibleError`.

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
