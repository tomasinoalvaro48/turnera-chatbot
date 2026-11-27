"""Tests de integracion del webhook de Chatwoot (RNF01).

Fase 2 de docs/desarrollo/testing.md: se mockea el colaborador que procesa el mensaje y solo
se prueba el transporte: verificacion de la firma, mapeo del payload y codigos de respuesta.
Estos tests no evaluan logica de negocio: la conversacion (RNF02, RNF03) llega en S4b.

La firma sigue el contrato de docs/implementacion/chatwoot.md: HMAC-SHA256 de "<marca>.<cuerpo_crudo>" con el
secret del Agent Bot, en las cabeceras X-Chatwoot-Timestamp y X-Chatwoot-Signature.
"""

import hashlib
import hmac
import json
import time

from fastapi.testclient import TestClient

from infrastructure.api.app import create_app
from infrastructure.api.dtos import MensajeEntrante

SECRETO = "secreto-de-prueba"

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


def un_cliente(secreto: str = SECRETO) -> tuple[TestClient, ProcesadorFalso]:
    procesador = ProcesadorFalso()
    return TestClient(create_app(procesador, secreto)), procesador


def firmar(cuerpo: bytes, marca: int, secreto: str = SECRETO) -> str:
    """Firma un cuerpo crudo como lo hace Chatwoot (docs/implementacion/chatwoot.md)."""
    mensaje = f"{marca}".encode("utf-8") + b"." + cuerpo
    hexdigest = hmac.new(secreto.encode("utf-8"), mensaje, hashlib.sha256).hexdigest()
    return f"sha256={hexdigest}"


def cuerpo_firmado(
    payload: dict,
    *,
    marca: int | None = None,
    secreto: str = SECRETO,
    firma: str | None = None,
) -> tuple[bytes, dict[str, str]]:
    """Devuelve el cuerpo crudo y las cabeceras de firma que le corresponden."""
    marca = int(time.time()) if marca is None else marca
    cuerpo = json.dumps(payload).encode("utf-8")
    firma = firmar(cuerpo, marca, secreto) if firma is None else firma
    return cuerpo, {
        "X-Chatwoot-Timestamp": str(marca),
        "X-Chatwoot-Signature": firma,
    }


def post_firmado(cliente: TestClient, payload: dict, **kwargs) -> object:
    """Manda el payload con una firma valida (salvo que se pise en `kwargs`)."""
    cuerpo, cabeceras = cuerpo_firmado(payload, **kwargs)
    return cliente.post("/webhooks/chatwoot", content=cuerpo, headers=cabeceras)


def test_acepta_un_mensaje_entrante_firmado():
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, UN_MENSAJE_ENTRANTE)

    assert respuesta.status_code == 202
    assert respuesta.json() == {"estado": "recibido"}
    assert procesador.mensajes == [
        MensajeEntrante(conversacion_id=7, texto="Hola, quiero un turno"),
    ]


def test_rechaza_un_payload_sin_evento():
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, {"conversation": {"id": 7}})

    assert respuesta.status_code == 422
    assert procesador.mensajes == []


def test_ignora_los_mensajes_salientes_del_bot():
    """RNF01: el webhook es para mensajes entrantes; los del bot no se procesan."""
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, {**UN_MENSAJE_ENTRANTE, "message_type": "outgoing"})

    assert respuesta.status_code == 202
    assert procesador.mensajes == []


# TRIANGULATE: bordes del payload que la especificacion no ejemplifica.


def test_ignora_los_eventos_que_no_son_mensajes():
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, {**UN_MENSAJE_ENTRANTE, "event": "conversation_updated"})

    assert respuesta.status_code == 202
    assert procesador.mensajes == []


def test_un_mensaje_sin_texto_se_delega_con_texto_vacio():
    """Chatwoot puede mandar un mensaje sin `content`, por ejemplo un adjunto."""
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, {**UN_MENSAJE_ENTRANTE, "content": None})

    assert respuesta.status_code == 202
    assert procesador.mensajes == [MensajeEntrante(conversacion_id=7, texto="")]


# El telefono del cliente es la identidad con la que se registra el turno: sin el, el turno no se
# puede guardar (hueco #41 de docs/pendientes.md).


UN_MENSAJE_CON_REMITENTE = {
    **UN_MENSAJE_ENTRANTE,
    "sender": {"id": 1, "name": "Rita Pavone", "phone_number": "+5493402666666"},
}


def test_el_telefono_del_remitente_llega_al_mensaje():
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, UN_MENSAJE_CON_REMITENTE)

    assert respuesta.status_code == 202
    assert procesador.mensajes == [
        MensajeEntrante(
            conversacion_id=7,
            texto="Hola, quiero un turno",
            telefono="+5493402666666",
        )
    ]


def test_sin_remitente_el_mensaje_queda_sin_telefono():
    """El DTO tolera un payload sin `sender`: el telefono queda vacio y no rompe."""
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, UN_MENSAJE_ENTRANTE)

    assert respuesta.status_code == 202
    assert procesador.mensajes == [
        MensajeEntrante(conversacion_id=7, texto="Hola, quiero un turno", telefono=None)
    ]


def test_un_remitente_sin_telefono_deja_el_mensaje_sin_telefono():
    """El telefono del remitente puede venir vacio: el mensaje entra igual."""
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, {**UN_MENSAJE_ENTRANTE, "sender": {"id": 1, "name": "Rita"}})

    assert respuesta.status_code == 202
    assert procesador.mensajes == [
        MensajeEntrante(conversacion_id=7, texto="Hola, quiero un turno", telefono=None)
    ]


# Verificacion de la firma (RNF01).


def test_rechaza_un_webhook_sin_firma():
    cliente, procesador = un_cliente()

    respuesta = cliente.post("/webhooks/chatwoot", json=UN_MENSAJE_ENTRANTE)

    assert respuesta.status_code == 401
    assert procesador.mensajes == []


def test_rechaza_un_webhook_con_firma_invalida():
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, UN_MENSAJE_ENTRANTE, firma="sha256=" + "0" * 64)

    assert respuesta.status_code == 401
    assert procesador.mensajes == []


def test_rechaza_un_webhook_firmado_con_otro_secreto():
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, UN_MENSAJE_ENTRANTE, secreto="otro-secreto")

    assert respuesta.status_code == 401
    assert procesador.mensajes == []


def test_rechaza_un_webhook_con_una_marca_vieja():
    """Ventana anti-replay: una firma valida pero vieja no sirve."""
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, UN_MENSAJE_ENTRANTE, marca=int(time.time()) - 3600)

    assert respuesta.status_code == 401
    assert procesador.mensajes == []


def test_rechaza_un_webhook_si_el_cuerpo_no_coincide_con_la_firma():
    """La firma cubre el cuerpo crudo: cambiarle una letra la invalida."""
    cliente, procesador = un_cliente()
    _, cabeceras = cuerpo_firmado(UN_MENSAJE_ENTRANTE)
    otro_cuerpo = json.dumps({**UN_MENSAJE_ENTRANTE, "content": "alterado"}).encode("utf-8")

    respuesta = cliente.post("/webhooks/chatwoot", content=otro_cuerpo, headers=cabeceras)

    assert respuesta.status_code == 401
    assert procesador.mensajes == []


def test_rechaza_la_falta_de_firma_antes_de_validar_el_payload():
    """La firma se verifica antes de interpretar el cuerpo: un payload invalido sin firma
    valida se rechaza con 401 y no con 422."""
    cliente, procesador = un_cliente()

    respuesta = cliente.post("/webhooks/chatwoot", json={"conversation": {"id": 7}})

    assert respuesta.status_code == 401
    assert procesador.mensajes == []


# TRIANGULATE: bordes de la ventana anti-replay y de la marca.


def test_acepta_una_firma_dentro_de_la_ventana():
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, UN_MENSAJE_ENTRANTE, marca=int(time.time()) - 200)

    assert respuesta.status_code == 202
    assert procesador.mensajes == [
        MensajeEntrante(conversacion_id=7, texto="Hola, quiero un turno"),
    ]


def test_rechaza_un_webhook_con_una_marca_no_numerica():
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, UN_MENSAJE_ENTRANTE, marca="no-es-un-numero")

    assert respuesta.status_code == 401
    assert procesador.mensajes == []


def test_rechaza_un_webhook_con_una_marca_del_futuro_lejano():
    cliente, procesador = un_cliente()

    respuesta = post_firmado(cliente, UN_MENSAJE_ENTRANTE, marca=int(time.time()) + 3600)

    assert respuesta.status_code == 401
    assert procesador.mensajes == []
