"""App de FastAPI: arma los controladores y expone el colaborador inyectado.

`create_app` recibe el procesador de mensajes y el secret del webhook en vez de buscarlos:
los tests inyectan valores falsos y el composition root los reales (docs/implementacion/infraestructura.md).
El secret es con lo que se verifica la firma de los webhooks de Chatwoot (RNF01).
"""

from fastapi import APIRouter, FastAPI

from infrastructure.api.webhooks import ProcesadorDeMensajes, router as router_de_webhooks

router_de_health = APIRouter()


@router_de_health.get("/health")
def health() -> dict[str, str]:
    """Confirma que la app arranco."""
    return {"estado": "ok"}


def create_app(procesar: ProcesadorDeMensajes, secreto_webhook: str) -> FastAPI:
    """Construye la app con el colaborador que procesa los mensajes y el secret del webhook."""
    app = FastAPI(title="proyecto-turnos")
    app.state.procesar = procesar
    app.state.secreto_webhook = secreto_webhook
    app.include_router(router_de_health)
    app.include_router(router_de_webhooks)
    return app
