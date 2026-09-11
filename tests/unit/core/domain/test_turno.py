"""Tests unitarios de la entidad de dominio Turno.

Derivados de los escenarios GIVEN-WHEN-THEN de /features/registrar-turno.feature
y de la regla de negocio RN01 (docs/requirements.md).

Esta capa es dominio puro: no conoce puertos, adapters, FastAPI ni serializacion.
Ver docs/testing-strategy.md (Fase 1: tests unitarios del Core).

Modelo de datos: la fecha no es un campo propio. El turno se define por
hora_inicio / hora_fin (datetime) y `fecha` se deriva de hora_inicio, para no
tener dos fuentes de verdad que puedan quedar incoherentes.
"""

from datetime import date, datetime

import pytest

from core.domain.errors import TurnoInvalidoError
from core.domain.turno import Turno

FECHA = date(2026, 11, 13)


def un_turno(**cambios):
    """Turno valido por defecto; cada test cambia solo lo que necesita."""
    datos = {
        "nombre": "Alvaro",
        "telefono": "3402666666",
        "hora_inicio": datetime(2026, 11, 13, 15, 0),
        "hora_fin": datetime(2026, 11, 13, 15, 30),
    }
    datos.update(cambios)
    return Turno(**datos)


# Escenario: El cliente registra un turno con horario disponible
# (el "Dado un turno con los siguientes datos" de la tabla).


def test_un_turno_valido_expone_los_datos_de_la_solicitud():
    turno = un_turno()

    assert turno.nombre == "Alvaro"
    assert turno.telefono == "3402666666"
    assert turno.hora_inicio == datetime(2026, 11, 13, 15, 0)
    assert turno.hora_fin == datetime(2026, 11, 13, 15, 30)


def test_la_fecha_del_turno_se_deriva_del_inicio():
    turno = un_turno(
        hora_inicio=datetime(2027, 1, 4, 9, 30),
        hora_fin=datetime(2027, 1, 4, 10, 0),
    )

    assert turno.fecha == date(2027, 1, 4)


# Escenario: El cliente intenta registrar un turno en un horario ya ocupado
# (el "Dado que existe un turno confirmado el 13/11/2026 de 15:00 a 15:30"
# frente al nuevo turno con el mismo horario).


def test_dos_turnos_en_el_mismo_horario_se_solapan():
    turno_confirmado = un_turno(nombre="Alvaro")
    nuevo_turno = un_turno(nombre="Bruno")

    assert nuevo_turno.se_solapa_con(turno_confirmado) is True


# RN01 (docs/requirements.md): la franja es un intervalo semiabierto
# [hora_inicio, hora_fin), asi que turnos consecutivos no se superponen.


def test_dos_turnos_consecutivos_no_se_solapan():
    turno_previo = un_turno(
        hora_inicio=datetime(2026, 11, 13, 15, 30),
        hora_fin=datetime(2026, 11, 13, 16, 0),
    )
    turno_siguiente = un_turno(
        hora_inicio=datetime(2026, 11, 13, 16, 0),
        hora_fin=datetime(2026, 11, 13, 16, 30),
    )

    assert turno_siguiente.se_solapa_con(turno_previo) is False


# Esquema del escenario: El cliente intenta registrar un turno con datos invalidos
# (tabla de Ejemplos del .feature, respetada literalmente).


@pytest.mark.parametrize(
    ("nombre", "hora_inicio", "hora_fin", "mensaje_error"),
    [
        ("", datetime(2026, 11, 13, 15, 0), datetime(2026, 11, 13, 15, 30), "El nombre es obligatorio"),
        (
            "Alvaro",
            datetime(2026, 11, 13, 15, 30),
            datetime(2026, 11, 13, 15, 0),
            "La hora de fin debe ser posterior al inicio",
        ),
        (
            "Alvaro",
            datetime(2026, 11, 13, 15, 0),
            datetime(2026, 11, 13, 15, 0),
            "La hora de fin debe ser posterior al inicio",
        ),
    ],
    ids=["nombre-vacio", "hora-fin-anterior-al-inicio", "hora-fin-igual-al-inicio"],
)
def test_un_turno_con_datos_invalidos_no_puede_existir(nombre, hora_inicio, hora_fin, mensaje_error):
    with pytest.raises(TurnoInvalidoError) as error:
        un_turno(nombre=nombre, hora_inicio=hora_inicio, hora_fin=hora_fin)

    assert str(error.value) == mensaje_error
