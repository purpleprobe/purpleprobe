"""phase 4: traffic headers/bodies

Revision ID: c9f3a8b14d7e
Revises: b7d4e1f29a03
Create Date: 2026-12-15 22:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c9f3a8b14d7e'
down_revision: Union[str, None] = 'b7d4e1f29a03'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('traffic_entries', sa.Column('request_headers', sa.JSON(), nullable=False, server_default='{}'))
    op.add_column('traffic_entries', sa.Column('request_body', sa.Text(), nullable=True))
    op.add_column('traffic_entries', sa.Column('request_body_truncated', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('traffic_entries', sa.Column('response_headers', sa.JSON(), nullable=False, server_default='{}'))
    op.add_column('traffic_entries', sa.Column('response_body', sa.Text(), nullable=True))
    op.add_column('traffic_entries', sa.Column('response_body_truncated', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('traffic_entries', sa.Column('duration_ms', sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column('traffic_entries', 'duration_ms')
    op.drop_column('traffic_entries', 'response_body_truncated')
    op.drop_column('traffic_entries', 'response_body')
    op.drop_column('traffic_entries', 'response_headers')
    op.drop_column('traffic_entries', 'request_body_truncated')
    op.drop_column('traffic_entries', 'request_body')
    op.drop_column('traffic_entries', 'request_headers')
