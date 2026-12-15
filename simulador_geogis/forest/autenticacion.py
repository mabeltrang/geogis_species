"""Autenticación simulada: acepta el token falso de settings.SIM_TOKEN, sea como
`Authorization: Bearer <token>` (como el JWT real) o como `X-API-Key: <token>`."""
import hmac
from dataclasses import dataclass

from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request

PREFIJO_BEARER = "Bearer "
CABECERA_API_KEY = "HTTP_X_API_KEY"


@dataclass(frozen=True)
class UsuarioApi:
    """Usuario mínimo para las llamadas hechas con token (no es un usuario de Django)."""

    username: str = "api-simulada"
    is_authenticated: bool = True


def _token_de(request: Request) -> str | None:
    auth = request.META.get("HTTP_AUTHORIZATION", "")
    if auth.startswith(PREFIJO_BEARER):
        return auth[len(PREFIJO_BEARER):].strip()
    return request.META.get(CABECERA_API_KEY)


class TokenSimulado(BaseAuthentication):
    def authenticate(self, request: Request) -> tuple[UsuarioApi, str] | None:
        token = _token_de(request)
        if token is None:
            return None
        if not hmac.compare_digest(token.encode(), settings.SIM_TOKEN.encode()):
            raise AuthenticationFailed("Token inválido.")
        return UsuarioApi(), token

    def authenticate_header(self, request: Request) -> str:
        return "Bearer"
