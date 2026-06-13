# Edu Agent Plus

Edu Agent Plus 是一个面向教学场景的智能助教系统，包含 Vue 3 前端和 FastAPI 后端。系统通过 LangGraph 编排多个教学智能体，支持智能问答、自动出题、作业/试卷批改、课程方案设计、人工审核和用户管理。

## 功能特性

- 智能对话：支持普通对话、SSE 流式输出、会话列表、历史消息和会话删除。
- 智能出题：按学科、主题、难度、题型和数量生成题目，并保存题集历史。
- 作业批改：对学生答案进行结构化评分，返回总分、评分维度、反馈、置信度和改进建议。
- 试卷批改：支持多题批改，输出总分、逐题评分和整体反馈。
- 人工审核：当 AI 批改置信度低于阈值时生成审核任务，教师可确认、修改或驳回。
- 课程设计：根据学科、主题、受众、课时、教学目标和上传文档生成课程方案。
- 文档解析：课程设计支持上传 PDF、Word 和 Markdown 文档作为参考材料。
- 用户管理：内置 JWT 认证，管理员可创建、编辑、停用教师账号。
- RAG 检索：使用 Chroma 持久化教学知识库，为出题、批改和课程设计提供参考知识。

## 技术栈

### 前端

- Vue 3
- Vite
- Vue Router
- Pinia
- Element Plus
- Axios
- Marked

### 后端

- FastAPI
- Uvicorn
- LangChain
- LangGraph
- LangGraph Checkpoint SQLite
- ChromaDB
- OpenAI-compatible API / DashScope
- SQLite / aiosqlite
- python-jose JWT

## 项目结构

```text
edu_agent_plus/
├── backend/
│   ├── agents/          # 多智能体实现：意图识别、出题、批改、课程设计、审核、闲聊等
│   ├── api/             # FastAPI 依赖、中间件和业务路由
│   ├── core/            # 配置、LLM 工厂、异常定义
│   ├── data/            # SQLite 数据访问层
│   ├── graph/           # LangGraph 状态和图编排
│   ├── models/          # 请求、响应和结构化输出模型
│   ├── rag/             # Chroma 知识库初始化和检索
│   ├── main.py          # 后端入口
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/         # 前端 API 封装
│   │   ├── components/  # 通用组件
│   │   ├── router/      # 页面路由
│   │   ├── stores/      # Pinia 状态
│   │   ├── utils/       # SSE、存储等工具
│   │   └── views/       # 页面视图
│   ├── vite.config.js
│   └── package.json
└── README.md
```

## 环境变量

后端读取 `backend/.env`。可以从示例文件复制：

```bash
cd backend
cp .env.example .env
```

主要配置项：

```env
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-plus
EMBEDDING_MODEL=text-embedding-v3
JWT_SECRET=change-this-in-production
RATE_LIMIT_RPM=30
DEBUG=false
```

说明：

- `OPENAI_API_KEY`：OpenAI 兼容接口密钥，当前示例默认指向 DashScope 兼容模式。
- `OPENAI_BASE_URL`：大模型 API 地址。
- `LLM_MODEL`：聊天/生成模型名称。
- `EMBEDDING_MODEL`：向量化模型名称。
- `JWT_SECRET`：JWT 签名密钥，生产环境必须修改。
- `DEBUG`：设为 `true` 时后端以调试模式运行。

## 本地开发

### 1. 启动后端

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

后端健康检查：

```text
http://localhost:8001/api/health
```

后端启动时会自动初始化：

- Chroma 向量库：`backend/chroma_db`
- LangGraph checkpoint：`backend/data/checkpoints.db`
- 业务数据库：`backend/data/product.db`
- 默认管理员账号：`admin / admin123`

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端开发地址：

```text
http://localhost:3000
```

Vite 已配置代理，开发环境下 `/api` 会转发到 `http://localhost:8001`。

## 默认账号

系统首次启动会自动创建管理员账号：

```text
用户名：admin
密码：admin123
角色：admin
```

登录后可进入用户管理页面创建教师账号。生产环境部署后请立即修改默认密码和 `JWT_SECRET`。

## API 概览

所有业务接口默认以 `/api` 开头，除登录/注册外均需要 Bearer Token。

### 认证

- `POST /api/auth/login`：登录并返回 JWT。
- `POST /api/auth/register`：兼容保留的注册接口。
- `GET /api/auth/me`：获取当前用户信息。

### 管理员

- `GET /api/admin/users`：用户列表。
- `POST /api/admin/users`：创建用户。
- `PUT /api/admin/users/{user_id}`：更新用户。
- `DELETE /api/admin/users/{user_id}`：停用用户。

### 对话

- `POST /api/chat`：非流式对话。
- `POST /api/chat/stream`：SSE 流式对话。
- `GET /api/chat/conversations`：会话列表。
- `GET /api/chat/conversations/{thread_id}/messages`：会话消息。
- `DELETE /api/chat/conversations/{thread_id}`：删除会话和对应 checkpoint。

### 出题

- `POST /api/question/generate`：非流式生成题目。
- `POST /api/question/generate/stream`：SSE 流式生成题目。
- `GET /api/question/history`：题集历史。
- `GET /api/question/history/{question_set_id}`：题集详情。

### 批改与审核

- `POST /api/homework/grade`：作业批改。
- `POST /api/homework/grade/stream`：SSE 流式作业批改。
- `POST /api/homework/exam`：试卷批改。
- `POST /api/homework/exam/stream`：SSE 流式试卷批改。
- `GET /api/homework/history`：批改历史。
- `GET /api/homework/history/{submission_id}`：批改详情。
- `GET /api/homework/review/tasks`：人工审核任务列表。
- `POST /api/homework/review`：提交审核动作。

### 课程设计

- `POST /api/course/upload`：上传并解析 PDF、Word 或 Markdown 文档。
- `POST /api/course/design`：非流式生成课程方案。
- `POST /api/course/design/stream`：SSE 流式生成课程方案。
- `GET /api/course/history`：课程方案历史。
- `GET /api/course/history/{course_plan_id}`：课程方案详情。

## 多智能体流程

后端使用 LangGraph 构建教学智能体工作流：

1. `supervisor` 根据用户输入识别意图。
2. 按意图路由到对应智能体：
   - `question_gen`：生成题目。
   - `answer_gen`：生成答案或解析。
   - `course_design`：设计课程方案。
   - `grader`：批改作业或试卷。
   - `chitchat`：普通问答。
3. 批改任务会进入 `review` 节点。
4. 当批改置信度低于 `0.7` 时触发人工审核 interrupt。
5. LangGraph 使用 SQLite checkpoint 保存多轮会话状态。

## Docker 部署

项目包含前后端 Dockerfile。后端容器默认监听 `8000`，前端 Nginx 默认监听 `80`，并将 `/api/` 代理到 `http://backend:8000`。

后端镜像构建示例：

```bash
cd backend
docker build -t edu-agent-plus-backend .
```

前端镜像构建示例：

```bash
cd frontend
docker build -t edu-agent-plus-frontend .
```

如果使用 Docker Compose，请确保后端服务名为 `backend`，或同步修改 `frontend/nginx.conf` 中的 `proxy_pass`。

## 数据与忽略规则

以下内容属于运行时数据或本地环境，不会提交到 Git：

- `backend/.env`
- `backend/.venv`
- `backend/chroma_db`
- `backend/data/*.db`
- `backend/data/*.db-shm`
- `backend/data/*.db-wal`
- `frontend/node_modules`
- `frontend/dist`
- Python `__pycache__`

## 注意事项

- 当前代码中的部分中文注释在终端查看时可能出现编码显示异常，不影响 Python/JavaScript 执行。
- 生产环境请关闭宽松 CORS，修改默认管理员密码，设置强 `JWT_SECRET`，并妥善保管 API Key。
- 流式接口依赖 SSE，反向代理需要关闭缓冲并设置较长读取超时。
