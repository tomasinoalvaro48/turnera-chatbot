"""Interprete de reglas del texto del cliente (RNF02).

Primer adapter del `InterpretadorDeMensajes`: reconoce el vocabulario de los `.feature` con
coincidencias de texto y devuelve la intencion candidata. Es determinista, no cuesta ni agrega
latencia, y no infiere fechas: las referencias relativas ("el viernes", "10 de octubre") viajan
como expresiones y las resuelve el Core con el ClockPort (docs/conversacion.md).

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
_NOMBRE = re.compile(r"a nombre de (.+)", re.IGNORECASE)


class InterpretadorDeReglas:
    """Implementacion de `InterpretadorDeMensajes` con coincidencias de texto."""

    def interpretar(self, texto: str, conversacion: Conversacion) -> Intencion:
        """Devuelve la intencion candidata con las expresiones que reconoce en el texto."""
        semana = _semana(texto)

        if _PIDE_TURNO.search(texto):
            return Intencion(
                tipo=TipoDeIntencion.PEDIR_TURNO,
                fecha=_fecha(texto),
                dia_y_mes=_dia_y_mes(texto),
                dia_semana=_dia_de_semana(texto),
                semana=semana,
                hora=_hora(texto),
                nombre=_nombre(texto),
            )

        # La respuesta "el que viene" no menciona el turno: es la contestacion a la pregunta que el
        # bot acaba de hacer, asi que solo significa algo en ese paso de la charla.
        if semana is not None and conversacion.estado is EstadoConversacion.ESPERANDO_DESAMBIGUACION_DE_FECHA:
            return Intencion(tipo=TipoDeIntencion.PEDIR_TURNO, semana=semana)

        return Intencion(tipo=TipoDeIntencion.DESCONOCIDA)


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
    """Hora de reloj ("a las 15:30")."""
    encontrado = _HORA.search(texto)
    if encontrado is None:
        return None
    return time(int(encontrado.group(1)), int(encontrado.group(2)))


def _nombre(texto: str) -> str | None:
    """Nombre que el cliente dicta en el mensaje ("a nombre de Rita Pavone")."""
    encontrado = _NOMBRE.search(texto)
    if encontrado is None:
        return None
    return encontrado.group(1).strip()
