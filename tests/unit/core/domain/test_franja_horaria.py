"""Tests unitarios de la franja horaria de una jornada laboral.

Derivados de los escenarios GIVEN-WHEN-THEN de
/features/registrar-jornada-laboral.feature.

Una franja es una hora de inicio y una de fin dentro de la jornada del Dueno:
horas de reloj, sin fecha ni zona horaria. La fecha y la zona son propias de un
turno, no de la configuracion del negocio (docs/desarrollo/arquitectura.md, regla 5).
"""

import pytest
from configuracion_global.jornadas import una_franja

from core.domain.errors import JornadaInvalidaError


# Esquema del escenario: El dueno intenta registrar una jornada laboral con datos
# invalidos (primera fila de Ejemplos: hora_inicio1 14:30, hora_fin1 13:30).


def test_una_franja_con_fin_anterior_al_inicio_no_puede_existir():
    with pytest.raises(JornadaInvalidaError) as error:
        una_franja((14, 30), (13, 30))

    assert str(error.value) == "La hora de fin debe ser posterior al inicio"


# Cuarta fila de Ejemplos: las franjas 10:30-13:30 y 13:00-18:30 se pisan.


def test_dos_franjas_que_se_pisan_se_solapan():
    franja_de_la_manana = una_franja((10, 30), (13, 30))
    franja_del_mediodia = una_franja((13, 0), (18, 30))

    assert franja_del_mediodia.se_solapa_con(franja_de_la_manana) is True


# TRIANGULATE: el borde del intervalo semiabierto (RN01) no cuenta como solapamiento.


def test_dos_franjas_consecutivas_no_se_solapan():
    franja_de_la_manana = una_franja((10, 0), (13, 0))
    franja_de_la_tarde = una_franja((13, 0), (18, 0))

    assert franja_de_la_tarde.se_solapa_con(franja_de_la_manana) is False
