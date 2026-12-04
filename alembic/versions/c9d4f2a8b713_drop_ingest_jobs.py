"""Drop unused ingest_jobs table

Revision ID: c9d4f2a8b713
Revises: f3c1a9d24e60
Create Date: 2026-12-04 16:12:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'c9d4f2a8b713'
down_revision: Union[str, Sequence[str], None] = 'f3c1a9d24e60'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Drop the unused ingest_jobs table."""
    op.drop_table('ingest_jobs')


def downgrade() -> None:
    """Recreate ingest_jobs table (structure only; no data to restore)."""
    op.create_table(
        'ingest_jobs',
        sa.Column('job_id', sa.UUID(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=True),
        sa.Column('total_articles', sa.Integer(), nullable=True),
        sa.Column('done_articles', sa.Integer(), nullable=True),
        sa.Column('total_chunks', sa.Integer(), nullable=True),
        sa.Column('failed_chunks', sa.Integer(), nullable=True),
        sa.Column('error_detail', sa.Text(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('triggered_by', sa.String(length=50), nullable=True),
        sa.PrimaryKeyConstraint('job_id'),
    )
