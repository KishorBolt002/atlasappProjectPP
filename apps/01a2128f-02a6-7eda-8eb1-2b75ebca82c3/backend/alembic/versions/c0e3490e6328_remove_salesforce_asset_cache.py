"""remove salesforce asset cache

Revision ID: c0e3490e6328
Revises: 6da7e5c2cceb
Create Date: 2026-12-11 13:26:37.639733

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import pgvector.sqlalchemy  # noqa: F401
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'c0e3490e6328'
down_revision: Union[str, None] = '6da7e5c2cceb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # The app no longer reads Salesforce: drop the cached Salesforce Asset rows
    # and the sync job history. Indexes are dropped with their tables.
    # test_notes is untouched.
    op.drop_table('cached_assets')
    op.drop_table('sync_jobs')


def downgrade() -> None:
    # Recreates the empty tables only; dropped cached records are not restored.
    op.create_table('sync_jobs',
    sa.Column('id', sa.UUID(), autoincrement=False, nullable=False),
    sa.Column('sync_type', sa.VARCHAR(length=255), autoincrement=False, nullable=False),
    sa.Column('status', sa.VARCHAR(length=32), server_default=sa.text("'pending'::character varying"), autoincrement=False, nullable=False),
    sa.Column('cursor', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), autoincrement=False, nullable=False),
    sa.Column('attempt', sa.INTEGER(), server_default=sa.text('0'), autoincrement=False, nullable=False),
    sa.Column('attempt_id', sa.UUID(), autoincrement=False, nullable=True),
    sa.Column('lease_expires_at', postgresql.TIMESTAMP(timezone=True), autoincrement=False, nullable=True),
    sa.Column('records_synced', sa.INTEGER(), server_default=sa.text('0'), autoincrement=False, nullable=False),
    sa.Column('failure_reason', sa.TEXT(), autoincrement=False, nullable=True),
    sa.Column('started_at', postgresql.TIMESTAMP(timezone=True), autoincrement=False, nullable=True),
    sa.Column('finished_at', postgresql.TIMESTAMP(timezone=True), autoincrement=False, nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), autoincrement=False, nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), autoincrement=False, nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sync_jobs'))
    )
    op.create_index(op.f('uq_sync_jobs_active'), 'sync_jobs', ['sync_type'], unique=True, postgresql_where=sa.text("status IN ('pending', 'running')"))
    op.create_index(op.f('ix_sync_jobs_sync_jobs_sync_type'), 'sync_jobs', ['sync_type'], unique=False)
    op.create_table('cached_assets',
    sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False),
    sa.Column('sf_id', sa.VARCHAR(length=18), autoincrement=False, nullable=False),
    sa.Column('name', sa.VARCHAR(length=255), autoincrement=False, nullable=False),
    sa.Column('account_name', sa.VARCHAR(length=255), autoincrement=False, nullable=True),
    sa.Column('product_code', sa.VARCHAR(length=255), autoincrement=False, nullable=True),
    sa.Column('product_family', sa.VARCHAR(length=255), autoincrement=False, nullable=True),
    sa.Column('current_mrr', sa.NUMERIC(), autoincrement=False, nullable=True),
    sa.Column('total_lifecycle_amount', sa.NUMERIC(), autoincrement=False, nullable=True),
    sa.Column('lifecycle_start_date', sa.DATE(), autoincrement=False, nullable=True),
    sa.Column('lifecycle_end_date', sa.DATE(), autoincrement=False, nullable=True),
    sa.Column('renewal_term', sa.INTEGER(), autoincrement=False, nullable=True),
    sa.Column('renewal_term_unit', sa.VARCHAR(length=255), autoincrement=False, nullable=True),
    sa.Column('owner_name', sa.VARCHAR(length=255), autoincrement=False, nullable=True),
    sa.Column('sf_created_date', postgresql.TIMESTAMP(timezone=True), autoincrement=False, nullable=True),
    sa.Column('synced_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), autoincrement=False, nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_cached_assets')),
    sa.UniqueConstraint('sf_id', name=op.f('uq_cached_assets_sf_id'))
    )
    # ### end Alembic commands ###