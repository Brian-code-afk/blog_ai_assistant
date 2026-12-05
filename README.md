# Blog AI Assistant

一个基于 RAG（检索增强生成）的博客智能问答后端。它能主动拉取你已发布的博客文章，切块后转成向量存入 PostgreSQL（pgvector），再通过流式接口回答只基于博客内容的问题——资料里没有的内容会明确拒绝回答，避免幻觉。

纯后端项目，不需要前端，所有测试都通过 FastAPI 自带的 Swagger 页面完成。

## 功能特性

- **数据同步（Ingest）**：分页拉取博客列表与正文，按标题/字符切块，调用 Embedding API 向量化后入库。
- **智能问答（Chat）**：问题向量化 → pgvector 相似度检索 → 拼装 Prompt → DeepSeek 流式生成（SSE，打字机效果）。
- **防幻觉**：相似度低于阈值时直接回答"没有提到相关内容"；Prompt 中明确要求只使用参考资料。
- **鉴权与限流**：`X-API-Key` 请求头鉴权（Swagger 支持 Authorize 按钮），每 IP 每分钟最多 10 次请求。
- **统一异常处理**：流建立前先校验 LLM 可用性，失败直接返回 500 JSON。

## 技术栈

| 组件 | 选型 |
|---|---|
| Web 框架 | FastAPI |
| ORM / 迁移 | SQLAlchemy 2.0 + Alembic |
| 数据库 | PostgreSQL 17 + pgvector（Docker 容器） |
| Embedding | 硅基流动 `BAAI/bge-m3`（1024 维，OpenAI 兼容接口） |
| LLM | DeepSeek（OpenAI 兼容接口） |
| HTTP 客户端 | httpx |
| Python | 3.13 |

## 目录结构

```
blog_ai_assistant/
├── app/
│   ├── main.py                 # 应用入口：中间件、全局异常、挂载路由
│   ├── config.py               # 读取 .env 的配置对象
│   ├── dependencies.py         # API Key 鉴权 + 内存限流
│   ├── models/                 # SQLAlchemy 模型（article_chunks / sync_state）
│   ├── schemas/                # Pydantic 请求模型
│   ├── routers/
│   │   ├── chat.py             # POST /api/chat（RAG 流式问答）
│   │   └── ingest.py           # POST /api/ingest（后台触发同步）
│   ├── services/
│   │   ├── blog_client.py      # 拉取博客文章（API 地址在此文件顶部）
│   │   ├── chunker.py          # Markdown 切块（max_len=500, overlap=80）
│   │   ├── embedding.py        # Embedding API 封装（含重试与数量校验）
│   │   ├── ingest_service.py   # 同步流程编排（删旧+插新同事务）
│   │   ├── llm.py              # LLM 流式生成 + 启动前校验
│   │   └── vector_store.py     # pgvector 读写与相似度检索
│   └── db/                     # 数据库 Session 与 Base
├── alembic/versions/           # 迁移脚本（自动 CREATE EXTENSION vector）
├── docker-compose.yml          # pgvector 数据库容器（宿主端口 5435）
├── .env.example                # 配置模板
├── .env.docker                 # 数据库容器的账号密码（已 gitignore）
├── requirements.txt
├── run_ingest.py               # 前台执行数据同步（方便看日志）
├── Dockerfile                  # API 服务镜像
└── README.md
```

---

## 一、本地开发启动

### 1. 安装依赖

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

如果激活脚本提示"禁止运行脚本"，先执行：
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 2. 配置环境变量

```powershell
Copy-Item .env.example .env
```

编辑 `.env`，填入真实值。注意两点：

- `DATABASE_URL` 的端口是 **5435**（对应 docker-compose 映射出来的宿主机端口），不是 5432。
- `#` 注释**不要紧贴值写**。错误示例：`LLM_API_KEY=sk-xxx#这是注释` 会把中文一起读进 Key，导致请求头编码失败。注释请单独占一行。

需要 LLM 和 Embedding 两个平台的 API Key；`API_KEY` 是你自己给这个服务设置的访问口令，调用方要在请求头里带上它。

### 3. 启动数据库

在项目根目录执行（Docker 在 WSL2 里时，先 `cd /mnt/c/Users/17375/Desktop/code/my_project/app/blog_ai_assistant`）：

```bash
docker compose --env-file .env.docker up -d
docker compose ps
```

`blog_ai_db` 显示 `Up (healthy)` 即可。数据存在名为 `pgdata` 的卷里，`down` 不会删数据。

### 4. 建表

```powershell
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\alembic.exe current   # 应显示 ac17f5a6ab33 (head)
```

迁移脚本会自动执行 `CREATE EXTENSION IF NOT EXISTS vector`，不需要手动装插件。

### 5. 同步博客数据

首次使用推荐用前台脚本，能看到每一步的进度：

```powershell
python run_ingest.py
```

也可以调用 `POST /api/ingest` 让它在后台跑（接口立即返回，去数据库看结果）。

### 6. 启动 API 服务

```powershell
uvicorn app.main:app --reload --port 8000
```

打开 <http://127.0.0.1:8000/docs> 即可测试。

---

## 二、环境变量说明

| 变量 | 说明 | 示例 |
|---|---|---|
| `DATABASE_URL` | 异步数据库连接串 | `postgresql+asyncpg://postgres:<密码>@localhost:5435/blog_ai_db` |
| `EMBEDDING_BASE_URL` | Embedding 接口地址 | `https://api.siliconflow.cn/v1` |
| `EMBEDDING_API_KEY` | Embedding 平台密钥 | — |
| `EMBEDDING_MODEL` | 向量模型名 | `BAAI/bge-m3` |
| `EMBEDDING_DIM` | 向量维度，必须与模型一致 | `1024` |
| `LLM_BASE_URL` | LLM 接口地址 | `https://api.deepseek.com` |
| `LLM_API_KEY` | LLM 平台密钥 | — |
| `LLM_MODEL` | 生成模型名 | `deepseek-chat` |
| `API_KEY` | 本服务的访问口令 | 自定义 |
| `TOP_K` | 检索返回的切片数 | `5` |
| `SIM_THRESHOLD` | 相似度阈值，低于此值拒绝回答 | `0.35` |
| `SYNC_ON_STARTUP` | 服务启动时是否后台同步一次文章 | `true` |
| `SYNC_INTERVAL_SECONDS` | 定时同步间隔（秒）；`0` 为不开启 | 开发 `0`，部署 `300` |

### 数据同步机制

文章**不会自动**进入问答库，需通过同步任务拉取。同步采用「指纹检测」避免浪费：

- 每次同步先拉一次文章列表（1 个 HTTP 请求），用 `slug + updated_at` 算指纹
- 指纹与上次相同 → 直接跳过，**不产生任何 embedding 费用**
- 指纹不同（文章有增删改）→ 才执行完整同步：拉正文 → 切块 → 向量化 → 入库

三种触发方式：

| 方式 | 行为 |
|---|---|
| 服务启动 | 由 `SYNC_ON_STARTUP` 控制，后台执行一次强制同步（失败只记日志，不影响启动） |
| 定时循环 | `SYNC_INTERVAL_SECONDS > 0` 时启用，每 N 秒检测一次（部署设 300 即每 5 分钟） |
| 手动 | `python run_ingest.py`（强制同步），或 `POST /api/ingest?force=false`（带指纹检测，force=true 强制） |

> 补充资料 `app/data/article_supplements.json` 的内容也计入指纹，改了它同样会触发同步。并发锁保证定时任务和手动触发不会同时写库。

> 修改 `EMBEDDING_MODEL` 时，`EMBEDDING_DIM` 和数据库 `Vector(1024)` 列必须同步修改，否则写入会报维度不匹配。

---

## 三、API 使用

Swagger 页面右上角点 **Authorize**，填入 `.env` 里的 `API_KEY`，之后所有接口自动带上鉴权头，不用每次手填。

| 方法 | 路径 | 说明 | 鉴权 |
|---|---|---|---|
| GET | `/` | 健康检查 | 否 |
| POST | `/api/ingest` | 触发博客数据同步（后台执行） | 是 |
| POST | `/api/chat` | RAG 流式问答（SSE） | 是 |

### 调用示例

```bash
curl -N -X POST http://127.0.0.1:8000/api/chat \
  -H "X-API-Key: <你的API_KEY>" \
  -H "Content-Type: application/json" \
  -d '{"question": "我博客里关于 Docker 讲了什么？"}'
```

Windows PowerShell 里 `curl` 是别名，请用 `curl.exe`，或直接在 Swagger 页面点 Try it out。

**多轮对话**：请求体可带可选的 `history` 数组（最多 10 轮），后端无状态、历史由前端保管：

```json
{
  "question": "它有什么实际用途？",
  "history": [
    {"role": "user", "content": "Docker 是什么？"},
    {"role": "assistant", "content": "Docker 是一个容器平台……[资料1]"}
  ]
}
```

> **已知限制**：模型能理解 `history` 里的指代（知道"它"= Docker），但**检索仍按当前问题原文进行**——"它有什么实际用途？"可能召回无关切片而答"没提到"。根治需要 query rewriting（检索前先改写成独立问题），当前版本未实现。对应地，向模型提追问时尽量带上实体名（如"Docker 有什么实际用途？"）可获得稳定结果。

### SSE 事件类型

```
data: {"type": "sources", "items": [{"title": "...", "slug": "...", "score": 0.9}]}
data: {"type": "chunk", "text": "..."}
data: {"type": "done"}
```

- `sources`：本次回答引用的资料及相似度分数。
- `chunk`：模型逐字生成的内容。
- `done`：生成结束。
- `error`：流中途失败时的降级错误（如果 LLM 在**开始前**就不可用，则直接返回 HTTP 500 JSON）。

---

## 四、Docker 部署

### 构建镜像

```bash
docker build -t blog-ai-assistant .
```

镜像不包含 `.env`，所有配置通过环境变量注入。启动流程由 `entrypoint.sh` 负责：**等待数据库就绪 → 执行 `alembic upgrade head` → 启动服务**。所以数据库还没完全启动时，容器会自己等（最多 60 秒），不会因迁移失败而退出。

### 运行容器

数据库容器已按前面步骤启动时，API 容器需要能访问到它。`DATABASE_URL` 里的 host 取决于网络方式：

- **同一 Docker 网络**（推荐）：把 host 写成服务名 `db`，容器间用内网通信。
- **访问宿主机映射端口**：host 写成 `host.docker.internal`，端口用 `5435`。

> 注意：`docker-compose.yml` 里的 `${POSTGRES_USER}` 等变量来自 `.env.docker`，启动数据库时**必须**带 `--env-file .env.docker`，否则会用兜底默认值（postgres/postgres/blog_ai_db），和你 `.env` 里配置的密码对不上。

```bash
docker run -d --name blog-ai-api -p 8000:8000 \
  --env-file .env \
  -e DATABASE_URL="postgresql+asyncpg://postgres:<密码>@host.docker.internal:5435/blog_ai_db" \
  --add-host=host.docker.internal:host-gateway \
  blog-ai-assistant
```

`-e` 会覆盖 `--env-file` 中的同名变量。启动后用 `docker logs -f blog-ai-api` 观察迁移和服务日志。

**部署时开启定时同步**：`.env` 里默认 `SYNC_INTERVAL_SECONDS=0`（不定时）。部署时用 `-e` 覆盖成 300 秒即可：

```bash
docker run -d --name blog-ai-api -p 8000:8000 \
  --env-file .env \
  -e SYNC_INTERVAL_SECONDS=300 \
  -e DATABASE_URL="postgresql+asyncpg://postgres:<密码>@host.docker.internal:5435/blog_ai_db" \
  --add-host=host.docker.internal:host-gateway \
  blog-ai-assistant
```

用 compose 时，在 `api` 服务的 `environment` 下加一行 `SYNC_INTERVAL_SECONDS: 300`。因为同步带指纹检测，文章没变化时每 5 分钟只发一个列表请求，不产生 embedding 费用。

### 与 docker-compose 集成

部署时建议把 API 也写进 compose，用服务名互联，避免手动拼接连接串：

```yaml
services:
  api:
    build: .
    container_name: blog_ai_api
    ports:
      - "8000:8000"
    env_file: .env
    environment:
      DATABASE_URL: postgresql+asyncpg://postgres:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}
    depends_on:
      db:
        condition: service_healthy
  # db 服务保持现有配置不变
```

> 关键点：示例里的 `${POSTGRES_PASSWORD}` 和 `${POSTGRES_DB}` 是 **compose 变量**，来自 `--env-file .env.docker`，**不是**来自 API 服务的 `env_file: .env`。所以启动整个栈时必须这样写：
> ```bash
> docker compose --env-file .env.docker up -d --build
> ```
> 少了 `--env-file`，这两个变量会是空值，API 容器里的连接串就拼错了。

另外，`api` 用 `db:5432` 走 Docker 内网（容器端口），不是宿主机的 5435——这是两个网络层面，别混用。

`entrypoint.sh` 里已经有数据库等待逻辑，和 `depends_on: condition: service_healthy` 是双保险。

---

## 五、常见问题

| 现象 | 原因与处理 |
|---|---|
| Alembic 报 `KeyError: 'url'` | `alembic.ini` 里的连接串是注释状态；`env.py` 已从 `.env` 注入，确认 `.env` 存在且 `DATABASE_URL` 正确。 |
| `Can't locate revision 'xxx'` | 数据库里有孤儿版本记录而本地脚本缺失；核对 `alembic/versions/`，必要时清理 `alembic_version` 表（先备份）。 |
| httpx 报 `UnicodeEncodeError` | `.env` 里密钥后面紧贴了 `#中文注释`，被 python-dotenv 读进了变量值。注释改成单独一行。 |
| 写库时报向量维度不匹配 | `EMBEDDING_DIM` 或 Embedding 模型与 `Vector(1024)` 不一致。 |
| `operator does not exist: vector <=> double precision[]` | 向量参数未绑定为 pgvector 类型；`vector_store.py` 已用 `bindparam(type_=Vector())` + `cast`，不要改回裸 list。 |
| 端口连不上 / WinError 1225 | 确认数据库容器已启动：`docker compose ps`，并核对端口是 **5435**（宿主机）而非 5432（容器内）。 |
| 限流报 429 | 每 IP 每分钟 10 次，等一分钟再试；阈值在 `app/dependencies.py` 顶部。 |
| Swagger 没有 Authorize 按钮 | 鉴权已改为标准 `APIKeyHeader`，刷新 `/docs` 页面即可看到。 |

## 备注

- 博客 API 地址目前硬编码在 `app/services/blog_client.py` 顶部的 `BLOG_API_BASE_URL`，换服务器时改这一处即可。
- `alembic/env.py` 里有 `include_object` 回调，忽略旧项目遗留的 `chunks` / `documents` 两张表，避免 autogenerate 生成删表语句。这两张表里还有历史数据，请勿手动删除。
- 切块参数是 `max_len=500`、`overlap=80`，在 `chunker.py` 的 `split_markdown()` 里调整。
