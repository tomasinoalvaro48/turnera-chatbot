"""Tests unitarios de la entidad de dominio Turno.

Derivados de los escenarios GIVEN-WHEN-THEN de /features/registrar-turno.feature
y de la regla de negocio RN01 (docs/requirements.md).

Esta capa es dominio puro: no conoce puertos, adapters, FastAPI ni serializacion.
Ver docs/testing-strategy.md (Fase 1: tests unitarios del Core).

Modelo de datos: la fecha no es un campo propio. El turno se define por
hora_inicio / hora_fin (datetime) y `fecha` se deriva de hora_inicio, para no
tener dos fuentes de verdad que puedan quedar incoherentes.

Zona horaria: el negocio opera en America/Argentina/Buenos_Aires. El dominio
exige datetimes tz-aware, pero no conoce el nombre de la zona: eso lo inyecta el
adapter desde la variable TIMEZONE.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from core.domain.errors import TurnoInvalidoError
from core.domain.turno import Turno

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")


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


# Escenario: El cliente registra un turno con horario disponible
# (el "Dado un turno con los siguientes datos" de la tabla).


def test_un_turno_valido_expone_los_datos_de_la_solicitud():
    turno = un_turno()

    assert turno.nombre == "Alvaro"
    assert turno.telefono == "3402666666"
    assert turno.hora_inicio == a_las(15, 0)
    assert turno.hora_fin == a_las(15, 30)


def test_la_fecha_del_turno_se_deriva_del_inicio():
    turno = un_turno(
        hora_inicio=datetime(2027, 1, 4, 9, 30, tzinfo=ZONA),
        hora_fin=datetime(2027, 1, 4, 10, 0, tzinfo=ZONA),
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
    turno_previo = un_turno(hora_inicio=a_las(15, 30), hora_fin=a_las(16, 0))
    turno_siguiente = un_turno(hora_inicio=a_las(16, 0), hora_fin=a_las(16, 30))

    assert turno_siguiente.se_solapa_con(turno_previo) is False


# RN02 (docs/requirements.md): un turno puede cruzar la medianoche, y su fecha es
# la del inicio.


def test_la_fecha_de_un_turno_que_cruza_la_medianoche_es_la_del_inicio():
    turno_nocturno = un_turno(hora_inicio=a_las(23, 45), hora_fin=a_las(0, 30, dia=14))

    assert turno_nocturno.fecha == date(2026, 11, 13)


def test_un_turno_que_cruza_la_medianoche_se_solapa_con_el_del_dia_siguiente():
    turno_nocturno = un_turno(hora_inicio=a_las(23, 45), hora_fin=a_las(0, 30, dia=14))
    turno_de_madrugada = un_turno(hora_inicio=a_las(0, 15, dia=14), hora_fin=a_las(1, 0, dia=14))

    assert turno_de_madrugada.se_solapa_con(turno_nocturno) is True


# Zona horaria (docs/requirements.md): un turno sin zona horaria es ambiguo.


def test_un_turno_sin_zona_horaria_no_puede_existir():
    with pytest.raises(TurnoInvalidoError) as error:
        Turno(
            nombre="Alvaro",
            telefono="3402666666",
            hora_inicio=datetime(2026, 11, 13, 15, 0),
            hora_fin=datetime(2026, 11, 13, 15, 30),
        )

    assert str(error.value) == "El turno debe incluir zona horaria"


# Esquema del escenario: El cliente intenta registrar un turno con datos invalidos
# (tabla de Ejemplos del .feature, respetada literalmente).


@pytest.mark.parametrize(
    ("nombre", "hora_inicio", "hora_fin", "mensaje_error"),
    [
        ("", a_las(15, 0), a_las(15, 30), "El nombre es obligatorio"),
        (
            "Alvaro",
            a_las(15, 30),
            a_las(15, 0),
            "La hora de fin debe ser posterior al inicio",
        ),
        (
            "Alvaro",
            a_las(15, 0),
            a_las(15, 0),
            "La hora de fin debe ser posterior al inicio",
        ),
    ],
    ids=["nombre-vacio", "hora-fin-anterior-al-inicio", "hora-fin-igual-al-inicio"],
)
def test_un_turno_con_datos_invalidos_no_puede_existir(nombre, hora_inicio, hora_fin, mensaje_error):
    with pytest.raises(TurnoInvalidoError) as error:
        un_turno(nombre=nombre, hora_inicio=hora_inicio, hora_fin=hora_fin)

    assert str(error.value) == mensaje_error
