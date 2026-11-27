"""Entidades de dominio de la conversacion.

El estado de la charla (RNF03) y lo que el interprete extrae del mensaje del cliente (RNF02).
Python puro: sin puertos, sin reloj y sin persistencia (docs/desarrollo/arquitectura.md, reglas 5, 6 y 12).

El estado vive detras de un ConversacionPort, el interprete detras de un InterpretadorDeMensajes y
la validacion es del Core: el interprete propone, el dominio decide (docs/implementacion/conversacion.md).
"""

from dataclasses import dataclass
from datetime import date, datetime, time
from enum import StrEnum


class EstadoConversacion(StrEnum):
    """Paso del flujo en el que esta la charla (RNF03).

    Los nombres son los que fija la especificacion en los `.feature` de /features/conversacion.
    """

    ESPERANDO_INTENCION = "esperando_intencion"
    ESPERANDO_FECHA_HORA = "esperando_fecha_hora"
    ESPERANDO_DESAMBIGUACION_DE_FECHA = "esperando_desambiguacion_de_fecha"
    ESPERANDO_DESAMBIGUACION_DE_HORA = "esperando_desambiguacion_de_hora"
    ESPERANDO_CONFIRMACION_HORARIO = "esperando_confirmacion_horario"
    ESPERANDO_ELECCION_DE_TURNO = "esperando_eleccion_de_turno"
    ESPERANDO_NOMBRE = "esperando_nombre"
    CONFIRMANDO_TURNO = "confirmando_turno"
    CONFIRMANDO_CANCELACION = "confirmando_cancelacion"
    ELIGIENDO_TURNO_A_CANCELAR = "eligiendo_turno_a_cancelar"


class TipoDeIntencion(StrEnum):
    """Que quiere el cliente, segun el interprete (RNF02)."""

    PEDIR_TURNO = "pedir_turno"
    CONFIRMAR_TURNO = "confirmar_turno"
    CONSULTAR_DISPONIBILIDAD = "consultar_disponibilidad"
    SALUDO = "saludo"
    DESCONOCIDA = "desconocida"


class ReferenciaDeSemana(StrEnum):
    """Como el cliente precisa el dia cuando el dia de la semana que pidio es hoy.

    El interprete extrae la referencia y la resuelve el Core con el ClockPort: "hoy" es hoy, y "la
    que viene" es el mismo dia de la semana, siete dias despues.
    """

    HOY = "hoy"
    LA_QUE_VIENE = "la_que_viene"


@dataclass(frozen=True)
class Intencion:
    """Lo que el interprete extrae del texto: expresiones, nunca fechas inferidas.

    `fecha` viene completa porque el cliente escribio el anio ("13/11/2026"). `dia_y_mes` ("10 de
    octubre"), `dia_semana` ("el viernes") y `semana` ("hoy", "el que viene") son referencias
    relativas: las resuelve el Core con el ClockPort, porque son las que dependen de que dia es hoy
    (docs/implementacion/conversacion.md).
    """

    tipo: TipoDeIntencion = TipoDeIntencion.DESCONOCIDA
    fecha: date | None = None
    dia_y_mes: tuple[int, int] | None = None
    dia_semana: int | None = None
    semana: ReferenciaDeSemana | None = None
    hora: time | None = None
    nombre: str | None = None
    fechas: tuple[date, ...] = ()   # una o mas fechas literales ("13/11/2026 y el 14/11/2026")


@dataclass(frozen=True)
class PedidoDeTurno:
    """Lo que el cliente ya eligio y todavia no confirmo: el borrador de la conversacion.

    Vive en el contexto para que el estado de la charla no dependa de lo que el interprete
    recuerde: cuando el bot pregunta el nombre, la fecha y la hora ya estan aca.
    """

    fecha: date | None = None
    hora: time | None = None
    nombre: str | None = None
    dia_semana: int | None = None   # el dia que quedo pendiente de desambiguar


@dataclass(frozen=True)
class Conversacion:
    """Contexto de la charla con un cliente (RNF03).

    La clave es el `conversacion_id` de Chatwoot y no el telefono: el telefono puede llegar vacio
    (hueco #41 de docs/pendientes.md) y es un dato del contexto, no su identidad.

    `actualizado_en` es el momento del ultimo mensaje: es lo que mide la expiracion del contexto
    (features/conversacion/expiracion-del-contexto.feature).
    """

    conversacion_id: int
    actualizado_en: datetime
    estado: EstadoConversacion = EstadoConversacion.ESPERANDO_INTENCION
    borrador: PedidoDeTurno | None = None
    telefono: str | None = None
