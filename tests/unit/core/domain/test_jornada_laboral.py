"""Tests unitarios de la entidad de dominio JornadaLaboral.

Derivados de los escenarios GIVEN-WHEN-THEN de
/features/registrar-jornada-laboral.feature y del diccionario de datos de
docs/requirements.md (jornada_laboral = 1{n franja_horaria} + duracion_turno +
dias_habiles).

La jornada es la configuracion del Dueno, no un turno: dominio puro, sin puertos,
sin adapters, sin Google Sheets y sin serializacion (docs/architecture.md, reglas
5 y 6).
"""

import pytest
from configuracion_global.jornadas import DIAS_DE_SEMANA_COMPLETA, los_dias, una_franja, una_jornada

from core.domain.errors import JornadaInvalidaError


# Escenario: El dueno registra o actualiza su jornada laboral.


def test_una_jornada_valida_expone_sus_franjas_duracion_y_dias_habiles():
    jornada = una_jornada()

    assert jornada.franjas == (una_franja((14, 0), (20, 0)),)
    assert jornada.duracion_turno == 30
    assert jornada.dias_habiles == los_dias(0, 1, 2, 3, 4, 5)


def test_una_jornada_puede_tener_mas_de_una_franja():
    """El diccionario de datos define jornada_laboral = 1{n franja_horaria}."""
    jornada = una_jornada(
        franjas=(((10, 30), (13, 30)), ((14, 0), (18, 30))),
        duracion_turno=60,
    )

    assert jornada.franjas == (una_franja((10, 30), (13, 30)), una_franja((14, 0), (18, 30)))


# Esquema del escenario: El dueno intenta registrar una jornada laboral con datos
# invalidos (tabla de Ejemplos del .feature, respetada literalmente).


@pytest.mark.parametrize(
    ("franjas", "duracion_turno", "dias_habiles", "mensaje_error"),
    [
        (
            (((14, 30), (13, 30)), ((16, 0), (18, 0))),
            30,
            DIAS_DE_SEMANA_COMPLETA,
            "La hora de fin debe ser posterior al inicio",
        ),
        (
            (((10, 30), (13, 30)), ((15, 0), (18, 30))),
            -5,
            DIAS_DE_SEMANA_COMPLETA,
            "La duración del turno debe ser mayor a cero",
        ),
        (
            (((10, 30), (13, 30)),),
            60,
            (),
            "Debe haber por lo menos un día de la semana laboral",
        ),
        (
            (((10, 30), (13, 30)), ((13, 0), (18, 30))),
            30,
            DIAS_DE_SEMANA_COMPLETA,
            "Franjas horarias solapadas",
        ),
    ],
    ids=[
        "franja-con-fin-antes-del-inicio",
        "duracion-no-positiva",
        "sin-dias-habiles",
        "franjas-solapadas",
    ],
)
def test_una_jornada_con_datos_invalidos_no_puede_existir(franjas, duracion_turno, dias_habiles, mensaje_error):
    with pytest.raises(JornadaInvalidaError) as error:
        una_jornada(franjas=franjas, duracion_turno=duracion_turno, dias_habiles=dias_habiles)

    assert str(error.value) == mensaje_error


# TRIANGULATE: bordes que la especificacion no ejemplifica pero las reglas si definen.


def test_una_duracion_de_un_minuto_es_valida():
    """El limite inferior de duracion_turno es > 0, no >= 1."""
    jornada = una_jornada(duracion_turno=1)

    assert jornada.duracion_turno == 1


def test_jornadas_en_dias_habiles_disjuntos_no_se_solapan():
    """RNF11: solo hay colision si comparten al menos un dia habil."""
    jornada_del_lunes = una_jornada(dias_habiles=(0,))
    jornada_del_martes = una_jornada(dias_habiles=(1,))

    assert jornada_del_lunes.se_solapa_con(jornada_del_martes) is False
