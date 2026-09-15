"""Controlador del webhook de Chatwoot (RNF01).

Solo traduce: valida el payload, extrae el mensaje y lo delega (regla 7 de
docs/architecture.md). No decide que hacer con el mensaje: eso es la logica de
conversacion, que todavia no existe (RNF02 y RNF03, rebanada S4b).
"""

from typing import Protocol

from fastapi import APIRouter, Depends, Request

from infrastructure.api.dtos import (
    EVENTO_DE_MENSAJE,
    MENSAJE_ENTRANTE,
    MensajeEntrante,
    PayloadDeChatwoot,
)

router = APIRouter()

RESPUESTA_RECIBIDO = {"estado": "recibido"}


class ProcesadorDeMensajes(Protocol):
    """Lo que el webhook necesita del resto del sistema.

    En S4b lo implementa el caso de uso de conversacion. Mientras tanto, el composition
    root inyecta un colaborador que registra el mensaje y no decide nada.
    """

    def procesar(self, mensaje: MensajeEntrante) -> None:
        """Hace lo que corresponda con el mensaje del cliente."""


def obtener_procesador(request: Request) -> ProcesadorDeMensajes:
    """Devuelve el colaborador que inyecto `create_app`."""
    return request.app.state.procesar


@router.post("/webhooks/chatwoot", status_code=202)
def recibir_webhook(
    payload: PayloadDeChatwoot,
    procesador: ProcesadorDeMensajes = Depends(obtener_procesador),
) -> dict[str, str]:
    """Recibe un evento de Chatwoot y delega los mensajes entrantes del cliente."""
    if payload.event != EVENTO_DE_MENSAJE or payload.message_type != MENSAJE_ENTRANTE:
        return RESPUESTA_RECIBIDO

    procesador.procesar(
        MensajeEntrante(
            conversacion_id=payload.conversation.id,
            texto=payload.content or "",
        )
    )
    return RESPUESTA_RECIBIDO
