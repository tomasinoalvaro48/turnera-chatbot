"""Tests unitarios del interprete de reglas.

Traduccion texto -> intencion (RNF02) sin puertos y sin red: es una funcion pura del texto y del
contexto (docs/implementacion/conversacion.md). Las frases son las de
/features/conversacion/pedir-turno.feature; el vocabulario del resto de las features llega con su
propia rebanada.

Los valores de la especificacion se afirman como literales propios de este archivo: si importaramos
las constantes de produccion, el test verificaria que el codigo coincide consigo mismo.
"""

from datetime import date, time

import pytest
from configuracion_global.turnos import a_las

from core.domain.conversacion import (
    Conversacion,
    EstadoConversacion,
    Intencion,
    PedidoDeTurno,
    ReferenciaDeSemana,
    TipoDeIntencion,
)
from infrastructure.adapters.interpretador_de_reglas import InterpretadorDeReglas

# El interprete recibe el contexto de la conversacion, pero el vocabulario de esta rebanada no lo
# necesita: las reglas que dependen del paso de la charla llegan con su feature.
UNA_CONVERSACION = Conversacion(conversacion_id=7, actualizado_en=a_las(12, 0, dia=9))


def interpretar(texto):
    return InterpretadorDeReglas().interpretar(texto, UNA_CONVERSACION)


def esperando_desambiguar():
    """El paso de la conversacion que sigue a la pregunta "¿Hoy o el que viene?"."""
    return Conversacion(
        conversacion_id=7,
        actualizado_en=a_las(12, 0, dia=12),
        estado=EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_FECHA,
        borrador=PedidoDeTurno(dia_semana=3),
    )


def esperando_la_confirmacion():
    """El paso que sigue a la pregunta "¿Confirmas el turno...?" (confirmar-turno.feature)."""
    return Conversacion(
        conversacion_id=7,
        actualizado_en=a_las(12, 0, dia=9),
        estado=EstadoConversacion.CONFIRMANDO_TURNO,
        borrador=PedidoDeTurno(
            fecha=date(2026, 11, 13), hora=time(15, 0), nombre="Rita Pavone"
        ),
    )


# Escenario: el cliente pide un turno pero no especifica fecha ni hora.


@pytest.mark.parametrize(
    "texto",
    [
        "quiero sacar un turno",
        "quiero un turno",
        "quiero otro turno",
        "Quiero un turno",
    ],
)
def test_reconoce_que_el_cliente_quiere_un_turno(texto):
    assert interpretar(texto) == Intencion(tipo=TipoDeIntencion.PEDIR_TURNO)


# Escenario: el Cliente pide turno para una fecha con disponibilidad parcial.


def test_extrae_la_fecha_escrita_con_anio():
    assert interpretar("quiero un turno para el 13/11/2026") == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        fecha=date(2026, 11, 13),
    )


# Escenario: el Cliente pide turno para un dia no laboral con motivo.


def test_extrae_el_dia_y_el_mes_sin_anio():
    assert interpretar("quiero un turno para el 10 de octubre") == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        dia_y_mes=(10, 10),
    )


# Escenario: El cliente solicita un turno para un dia de la semana.


def test_extrae_el_dia_de_la_semana():
    assert interpretar("quiero un turno para el viernes") == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        dia_semana=4,
    )


# Escenario: el cliente pide un turno para un dia de la semana que tambien es hoy.


def test_extrae_el_dia_de_la_semana_de_un_pedido_con_verbo_compuesto():
    assert interpretar("quiero sacar un turno para el jueves") == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        dia_semana=3,
    )


# Escenario: El cliente solicita un turno para una fecha y hora especifica disponible.


def test_extrae_la_hora():
    assert interpretar("Quiero un turno para el 13/11/2026 a las 15:30") == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        fecha=date(2026, 11, 13),
        hora=time(15, 30),
    )


# Escenario: El cliente solicita un turno diciendo su nombre y apellido.


def test_extrae_el_nombre_del_cliente():
    assert interpretar(
        "Quiero un turno para el 13/11/2026 a las 15:30 a nombre de Rita Pavone"
    ) == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        fecha=date(2026, 11, 13),
        hora=time(15, 30),
        nombre="Rita Pavone",
    )


# docs/implementacion/conversacion.md usa esta frase como ejemplo de referencia relativa: el dia y la hora se
# extraen como expresiones y el Core los resuelve.


def test_extrae_el_dia_y_la_hora_de_una_frase_coloquial():
    assert interpretar("quiero un turno jueves 18:00hs") == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        dia_semana=3,
        hora=time(18, 0),
    )


# Escenario: el cliente realiza un mensaje que el bot no puede interpretar.


def test_un_mensaje_de_otro_tema_queda_como_desconocido():
    assert interpretar("¿a cuanto está el café?") == Intencion(tipo=TipoDeIntencion.DESCONOCIDA)


# Casos borde del vocabulario: el interprete no puede romper con lo que el cliente escriba.


def test_una_fecha_imposible_se_ignora_y_el_pedido_queda_sin_fecha():
    """Un 45/13/2026 no existe: se descarta la fecha y el caso de uso vuelve a preguntar."""
    assert interpretar("quiero un turno para el 45/13/2026") == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO
    )


def test_el_dia_de_la_semana_se_reconoce_con_o_sin_tilde():
    assert interpretar("quiero un turno el miercoles") == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        dia_semana=2,
    )


# Escenario: el cliente pide un turno para un dia de la semana que tambien es hoy.


def test_reconoce_hoy_como_referencia_del_dia():
    assert interpretar("quiero un turno para hoy") == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        semana=ReferenciaDeSemana.HOY,
    )


# Escenario: el cliente desambigua y elige el jueves que viene.


def test_reconoce_el_que_viene_cuando_el_bot_acaba_de_preguntar():
    """La respuesta "el que viene" no dice "turno": solo se entiende con el contexto preguntado."""
    respuesta = InterpretadorDeReglas().interpretar("el que viene", esperando_desambiguar())

    assert respuesta == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        semana=ReferenciaDeSemana.LA_QUE_VIENE,
    )


# Escenario: el cliente desambigua escribiendo la fecha.


def test_reconoce_una_fecha_escrita_como_respuesta_a_la_pregunta():
    """La contestacion tambien puede ser la fecha concreta, no solo "hoy" o "el que viene"."""
    respuesta = InterpretadorDeReglas().interpretar("el 19/11/2026", esperando_desambiguar())

    assert respuesta == Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, fecha=date(2026, 11, 19))


# Casos borde de la respuesta: las otras formas de decir un dia, y lo que no es una respuesta.


def test_una_referencia_al_lunes_tambien_cierra_la_pregunta():
    """El lunes es 0: si la comprobacion fuera por veracidad, una referencia valida se perderia."""
    respuesta = InterpretadorDeReglas().interpretar("el lunes", esperando_desambiguar())

    assert respuesta == Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, dia_semana=0)


def test_una_fecha_sin_anio_tambien_cierra_la_pregunta():
    respuesta = InterpretadorDeReglas().interpretar("el 19 de noviembre", esperando_desambiguar())

    assert respuesta == Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, dia_y_mes=(19, 11))


def test_esperando_la_desambiguacion_un_mensaje_sin_dia_sigue_siendo_desconocido():
    respuesta = InterpretadorDeReglas().interpretar(
        "¿a cuanto está el café?", esperando_desambiguar()
    )

    assert respuesta == Intencion(tipo=TipoDeIntencion.DESCONOCIDA)


# El bot pregunto "¿Cual es tu nombre y apellido?": la respuesta es el nombre.


def test_esperando_el_nombre_el_mensaje_es_el_nombre():
    esperando = Conversacion(
        conversacion_id=7,
        actualizado_en=a_las(12, 0, dia=9),
        estado=EstadoConversacion.ESPERANDO_NOMBRE,
        borrador=PedidoDeTurno(fecha=date(2026, 11, 13), hora=time(15, 30)),
    )

    respuesta = InterpretadorDeReglas().interpretar("Rita Pavone", esperando)

    assert respuesta == Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, nombre="Rita Pavone")


# Escenario: el cliente confirma fecha y hora del turno (confirmar-turno.feature).


@pytest.mark.parametrize("texto", ["sí", "si", "dale", "Dale!", "confirmo", "ok", "listo"])
def test_reconoce_la_confirmacion_cuando_el_bot_pregunto_por_el_turno(texto):
    respuesta = InterpretadorDeReglas().interpretar(texto, esperando_la_confirmacion())

    assert respuesta == Intencion(tipo=TipoDeIntencion.CONFIRMAR_TURNO)


def test_una_confirmacion_fuera_de_la_pregunta_no_significa_nada():
    """En ESPERANDO_INTENCION (el contexto por defecto de este archivo) un "si" suelto no es nada."""
    assert interpretar("sí") == Intencion(tipo=TipoDeIntencion.DESCONOCIDA)


# Caso borde: fuera de la pregunta no hay nada que desambiguar.


def test_el_que_viene_fuera_de_la_pregunta_no_significa_nada():
    """`UNA_CONVERSACION` esta en ESPERANDO_INTENCION: ahi "el que viene" no cierra ninguna pregunta."""
    assert interpretar("el que viene") == Intencion(tipo=TipoDeIntencion.DESCONOCIDA)


# Escenario: el cliente realiza un saludo de presentación (saludo.feature).


@pytest.mark.parametrize("texto", ["Hola", "hola", "Buenas", "buen día", "Buenas tardes", "Hey"])
def test_reconoce_el_saludo(texto):
    assert interpretar(texto) == Intencion(tipo=TipoDeIntencion.SALUDO)


def test_un_saludo_con_un_pedido_de_turno_es_pedir_turno():
    """Si ademas pide un turno, gana el pedido: el saludo es solo cuando no pide nada."""
    assert interpretar("hola quiero un turno").tipo is TipoDeIntencion.PEDIR_TURNO


# Escenario: el cliente pide conocer los turnos disponibles (consultar-disponibilidad.feature).


@pytest.mark.parametrize(
    "texto",
    [
        "quiero conocer los turnos disponibles para el 13/11/2026",
        "qué turnos hay para el 13/11/2026",
        "disponibilidad para el 13/11/2026",
    ],
)
def test_reconoce_la_consulta_de_disponibilidad(texto):
    assert interpretar(texto) == Intencion(
        tipo=TipoDeIntencion.CONSULTAR_DISPONIBILIDAD, fechas=(date(2026, 11, 13),)
    )


def test_la_consulta_puede_traer_mas_de_una_fecha():
    assert interpretar(
        "quiero conocer los turnos disponibles para el 13/11/2026 y el 14/11/2026"
    ) == Intencion(
        tipo=TipoDeIntencion.CONSULTAR_DISPONIBILIDAD,
        fechas=(date(2026, 11, 13), date(2026, 11, 14)),
    )


def test_pedir_un_turno_para_un_dia_no_es_consultar_disponibilidad():
    assert interpretar("quiero un turno para el 13/11/2026").tipo is TipoDeIntencion.PEDIR_TURNO


# Escenario: el cliente escribe la hora sin minutos ni ambiguedad, con o sin "hs"
# (interpretar-horas.feature).
#
# RN12: la hora se lee en formato de 24 horas, una hora sin minutos es esa hora en punto, y un numero
# pelado es una hora solo cuando el cliente lo escribe como hora.


@pytest.mark.parametrize(
    "texto",
    [
        "quiero un turno para el viernes a las 14",
        "quiero un turno para el viernes a las 14hs",
        "quiero un turno para el viernes las 14",
    ],
    ids=["hora-pelada", "hora-con-hs", "hora-pelada-sin-la-preposicion"],
)
def test_extrae_la_hora_sin_minutos(texto):
    assert interpretar(texto) == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        dia_semana=4,
        hora=time(14, 0),
    )


def test_el_numero_del_dia_no_se_lee_como_hora():
    """RN12: en "quiero un turno para el viernes 25" el 25 es el dia, no una hora."""
    assert interpretar("quiero un turno para el viernes 25") == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        dia_semana=4,
    )


def test_la_fecha_con_barra_conserva_su_dia_y_su_hora():
    """RN12: el dia de una fecha con barra no se lee como hora, y la hora si."""
    assert interpretar("quiero un turno para el 25/11/2026 a las 14") == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        fecha=date(2026, 11, 25),
        hora=time(14, 0),
    )


# Escenario: el cliente desambigua la hora (interpretar-horas.feature).


def esperando_elegir_la_hora():
    """El paso que sigue a la pregunta "¿A las 08:00 o a las 20:00?"."""
    return Conversacion(
        conversacion_id=7,
        actualizado_en=a_las(12, 0, dia=9),
        estado=EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_HORA,
        borrador=PedidoDeTurno(fecha=date(2026, 11, 13)),
    )


def test_esperando_la_hora_el_mensaje_es_la_hora_elegida():
    respuesta = InterpretadorDeReglas().interpretar("a las 20:00", esperando_elegir_la_hora())

    assert respuesta == Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, hora=time(20, 0))


def test_esperando_la_hora_un_mensaje_sin_hora_sigue_siendo_desconocido():
    respuesta = InterpretadorDeReglas().interpretar(
        "¿a cuanto está el café?", esperando_elegir_la_hora()
    )

    assert respuesta == Intencion(tipo=TipoDeIntencion.DESCONOCIDA)


def test_una_hora_imposible_se_ignora_y_el_pedido_queda_sin_hora():
    """"a las 24" no es una hora de reloj: se descarta, igual que una fecha imposible."""
    assert interpretar("quiero un turno para el viernes a las 24") == Intencion(
        tipo=TipoDeIntencion.PEDIR_TURNO,
        dia_semana=4,
    )

