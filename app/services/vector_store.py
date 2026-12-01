from sqlalchemy import bindparam, delete, insert, text
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.article_chunk import ArticleChunk
from pgvector.sqlalchemy import Vector
from typing import List, Dict


async def delete_article_chunks(db: AsyncSession, slugs: List[str]):
    """根据 slug 批量删除旧切片（不提交，由调用方统一事务）"""
    if not slugs:
        return
    await db.execute(delete(ArticleChunk).where(ArticleChunk.article_slug.in_(slugs)))


async def bulk_insert_chunks(db: AsyncSession, rows: List[Dict]):
    """批量插入新切片（不提交，由调用方统一事务）"""
    if not rows:
        return
    # 用 insert() 比逐条 add() 快几十倍
    await db.execute(insert(ArticleChunk), rows)


# 检索函数：把 list 显式绑定为 Vector 类型，否则 asyncpg 会当成 float[] 而报类型不匹配
# 按文章去重：每篇最多取 PER_ARTICLE 条，避免 top-k 被同一篇文章的相似切片占满，
# 让送进 LLM 的上下文覆盖更多来源，同时减少重复内容带来的 token 浪费。
PER_ARTICLE = 2


async def search_similar(
    db: AsyncSession,
    vec: List[float],
    limit: int = 5,
    per_article: int = PER_ARTICLE,
):
    if per_article < 1:
        raise ValueError("per_article 必须大于等于 1")

    sql = text("""
        WITH ranked AS (
            SELECT article_slug, article_title, chunk_text,
                   1 - (embedding <=> cast(:vec as vector)) AS score,
                   ROW_NUMBER() OVER (
                       PARTITION BY article_slug
                       ORDER BY embedding <=> cast(:vec as vector)
                   ) AS rn
            FROM article_chunks
            WHERE embedding IS NOT NULL
        )
        SELECT article_slug, article_title, chunk_text, score
        FROM ranked
        WHERE rn <= :per_article
        ORDER BY score DESC
        LIMIT :limit
    """).bindparams(bindparam("vec", type_=Vector()))
    result = await db.execute(
        sql, {"vec": vec, "limit": limit, "per_article": per_article}
    )
    return result.mappings().all()
