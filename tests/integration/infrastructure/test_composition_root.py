"""Tests de integracion del composition root.

Verifican que `build_app` arme un grafo coherente: los casos de uso comparten los mismos
adapters, asi que lo que registra uno lo ve el otro. No prueban adapters contra servicios
reales (docs/desarrollo/testing.md).
"""

import pytest
from fastapi.testclient import TestClient

from configuracion_global.dias_no_laborales import una_fecha, un_dia_no_laboral
from configuracion_global.jornadas import una_jornada
from core.domain.errors import MensajeriaNoDisponibleError
from core.use_cases.informar_turnos import DiaMarcadoNoLaboral
from infrastructure.adapters.chatwoot import ChatwootMessaging
from infrastructure.api.dtos import MensajeEntrante
from main import build_app

MENSAJE_CHATWOOT_SIN_CONFIGURAR = (
    "Chatwoot no está configurado: faltan variables de entorno (ver docs/env.template)"
)


def test_el_composition_root_arma_una_app_que_responde():
    cliente = TestClient(build_app())

    respuesta = cliente.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok"}


def test_los_casos_de_uso_comparten_los_adapters_del_grafo():
    dependencias = build_app().state.dependencias

    dependencias.registrar_jornada_laboral.ejecutar(una_jornada())
    dependencias.registrar_dia_no_laboral.ejecutar(un_dia_no_laboral(fecha=una_fecha(13, 11)))
    resultado = dependencias.informar_turnos.ejecutar([una_fecha(13, 11)])

    assert resultado == (
        DiaMarcadoNoLaboral(
            fecha=una_fecha(13, 11),
            motivo="Navidad",
            mensaje="Ese día no se trabaja",
        ),
    )


# La mensajeria se arma con las variables del ambiente; sin ellas, la app arranca igual y
# falla recien cuando alguien intenta usar Chatwoot (docs/implementacion/infraestructura.md, S4a).


def test_sin_configuracion_de_chatwoot_el_grafo_arranca_igual(monkeypatch):
    monkeypatch.setenv("CHATWOOT_BASE_URL", "")
    monkeypatch.setenv("CHATWOOT_ACCOUNT_ID", "")
    monkeypatch.setenv("CHATWOOT_API_TOKEN", "")

    dependencias = build_app().state.dependencias

    with pytest.raises(MensajeriaNoDisponibleError) as error:
        dependencias.mensajeria.enviar_mensaje(conversacion_id=7, texto="Hola")

    assert str(error.value) == MENSAJE_CHATWOOT_SIN_CONFIGURAR


def test_con_configuracion_de_chatwoot_el_grafo_arma_el_adapter(monkeypatch):
    monkeypatch.setenv("CHATWOOT_BASE_URL", "https://chatwoot.test")
    monkeypatch.setenv("CHATWOOT_ACCOUNT_ID", "1")
    monkeypatch.setenv("CHATWOOT_API_TOKEN", "token-de-prueba")

    dependencias = build_app().state.dependencias

    assert isinstance(dependencias.mensajeria, ChatwootMessaging)


# La conversacion (RNF02, RNF03) cierra la cadena: webhook -> PedirTurno -> interprete de reglas ->
# mensajeria. El interprete real se usa a proposito: es lo que prueba que el wiring quedo armado.


def test_el_webhook_delega_en_el_caso_de_uso_de_conversacion(monkeypatch):
    monkeypatch.setenv("CHATWOOT_BASE_URL", "")
    monkeypatch.setenv("CHATWOOT_ACCOUNT_ID", "")
    monkeypatch.setenv("CHATWOOT_API_TOKEN", "")

    app = build_app()

    # Un mensaje que no pide un turno no responde nada ni deja contexto.
    app.state.procesar.procesar(MensajeEntrante(conversacion_id=7, texto="¿a cuanto está el café?"))

    assert app.state.dependencias.conversaciones.obtener(7) is None


def test_un_pedido_de_turno_llega_hasta_la_mensajeria_y_no_avanza_si_falla(monkeypatch):
    monkeypatch.setenv("CHATWOOT_BASE_URL", "")
    monkeypatch.setenv("CHATWOOT_ACCOUNT_ID", "")
    monkeypatch.setenv("CHATWOOT_API_TOKEN", "")

    app = build_app()

    with pytest.raises(MensajeriaNoDisponibleError):
        app.state.procesar.procesar(
            MensajeEntrante(conversacion_id=7, texto="quiero un turno para el 13/11/2026")
        )

    # El contexto no avanza si no se pudo responder: un reintento de Chatwoot vuelve a empezar igual.
    assert app.state.dependencias.conversaciones.obtener(7) is None


# El ruteo por intencion (docs/implementacion/conversacion.md): "Hola" no pide un turno, va al caso de uso Saludar.


def test_un_saludo_llega_hasta_la_mensajeria(monkeypatch):
    monkeypatch.setenv("CHATWOOT_BASE_URL", "")
    monkeypatch.setenv("CHATWOOT_ACCOUNT_ID", "")
    monkeypatch.setenv("CHATWOOT_API_TOKEN", "")

    app = build_app()

    with pytest.raises(MensajeriaNoDisponibleError):
        app.state.procesar.procesar(MensajeEntrante(conversacion_id=7, texto="Hola"))


def test_una_consulta_de_disponibilidad_llega_hasta_la_mensajeria(monkeypatch):
    monkeypatch.setenv("CHATWOOT_BASE_URL", "")
    monkeypatch.setenv("CHATWOOT_ACCOUNT_ID", "")
    monkeypatch.setenv("CHATWOOT_API_TOKEN", "")

    app = build_app()

    with pytest.raises(MensajeriaNoDisponibleError):
        app.state.procesar.procesar(
            MensajeEntrante(conversacion_id=7, texto="disponibilidad para el 13/11/2026")
        )

