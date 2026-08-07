"""Credencial de ingesta.

LogMon pasó a exigir autenticación y el cliente no mandaba nada, así que toda
app instrumentada recibía 401. Además ``GET /api/sources`` quedó detrás de la
clave de **administración**, que una app no tiene por qué conocer: por eso ahora
se puede configurar el ``source_id`` directamente.
"""

from __future__ import annotations

import httpx
import pytest

from logmon_client import LogMon
from logmon_client.client import FuenteDesconocida


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def test_hace_falta_el_nombre_o_el_id_de_la_fuente() -> None:
    with pytest.raises(ValueError):
        LogMon()


def test_alcanza_con_el_source_id() -> None:
    cliente = LogMon(source_id="src-1")

    assert cliente._source_id == "src-1"


@pytest.mark.anyio
async def test_la_key_viaja_en_el_header_de_cada_peticion() -> None:
    cliente = LogMon(source_id="src-1", ingest_key="lmk_secreta")
    cliente._arrancar_si_hace_falta()

    try:
        assert cliente._http.headers["X-API-Key"] == "lmk_secreta"
    finally:
        await cliente.cerrar()


@pytest.mark.anyio
async def test_sin_key_no_se_manda_el_header() -> None:
    """En modo abierto la cabecera no debe aparecer vacía."""

    cliente = LogMon(source_id="src-1")
    cliente._arrancar_si_hace_falta()

    try:
        assert "X-API-Key" not in cliente._http.headers
    finally:
        await cliente.cerrar()


@pytest.mark.anyio
async def test_con_source_id_no_se_consulta_la_api() -> None:
    """Configurar el id evita el endpoint de administración por completo."""

    llamadas = []

    def handler(request: httpx.Request) -> httpx.Response:
        llamadas.append(str(request.url))
        return httpx.Response(200, json=[])

    cliente = LogMon(source_id="src-1", ingest_key="lmk_x")
    cliente._arrancar_si_hace_falta()
    cliente._http = httpx.AsyncClient(transport=httpx.MockTransport(handler))

    try:
        assert await cliente._resolver_fuente() == "src-1"
        assert llamadas == []
    finally:
        await cliente.cerrar()


@pytest.mark.anyio
async def test_un_403_al_listar_fuentes_explica_que_hacer() -> None:
    """El caso que más va a confundir a quien instrumente una app.

    Con la key de ingesta, listar fuentes devuelve 403 porque es administración.
    El mensaje tiene que decir qué configurar, no propagar un error de HTTP.
    """

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"detail": "Las API keys sólo habilitan la ingesta"})

    cliente = LogMon(fuente="ventas", ingest_key="lmk_x")
    cliente._arrancar_si_hace_falta()
    cliente._http = httpx.AsyncClient(transport=httpx.MockTransport(handler))

    try:
        with pytest.raises(FuenteDesconocida) as excinfo:
            await cliente._resolver_fuente()

        assert "source_id" in str(excinfo.value)
    finally:
        await cliente.cerrar()


@pytest.mark.anyio
async def test_un_401_en_la_ingesta_se_cuenta_y_no_se_reintenta() -> None:
    """Una credencial mala no mejora reintentando: se cuenta y se sigue."""

    intentos = []

    def handler(request: httpx.Request) -> httpx.Response:
        intentos.append(str(request.url))
        return httpx.Response(401, json={"detail": "Falta el header X-API-Key"})

    cliente = LogMon(source_id="src-1")
    cliente._arrancar_si_hace_falta()
    cliente._http = httpx.AsyncClient(transport=httpx.MockTransport(handler))

    try:
        await cliente._enviar({"parent_type": "API", "steps": []})

        assert len(intentos) == 1, "un 4xx no se reintenta"
        assert cliente.contadores.fallidos == 1
        assert "401" in (cliente.contadores.ultimo_error or "")
    finally:
        await cliente.cerrar()
