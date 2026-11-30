import asyncio
import httpx
from typing import List
from app.config import settings

EMBEDDING_URL = f"{settings.EMBEDDING_BASE_URL}/embeddings"


async def embed_texts(texts: List[str]) -> List[List[float]]:
    if not texts:
        return []

    headers = {
        "Authorization": f"Bearer {settings.EMBEDDING_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": settings.EMBEDDING_MODEL,
        "input": texts,
        "encoding_format": "float"
    }

    # 网络抖动重试：最多 3 次，间隔递增
    async with httpx.AsyncClient(timeout=30.0) as client:
        for attempt in range(1, 4):
            try:
                response = await client.post(EMBEDDING_URL, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                break
            except Exception as e:
                print(f"⚠️ Embedding API 第 {attempt} 次失败: {e}")
                if attempt == 3:
                    raise
                await asyncio.sleep(1.0 * attempt)

    embeddings = [item["embedding"] for item in data["data"]]

    # 必须和输入一一对应，否则后面写库时会错位或 IndexError
    if len(embeddings) != len(texts):
        raise ValueError(f"向量数量不匹配：输入 {len(texts)} 条，返回 {len(embeddings)} 条")

    if len(embeddings[0]) != settings.EMBEDDING_DIM:
        raise ValueError(f"维度错误：期望 {settings.EMBEDDING_DIM}，实际得到 {len(embeddings[0])}")

    return embeddings
