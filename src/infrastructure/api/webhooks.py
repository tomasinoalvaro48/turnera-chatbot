"""Controlador del webhook de Chatwoot (RNF01).

Solo traduce: verifica la firma, valida el payload, extrae el mensaje y lo delega (regla 7 de
docs/desarrollo/arquitectura.md). No decide que hacer con el mensaje: eso es la logica de conversacion,
que todavia no existe (RNF02 y RNF03, rebanada S4b).

La firma sigue el contrato de docs/implementacion/chatwoot.md y se verifico contra Chatwoot v4.17.1.

Se registra por consola lo que llega y lo que se rechaza: es lo que permite verificar la
integracion contra la instancia de `chatwoot-selfhost` (docs/implementacion/infraestructura.md).
"""

import logging
from typing import Protocol

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import ValidationError

from infrastructure.api.dtos import (
    EVENTO_DE_MENSAJE,
    MENSAJE_ENTRANTE,
    MensajeEntrante,
    PayloadDeChatwoot,
)
from infrastructure.api.firma_de_chatwoot import firma_valida

router = APIRouter()
logger = logging.getLogger(__name__)

RESPUESTA_RECIBIDO = {"estado": "recibido"}

CABECERA_DE_MARCA = "X-Chatwoot-Timestamp"
CABECERA_DE_FIRMA = "X-Chatwoot-Signature"
MENSAJE_FIRMA_INVALIDA = "Firma de webhook invalida"
MENSAJE_PAYLOAD_INVALIDO = "Payload de webhook invalido"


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


async def payload_verificado(request: Request) -> PayloadDeChatwoot:
    """Verifica la firma sobre el cuerpo crudo y recien despues interpreta el payload.

    El orden importa: primero se autentica el origen y despues se valida el contenido, asi
    que un payload invalido sin firma valida se rechaza con 401 y no con 422.
    """
    cuerpo = await request.body()
    # El payload crudo sirve para contrastar el DTO contra una instancia real (docs/implementacion/chatwoot.md,
    # "Contrastar el DTO con un payload real"). Es dato personal del cliente: va en DEBUG.
    logger.debug("Payload crudo de Chatwoot: %s", cuerpo.decode("utf-8", errors="replace"))

    if not firma_valida(
        request.app.state.secreto_webhook,
        request.headers.get(CABECERA_DE_MARCA),
        request.headers.get(CABECERA_DE_FIRMA),
        cuerpo,
    ):
        # No se registra el cuerpo: puede traer datos del cliente y no hace falta para depurar.
        logger.warning("Webhook rechazado: la firma no valida")
        raise HTTPException(status_code=401, detail=MENSAJE_FIRMA_INVALIDA)

    try:
        return PayloadDeChatwoot.model_validate_json(cuerpo)
    except ValidationError as error:
        # Solo las rutas de los campos que fallaron, nunca los valores.
        logger.warning(
            "Webhook rechazado: payload invalido en %s",
            [list(falla["loc"]) for falla in error.errors()],
        )
        raise HTTPException(status_code=422, detail=MENSAJE_PAYLOAD_INVALIDO) from error


@router.post("/webhooks/chatwoot", status_code=202)
def recibir_webhook(
    payload: PayloadDeChatwoot = Depends(payload_verificado),
    procesador: ProcesadorDeMensajes = Depends(obtener_procesador),
) -> dict[str, str]:
    """Recibe un evento de Chatwoot y delega los mensajes entrantes del cliente."""
    if payload.event != EVENTO_DE_MENSAJE or payload.message_type != MENSAJE_ENTRANTE:
        logger.debug("Evento ignorado: %s (%s)", payload.event, payload.message_type)
        return RESPUESTA_RECIBIDO

    # El texto es dato personal del cliente: sirve para depurar la integracion, pero en
    # produccion con clientes reales esta linea baja a DEBUG o se retira.
    logger.info(
        "Mensaje entrante de la conversacion %s: %r",
        payload.conversation.id,
        payload.content or "",
    )

    procesador.procesar(
        MensajeEntrante(
            conversacion_id=payload.conversation.id,
            texto=payload.content or "",
            telefono=payload.sender.phone_number if payload.sender else None,
        )
    )
    return RESPUESTA_RECIBIDO
