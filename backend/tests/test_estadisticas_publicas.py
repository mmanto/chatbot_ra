from datetime import datetime
from zoneinfo import ZoneInfo

from tests.conftest import crear_negocio

ANIO_ACTUAL = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).year
MES_ACTUAL = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).month
DATOS_CIUDADANO = {"nombre": "Ana", "apellido": "Pérez", "dni": "30123456"}


async def _negocio_con_contacto(authed_client) -> tuple[dict, dict]:
    negocio = await crear_negocio(authed_client, {"nombre": "Panadería La Aurora"})
    await authed_client.post(
        f"/api/negocios/{negocio['id']}/reglas",
        json={"keyword": "precio", "respuesta": "Sale $3.500."},
    )
    await authed_client.patch(
        f"/api/negocios/{negocio['id']}",
        json={"greeting": "¡Hola!", "default_reply": "Te atenderemos."},
    )
    start = await authed_client.post(
        f"/api/public/{negocio['slug']}/start", json=DATOS_CIUDADANO
    )
    assert start.status_code == 200, start.text
    token = start.json()["token"]
    msg = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": token, "contenido": "precio"},
    )
    assert msg.status_code == 200, msg.text
    return negocio, start.json()


async def test_estadisticas_publicas_con_api_key_sin_cookie(authed_client):
    negocio, _ = await _negocio_con_contacto(authed_client)
    api_key = negocio["api_key"]
    assert isinstance(api_key, str) and len(api_key) >= 32

    authed_client.cookies.clear()
    resp = await authed_client.get(
        f"/api/public/{negocio['slug']}/estadisticas",
        headers={"X-API-Key": api_key},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["total_contactos"] == 1
    assert body["total_ciudadanos"] == 1
    assert body["por_opcion"] == [{"opcion": "precio", "cantidad": 1}]
    assert body["por_ciudadano"][0]["dni"] == "30123456"
    assert body["ciudadanos"][0]["opciones"] == ["precio"]


async def test_estadisticas_publicas_acepta_api_key_en_query(authed_client):
    negocio, _ = await _negocio_con_contacto(authed_client)
    authed_client.cookies.clear()
    resp = await authed_client.get(
        f"/api/public/{negocio['slug']}/estadisticas",
        params={"api_key": negocio["api_key"]},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["total_contactos"] == 1


async def test_estadisticas_publicas_rechaza_key_ausente_o_invalida(authed_client):
    negocio, _ = await _negocio_con_contacto(authed_client)

    sin_key = await authed_client.get(f"/api/public/{negocio['slug']}/estadisticas")
    assert sin_key.status_code == 401

    otra_key = "clave-incorrecta"
    mala = await authed_client.get(
        f"/api/public/{negocio['slug']}/estadisticas",
        headers={"X-API-Key": otra_key},
    )
    assert mala.status_code == 401

    # token no ASCII no debe romper la comparación (500)
    rara = await authed_client.get(
        f"/api/public/{negocio['slug']}/estadisticas",
        params={"api_key": "ñ"},
    )
    assert rara.status_code == 401


async def test_estadisticas_publicas_key_de_otro_negocio_401(authed_client):
    negocio, _ = await _negocio_con_contacto(authed_client)
    otro = await crear_negocio(authed_client, {"nombre": "Otro"})

    resp = await authed_client.get(
        f"/api/public/{negocio['slug']}/estadisticas",
        headers={"X-API-Key": otro["api_key"]},
    )
    assert resp.status_code == 401


async def test_estadisticas_publicas_slug_inexistente_404(authed_client):
    negocio, _ = await _negocio_con_contacto(authed_client)
    resp = await authed_client.get(
        "/api/public/no-existe/estadisticas",
        headers={"X-API-Key": negocio["api_key"]},
    )
    assert resp.status_code == 404


async def test_estadisticas_publicas_filtros(authed_client):
    negocio, _ = await _negocio_con_contacto(authed_client)
    key = negocio["api_key"]

    assert (
        await authed_client.get(
            f"/api/public/{negocio['slug']}/estadisticas",
            params={"anio": ANIO_ACTUAL},
            headers={"X-API-Key": key},
        )
    ).json()["total_contactos"] == 1

    vacio = await authed_client.get(
        f"/api/public/{negocio['slug']}/estadisticas",
        params={"anio": 2000},
        headers={"X-API-Key": key},
    )
    assert vacio.status_code == 200
    assert vacio.json()["total_contactos"] == 0

    mes_inexistente = 1 if MES_ACTUAL != 1 else 2
    filtrado = await authed_client.get(
        f"/api/public/{negocio['slug']}/estadisticas",
        params={"anio": ANIO_ACTUAL, "mes": mes_inexistente},
        headers={"X-API-Key": key},
    )
    assert filtrado.status_code == 200
    assert filtrado.json()["total_contactos"] == 0

    sin_anio = await authed_client.get(
        f"/api/public/{negocio['slug']}/estadisticas",
        params={"mes": 5},
        headers={"X-API-Key": key},
    )
    assert sin_anio.status_code == 422
    assert sin_anio.json()["detail"] == "Debe indicar el año para filtrar por mes"


async def test_rotar_api_key_invalida_anterior(authed_client):
    negocio, _ = await _negocio_con_contacto(authed_client)
    vieja = negocio["api_key"]

    rotada = await authed_client.post(
        f"/api/negocios/{negocio['id']}/api-key/rotate"
    )
    assert rotada.status_code == 200, rotada.text
    nueva = rotada.json()["api_key"]
    assert nueva and nueva != vieja

    con_vieja = await authed_client.get(
        f"/api/public/{negocio['slug']}/estadisticas",
        headers={"X-API-Key": vieja},
    )
    assert con_vieja.status_code == 401

    con_nueva = await authed_client.get(
        f"/api/public/{negocio['slug']}/estadisticas",
        headers={"X-API-Key": nueva},
    )
    assert con_nueva.status_code == 200


async def test_rotar_api_key_requiere_operador(authed_client):
    negocio, _ = await _negocio_con_contacto(authed_client)
    authed_client.cookies.clear()
    resp = await authed_client.post(
        f"/api/negocios/{negocio['id']}/api-key/rotate"
    )
    assert resp.status_code == 401


async def test_cada_negocio_tiene_api_key_unica(authed_client):
    uno = await crear_negocio(authed_client, {"nombre": "Uno"})
    dos = await crear_negocio(authed_client, {"nombre": "Dos"})
    assert uno["api_key"] and dos["api_key"]
    assert uno["api_key"] != dos["api_key"]
