"""Interprete de reglas del texto del cliente (RNF02).

Primer adapter del `InterpretadorDeMensajes`: reconoce el vocabulario de los `.feature` con
coincidencias de texto y devuelve la intencion candidata. Es determinista, no cuesta ni agrega
latencia, y no infiere fechas: las referencias relativas ("el viernes", "10 de octubre") viajan
como expresiones y las resuelve el Core con el ClockPort (docs/implementacion/conversacion.md).

El adapter del LLM entra mas adelante, detras del mismo puerto, como respaldo de lo que estas reglas
no matcheen. El vocabulario crece con cada `.feature`: hoy cubre solo pedir un turno.
"""

import re
from datetime import date, time

from core.domain.conversacion import (
    Conversacion,
    EstadoConversacion,
    Intencion,
    ReferenciaDeSemana,
    TipoDeIntencion,
)

MESES = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}

# 0 = lunes ... 6 = domingo, igual que `date.weekday()`. Las dos formas -con y sin tilde- porque el
# cliente escribe como quiere.
DIAS_DE_SEMANA = {
    "lunes": 0,
    "martes": 1,
    "miercoles": 2,
    "miércoles": 2,
    "jueves": 3,
    "viernes": 4,
    "sabado": 5,
    "sábado": 5,
    "domingo": 6,
}

_PIDE_TURNO = re.compile(r"\bturno\b", re.IGNORECASE)
_HOY = re.compile(r"\bhoy\b", re.IGNORECASE)
_LA_QUE_VIENE = re.compile(r"\b(?:el|la) que viene\b|\bsemana que viene\b", re.IGNORECASE)
_FECHA_CON_ANIO = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_DIA_Y_MES = re.compile(r"\b(\d{1,2}) de (" + "|".join(MESES) + r")\b", re.IGNORECASE)
_DIA_DE_SEMANA = re.compile(r"\b(" + "|".join(DIAS_DE_SEMANA) + r")\b", re.IGNORECASE)
# Sin \b al final: el cliente escribe "18:00hs", y ahi no hay frontera de palabra despues de los
# minutos.
_HORA = re.compile(r"\b(\d{1,2}):(\d{2})")
# Una hora sin minutos existe solo como respuesta a "las": "a las 14", "a las 14hs" (RN12). Sin ese
# marcador, un numero pelado es un dia ("el viernes 25", "25/11") y no una hora.
_HORA_PELADA = re.compile(r"\b(?:a )?las\s+(\d{1,2})(?!\d)", re.IGNORECASE)
_NOMBRE = re.compile(r"a nombre de (.+)", re.IGNORECASE)

# La confirmacion se reconoce con el mensaje entero: un "si" suelto confirma, un "si" dentro de
# otra frase no.
_CONFIRMA = re.compile(
    r"^\s*(si|sí|dale|confirmo|ok|de acuerdo|listo)\s*[.!]*\s*$", re.IGNORECASE
)

_CONSULTA = re.compile(
    r"disponibilidad|turnos\s+disponibles|qu[eé]\s+turnos|conocer los turnos", re.IGNORECASE
)

# El saludo es la presentacion del cliente: se reconoce al principio del mensaje.
_SALUDO = re.compile(r"^\s*(hola|buenas|buen d[ií]a|hey)\b", re.IGNORECASE)


class InterpretadorDeReglas:
    """Implementacion de `InterpretadorDeMensajes` con coincidencias de texto."""

    def interpretar(self, texto: str, conversacion: Conversacion) -> Intencion:
        """Devuelve la intencion candidata con las expresiones que reconoce en el texto."""
        semana = _semana(texto)
        fecha = _fecha(texto)
        dia_y_mes = _dia_y_mes(texto)
        dia_semana = _dia_de_semana(texto)
        hora = _hora(texto)
        hay_referencia_del_dia = _hay_referencia_del_dia(semana, fecha, dia_y_mes, dia_semana)

        # El bot acaba de preguntar "¿Confirmas el turno...?": un "si" suelto es la respuesta.
        if conversacion.estado is EstadoConversacion.CONFIRMANDO_TURNO and _CONFIRMA.match(texto):
            return Intencion(tipo=TipoDeIntencion.CONFIRMAR_TURNO)

        # El bot acaba de preguntar "¿A las 08:00 o a las 20:00?": la respuesta es la hora elegida.
        if (
            conversacion.estado is EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_HORA
            and hora is not None
        ):
            return Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, hora=hora)

        # El cliente saluda: si ademas pide un turno, gana el pedido (el saludo no pide nada).
        if _SALUDO.search(texto) and not _PIDE_TURNO.search(texto):
            return Intencion(tipo=TipoDeIntencion.SALUDO)

        # El cliente pide la disponibilidad de uno o mas dias: no es un pedido de turno.
        if _CONSULTA.search(texto):
            return Intencion(tipo=TipoDeIntencion.CONSULTAR_DISPONIBILIDAD, fechas=_fechas(texto))

        # El bot acaba de preguntar "¿Cual es tu nombre y apellido?": lo que sigue es el nombre,
        # salvo que el cliente este corrigiendo el dia o la hora.
        if (
            conversacion.estado is EstadoConversacion.ESPERANDO_NOMBRE
            and not _PIDE_TURNO.search(texto)
            and not hay_referencia_del_dia
            and hora is None
        ):
            return Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, nombre=texto.strip())

        # La contestacion a "¿Hoy o el que viene?" no menciona el turno: es la respuesta a la
        # pregunta que el bot acaba de hacer, asi que solo significa algo en ese paso de la charla.
        responde_la_pregunta_del_dia = (
            conversacion.estado is EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_FECHA
            and hay_referencia_del_dia
        )

        if not _PIDE_TURNO.search(texto) and not responde_la_pregunta_del_dia:
            return Intencion(tipo=TipoDeIntencion.DESCONOCIDA)

        return Intencion(
            tipo=TipoDeIntencion.PEDIR_TURNO,
            fecha=fecha,
            dia_y_mes=dia_y_mes,
            dia_semana=dia_semana,
            semana=semana,
            hora=hora,
            nombre=_nombre(texto),
        )


def _hay_referencia_del_dia(semana, fecha, dia_y_mes, dia_semana) -> bool:
    """Cualquier forma de decir un dia: "hoy", "el que viene", "el viernes", "19/11/2026".

    La comprobacion es contra None y no por veracidad: el lunes es 0 y tambien es un dia.
    """
    return any(valor is not None for valor in (semana, fecha, dia_y_mes, dia_semana))


def _fecha(texto: str) -> date | None:
    """Fecha escrita completa ("13/11/2026"). Un texto con dia o mes inexistente se ignora."""
    encontrado = _FECHA_CON_ANIO.search(texto)
    if encontrado is None:
        return None
    dia, mes, anio = (int(parte) for parte in encontrado.groups())
    try:
        return date(anio, mes, dia)
    except ValueError:
        return None


def _fechas(texto: str) -> tuple[date, ...]:
    """Todas las fechas completas del texto ("13/11/2026 y el 14/11/2026")."""
    fechas = []
    for dia, mes, anio in _FECHA_CON_ANIO.findall(texto):
        try:
            fechas.append(date(int(anio), int(mes), int(dia)))
        except ValueError:
            continue
    return tuple(fechas)


def _dia_y_mes(texto: str) -> tuple[int, int] | None:
    """Dia y mes sin anio ("10 de octubre"): el anio lo resuelve el Core con el reloj."""
    encontrado = _DIA_Y_MES.search(texto)
    if encontrado is None:
        return None
    dia, mes = encontrado.groups()
    return (int(dia), MESES[mes.lower()])


def _dia_de_semana(texto: str) -> int | None:
    """Dia de la semana ("el viernes"): resolverlo depende de que dia es hoy."""
    encontrado = _DIA_DE_SEMANA.search(texto)
    if encontrado is None:
        return None
    return DIAS_DE_SEMANA[encontrado.group(1).lower()]


def _semana(texto: str) -> ReferenciaDeSemana | None:
    """Referencia explicita al dia de hoy o a la semana que viene."""
    if _HOY.search(texto):
        return ReferenciaDeSemana.HOY
    if _LA_QUE_VIENE.search(texto):
        return ReferenciaDeSemana.LA_QUE_VIENE
    return None


def _hora(texto: str) -> time | None:
    """Hora de reloj ("a las 15:30") o hora en punto ("a las 14", "a las 14hs"), nunca un dia."""
    encontrado = _HORA.search(texto)
    if encontrado is not None:
        return time(int(encontrado.group(1)), int(encontrado.group(2)))

    encontrado = _HORA_PELADA.search(texto)
    if encontrado is None:
        return None

    numero = int(encontrado.group(1))
    if numero > 23:
        # "a las 24" no es una hora de reloj: se descarta, como una fecha imposible.
        return None
    return time(numero, 0)


def _nombre(texto: str) -> str | None:
    """Nombre que el cliente dicta en el mensaje ("a nombre de Rita Pavone")."""
    encontrado = _NOMBRE.search(texto)
    if encontrado is None:
        return None
    return encontrado.group(1).strip()
