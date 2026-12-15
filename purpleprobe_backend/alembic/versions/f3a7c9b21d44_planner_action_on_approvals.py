"""planner action on approvals

Revision ID: f3a7c9b21d44
Revises: 8c90ba211a61
Create Date: 2026-12-15 19:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f3a7c9b21d44'
down_revision: Union[str, None] = '8c90ba211a61'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # The planner's proposed action (app/engine/orchestrator.py _decide_next_action), so approving/denying
    # it resumes the exact same action instead of asking the LLM to decide again.
    op.add_column('approvals', sa.Column('action_json', sa.JSON(), nullable=True))
    op.add_column('approvals', sa.Column('consumed', sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    op.drop_column('approvals', 'consumed')
    op.drop_column('approvals', 'action_json')
