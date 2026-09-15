"""Tests unitarios de la entidad de dominio DiaNoLaboral.

Derivados del primer escenario de /features/registrar-dia-no-laboral.feature y del
diccionario de datos de docs/requirements.md (dia_no_laboral = fecha + motivo).

RN04 y RN06 definen lo que esta entidad *no* hace: no se valida contra el momento
actual (RN03 rige solo para turnos) ni contra las jornadas de trabajo. Dominio puro:
sin puertos, sin reloj, sin adapters (docs/architecture.md, reglas 5, 6 y 12).
"""

from configuracion_global.dias_no_laborales import una_fecha, un_dia_no_laboral


# Escenario: El dueno registra un dia no laboral (fecha + motivo).


def test_un_dia_no_laboral_expone_su_fecha_y_su_motivo():
    dia = un_dia_no_laboral(fecha=una_fecha(25, 12), motivo="Navidad")

    assert dia.fecha == una_fecha(25, 12)
    assert dia.motivo == "Navidad"


# RN05: el motivo es opcional; el .feature lo ejemplifica vacio (13/11/2026).


def test_un_dia_no_laboral_sin_motivo_es_valido():
    dia = un_dia_no_laboral(fecha=una_fecha(13, 11), motivo="")

    assert dia.motivo == ""


# RN04: una fecha pasada es valida. Si la entidad consultara el reloj del sistema,
# este test fallaria por una razon que el negocio no pide.


def test_un_dia_no_laboral_puede_estar_en_el_pasado():
    dia = un_dia_no_laboral(fecha=una_fecha(10, 10), motivo="Vacaciones")

    assert dia.fecha == una_fecha(10, 10)
