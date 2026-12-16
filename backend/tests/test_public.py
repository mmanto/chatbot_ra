from datetime import datetime
from zoneinfo import ZoneInfo

from tests.conftest import crear_negocio

ANIO_ACTUAL = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).year
MES_ACTUAL = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).month
DATOS_CIUDADANO = {"nombre": "Ana", "apellido": "Pérez", "dni": "30123456"}

GREETING = "¡Hola! Soy el asistente virtual."
DEFAULT_REPLY = "Un asesor te atenderá en breve."
REGLA_PRECIO = "Nuestro kilo de pan sale $3.500."
SEGUIMIENTO = (
    "Espero que la información te sea útil, ¿tienes alguna otra consulta?\n\n"
    "1. Sí, mostrar el menú principal.\n"
    "2. No, gracias."
)


async def _negocio_listo(authed_client, slug: str | None = None, **patch) -> dict:
    payload = {"nombre": "Panadería La Aurora"}
    if slug:
        payload["slug"] = slug
    negocio = await crear_negocio(authed_client, payload)
    await authed_client.post(
        f"/api/negocios/{negocio['id']}/reglas",
        json={"keyword": "precio", "respuesta": REGLA_PRECIO},
    )
    await authed_client.post(
        f"/api/negocios/{negocio['id']}/reglas",
        json={"keyword": "horario", "respuesta": "Abierto lun-sáb de 7 a 20 h."},
    )
    # PATCH: los campos de comportamiento (autoresponder, activo, textos)
    # no se aceptan al crear; se aplican aquí.
    resp = await authed_client.patch(
        f"/api/negocios/{negocio['id']}",
        json={"greeting": GREETING, "default_reply": DEFAULT_REPLY, **patch},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


async def _start(authed_client, slug: str, datos: dict | None = None) -> dict:
    resp = await authed_client.post(
        f"/api/public/{slug}/start", json=datos or DATOS_CIUDADANO
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


async def test_start_devuelve_greeting(authed_client):
    negocio = await _negocio_listo(authed_client)
    data = await _start(authed_client, negocio["slug"])

    assert data["negocio"] == {"slug": negocio["slug"], "nombre": negocio["nombre"]}
    assert len(data["mensajes"]) == 1
    m = data["mensajes"][0]
    assert m["autor"] == "bot"
    assert m["contenido"] == GREETING
    assert m["created_at"] is not None

    # segundo start genera otra conversación
    data2 = await _start(authed_client, negocio["slug"])
    assert data2["token"] != data["token"]


async def test_message_regla_y_default(authed_client):
    negocio = await _negocio_listo(authed_client)
    data = await _start(authed_client, negocio["slug"])

    # el mensaje contiene la keyword "precio" (insensible a acentos no aplica acá)
    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "¿cuál es el PRECIO del pan?"},
    )
    assert resp.status_code == 200
    assert resp.json()["reply"] == f"{REGLA_PRECIO}\n\n{SEGUIMIENTO}"

    resp2 = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "hola, buen día"},
    )
    assert resp2.status_code == 200
    assert resp2.json()["reply"] == DEFAULT_REPLY

    # historial: greeting + visitor + bot + visitor + bot
    hist = await authed_client.get(
        f"/api/public/{negocio['slug']}/history", params={"token": data["token"]}
    )
    assert hist.status_code == 200
    autores = [m["autor"] for m in hist.json()]
    assert autores == ["bot", "visitor", "bot", "visitor", "bot"]
    contenidos = [m["contenido"] for m in hist.json()]
    assert contenidos[0] == GREETING
    assert contenidos[2] == f"{REGLA_PRECIO}\n\n{SEGUIMIENTO}"
    assert contenidos[4] == DEFAULT_REPLY


async def test_keyword_con_acentos_y_puntuacion(authed_client):
    """Un keyword con acentos detecta la frase escrita sin acentos y con signos."""
    negocio = await crear_negocio(authed_client, {"nombre": "Ferretería"})
    resp = await authed_client.post(
        f"/api/negocios/{negocio['id']}/reglas",
        json={"keyword": "cuánto cuesta", "respuesta": "Te paso el precio."},
    )
    assert resp.status_code == 200
    data = await _start(authed_client, negocio["slug"])
    msg = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "¿Cuánto cuesta?"},
    )
    assert msg.json()["reply"] == f"Te paso el precio.\n\n{SEGUIMIENTO}"


async def test_message_sin_match_sin_default_no_responde(authed_client):
    negocio = await _negocio_listo(authed_client)
    # sin default_reply ni greeting
    await authed_client.patch(
        f"/api/negocios/{negocio['id']}", json={"default_reply": None, "greeting": None}
    )
    data = await _start(authed_client, negocio["slug"])
    assert data["mensajes"] == []

    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "frase aleatoria sin match"},
    )
    assert resp.status_code == 200
    assert resp.json()["reply"] is None

    hist = await authed_client.get(
        f"/api/public/{negocio['slug']}/history", params={"token": data["token"]}
    )
    autores = [m["autor"] for m in hist.json()]
    assert autores == ["visitor"]  # sin greeting ni bot


async def test_autoresponder_false_no_contesta(authed_client):
    negocio = await _negocio_listo(authed_client, autoresponder=False)
    data = await _start(authed_client, negocio["slug"])
    assert data["mensajes"] == []  # sin greeting

    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "¿cuál es el precio del pan?"},
    )
    assert resp.status_code == 200
    assert resp.json()["reply"] is None

    hist = await authed_client.get(
        f"/api/public/{negocio['slug']}/history", params={"token": data["token"]}
    )
    autores = [m["autor"] for m in hist.json()]
    assert autores == ["visitor"]  # el mensaje queda registrado, sin bot


async def test_token_de_otra_conversacion_es_valido(authed_client):
    """D1: el token vale si su conversación pertenece al slug (aunque sea otra)."""
    negocio = await _negocio_listo(authed_client)
    data = await _start(authed_client, negocio["slug"])
    data_otro = await _start(authed_client, negocio["slug"])

    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data_otro["token"], "contenido": "hola"},
    )
    assert resp.status_code == 200
    assert resp.json()["reply"] == DEFAULT_REPLY

    # el mensaje quedó en la otra conversación
    hist = await authed_client.get(
        f"/api/public/{negocio['slug']}/history", params={"token": data_otro["token"]}
    )
    assert len(hist.json()) == 3  # greeting + visitor + bot


async def test_token_cruzado_entre_slugs_404(authed_client):
    negocio = await _negocio_listo(authed_client)
    otro = await _negocio_listo(authed_client, slug="otro-negocio")
    data = await _start(authed_client, negocio["slug"])

    resp = await authed_client.post(
        f"/api/public/{otro['slug']}/message",
        json={"token": data["token"], "contenido": "hola"},
    )
    assert resp.status_code == 404
    assert resp.json()["detail"] == "no_disponible"


async def test_negocio_inactivo_404(authed_client):
    negocio = await _negocio_listo(authed_client)
    resp = await authed_client.patch(
        f"/api/negocios/{negocio['id']}", json={"activo": False}
    )
    assert resp.status_code == 200

    start = await authed_client.post(
        f"/api/public/{negocio['slug']}/start", json=DATOS_CIUDADANO
    )
    assert start.status_code == 404
    assert start.json()["detail"] == "no_disponible"

    message = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": "00000000-0000-0000-0000-000000000000", "contenido": "hola"},
    )
    assert message.status_code == 404

    hist = await authed_client.get(
        f"/api/public/{negocio['slug']}/history", params={"token": "00000000-0000-0000-0000-000000000000"}
    )
    assert hist.status_code == 404


async def test_slug_inexistente_404(authed_client):
    resp = await authed_client.post(
        "/api/public/no-existe/start", json=DATOS_CIUDADANO
    )
    assert resp.status_code == 404
    assert resp.json()["detail"] == "no_disponible"


async def test_contenido_vacio_o_largo_422(authed_client):
    negocio = await _negocio_listo(authed_client)
    data = await _start(authed_client, negocio["slug"])

    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "   "},
    )
    assert resp.status_code == 422

    resp2 = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "x" * 2001},
    )
    assert resp2.status_code == 422


async def test_seguimiento_permite_volver_al_menu_o_cerrar(authed_client):
    negocio = await _negocio_listo(authed_client)
    data = await _start(authed_client, negocio["slug"])

    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "precio"},
    )
    assert resp.json()["reply"] == f"{REGLA_PRECIO}\n\n{SEGUIMIENTO}"

    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "1"},
    )
    assert resp.json()["reply"] == GREETING

    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "precio"},
    )
    assert resp.json()["reply"] == f"{REGLA_PRECIO}\n\n{SEGUIMIENTO}"

    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "2"},
    )
    assert resp.json()["reply"] == (
        f"Gracias por comunicarte con {negocio['nombre']}. "
        "¡Que tengas un buen día!"
    )


async def test_confirmacion_desambigua_opcion_numerica(authed_client):
    negocio = await _negocio_listo(authed_client)
    resp = await authed_client.post(
        f"/api/negocios/{negocio['id']}/reglas",
        json={"keyword": "1", "respuesta": "Opción uno"},
    )
    assert resp.status_code == 200, resp.text

    data = await _start(authed_client, negocio["slug"])
    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "precio"},
    )
    assert resp.json()["reply"] == f"{REGLA_PRECIO}\n\n{SEGUIMIENTO}"

    # En espera de confirmación, "1" muestra el menú y no la opción 1.
    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "1"},
    )
    assert resp.json()["reply"] == GREETING

    # Ya sin espera, "1" vuelve a ser la regla de la opción 1.
    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "1"},
    )
    assert resp.json()["reply"] == f"Opción uno\n\n{SEGUIMIENTO}"


async def test_start_valida_datos_ciudadano(authed_client):
    negocio = await _negocio_listo(authed_client)

    sin_dni = await authed_client.post(
        f"/api/public/{negocio['slug']}/start",
        json={"nombre": "Ana", "apellido": "Pérez"},
    )
    assert sin_dni.status_code == 422

    dni_invalido = await authed_client.post(
        f"/api/public/{negocio['slug']}/start",
        json={"nombre": "Ana", "apellido": "Pérez", "dni": "12ab"},
    )
    assert dni_invalido.status_code == 422

    valido = await _start(authed_client, negocio["slug"])
    assert len(valido["mensajes"]) == 1
    assert valido["mensajes"][0]["contenido"] == GREETING


async def test_estadisticas_flujo_basico(authed_client):
    negocio = await _negocio_listo(authed_client)
    data = await _start(authed_client, negocio["slug"])

    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "precio"},
    )
    assert resp.status_code == 200
    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "hola"},
    )
    assert resp.status_code == 200

    stats = await authed_client.get(
        "/api/estadisticas", params={"negocio_id": negocio["id"]}
    )
    assert stats.status_code == 200, stats.text
    body = stats.json()
    assert body["total_contactos"] == 1
    assert body["total_ciudadanos"] == 1
    assert body["por_ciudadano"] == [
        {
            "nombre": "Ana",
            "apellido": "Pérez",
            "dni": "30123456",
            "cantidad_contactos": 1,
        }
    ]
    assert len(body["ciudadanos"]) == 1
    ciudadano = body["ciudadanos"][0]
    assert ciudadano["nombre"] == "Ana"
    assert ciudadano["apellido"] == "Pérez"
    assert ciudadano["dni"] == "30123456"
    assert ciudadano["opciones"] == ["precio"]
    assert body["por_opcion"] == [{"opcion": "precio", "cantidad": 1}]
    assert sum(f["cantidad"] for f in body["por_anio"]) == 1
    assert sum(f["cantidad"] for f in body["por_mes"]) == 1
    assert ANIO_ACTUAL in body["anios_disponibles"]

    mismo_anio = await authed_client.get(
        "/api/estadisticas",
        params={"negocio_id": negocio["id"], "anio": ANIO_ACTUAL},
    )
    assert mismo_anio.status_code == 200
    assert mismo_anio.json()["total_contactos"] == 1

    otro_anio = await authed_client.get(
        "/api/estadisticas", params={"negocio_id": negocio["id"], "anio": 2000}
    )
    assert otro_anio.status_code == 200
    otro = otro_anio.json()
    assert otro["total_contactos"] == 0
    assert otro["total_ciudadanos"] == 0
    assert otro["por_anio"] == []
    assert otro["por_mes"] == []
    assert otro["por_opcion"] == []
    assert otro["por_ciudadano"] == []
    assert otro["ciudadanos"] == []


async def test_estadisticas_contactos_multiples(authed_client):
    negocio = await _negocio_listo(authed_client)
    await _start(authed_client, negocio["slug"])
    await _start(authed_client, negocio["slug"])
    await _start(
        authed_client,
        negocio["slug"],
        {"nombre": "Juan", "apellido": "Gómez", "dni": "40555888"},
    )

    stats = await authed_client.get(
        "/api/estadisticas", params={"negocio_id": negocio["id"]}
    )
    assert stats.status_code == 200, stats.text
    body = stats.json()
    assert body["total_contactos"] == 3
    assert body["total_ciudadanos"] == 2
    assert body["por_ciudadano"] == [
        {
            "nombre": "Ana",
            "apellido": "Pérez",
            "dni": "30123456",
            "cantidad_contactos": 2,
        },
        {
            "nombre": "Juan",
            "apellido": "Gómez",
            "dni": "40555888",
            "cantidad_contactos": 1,
        },
    ]
    assert sum(f["cantidad"] for f in body["por_anio"]) == 3
    assert sum(f["cantidad"] for f in body["por_mes"]) == 3

    mes_inexistente = 1 if MES_ACTUAL != 1 else 2
    filtrado = await authed_client.get(
        "/api/estadisticas",
        params={
            "negocio_id": negocio["id"],
            "anio": ANIO_ACTUAL,
            "mes": mes_inexistente,
        },
    )
    assert filtrado.status_code == 200
    assert filtrado.json()["total_contactos"] == 0
    assert filtrado.json()["por_ciudadano"] == []


async def test_estadisticas_requiere_sesion(authed_client):
    negocio = await _negocio_listo(authed_client)
    authed_client.cookies.clear()
    resp = await authed_client.get(
        "/api/estadisticas", params={"negocio_id": negocio["id"]}
    )
    assert resp.status_code == 401


async def test_estadisticas_negocio_inexistente_404(authed_client):
    resp = await authed_client.get(
        "/api/estadisticas",
        params={"negocio_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert resp.status_code == 404


async def test_estadisticas_mes_sin_anio_422(authed_client):
    negocio = await _negocio_listo(authed_client)
    resp = await authed_client.get(
        "/api/estadisticas", params={"negocio_id": negocio["id"], "mes": 5}
    )
    assert resp.status_code == 422
    assert resp.json()["detail"] == "Debe indicar el año para filtrar por mes"


async def test_confirmacion_no_registra_seleccion(authed_client):
    negocio = await _negocio_listo(authed_client)
    data = await _start(authed_client, negocio["slug"])

    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "precio"},
    )
    assert resp.status_code == 200
    resp = await authed_client.post(
        f"/api/public/{negocio['slug']}/message",
        json={"token": data["token"], "contenido": "1"},
    )
    assert resp.status_code == 200

    stats = await authed_client.get(
        "/api/estadisticas", params={"negocio_id": negocio["id"]}
    )
    assert stats.status_code == 200
    assert stats.json()["por_opcion"] == [{"opcion": "precio", "cantidad": 1}]
