"""phase 5: task schedules, mcp tools/fields, skill content

Revision ID: d1e2f3a4b5c6
Revises: c9f3a8b14d7e
Create Date: 2026-12-16 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd1e2f3a4b5c6'
down_revision: Union[str, None] = 'c9f3a8b14d7e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'task_schedules',
        sa.Column('company_id', sa.String(length=36), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('target', sa.String(length=255), nullable=False),
        sa.Column('goal', sa.Text(), nullable=False),
        sa.Column('llm_profile_id', sa.String(length=36), nullable=True),
        sa.Column('kind', sa.String(length=10), nullable=False),
        sa.Column('interval_minutes', sa.Integer(), nullable=True),
        sa.Column('weekday', sa.Integer(), nullable=True),
        sa.Column('time_of_day', sa.String(length=5), nullable=True),
        sa.Column('enabled', sa.Boolean(), nullable=False),
        sa.Column('last_run_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('next_run_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('run_count', sa.Integer(), nullable=False),
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('org_id', sa.String(length=36), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['llm_profile_id'], ['llm_profiles.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_task_schedules_org_id'), 'task_schedules', ['org_id'], unique=False)
    op.create_index(op.f('ix_task_schedules_company_id'), 'task_schedules', ['company_id'], unique=False)

    op.add_column('mcp_servers', sa.Column('command', sa.String(length=500), nullable=True))
    op.add_column('mcp_servers', sa.Column('args', sa.JSON(), nullable=False, server_default='[]'))
    op.add_column('mcp_servers', sa.Column('url', sa.String(length=500), nullable=True))
    op.add_column('mcp_servers', sa.Column('last_error', sa.Text(), nullable=True))

    op.create_table(
        'mcp_tools',
        sa.Column('mcp_server_id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(length=160), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('input_schema', sa.JSON(), nullable=False),
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['mcp_server_id'], ['mcp_servers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_mcp_tools_mcp_server_id'), 'mcp_tools', ['mcp_server_id'], unique=False)

    op.add_column('skills', sa.Column('content', sa.Text(), nullable=False, server_default=''))


def downgrade() -> None:
    op.drop_column('skills', 'content')

    op.drop_index(op.f('ix_mcp_tools_mcp_server_id'), table_name='mcp_tools')
    op.drop_table('mcp_tools')

    op.drop_column('mcp_servers', 'last_error')
    op.drop_column('mcp_servers', 'url')
    op.drop_column('mcp_servers', 'args')
    op.drop_column('mcp_servers', 'command')

    op.drop_index(op.f('ix_task_schedules_company_id'), table_name='task_schedules')
    op.drop_index(op.f('ix_task_schedules_org_id'), table_name='task_schedules')
    op.drop_table('task_schedules')
