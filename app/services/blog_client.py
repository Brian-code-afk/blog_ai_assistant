import httpx
import asyncio
import json
from pathlib import Path
from typing import List, Dict, Any

BLOG_API_BASE_URL = "http://8.137.200.124"

# 概念性补充资料：博客原文只写了命令速查，缺"是什么"这类定义。
# 这里按 slug 合并一段说明到正文最前面，不改动线上博客数据。
_SUPPLEMENTS_FILE = Path(__file__).resolve().parent.parent / "data" / "article_supplements.json"


def _load_supplements() -> Dict[str, str]:
    """读取补充资料配置；文件不存在或格式错误时返回空，不影响主流程。"""
    try:
        with _SUPPLEMENTS_FILE.open(encoding="utf-8") as f:
            data = json.load(f)
        return {k: v for k, v in data.items() if not k.startswith("_") and isinstance(v, str)}
    except (FileNotFoundError, json.JSONDecodeError, OSError) as e:
        print(f"⚠️ 补充资料未加载（{_SUPPLEMENTS_FILE.name}）: {e}")
        return {}


async def fetch_article_list() -> List[Dict[str, Any]]:
    """只拉文章列表（不拉正文），用于计算变更指纹。一次请求即可完成。"""
    all_articles = []
    page_num = 1
    page_size = 20
    url = f"{BLOG_API_BASE_URL}/api/articles"

    async with httpx.AsyncClient(timeout=15.0) as client:
        while True:
            try:
                response = await client.get(
                    url, params={"page_num": page_num, "page_size": page_size}
                )
                data = response.json().get("data", {})
                items = data.get("items", [])
                if not items:
                    break
                all_articles.extend(items)
                if len(all_articles) >= data.get("total", 0) or len(items) < page_size:
                    break
                page_num += 1
            except Exception as e:
                print(f"拉取列表失败: {e}")
                break
    return all_articles


def compute_fingerprint(articles: List[Dict[str, Any]]) -> str:
    """用 文章的 slug + updated_at 算指纹；文章无变化时指纹不变。"""
    import hashlib

    parts = [
        f"{a.get('slug', '')}:{a.get('updated_at', '')}"
        for a in sorted(articles, key=lambda x: x.get("slug", ""))
    ]
    # 把补充资料的内容也纳入指纹：改了补充文本同样触发同步
    supplements = _load_supplements()
    for slug in sorted(supplements):
        parts.append(f"supplement:{slug}:{supplements[slug]}")

    raw = "|".join(parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


async def fetch_all_articles() -> List[Dict[str, Any]]:
    all_articles = []
    page_num = 1
    page_size = 20
    url = f"{BLOG_API_BASE_URL}/api/articles"

    async with httpx.AsyncClient(timeout=15.0) as client:
        # 1. 先拉列表
        while True:
            try:
                response = await client.get(url, params={"page_num": page_num, "page_size": page_size})
                data = response.json().get("data", {})
                items = data.get("items", [])
                if not items: break

                all_articles.extend(items)
                if len(all_articles) >= data.get("total", 0) or len(items) < page_size: break
                page_num += 1
            except Exception as e:
                print(f"拉取列表失败: {e}")
                break

        print(f"✅ 列表拉取完毕，共 {len(all_articles)} 篇。开始拉取正文...")

        supplements = _load_supplements()

        # 2. 循环拉取每篇文章的详情正文
        for idx, article in enumerate(all_articles):
            slug = article.get("slug")
            detail_url = f"{BLOG_API_BASE_URL}/api/articles/{slug}"
            try:
                # 这里稍微等待一下，防止请求太快
                await asyncio.sleep(0.1)
                res = await client.get(detail_url)
                detail_data = res.json().get("data", {})

                # 把正文塞进原来的字典里
                # 注意：这里的 "content" 要根据你详情接口返回的真实字段名改！
                article["content"] = detail_data.get("content", article.get("summary", ""))

                print(f"已处理: {article['title'][:10]}...")
            except Exception as e:
                print(f"获取正文失败 {slug}: {e}")
                article["content"] = article.get("summary", "")

            # 概念性补充：合并到正文最前面，让"是什么"这类问题能检索到
            extra = supplements.get(slug)
            if extra:
                article["content"] = extra + "\n" + article["content"]

    return all_articles