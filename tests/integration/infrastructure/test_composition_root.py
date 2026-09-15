"""Tests de integracion del composition root.

Verifican que `build_app` arme un grafo coherente: los casos de uso comparten los mismos
adapters, asi que lo que registra uno lo ve el otro. No prueban adapters contra servicios
reales (docs/testing-strategy.md).
"""

from fastapi.testclient import TestClient

from configuracion_global.dias_no_laborales import una_fecha, un_dia_no_laboral
from configuracion_global.jornadas import una_jornada
from core.use_cases.informar_turnos import DiaMarcadoNoLaboral
from main import build_app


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
