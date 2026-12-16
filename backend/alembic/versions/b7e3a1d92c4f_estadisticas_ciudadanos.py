"""datos del ciudadano y opciones elegidas

Revision ID: b7e3a1d92c4f
Revises: 9f4c2a7b1d3e
Create Date: 2026-12-11 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b7e3a1d92c4f"
down_revision: Union[str, None] = "9f4c2a7b1d3e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("conversaciones", sa.Column("nombre", sa.String(length=120), nullable=True))
    op.add_column("conversaciones", sa.Column("apellido", sa.String(length=120), nullable=True))
    op.add_column("conversaciones", sa.Column("dni", sa.String(length=8), nullable=True))
    op.create_table(
        "selecciones",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("conversacion_id", sa.Uuid(), nullable=False),
        sa.Column("opcion", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["conversacion_id"],
            ["conversaciones.id"],
            name=op.f("fk_selecciones_conversacion_id_conversaciones"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_selecciones")),
    )
    op.create_index(
        op.f("ix_selecciones_conversacion_id"),
        "selecciones",
        ["conversacion_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_selecciones_conversacion_id"), table_name="selecciones")
    op.drop_table("selecciones")
    op.drop_column("conversaciones", "dni")
    op.drop_column("conversaciones", "apellido")
    op.drop_column("conversaciones", "nombre")
