import asyncio
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.blog_client import BLOG_API_BASE_URL, fetch_all_articles
from app.services.chunker import split_markdown
from app.services.embedding import embed_texts
from app.services.vector_store import delete_article_chunks, bulk_insert_chunks
from app.config import settings


async def process_ingest(db: AsyncSession):
    print("🚀 开始执行同步任务...")

    # fetch_all_articles 已包含正文拉取，无需再包装一层重复请求详情
    articles = await fetch_all_articles()
    if not articles:
        print("❌ 没有拉取到任何文章，任务结束")
        return

    print(f"📄 共获取 {len(articles)} 篇文章，开始切块...")

    all_chunks_data = []
    all_slugs = []

    for art in articles:
        slug = art.get("slug")
        title = art.get("title", "无标题")
        content = art.get("content", "")
        published_at_str = art.get("published_at")

        published_at = None
        if published_at_str:
            try:
                published_at = datetime.fromisoformat(published_at_str)
                # 接口返回的时间不带时区，补 UTC，避免写入 timestamptz 时报错或被按本地时区解释
                if published_at.tzinfo is None:
                    published_at = published_at.replace(tzinfo=timezone.utc)
            except ValueError:
                published_at = None

        if not content or not slug:
            continue

        all_slugs.append(slug)
        chunks = split_markdown(content, title)

        for idx, chunk_text in enumerate(chunks):
            all_chunks_data.append({
                "article_slug": slug,
                "chunk_index": idx,
                "chunk_text": chunk_text,
                "article_title": title,
                "article_url": f"{BLOG_API_BASE_URL}/articles/{slug}",
                "published_at": published_at,
                "token_count": len(chunk_text),  # 近似值：按字符数估算，非分词器结果
                "embedded_model": settings.EMBEDDING_MODEL,
            })

    print(f"🔪 切块完成，共产生 {len(all_chunks_data)} 个切片。开始向量化...")

    # 硅基流动限制，每批 16 条
    batch_size = 16
    for i in range(0, len(all_chunks_data), batch_size):
        batch = all_chunks_data[i:i + batch_size]
        texts_to_embed = [c["chunk_text"] for c in batch]

        try:
            embeddings = await embed_texts(texts_to_embed)
            for j, emb in enumerate(embeddings):
                batch[j]["embedding"] = emb
            print(f"  -> 已处理 {min(i + batch_size, len(all_chunks_data))}/{len(all_chunks_data)} 个切片")
            await asyncio.sleep(0.5)  # 防限流
        except Exception as e:
            # 此时还没写库，直接返回是安全的
            print(f"❌ 向量化失败 (第 {i} 到 {i + batch_size} 条): {e}")
            return

    print("💾 正在写入数据库...")
    try:
        # 删除旧数据和插入新数据放在同一个事务里：
        # 任一步失败都会整体回滚，避免"旧数据删了、新数据没插进去"
        await delete_article_chunks(db, all_slugs)
        await bulk_insert_chunks(db, all_chunks_data)
        await db.commit()
        print("✅ 入库成功！数据同步任务完成。")
    except Exception as e:
        await db.rollback()
        print(f"❌ 数据库写入失败，已回滚: {e}")
