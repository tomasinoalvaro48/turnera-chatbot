"""Tests unitarios del caso de uso RegistrarTurno.

Derivados de los escenarios GIVEN-WHEN-THEN de /features/registrar-turno.feature
y de la regla de negocio RN01 (docs/requirements.md).

El caso de uso se prueba con un fake del CalendarPort: nunca se llama a Google
Calendar ni a Chatwoot. Ver docs/testing-strategy.md (Fase 1) y la regla 10 de
docs/architecture.md.

Zona horaria: los turnos son tz-aware en America/Argentina/Buenos_Aires.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from core.domain.errors import HorarioOcupadoError
from core.domain.turno import Turno
from core.use_cases.registrar_turno import RegistrarTurno

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")

MENSAJE_CONFIRMACION = "Turno registrado"
MENSAJE_HORARIO_OCUPADO = "Ese horario ya está ocupado"


class FakeCalendarPort:
    """Doble de prueba en memoria del CalendarPort."""

    def __init__(self, turnos_confirmados=None):
        self._turnos = list(turnos_confirmados or [])
        self.turnos_guardados = []

    def listar_turnos(self, fecha):
        return [turno for turno in self._turnos if turno.fecha == fecha]

    def guardar_turno(self, turno):
        self._turnos.append(turno)
        self.turnos_guardados.append(turno)


def a_las(hora: int, minuto: int, dia: int = 13) -> datetime:
    """Datetime tz-aware del 13/11/2026, la fecha de los ejemplos del .feature."""
    return datetime(2026, 11, dia, hora, minuto, tzinfo=ZONA)


def un_turno(**cambios):
    """Turno valido por defecto; cada test cambia solo lo que necesita."""
    datos = {
        "nombre": "Alvaro",
        "telefono": "3402666666",
        "hora_inicio": a_las(15, 0),
        "hora_fin": a_las(15, 30),
    }
    datos.update(cambios)
    return Turno(**datos)


# Escenario: El cliente registra un turno con horario disponible.


def test_registra_el_turno_y_responde_con_el_mensaje_de_confirmacion():
    calendar = FakeCalendarPort()
    turno = un_turno()

    resultado = RegistrarTurno(calendar).ejecutar(turno)

    assert resultado == MENSAJE_CONFIRMACION
    assert calendar.turnos_guardados == [turno]


# Escenario: El cliente intenta registrar un turno en un horario ya ocupado.


def test_falla_cuando_el_horario_ya_esta_ocupado_y_no_registra_nada():
    turno_confirmado = un_turno(nombre="Alvaro")
    nuevo_turno = un_turno(nombre="Bruno")
    calendar = FakeCalendarPort([turno_confirmado])

    with pytest.raises(HorarioOcupadoError) as error:
        RegistrarTurno(calendar).ejecutar(nuevo_turno)

    assert str(error.value) == MENSAJE_HORARIO_OCUPADO
    assert calendar.turnos_guardados == []


# RN01 (docs/requirements.md): 15:30-16:00 y 16:00-16:30 son dos turnos validos.


def test_registra_un_turno_consecutivo_a_otro_ya_confirmado():
    turno_previo = un_turno(nombre="Alvaro", hora_inicio=a_las(15, 30), hora_fin=a_las(16, 0))
    turno_siguiente = un_turno(nombre="Bruno", hora_inicio=a_las(16, 0), hora_fin=a_las(16, 30))
    calendar = FakeCalendarPort([turno_previo])

    resultado = RegistrarTurno(calendar).ejecutar(turno_siguiente)

    assert resultado == MENSAJE_CONFIRMACION
    assert calendar.turnos_guardados == [turno_siguiente]


# Escenario: El cliente intenta registrar un turno que se superpone con uno que
# cruza la medianoche (RN02, docs/requirements.md).


def test_falla_cuando_un_turno_del_dia_anterior_cruza_la_medianoche():
    turno_nocturno = un_turno(
        nombre="Alvaro",
        hora_inicio=a_las(23, 45),
        hora_fin=a_las(0, 30, dia=14),
    )
    nuevo_turno = un_turno(
        nombre="Bruno",
        hora_inicio=a_las(0, 15, dia=14),
        hora_fin=a_las(1, 0, dia=14),
    )
    calendar = FakeCalendarPort([turno_nocturno])

    with pytest.raises(HorarioOcupadoError) as error:
        RegistrarTurno(calendar).ejecutar(nuevo_turno)

    assert str(error.value) == MENSAJE_HORARIO_OCUPADO
    assert calendar.turnos_guardados == []


def test_registra_un_turno_de_madrugada_que_arranca_cuando_termina_el_nocturno():
    turno_nocturno = un_turno(
        nombre="Alvaro",
        hora_inicio=a_las(23, 45),
        hora_fin=a_las(0, 30, dia=14),
    )
    nuevo_turno = un_turno(
        nombre="Bruno",
        hora_inicio=a_las(0, 30, dia=14),
        hora_fin=a_las(1, 0, dia=14),
    )
    calendar = FakeCalendarPort([turno_nocturno])

    resultado = RegistrarTurno(calendar).ejecutar(nuevo_turno)

    assert resultado == MENSAJE_CONFIRMACION
    assert calendar.turnos_guardados == [nuevo_turno]
