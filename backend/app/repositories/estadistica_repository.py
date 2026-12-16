import uuid

from sqlalchemy import extract, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversacion import Conversacion
from app.models.seleccion import Seleccion

ZONA_HORARIA = "America/Argentina/Buenos_Aires"


def _local_created_at():
    return func.timezone(ZONA_HORARIA, Conversacion.created_at)


def _filtros(
    negocio_id: uuid.UUID, anio: int | None, mes: int | None
) -> list:
    condiciones = [
        Conversacion.negocio_id == negocio_id,
        Conversacion.dni.is_not(None),
    ]
    if anio is not None:
        condiciones.append(extract("year", _local_created_at()) == anio)
    if mes is not None:
        condiciones.append(extract("month", _local_created_at()) == mes)
    return condiciones


async def anios_disponibles(
    session: AsyncSession, negocio_id: uuid.UUID
) -> list[int]:
    anio_expr = extract("year", _local_created_at())
    result = await session.scalars(
        select(anio_expr)
        .where(
            Conversacion.negocio_id == negocio_id,
            Conversacion.dni.is_not(None),
        )
        .distinct()
        .order_by(anio_expr.asc())
    )
    return [int(a) for a in result]


async def contar_por_anio(
    session: AsyncSession, negocio_id: uuid.UUID, anio: int | None, mes: int | None
) -> list[tuple[int, int]]:
    anio_expr = extract("year", _local_created_at())
    result = await session.execute(
        select(anio_expr, func.count(Conversacion.id))
        .where(*_filtros(negocio_id, anio, mes))
        .group_by(anio_expr)
        .order_by(anio_expr.asc())
    )
    return [(int(a), int(c)) for a, c in result.all()]


async def contar_por_mes(
    session: AsyncSession, negocio_id: uuid.UUID, anio: int | None, mes: int | None
) -> list[tuple[int, int, int]]:
    anio_expr = extract("year", _local_created_at())
    mes_expr = extract("month", _local_created_at())
    result = await session.execute(
        select(anio_expr, mes_expr, func.count(Conversacion.id))
        .where(*_filtros(negocio_id, anio, mes))
        .group_by(anio_expr, mes_expr)
        .order_by(anio_expr.asc(), mes_expr.asc())
    )
    return [(int(a), int(m), int(c)) for a, m, c in result.all()]


async def contar_por_opcion(
    session: AsyncSession, negocio_id: uuid.UUID, anio: int | None, mes: int | None
) -> list[tuple[str, int]]:
    result = await session.execute(
        select(Seleccion.opcion, func.count(Seleccion.id))
        .join(Conversacion, Seleccion.conversacion_id == Conversacion.id)
        .where(*_filtros(negocio_id, anio, mes))
        .group_by(Seleccion.opcion)
        .order_by(func.count(Seleccion.id).desc(), Seleccion.opcion.asc())
    )
    return [(opcion, int(c)) for opcion, c in result.all()]


async def contar_contactos(
    session: AsyncSession, negocio_id: uuid.UUID, anio: int | None, mes: int | None
) -> int:
    total = await session.scalar(
        select(func.count(Conversacion.id)).where(*_filtros(negocio_id, anio, mes))
    )
    return int(total or 0)


async def contar_ciudadanos_distintos(
    session: AsyncSession, negocio_id: uuid.UUID, anio: int | None, mes: int | None
) -> int:
    total = await session.scalar(
        select(func.count(func.distinct(Conversacion.dni))).where(
            *_filtros(negocio_id, anio, mes)
        )
    )
    return int(total or 0)


async def contar_por_ciudadano(
    session: AsyncSession, negocio_id: uuid.UUID, anio: int | None, mes: int | None
) -> list[tuple[str, str, str, int]]:
    base = (
        select(
            Conversacion.dni,
            Conversacion.nombre,
            Conversacion.apellido,
            Conversacion.created_at,
            Conversacion.id,
        )
        .where(*_filtros(negocio_id, anio, mes))
        .subquery()
    )
    ranked = (
        select(
            base.c.dni,
            base.c.nombre,
            base.c.apellido,
            func.row_number()
            .over(
                partition_by=base.c.dni,
                order_by=(base.c.created_at.desc(), base.c.id.desc()),
            )
            .label("rn"),
        )
        .subquery()
    )
    counts = (
        select(base.c.dni.label("dni"), func.count().label("cantidad"))
        .group_by(base.c.dni)
        .subquery()
    )
    result = await session.execute(
        select(
            func.coalesce(ranked.c.nombre, "").label("nombre"),
            func.coalesce(ranked.c.apellido, "").label("apellido"),
            ranked.c.dni,
            counts.c.cantidad,
        )
        .select_from(ranked)
        .join(counts, counts.c.dni == ranked.c.dni)
        .where(ranked.c.rn == 1)
        .order_by(
            counts.c.cantidad.desc(),
            func.coalesce(ranked.c.apellido, "").asc(),
            func.coalesce(ranked.c.nombre, "").asc(),
            ranked.c.dni.asc(),
        )
    )
    return [(str(n), str(a), str(d), int(c)) for n, a, d, c in result.all()]


async def listar_ciudadanos(
    session: AsyncSession, negocio_id: uuid.UUID, anio: int | None, mes: int | None
) -> list[tuple[Conversacion, list[str]]]:
    conversaciones = list(
        await session.scalars(
            select(Conversacion)
            .where(*_filtros(negocio_id, anio, mes))
            .order_by(Conversacion.created_at.desc(), Conversacion.id.desc())
        )
    )
    if not conversaciones:
        return []

    ids = [c.id for c in conversaciones]
    selecciones = await session.execute(
        select(Seleccion.conversacion_id, Seleccion.opcion)
        .where(Seleccion.conversacion_id.in_(ids))
        .order_by(Seleccion.created_at.asc(), Seleccion.id.asc())
    )
    opciones_por_conversacion: dict[uuid.UUID, list[str]] = {c.id: [] for c in conversaciones}
    for conversacion_id, opcion in selecciones.all():
        opciones_por_conversacion[conversacion_id].append(opcion)

    return [(c, opciones_por_conversacion[c.id]) for c in conversaciones]
