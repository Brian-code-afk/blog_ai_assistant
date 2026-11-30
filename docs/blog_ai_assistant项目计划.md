

# 项目计划

## 项目名称：博客智能问答 API (`blog_ai_assistant`)

## 一、 核心需求描述
1.  **数据同步（Ingest）**：提供接口，主动去拉取你 `blog_api` 中已发布的文章，将其切块并转化为向量存入数据库。
2.  **智能问答（Chat）**：接收用户问题，去数据库检索最相关的博客片段，结合用户问题发送给大模型，以流式（Streaming）返回回答。
3.  **纯后端实现**：不需要写任何前端界面，全部通过 FastAPI 自带的 `/docs` Swagger 页面进行测试。

## 二、 技术选型约束
*   **框架**：FastAPI（保持一致）
*   **数据库**：PostgreSQL 16 + `pgvector` 插件（使用 Docker 启动）
*   **向量化模型（Embedding）**：使用 OpenAI 接口格式（如硅基流动的 `BAAI/bge-m3`，维度是 1024），保证免费且好用。
*   **生成大模型（LLM）**：使用 DeepSeek 或 OpenAI（兼容接口），生成最终回答。
*   **ORM 框架**：SQLAlchemy 2.0（和你之前的一致）

---

## 三、 详细分步任务清单（按执行顺序）

### 阶段一：基建与数据库表（预计 1-2 小时）
*   [ ] **任务 1.1**：新建项目文件夹 `blog_ai_assistant`，初始化 Git 和 Python 虚拟环境。
*   [ ] **任务 1.2**：编写 `docker-compose.yml`，启动 `pgvector/pgvector:pg16` 容器。
*   [ ] **任务 1.3**：编写 `.env` 文件，配置数据库连接、大模型 API Key。
*   [ ] **任务 1.4**：参照你 `blog_api` 的结构，写 SQLAlchemy 模型，建一张表 `article_chunks`。字段包括：
    *   `id` (主键)
    *   `article_slug` (文章标识)
    *   `chunk_text` (文章切片文本)
    *   `embedding` (向量字段，类型为 `Vector(1024)`)

### 阶段二：封装外部调用工具（预计 2-3 小时）
*   [ ] **任务 2.1**：写 `services/blog_client.py`，用 `httpx` 请求你的 `blog_api`，获取所有已发布文章的列表和正文。
*   [ ] **任务 2.2**：写 `services/embedding.py`，封装调用 Embedding API 的代码（输入一段文本，返回 1024 维的浮点数数组）。
*   [ ] **任务 2.3**：写 `services/llm.py`，封装调用 DeepSeek/OpenAI 生成回答的代码（支持流式输出）。

### 阶段三：知识入库（Ingestion）（预计 2 小时）
*   [ ] **任务 3.1**：写文本切块逻辑（比如按 500 个字符切分，保留一点重叠以防断句）。
*   [ ] **任务 3.2**：编写一个 `/api/ingest` 路由。当你访问它时，它会：
    1. 拉取所有文章。
    2. 切块。
    3. 调 Embedding API 转向量。
    4. 存入 PostgreSQL。

### 阶段四：RAG 问答接口（预计 2-3 小时）
*   [ ] **任务 4.1**：编写 `/api/chat` 路由，接收用户提问。
*   [ ] **任务 4.2**：把用户问题转向量。
*   [ ] **任务 4.3**：用 SQLAlchemy 查询 `pgvector`，查出最相关的 3 条文章切片。
*   [ ] **任务 4.4**：把【检索结果 + 用户问题】拼成 Prompt，调用大模型生成回答并返回。

---

## 四、 验收标准（做完这些，项目就成功了）
1.  在 `/docs` 页面调用 `/ingest` 接口，控制台显示文章成功拉取、转向量并入库存。
2.  用数据库工具（如 DBeaver）连上 PostgreSQL，能看到 `article_chunks` 表里有数据。
3.  在 `/docs` 页面调用 `/chat` 接口，输入“我博客里关于 Docker 讲了什么？”，能看到大模型像打字机一样吐出基于你文章内容的回答。

## 补充：

### 1.模型基础架构

```txt
blog_ai_assistant/
├── app/
│   ├── main.py              # 应用入口（挂载路由、初始化数据库连接）
│   ├── config.py            # 读取 .env 配置（包含数据库连接、LLM API Key）
│   ├── dependencies.py      # 依赖注入（比如获取数据库 Session）
│   ├── models/              # SQLAlchemy 模型（建文章向量表）
│   ├── schemas/             # Pydantic 模型（校验请求和响应参数）
│   ├── routers/             # 路由层
│   │   ├── chat.py          # 问答接口（用户提问）
│   │   └── ingest.py        # 数据接入接口（手动触发拉取博客）
│   ├── services/            # 核心业务逻辑
│   │   ├── blog_client.py   # 封装请求你之前的 blog_api 拿文章
│   │   ├── embedding.py     # 封装调用 Embedding API 转向量
│   │   ├── llm.py           # 封装调用大模型 API 生成回答
│   │   └── vector_store.py  # 封装 pgvector 的增删改查逻辑
│   └── db/                  # 数据库基础配置
├── docker-compose.yml       # 启动 pgvector（可能还要加上你的原 blog_api 和 mysql/redis）
├── requirements.txt
└── .env
```

