"""Tests de integracion del webhook de Chatwoot (RNF01).

Fase 2 de docs/testing-strategy.md: se mockea el colaborador que procesa el mensaje y
solo se prueba el mapeo del payload y los codigos de respuesta. Estos tests no evaluan
logica de negocio: la conversacion (RNF02, RNF03) llega en S4b.
"""

from fastapi.testclient import TestClient

from infrastructure.api.app import create_app
from infrastructure.api.dtos import MensajeEntrante

UN_MENSAJE_ENTRANTE = {
    "event": "message_created",
    "message_type": "incoming",
    "content": "Hola, quiero un turno",
    "conversation": {"id": 7},
}


class ProcesadorFalso:
    """Colaborador de prueba: registra los mensajes que recibe."""

    def __init__(self) -> None:
        self.mensajes: list[MensajeEntrante] = []

    def procesar(self, mensaje: MensajeEntrante) -> None:
        self.mensajes.append(mensaje)


def un_cliente() -> tuple[TestClient, ProcesadorFalso]:
    procesador = ProcesadorFalso()
    return TestClient(create_app(procesador)), procesador


def test_acepta_un_mensaje_entrante_y_lo_delega():
    cliente, procesador = un_cliente()

    respuesta = cliente.post("/webhooks/chatwoot", json=UN_MENSAJE_ENTRANTE)

    assert respuesta.status_code == 202
    assert respuesta.json() == {"estado": "recibido"}
    assert procesador.mensajes == [
        MensajeEntrante(conversacion_id=7, texto="Hola, quiero un turno"),
    ]


def test_rechaza_un_payload_sin_evento():
    cliente, procesador = un_cliente()

    respuesta = cliente.post("/webhooks/chatwoot", json={"conversation": {"id": 7}})

    assert respuesta.status_code == 422
    assert procesador.mensajes == []


def test_ignora_los_mensajes_salientes_del_bot():
    """RNF01: el webhook es para mensajes entrantes; los del bot no se procesan."""
    cliente, procesador = un_cliente()

    respuesta = cliente.post(
        "/webhooks/chatwoot",
        json={**UN_MENSAJE_ENTRANTE, "message_type": "outgoing"},
    )

    assert respuesta.status_code == 202
    assert procesador.mensajes == []


# TRIANGULATE: bordes del payload que la especificacion no ejemplifica.


def test_ignora_los_eventos_que_no_son_mensajes():
    cliente, procesador = un_cliente()

    respuesta = cliente.post(
        "/webhooks/chatwoot",
        json={**UN_MENSAJE_ENTRANTE, "event": "conversation_updated"},
    )

    assert respuesta.status_code == 202
    assert procesador.mensajes == []


def test_un_mensaje_sin_texto_se_delega_con_texto_vacio():
    """Chatwoot puede mandar un mensaje sin `content`, por ejemplo un adjunto."""
    cliente, procesador = un_cliente()

    respuesta = cliente.post(
        "/webhooks/chatwoot",
        json={**UN_MENSAJE_ENTRANTE, "content": None},
    )

    assert respuesta.status_code == 202
    assert procesador.mensajes == [MensajeEntrante(conversacion_id=7, texto="")]
