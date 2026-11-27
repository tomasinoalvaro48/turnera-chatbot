"""Adapter en memoria de los datos del negocio.

Existe para poder levantar la app sin credenciales de Google Sheets (docs/implementacion/infraestructura.md,
mismo criterio que `InMemoryAgenda`). En S3 lo reemplaza el adapter de Sheets, que sirve este
puerto y `AgendaPort` a la vez (issue #42).
"""

from core.domain.datos_del_negocio import DatosDelNegocio


class InMemoryDatosDelNegocio:
    """Datos del negocio en memoria: se pierden al reiniciar el proceso."""

    def __init__(self, datos: DatosDelNegocio) -> None:
        self._datos = datos

    def obtener_datos_del_negocio(self) -> DatosDelNegocio:
        """Devuelve los datos con los que se construyo el adapter."""
        return self._datos
