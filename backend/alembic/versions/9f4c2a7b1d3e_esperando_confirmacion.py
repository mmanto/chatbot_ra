"""estado de confirmación en conversaciones

Revision ID: 9f4c2a7b1d3e
Revises: cfe6121cceda
Create Date: 2026-12-10 14:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9f4c2a7b1d3e"
down_revision: Union[str, None] = "cfe6121cceda"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "conversaciones",
        sa.Column(
            "esperando_confirmacion",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
    )
    op.alter_column("conversaciones", "esperando_confirmacion", server_default=None)


def downgrade() -> None:
    op.drop_column("conversaciones", "esperando_confirmacion")
