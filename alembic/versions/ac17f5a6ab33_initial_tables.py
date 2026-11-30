"""Initial tables

Revision ID: ac17f5a6ab33
Revises: 
Create Date: 2026-11-29 15:44:06.106960

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision: str = 'ac17f5a6ab33'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 新库需要 pgvector 扩展才能建 Vector 列；已有库上这条语句无副作用
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table('article_chunks',
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('article_slug', sa.String(length=200), nullable=False),
    sa.Column('chunk_index', sa.Integer(), nullable=False),
    sa.Column('chunk_text', sa.Text(), nullable=False),
    sa.Column('article_title', sa.String(length=300), nullable=True),
    sa.Column('article_url', sa.String(length=500), nullable=True),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('token_count', sa.Integer(), nullable=True),
    sa.Column('embedding', Vector(dim=1024), nullable=True),
    sa.Column('embedded_model', sa.String(length=100), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_article_chunks_article_slug'), 'article_chunks', ['article_slug'], unique=False)
    op.create_table('ingest_jobs',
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
    sa.PrimaryKeyConstraint('job_id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('ingest_jobs')
    op.drop_index(op.f('ix_article_chunks_article_slug'), table_name='article_chunks')
    op.drop_table('article_chunks')
