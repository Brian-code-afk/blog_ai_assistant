import re
from typing import List, Dict


def split_markdown(md_text: str, title: str, max_len: int = 500, overlap: int = 80) -> List[str]:
    """
    将 Markdown 文本切块：
    1. 按二级/三级标题切
    2. 保证块大小在 max_len 左右，重叠 overlap
    3. 每块前面拼接上文章标题，增强检索时的上下文
    """
    if not md_text:
        return []
    if max_len <= 0:
        raise ValueError("max_len 必须大于 0")
    if overlap < 0 or overlap >= max_len:
        raise ValueError("overlap 必须大于等于 0 且小于 max_len，否则切块会死循环")

    chunks = []
    # 先按 ## 或 ### 这种标题切分成大段
    sections = re.split(r'(?=^#{2,3}\s)', md_text, flags=re.MULTILINE)

    for sec in sections:
        if not sec.strip():
            continue

        # 提取小标题
        head_match = re.match(r'^#{2,3}\s*(.+)', sec)
        sub_title = head_match.group(1).strip() if head_match else title

        # 简单的按字符硬切（实际生产中应该按段落、句号递归切）
        body = sec.strip()
        start = 0
        while start < len(body):
            end = start + max_len
            piece = body[start:end]

            # 拼上前缀，这对向量检索的准确度提升极大
            prefix = f"文章标题：{title}。本段小标题：{sub_title}。\n"
            chunks.append(prefix + piece)

            # 如果已经切到最后，就结束
            if end >= len(body):
                break

            # 否则往后挪，保留 overlap 的重叠部分
            start = end - overlap

    # 过滤掉太碎的垃圾块
    return [c for c in chunks if len(c) > 50]


# --- 测试 ---
if __name__ == "__main__":
    test_text = """
## 第一段
Docker 是一个开源的容器化平台。它可以让开发者将应用及其依赖打包到一个轻量级的容器中。

## 第二段
然后就可以在任何支持 Docker 的操作系统上运行。这解决了“在我的机器上能跑，在别人那里不能跑”的经典问题。
    """
    result = split_markdown(test_text, "Docker 入门教程")
    for i, c in enumerate(result):
        print(f"--- Chunk {i} ---")
        print(c)