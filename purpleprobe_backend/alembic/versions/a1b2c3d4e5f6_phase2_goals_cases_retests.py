"""phase 2: goals, finding cases, finding retests

Revision ID: a1b2c3d4e5f6
Revises: f3a7c9b21d44
Create Date: 2026-12-15 21:25:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = 'f3a7c9b21d44'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'finding_cases',
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('summary', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=10), nullable=False),
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('org_id', sa.String(length=36), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_finding_cases_org_id'), 'finding_cases', ['org_id'], unique=False)

    op.create_table(
        'goals',
        sa.Column('task_id', sa.String(length=36), nullable=False),
        sa.Column('order', sa.Integer(), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('criterion', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=10), nullable=False),
        sa.Column('evidence', sa.Text(), nullable=False),
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('org_id', sa.String(length=36), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_goals_org_id'), 'goals', ['org_id'], unique=False)
    op.create_index(op.f('ix_goals_task_id'), 'goals', ['task_id'], unique=False)

    op.create_table(
        'finding_retests',
        sa.Column('finding_id', sa.String(length=36), nullable=False),
        sa.Column('verdict', sa.String(length=20), nullable=False),
        sa.Column('summary', sa.Text(), nullable=False),
        sa.Column('evidence', sa.Text(), nullable=False),
        sa.Column('command', sa.Text(), nullable=False),
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('org_id', sa.String(length=36), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['org_id'], ['organizations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['finding_id'], ['findings.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_finding_retests_org_id'), 'finding_retests', ['org_id'], unique=False)
    op.create_index(op.f('ix_finding_retests_finding_id'), 'finding_retests', ['finding_id'], unique=False)

    op.add_column('findings', sa.Column('source_tool', sa.String(length=40), nullable=True))
    op.add_column('findings', sa.Column('source_command', sa.Text(), nullable=True))
    op.add_column('findings', sa.Column('case_id', sa.String(length=36), nullable=True))
    op.create_index(op.f('ix_findings_case_id'), 'findings', ['case_id'], unique=False)
    op.create_foreign_key('fk_findings_case_id', 'findings', 'finding_cases', ['case_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    op.drop_constraint('fk_findings_case_id', 'findings', type_='foreignkey')
    op.drop_index(op.f('ix_findings_case_id'), table_name='findings')
    op.drop_column('findings', 'case_id')
    op.drop_column('findings', 'source_command')
    op.drop_column('findings', 'source_tool')

    op.drop_index(op.f('ix_finding_retests_finding_id'), table_name='finding_retests')
    op.drop_index(op.f('ix_finding_retests_org_id'), table_name='finding_retests')
    op.drop_table('finding_retests')

    op.drop_index(op.f('ix_goals_task_id'), table_name='goals')
    op.drop_index(op.f('ix_goals_org_id'), table_name='goals')
    op.drop_table('goals')

    op.drop_index(op.f('ix_finding_cases_org_id'), table_name='finding_cases')
    op.drop_table('finding_cases')
