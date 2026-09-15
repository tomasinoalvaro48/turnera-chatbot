"""App de FastAPI: arma los controladores y expone el colaborador inyectado.

`create_app` recibe el procesador de mensajes en vez de buscarlo: los tests inyectan uno
falso y el composition root el real (docs/infraestructura.md).
"""

from fastapi import APIRouter, FastAPI

from infrastructure.api.webhooks import ProcesadorDeMensajes, router as router_de_webhooks

router_de_health = APIRouter()


@router_de_health.get("/health")
def health() -> dict[str, str]:
    """Confirma que la app arranco."""
    return {"estado": "ok"}


def create_app(procesar: ProcesadorDeMensajes) -> FastAPI:
    """Construye la app con el colaborador que procesa los mensajes."""
    app = FastAPI(title="proyecto-turnos")
    app.state.procesar = procesar
    app.include_router(router_de_health)
    app.include_router(router_de_webhooks)
    return app
