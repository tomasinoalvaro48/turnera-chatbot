"""Tests unitarios de los datos del negocio.

Derivados de features/conversacion/saludo.feature y del diseno de la issue #42.

DatosDelNegocio es un value object puro: sin persistencia, sin serializacion y sin saber de
Google Sheets (docs/desarrollo/arquitectura.md, reglas 5 y 12). El saludo lo necesita para presentarse
con el nombre del Dueno.
"""

from decimal import Decimal

import pytest

from core.domain.datos_del_negocio import DatosDelNegocio, PrecioDeTurno
from core.domain.errors import DatosDelNegocioInvalidoError


def test_los_datos_del_negocio_guardan_lo_que_la_conversacion_necesita():
    datos = DatosDelNegocio(
        nombre_del_negocio="Peluqueria Ejemplo",
        nombre_del_dueno="Santiago",
        ubicacion="Av. Siempre Viva 742",
        precios=(PrecioDeTurno(tipo_de_turno="corte", monto=Decimal("5000")),),
    )

    assert datos.nombre_del_dueno == "Santiago"


def test_los_precios_son_opcionales():
    datos = DatosDelNegocio(
        nombre_del_negocio="Peluqueria Ejemplo",
        nombre_del_dueno="Santiago",
        ubicacion="Av. Siempre Viva 742",
    )

    assert datos.precios == ()


# TRIANGULATE: los campos vacios no son validos, la conversacion se presentaria sin nombre.


def test_el_nombre_del_dueno_es_obligatorio():
    with pytest.raises(DatosDelNegocioInvalidoError) as error:
        DatosDelNegocio(
            nombre_del_negocio="Peluqueria Ejemplo",
            nombre_del_dueno="   ",
            ubicacion="Av. Siempre Viva 742",
        )

    assert str(error.value) == "El nombre del dueño es obligatorio"


def test_el_nombre_del_negocio_es_obligatorio():
    with pytest.raises(DatosDelNegocioInvalidoError) as error:
        DatosDelNegocio(
            nombre_del_negocio="",
            nombre_del_dueno="Santiago",
            ubicacion="Av. Siempre Viva 742",
        )

    assert str(error.value) == "El nombre del negocio es obligatorio"


def test_un_precio_con_monto_negativo_no_es_valido():
    with pytest.raises(DatosDelNegocioInvalidoError) as error:
        PrecioDeTurno(tipo_de_turno="corte", monto=Decimal("-1"))

    assert str(error.value) == "El monto del precio no puede ser negativo"
