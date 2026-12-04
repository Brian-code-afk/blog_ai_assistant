复习这个项目,最有效的路径是**先记住数据流,再顺着流读代码**——不要一上来就从 `main.py` 逐行看。我先用一张图把整个项目的骨架画出来,这是你复习时要牢牢记住的核心。
这张图就是整个项目的骨架。**两条流程共用一张 `article_chunks` 表和一个 `embedding` 服务**——这是理解它的关键。复习分四轮,按下面的顺序走,每一轮都回答我给的自测问题。

## 第 1 轮:先读"是什么"(半小时)

按这个顺序,每个文件只看 5 分钟:

| 文件                                | 看什么                                    |
| ----------------------------------- | ----------------------------------------- |
| `docs/blog_ai_assistant项目计划.md` | 项目最初的目标和验收标准                  |
| `README.md`                         | 现在实际做成了什么、怎么启动              |
| `app/main.py`                       | 应用入口:挂载了哪些路由、全局异常怎么处理 |
| `app/config.py`                     | 有哪些配置项,从哪读                       |

**自测**:这个项目解决什么问题?有几条 API?分别干什么?

## 第 2 轮:顺着图读核心链路(重点)

按图里的箭头顺序读,一边读一边对照:

**入库线**:`services/blog_client.py` → `chunker.py` → `embedding.py` → `vector_store.py` → `ingest_service.py`(它把前面几个串起来)→ `routers/ingest.py`(触发入口)

**问答线**:`routers/chat.py`(先看 1-5 步:转向量、检索、过滤、拼 Prompt)→ `vector_store.py` 的 `search_similar` → `services/llm.py`

**自测**:

- 切块为什么要有 overlap?多长?(`chunker.py`,500/80)
- 检索结果为什么按 `score` 过滤?阈值多少?(`chat.py`,0.35)
- 为什么删旧数据和插新数据要在同一个事务?(`ingest_service.py`)

## 第 3 轮:补基础设施

`app/models/`(表结构)→ `app/db/`(Session 怎么来的)→ `alembic/versions/`(建表迁移)→ `app/dependencies.py`(鉴权 + 限流)

**自测**:`Vector(1024)` 的 1024 是怎么来的?和哪个配置必须一致?(`EMBEDDING_DIM`)

## 第 4 轮:部署与工程化

`docker-compose.yml` → `Dockerfile` → `entrypoint.sh` → `.env.example` / `.env.docker`

**自测**:

- 为什么数据库映射 5435 而不是 5432?
- 为什么 `entrypoint.sh` 要先探测数据库再迁移?
- `.gitattributes` 是防止什么问题?

