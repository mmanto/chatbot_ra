import secrets
import uuid

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories import estadistica_repository, negocio_repository
from app.schemas.estadistica import (
    CiudadanoConteo,
    CiudadanoEstadistica,
    ConteoAnio,
    ConteoMes,
    ConteoOpcion,
    EstadisticasOut,
)
from app.services import negocio_service


def _validar_filtros(anio: int | None, mes: int | None) -> None:
    if mes is not None and anio is None:
        raise HTTPException(
            status_code=422,
            detail="Debe indicar el año para filtrar por mes",
        )


async def obtener(
    session: AsyncSession,
    negocio_id: uuid.UUID,
    anio: int | None,
    mes: int | None,
) -> EstadisticasOut:
    await negocio_service.obtener(session, negocio_id)
    _validar_filtros(anio, mes)
    return await _construir(session, negocio_id, anio, mes)


async def obtener_publico(
    session: AsyncSession,
    slug: str,
    api_key: str | None,
    anio: int | None,
    mes: int | None,
) -> EstadisticasOut:
    negocio = await negocio_repository.get_by_slug(session, slug)
    if negocio is None:
        raise HTTPException(
            status_code=404,
            detail="Negocio no encontrado",
        )
    if not api_key or not secrets.compare_digest(
        negocio.api_key.encode(), api_key.encode()
    ):
        raise HTTPException(
            status_code=401,
            detail="API key inválida o ausente",
        )
    _validar_filtros(anio, mes)
    return await _construir(session, negocio.id, anio, mes)


async def _construir(
    session: AsyncSession,
    negocio_id: uuid.UUID,
    anio: int | None,
    mes: int | None,
) -> EstadisticasOut:
    total_contactos = await estadistica_repository.contar_contactos(
        session, negocio_id, anio, mes
    )
    total_ciudadanos = await estadistica_repository.contar_ciudadanos_distintos(
        session, negocio_id, anio, mes
    )
    anios_disponibles = await estadistica_repository.anios_disponibles(
        session, negocio_id
    )
    por_anio = await estadistica_repository.contar_por_anio(
        session, negocio_id, anio, mes
    )
    por_mes = await estadistica_repository.contar_por_mes(
        session, negocio_id, anio, mes
    )
    por_opcion = await estadistica_repository.contar_por_opcion(
        session, negocio_id, anio, mes
    )
    por_ciudadano = await estadistica_repository.contar_por_ciudadano(
        session, negocio_id, anio, mes
    )
    detalle = await estadistica_repository.listar_ciudadanos(
        session, negocio_id, anio, mes
    )

    return EstadisticasOut(
        total_contactos=total_contactos,
        total_ciudadanos=total_ciudadanos,
        anios_disponibles=anios_disponibles,
        por_anio=[ConteoAnio(anio=a, cantidad=c) for a, c in por_anio],
        por_mes=[ConteoMes(anio=a, mes=m, cantidad=c) for a, m, c in por_mes],
        por_opcion=[ConteoOpcion(opcion=o, cantidad=c) for o, c in por_opcion],
        por_ciudadano=[
            CiudadanoConteo(
                nombre=n, apellido=a, dni=d, cantidad_contactos=c
            )
            for n, a, d, c in por_ciudadano
        ],
        ciudadanos=[
            CiudadanoEstadistica(
                nombre=conversacion.nombre or "",
                apellido=conversacion.apellido or "",
                dni=conversacion.dni or "",
                created_at=conversacion.created_at,
                opciones=opciones,
            )
            for conversacion, opciones in detalle
        ],
    )
