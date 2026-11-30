from openai import AsyncOpenAI
from typing import AsyncGenerator, List, Dict
from app.config import settings

client = AsyncOpenAI(
    api_key=settings.LLM_API_KEY,
    base_url=settings.LLM_BASE_URL
)


async def stream_chat(messages: List[Dict[str, str]]) -> AsyncGenerator[str, None]:
    try:
        response = await client.chat.completions.create(
            model=settings.LLM_MODEL,
            messages=messages,
            stream=True,
            temperature=0.3,
        )

        async for chunk in response:
            # 流式响应末尾可能出现 choices 为空的块，先判空再取值
            if not chunk.choices:
                continue
            content = chunk.choices[0].delta.content
            if content:
                yield content

    except Exception as e:
        print(f"LLM 接口报错: {e}")
        yield "\n[生成中断，请稍后重试]"


async def verify_llm() -> None:
    """在 SSE 流真正开始前校验 LLM 是否可用。

    用一次 max_tokens=1 的极短非流式请求验证模型名、API Key、base_url 和网络。
    失败时直接抛异常，交给 FastAPI 全局异常处理器返回统一的 500 JSON；
    成功才允许建立流式响应，避免流开始后才报错、被迫返回 200 + 错误文本。
    """
    try:
        await client.chat.completions.create(
            model=settings.LLM_MODEL,
            messages=[{"role": "user", "content": "ping"}],
            max_tokens=1,
        )
    except Exception as e:
        raise RuntimeError(f"LLM 配置校验失败，无法开始生成: {e}") from e
