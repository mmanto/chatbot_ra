"""api key por negocio

Revision ID: c4d9e7f1a2b8
Revises: b7e3a1d92c4f
Create Date: 2026-12-16 10:00:00.000000

"""
import secrets
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c4d9e7f1a2b8"
down_revision: Union[str, None] = "b7e3a1d92c4f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "negocios", sa.Column("api_key", sa.String(length=64), nullable=True)
    )

    negocios = sa.table(
        "negocios",
        sa.column("id", sa.Uuid()),
        sa.column("api_key", sa.String(length=64)),
    )
    conn = op.get_bind()
    for (negocio_id,) in conn.execute(sa.text("SELECT id FROM negocios")).all():
        conn.execute(
            negocios.update()
            .where(negocios.c.id == negocio_id)
            .values(api_key=secrets.token_urlsafe(32))
        )

    op.alter_column("negocios", "api_key", nullable=False)
    op.create_index(
        op.f("ix_negocios_api_key"), "negocios", ["api_key"], unique=True
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_negocios_api_key"), table_name="negocios")
    op.drop_column("negocios", "api_key")
