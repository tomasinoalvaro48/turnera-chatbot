# Chatwoot self-hosted

Decisión: en lugar de Chatwoot Cloud —cuya API requiere plan pago—, Chatwoot corre en un servidor propio. La API REST es la misma que consume el adapter `ChatwootMessaging` (RNF06, RNF07) y el webhook sigue siendo el punto de entrada del sistema (RNF01).

**La definición de la instancia vive en su propio repo privado: [chatwoot-selfhost](https://github.com/tomasinoalvaro48/chatwoot-selfhost)**, hermano de este proyecto: compose pineado, `Caddyfile`, scripts de backup y runbook. Este documento es la guía; ese repo es la fuente de verdad de la configuración.

Los comandos y las variables salen de los archivos oficiales del repo de Chatwoot (`docker-compose.production.yaml`, `.env.example`, `docker/entrypoints/rails.sh`) y de <https://www.chatwoot.com/docs/self-hosted/deployment/docker>. Los pasos marcados **verificar** dependen de la versión de la interfaz y hay que confirmarlos en la instancia.

## 0. Decisiones (ya tomadas)

| Decisión | Definido |
| --- | --- |
| Dónde corre | **Local por ahora** (Docker en la máquina del Dueño, `http://localhost:3000`); después un VPS con dominio y HTTPS |
| Edición | **Community, pineada**: `chatwoot/chatwoot:v4.17.1-ce`. El tag `foss` ya no se publica con ese nombre: los tags Community son `-ce` |
| Con qué token habla el backend | **Token de usuario** por ahora; el Agent Bot se evalúa en S4b |

Verificación de que la edición Community sirve: las rutas que usamos (`resources :messages` y `post :toggle_status`) están en el `config/routes.rb` del core —hay un solo `namespace :enterprise` en todo el archivo— y los controladores `conversations_controller.rb` y `conversations/messages_controller.rb` no tienen ninguna referencia a `enterprise`. La API no está gateada por Enterprise.

## 1. Requisitos

- Docker ≥ 20.10.10 y Docker Compose ≥ v2.14.1: `docker compose version`.
- 4 GB de RAM y 2 vCPU como mínimo razonable. El compose levanta cuatro servicios: `rails`, `sidekiq`, `postgres` (pgvector/pg16) y `redis`.
- Un dominio (por ejemplo `chatwoot.tudominio.com`) apuntando a la IP del servidor.
- Puertos 80 y 443 libres para el reverse proxy del paso 8.

## 2. Instalar Docker

Ejemplo en Ubuntu, tomado de la doc oficial:

```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo apt install docker-compose-plugin
```

## 3. Los archivos

No se clona el repo de Chatwoot: se usa la imagen oficial pineada con el compose propio, que ya está en el repo de la instancia.

```bash
git clone https://github.com/tomasinoalvaro48/chatwoot-selfhost.git
cd chatwoot-selfhost
```

Los archivos oficiales (`docker-compose.production.yaml`, `.env.example`) se tomaron como referencia **una sola vez**, para no arrastrar cambios de upstream a nuestra configuración. En ese repo también están el `Caddyfile` y los scripts de backup y restore.

## 4. Configurar las variables

```bash
cp .env.example .env      # .env.example lo mantiene el Dueno: el harness del agente bloquea esa ruta
openssl rand -hex 64      # valor para SECRET_KEY_BASE (alphanumérico, sin símbolos)
```

| Variable | Dónde | Valor |
| --- | --- | --- |
| `FRONTEND_URL` | `.env` | `http://localhost:3000` en local; `https://chatwoot.tudominio.com` en un VPS |
| `SECRET_KEY_BASE` | `.env` | el resultado de `openssl rand -hex 64` |
| `REDIS_PASSWORD` | `.env` | una password propia |
| `POSTGRES_PASSWORD` | `.env` | password propia. Nuestro compose la lee de `.env`; el oficial la tiene escrita dentro del compose |
| `FORCE_SSL` | `.env` | `true` cuando el HTTPS del paso 8 ya funcione |
| `ENABLE_ACCOUNT_SIGNUP` | `.env` | `false` en un servidor público; dejalo en `true` solo mientras creás el primer usuario (paso 9) |
| `SMTP_*` | `.env` | opcional: sin SMTP no salen mails (invitaciones, notificaciones) |

## 5. Preparar la base

```bash
docker compose run --rm rails bundle exec rails db:chatwoot_prepare
```

Este comando se vuelve a correr **cada vez** que actualices las imágenes: es el que aplica las migraciones.

## 6. Levantar los servicios

```bash
docker compose up -d
docker compose ps
```

## 7. Verificar

```bash
curl -I localhost:3000/api      # espera 200
```

El compose oficial bindea `127.0.0.1:3000`, así que la instancia **no** queda expuesta a internet: para eso hace falta el paso 8.

## 8. HTTPS con un reverse proxy

Ejemplo con Caddy, que saca el certificado solo:

```
chatwoot.tudominio.com {
    reverse_proxy 127.0.0.1:3000
}
```

La doc oficial recomienda Nginx + certbot; cualquiera de los dos sirve. Cuando el dominio responda por HTTPS, poné `FORCE_SSL=true` en `.env` y reiniciá el contenedor de `rails`.

## 9. Primer usuario y cuenta

1. Con `ENABLE_ACCOUNT_SIGNUP=true`, entrá a `https://chatwoot.tudominio.com` y creá tu usuario y tu cuenta.
2. Volvé a poner `ENABLE_ACCOUNT_SIGNUP=false` y reiniciá `rails`.
3. Si más adelante hace falta crear usuarios sin signup, la consola de Rails se abre así (comando de la doc oficial):

```bash
docker exec -it $(basename $(pwd))-rails-1 sh -c 'RAILS_ENV=production bundle exec rails c'
```

## 10. Canal de WhatsApp

Chatwoot recibe los mensajes por un inbox de tipo **WhatsApp Cloud** (Meta Cloud API). De tu lado de Meta hacen falta la app, el número de WhatsApp Business y un token permanente. **Verificar** el nombre exacto del canal en tu versión: `Settings → Inboxes → Add inbox`.

Para probar nuestra API **sin** depender de Meta, Chatwoot tiene un inbox de tipo **API** que permite simular mensajes desde la interfaz. **Verificar** que exista en tu versión.

## 11. Los datos que van a nuestro `.env`

| Variable nuestra | De dónde sale |
| --- | --- |
| `CHATWOOT_BASE_URL` | `https://chatwoot.tudominio.com` |
| `CHATWOOT_ACCOUNT_ID` | El número que aparece en la URL del panel: `/app/accounts/1/...` |
| `CHATWOOT_API_TOKEN` | Profile → Access Token (token de usuario), o el token del Agent Bot |

## 12. El webhook de Chatwoot hacia nuestro backend

Chatwoot tiene que avisarle a nuestro backend de cada mensaje entrante (RNF01). Se configura desde la instancia (Integrations → Webhooks; **verificar** el nombre en tu versión) apuntando a:

```
https://<nuestro-backend>/webhooks/chatwoot
```

Como el backend todavía no está desplegado, para probar de punta a punta hay dos caminos:

- un túnel que le dé una URL HTTPS pública a tu `uvicorn` local (`cloudflared tunnel --url http://localhost:8000` o ngrok);
- o, si Chatwoot corre en la misma máquina que el backend, apuntar el webhook a la IP del host vista desde el contenedor.

Queda pendiente una decisión de seguridad: hoy el endpoint es público y no verifica el origen del pedido (está anotado en [infraestructura.md](./infraestructura.md)).

## 13. Actualizaciones

```bash
docker compose pull
docker compose run --rm rails bundle exec rails db:chatwoot_prepare
docker compose up -d
```

Antes de actualizar, backup de los volúmenes `postgres_data` y `storage_data`; la doc oficial tiene una guía de backup y restauración.

## Lo que falta decidir

1. ¿VPS con dominio o tu máquina para la primera prueba?
2. ¿`latest` o `foss`?
3. ¿Tenés listo el lado de Meta (WhatsApp Cloud API) o arrancamos con un inbox de API para probar el adapter?
4. ¿Token de usuario o Agent Bot como `CHATWOOT_API_TOKEN`?
