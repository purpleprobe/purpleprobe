"""phase 3: context compaction digest on tasks

Revision ID: b7d4e1f29a03
Revises: a1b2c3d4e5f6
Create Date: 2026-12-15 21:55:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7d4e1f29a03'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('tasks', sa.Column('context_digest', sa.Text(), nullable=True))
    op.add_column('tasks', sa.Column('context_digest_covers', sa.Integer(), nullable=False, server_default='0'))


def downgrade() -> None:
    op.drop_column('tasks', 'context_digest_covers')
    op.drop_column('tasks', 'context_digest')
