"""DTOs de la API.

No son entidades del dominio (regla 9 de docs/architecture.md): `PayloadDeChatwoot` es
el schema externo y `MensajeEntrante` es lo que el transporte le entrega a la logica de
conversacion. El mapeo es explicito para que un cambio de Chatwoot no toque el Core.

Del payload de Chatwoot se modelan los campos que hacen falta hoy; se amplia en S4a,
contrastandolo contra un payload real.
"""

from dataclasses import dataclass

from pydantic import BaseModel

EVENTO_DE_MENSAJE = "message_created"
MENSAJE_ENTRANTE = "incoming"


class ConversacionDeChatwoot(BaseModel):
    """Conversacion de Chatwoot: por ahora solo el id, que es lo que necesita RNF06."""

    id: int


class PayloadDeChatwoot(BaseModel):
    """Payload del webhook de Chatwoot (RNF01)."""

    event: str
    message_type: str | None = None
    content: str | None = None
    conversation: ConversacionDeChatwoot


@dataclass(frozen=True)
class MensajeEntrante:
    """Mensaje del cliente listo para la logica de conversacion (RNF02, S4b)."""

    conversacion_id: int
    texto: str
