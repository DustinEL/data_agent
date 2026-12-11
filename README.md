# data_agent

[![Python](https://img.shields.io/badge/Python-3.12%2B-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.162%2B-009485)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.2%2B-7c3aed)](https://langchain-ai.github.io/langgraph/)
[![Vue](https://img.shields.io/badge/Vue-3.5-4FC08D?logo=vue&logoColor=white)](https://vuejs.org/)
[![Version](https://img.shields.io/badge/version-0.1.0-blue)](./backend/pyproject.toml)

> 用中文提问，自动检索元数据、生成并校验 SQL，再把查询结果以流式表格返回的数据分析 Agent。

## ✨ 能做什么

- **自然语言查数**：提问 → 关键词抽取 → 字段 / 指标 / 取值三路并行召回 → 表与指标筛选 → 生成 SQL → 校验 → 出错自动纠正 → 执行。
- **混合检索**：Qdrant + BGE 向量召回字段和指标，Elasticsearch（IK 中文分词）召回维度取值，MySQL 保存结构化元数据。
- **流式交互**：后端通过 SSE 持续推送 `progress` / `result` / `error` 事件，前端聊天界面实时显示步骤状态和结果表格。
- **元知识可重建**：`conf/meta_config.yaml` 声明表、字段、别名、指标；构建脚本同步到 MySQL / Qdrant / ES，向量点 ID 稳定，可重复执行。
- **开箱示例数据集**：订单星型模型（地区、客户、商品、日期维度 + 订单事实表）和 GMV、AOV 两个指标。

## 📁 目录结构

```text
backend/    FastAPI 服务、LangGraph 工作流、检索仓储、元知识构建脚本
  main.py                       API 入口（/api/query）
  app/agent/                    图定义、节点、LLM、运行状态
  app/api/                      路由、依赖注入、生命周期
  app/clients/                  MySQL / Qdrant / ES / Embedding 客户端
  app/repositories/             数据访问层
  app/scripts/                  元知识构建与清理
  conf/                         应用配置、元知识配置
  docker/                       基础服务 Compose 与初始化 SQL
  prompts/                      SQL 生成、纠错、关键词扩展等提示词
fronted/    Vue 3 + Vite 聊天前端（目录名沿用仓库现状）
```

## 📦 安装

需要 Python ≥ 3.12（推荐 `uv`）、Node.js + npm、Docker + Docker Compose，以及一个 OpenAI 兼容的 LLM API。

```bash
git clone https://github.com/DustinEL/data_agent.git
cd data_agent
cd backend && uv sync && cd ..
cd fronted && npm install && cd ..
```

`backend/conf/app_config.yaml` 和 `backend/.env` 都不入库，克隆后需要自己创建。先写 `.env`：

```bash
# backend/.env
MYSQL_USER=Dustin
MYSQL_PASSWORD=dustin123
LLM_API_KEY=<你的 API Key>
```

再创建 `backend/conf/app_config.yaml`（下面为最小配置，按实际情况改地址和模型）：

```yaml
logging:
  file: {enable: true, level: INFO, path: logs, rotation: "10 MB", retention: "7 days"}
  console: {enable: true, level: INFO}
db_meta: {host: localhost, port: 3306, user: Dustin, password: dustin123, database: meta}
db_dw: {host: localhost, port: 3306, user: Dustin, password: dustin123, database: dw}
```

```yaml
qdrant: {host: localhost, port: 6333, embedding_size: 1024}
embedding: {host: localhost, port: 8081, model: BAAI/bge-large-zh-v1.5}
es: {host: localhost, port: 9200, index_name: data_agent}
llm:
  model_name: <你的模型名>
  base_url: <OpenAI 兼容 API 地址，如 http://localhost:8080/v1>
  api_key: ${oc.env:LLM_API_KEY,''}
```

> 端口和密码要与 `backend/docker/docker-compose.yaml` 保持一致；改了 Compose 里的密码，两处配置都要跟着改。

## 🚀 快速开始

**1. 启动基础服务**（MySQL、Elasticsearch + Kibana、Qdrant、Embedding 服务）：

```bash
cd backend/docker
docker compose up -d
```

Embedding 模型文件不在 Git 里，需要放到 `backend/docker/embedding/bge-large-zh-v1.5/`：

```bash
huggingface-cli download BAAI/bge-large-zh-v1.5 \
  --local-dir backend/docker/embedding/bge-large-zh-v1.5
```

**2. 构建元知识索引**（MySQL 初始化 SQL 会在首次启动时自动导入到 `meta` / `dw` 库）：

```bash
cd backend
uv run python -m app.scripts.build_meta_knowledge --conf conf/meta_config.yaml
```

**3. 启动后端**：

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**4. 启动前端**（另一个终端）：

```bash
cd fronted
npm run dev
```

打开 Vite 提示的地址（默认 `http://localhost:5173`）。`/api` 已在 `vite.config.js` 中代理到 `http://localhost:8000`。接口文档在 `http://localhost:8000/docs`。

也可以直接调接口：

```bash
curl -N -X POST http://localhost:8000/api/query \
  -H 'Content-Type: application/json' \
  -d '{"query":"统计华北地区的销售总额"}'
```

## ⚙️ 配置说明

| 配置项 | 作用 |
|--------|------|
| `MYSQL_USER` / `MYSQL_PASSWORD` | MySQL 账号，供元数据配置引用 |
| `LLM_API_KEY` | OpenAI 兼容 LLM 的密钥，从 `backend/.env` 读取 |
| `conf/app_config.yaml` | 数据库连接、Qdrant / ES / Embedding 地址、LLM 模型与日志 |
| `conf/meta_config.yaml` | 要同步的表、字段别名、指标定义；`sync: true` 的字段取值才写入 ES |

示例数据中的表：`dim_region`、`dim_customer`、`dim_product`、`dim_date`、`fact_order`；指标：GMV（成交总额）、AOV（平均订单金额）。

## 🛠️ 开发

仓库目前没有配置测试、lint 或 CI 工作流。可用的命令：

```bash
# 前端生产构建
cd fronted && npm run build

# 清空元数据后重建（会删除 meta 库四表、Qdrant 集合和 ES 索引，不碰 dw 库）
cd backend && uv run python -m app.scripts.clear_meta_knowledge
```

`POST /api/query` 返回 `text/event-stream`，事件格式：

```text
data: {"type":"progress","step":"生成SQL语句","status":"running"}
data: {"type":"result","data":[{"region_name":"华北","total":12345}]}
data: {"type":"error","message":"..."}
```

## 🐳 Docker 说明

`backend/docker/docker-compose.yaml` 只包含依赖服务，不包含应用本身：MySQL 8.0（含初始化 SQL）、Elasticsearch 8.19.10（装了 IK 插件）、Kibana、Qdrant、HuggingFace text-embeddings-inference（CPU）。后端和前端按上面的步骤在本地运行。

## 📄 许可证

仓库中暂无 `LICENSE` 文件，未指定开源协议。
