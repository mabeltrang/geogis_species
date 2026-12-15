"""Errores de autenticación con el mismo formato que el GeoGIS real:

{"title": "Autenticacion fallida", "detail": "...", "status_code": 401,
 "code": "authentication_failed", "errors": [], "uuid": "..."}

Los demás errores (400, 404) quedan como dice la documentación de la API.
"""
import uuid

from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler

TITULO_AUTENTICACION = "Autenticacion fallida"
CODIGO_AUTENTICACION = "authentication_failed"
SIN_CREDENCIALES = "No se han proporcionado credenciales de autenticación"


def manejar_errores(exc: Exception, context: dict[str, object]) -> Response | None:
    respuesta = exception_handler(exc, context)
    if respuesta is None or not isinstance(exc, (exceptions.NotAuthenticated, exceptions.AuthenticationFailed)):
        return respuesta
    detalle = SIN_CREDENCIALES if isinstance(exc, exceptions.NotAuthenticated) else str(exc.detail)
    respuesta.data = {
        "title": TITULO_AUTENTICACION, "detail": detalle, "status_code": respuesta.status_code,
        "code": CODIGO_AUTENTICACION, "errors": [], "uuid": uuid.uuid4().hex,
    }
    return respuesta
