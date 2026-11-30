import httpx
import asyncio
from typing import List, Dict, Any

BLOG_API_BASE_URL = "http://8.137.200.124"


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

    return all_articles