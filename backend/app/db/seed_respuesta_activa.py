"""Seed idempotente del negocio Respuesta Activa y sus reglas.

La estructura replica las dos pantallas de `estructura BOT.xlsx`: un menú de
cinco opciones y, para cada una, los requisitos, descargas o contactos
correspondientes. Los PDFs viven en `web/public/docs` y se enlazan con rutas
relativas, de modo que funcionan en cualquier dominio donde se publique el chat.
"""
import asyncio
import logging

from sqlalchemy import func, select

from app.db.session import async_session_factory
from app.models.negocio import Negocio
from app.models.regla import Regla

logger = logging.getLogger("seed_respuesta_activa")

SLUG = "respuesta-activa"
NOMBRE = "Respuesta Activa"
DOCS = "/docs"

MENU = (
    "¿Con qué información te podemos ayudar?\n\n"
    "1. Cómo tramitar la escritura de tu casa por la Ley 24.374 (Ley Pierri).\n"
    "2. Cómo inscribir a una organización en el Registro Provincial de ONG'S.\n"
    "3. Saber si tu barrio está inscripto en el Registro Público Provincial de "
    "Villas y Asentamientos Precarios.\n"
    "4. Información sobre alquileres.\n"
    "5. Trámites ya iniciados / Otras consultas.\n\n"
    "Escribí el número de la opción o el tema que te interesa."
)

GREETING = "¡Hola! Soy el asistente virtual de Respuesta Activa.\n\n" + MENU
DEFAULT_REPLY = "No encontré una respuesta para tu consulta.\n\n" + MENU

LEY_24374 = (
    "Escritura de tu casa por la Ley 24.374 (Ley Pierri)\n\n"
    "A) Requisitos de la Ley 24.374:\n"
    f"{DOCS}/ley-24374-requisitos.pdf\n\n"
    "B) Preguntas frecuentes:\n"
    f"{DOCS}/ley-24374-preguntas-frecuentes.pdf\n\n"
    "Si el trámite ya está iniciado, escribí «trámites ya iniciados»."
)

ONG = (
    "Inscripción de organizaciones en el Registro Provincial de ONG'S\n\n"
    "A) Requisitos para la inscripción:\n"
    f"{DOCS}/ong-requisitos-2025.pdf\n\n"
    "B) Planilla de inscripción:\n"
    f"{DOCS}/ong-planilla-inscripcion-2025.pdf"
)

VILLAS = (
    "Registro Público Provincial de Villas y Asentamientos Precarios\n\n"
    "Comunicate al 0221 427-2266 int. 156 o por mail: "
    "registrovillasyasentamientos@gmail.com"
)

ALQUILERES = (
    "Información sobre alquileres\n\n"
    "A) Algunos aspectos de la Ley de Alquileres. Según la fecha de tu contrato:\n"
    f"• Hasta el 16/10/2023 (Ley 27.551):\n{DOCS}/alquileres-hasta-2023-10-16.pdf\n"
    "• Entre el 17/10/2023 y el 28/12/2023 (Ley 27.737):\n"
    f"{DOCS}/alquileres-2023-10-17-a-2023-12-28.pdf\n"
    f"• A partir del 29/12/2023 (DNU 70/2023):\n{DOCS}/alquileres-desde-2023-12-29.pdf\n\n"
    "B) Ejemplo de contrato y guía de derechos para inquilinos/as: "
    "consultá a coordinacionalquileres@gmail.com\n"
    "Otras consultas: coordinacionalquileres@gmail.com"
)

TRAMITES = (
    "Trámites ya iniciados y otras consultas\n\n"
    "A) Trámites por Ley 24.374 (Ley Pierri): tel. (0221) 427-2266 "
    "ints. 100, 118 y 109 (9 a 14 hs) — rtaactiva@gmail.com\n"
    "B) Trámites de ONG'S: tel. 0221 427-2266 int. 156 — "
    "registrovillasyasentamientos@gmail.com\n"
    "C) Consultas de Regularización Dominial: 0221 427-2266 ints. 142/119 "
    "(9 a 14 hs)\n"
    "D) Consultas de otros Programas de Escrituración Social: 0221 427-2266 "
    "ints. 147/133 (9 a 14 hs)\n"
    "E) Consultas de Regularización Dominial de Clubes, Instituciones y "
    "Entidades Deportivas: 0221 427-2266 int. 124 (9 a 14 hs)\n"
    "F) Departamento Social: 0221 427-2266 ints. 110/142 (8 a 14 hs) — "
    "socialtierras7@gmail.com"
)

REQUISITOS_LEY = (
    "Requisitos de la Ley 24.374 (Ley Pierri):\n"
    f"{DOCS}/ley-24374-requisitos.pdf"
)
FAQ_LEY = (
    "Preguntas frecuentes de la Ley 24.374 (Ley Pierri):\n"
    f"{DOCS}/ley-24374-preguntas-frecuentes.pdf"
)
REQUISITOS_ONG = (
    "Requisitos para la inscripción en el Registro Provincial de ONG'S:\n"
    f"{DOCS}/ong-requisitos-2025.pdf"
)
PLANILLA_ONG = (
    "Planilla de inscripción al Registro Provincial de ONG'S:\n"
    f"{DOCS}/ong-planilla-inscripcion-2025.pdf"
)
CONTACTO_LEY = (
    "Trámites por Ley 24.374 (Ley Pierri): tel. (0221) 427-2266 "
    "ints. 100, 118 y 109 (9 a 14 hs) — rtaactiva@gmail.com"
)
CONTACTO_ONG = (
    "Trámites de ONG'S: tel. 0221 427-2266 int. 156 — "
    "registrovillasyasentamientos@gmail.com"
)
CONTACTO_DOMINIAL = (
    "Consultas de Regularización Dominial: 0221 427-2266 ints. 142/119 "
    "(9 a 14 hs)"
)
CONTACTO_ESCRITURACION = (
    "Consultas de otros Programas de Escrituración Social: 0221 427-2266 "
    "ints. 147/133 (9 a 14 hs)"
)
CONTACTO_CLUBES = (
    "Consultas de Regularización Dominial de Clubes, Instituciones y "
    "Entidades Deportivas: 0221 427-2266 int. 124 (9 a 14 hs)"
)
CONTACTO_SOCIAL = (
    "Departamento Social: 0221 427-2266 ints. 110/142 (8 a 14 hs) — "
    "socialtierras7@gmail.com"
)
REGULARIZACION = (
    "Regularización dominial (Ley 24.374 / Ley Pierri)\n\n"
    "A) Requisitos:\n"
    f"{DOCS}/ley-24374-requisitos.pdf\n\n"
    "B) Preguntas frecuentes:\n"
    f"{DOCS}/ley-24374-preguntas-frecuentes.pdf\n\n"
    "Si ya iniciaste el trámite: 0221 427-2266 ints. 142/119 (9 a 14 hs)."
)
ALQUILER_1 = (
    "Contratos firmados hasta el 16/10/2023 (Ley 27.551):\n"
    f"{DOCS}/alquileres-hasta-2023-10-16.pdf"
)
ALQUILER_2 = (
    "Contratos firmados entre el 17/10/2023 y el 28/12/2023 (Ley 27.737):\n"
    f"{DOCS}/alquileres-2023-10-17-a-2023-12-28.pdf"
)
ALQUILER_3 = (
    "Contratos firmados a partir del 29/12/2023 (DNU 70/2023):\n"
    f"{DOCS}/alquileres-desde-2023-12-29.pdf"
)
CONTRATO_GUIA = (
    "Ejemplo de contrato y guía de derechos para inquilinos/as: "
    "consultá a coordinacionalquileres@gmail.com"
)

# El orden importa: el motor responde con la primera regla que coincide.
# Las reglas específicas van antes que las generales.
REGLAS: list[tuple[str, str]] = [
    # Atajos numéricos del menú (coinciden solo con el número de la opción).
    ("1", LEY_24374),
    ("2", ONG),
    ("3", VILLAS),
    ("4", ALQUILERES),
    ("5", TRAMITES),
    # Consultas de trámites ya iniciados.
    ("clubes", CONTACTO_CLUBES),
    ("entidades deportivas", CONTACTO_CLUBES),
    ("departamento social", CONTACTO_SOCIAL),
    ("social tierras", CONTACTO_SOCIAL),
    ("escrituracion social", CONTACTO_ESCRITURACION),
    ("otros programas de escrituracion", CONTACTO_ESCRITURACION),
    ("ya iniciado", TRAMITES),
    ("tramite ley 24 374", CONTACTO_LEY),
    ("tramite ley pierri", CONTACTO_LEY),
    ("tramite ong", CONTACTO_ONG),
    ("consulta regularizacion dominial", CONTACTO_DOMINIAL),
    ("regularizacion dominial", REGULARIZACION),
    # Descargas y sub-opciones.
    ("planilla de inscripcion", PLANILLA_ONG),
    ("formulario de inscripcion", PLANILLA_ONG),
    ("planilla ong", PLANILLA_ONG),
    ("requisitos ong", REQUISITOS_ONG),
    ("requisitos organizacion", REQUISITOS_ONG),
    ("requisitos registro ong", REQUISITOS_ONG),
    ("preguntas frecuentes", FAQ_LEY),
    ("faq", FAQ_LEY),
    ("requisitos ley 24 374", REQUISITOS_LEY),
    ("requisitos ley pierri", REQUISITOS_LEY),
    ("requisitos pierri", REQUISITOS_LEY),
    ("ley 24374", REQUISITOS_LEY),
    ("16 10 2023", ALQUILER_1),
    ("contrato hasta el 16 10 2023", ALQUILER_1),
    ("ley 27 551", ALQUILER_1),
    ("folleto 1", ALQUILER_1),
    ("17 10 2023", ALQUILER_2),
    ("28 12 2023", ALQUILER_2),
    ("contrato entre el 17 10 2023 y el 28 12 2023", ALQUILER_2),
    ("ley 27 737", ALQUILER_2),
    ("folleto 2", ALQUILER_2),
    ("29 12 2023", ALQUILER_3),
    ("contrato a partir del 29 12 2023", ALQUILER_3),
    ("dnu 70", ALQUILER_3),
    ("folleto 3", ALQUILER_3),
    ("ejemplo de contrato", CONTRATO_GUIA),
    ("modelo de contrato", CONTRATO_GUIA),
    ("guia de derechos", CONTRATO_GUIA),
    ("derechos de inquilinos", CONTRATO_GUIA),
    ("derechos para inquilinos", CONTRATO_GUIA),
    # Opciones generales del menú.
    ("villas y asentamientos", VILLAS),
    ("villas", VILLAS),
    ("villa", VILLAS),
    ("barrio inscripto", VILLAS),
    ("barrio", VILLAS),
    ("registro publico provincial", VILLAS),
    ("alquiler", ALQUILERES),
    ("inquilino", ALQUILERES),
    ("inscripcion ong", ONG),
    ("registro provincial de ong", ONG),
    ("organizacion", ONG),
    ("ong", ONG),
    ("escritura de tu casa", LEY_24374),
    ("escritura casa", LEY_24374),
    ("ley 24 374", LEY_24374),
    ("ley pierri", LEY_24374),
    ("escritura", LEY_24374),
]


async def seed_respuesta_activa() -> bool:
    """Crea el negocio si falta y carga sus reglas si todavía no tiene.

    Devuelve True si incorporó las reglas; False si el negocio ya tenía reglas.
    """
    async with async_session_factory() as session:
        negocio = await session.scalar(
            select(Negocio).where(Negocio.slug == SLUG)
        )
        if negocio is None:
            negocio = Negocio(
                slug=SLUG,
                nombre=NOMBRE,
                activo=True,
                autoresponder=True,
            )
            session.add(negocio)
            await session.flush()

        cantidad = await session.scalar(
            select(func.count(Regla.id)).where(Regla.negocio_id == negocio.id)
        )
        if cantidad:
            return False

        negocio.greeting = negocio.greeting or GREETING
        negocio.default_reply = negocio.default_reply or DEFAULT_REPLY

        for posicion, (keyword, respuesta) in enumerate(REGLAS):
            session.add(
                Regla(
                    negocio_id=negocio.id,
                    keyword=keyword,
                    respuesta=respuesta,
                    posicion=posicion,
                )
            )

        await session.commit()
        return True


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    creadas = asyncio.run(seed_respuesta_activa())
    if creadas:
        logger.info("reglas de Respuesta Activa incorporadas (%d)", len(REGLAS))
    else:
        logger.info("Respuesta Activa ya tenía reglas; no se modificó")


if __name__ == "__main__":
    main()
