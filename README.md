<p align="center">
  <img src=".github/assets/cover.svg" alt="CareerMind AI — 让努力有方向，让面试有底气" width="100%" />
</p>

<p align="center">
  <strong>从真实岗位出发，找到能力差距；在模拟面试中练习，用反馈推动下一步成长。</strong>
</p>

<p align="center">
  <a href="https://github.com/lxz456/CareerMind"><img alt="Vue 3" src="https://img.shields.io/badge/Vue-3-2563eb?logo=vuedotjs&logoColor=white" /></a>
  <a href="https://github.com/lxz456/CareerMind"><img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Async-3272b7?logo=fastapi&logoColor=white" /></a>
  <a href="https://github.com/lxz456/CareerMind"><img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-Workflow-183f7a" /></a>
  <a href="LICENSE"><img alt="PolyForm Noncommercial 1.0.0 License" src="https://img.shields.io/badge/License-PolyForm%20Noncommercial%201.0.0-2563eb" /></a>
</p>

<p align="center">
  <a href="#成长首页">界面预览</a> ·
  <a href="#五个模块两条核心路径">功能与流程</a> ·
  <a href="#技术架构">架构设计</a> ·
  <a href="#项目运行">项目运行</a>
</p>

## 项目介绍

CareerMind AI 是一个面向高校学生与初入职场求职者的 AI 职业成长应用。它围绕两个问题展开：**“离目标岗位还差什么？”** 和 **“我的面试回答可以怎样改进？”**

路径 A 将简历与国内真实岗位要求对照，输出能力画像、技能差距和学习路线；路径 B 提供逐题作答、针对性追问与结构化反馈。个人题库与历史记录将练习内容沉淀下来，支持后续复习与继续练习。

### 成长首页

![成长首页：职业规划与模拟面试双路径](.github/assets/screenshots/desktop-home.png)

### 职业规划：从岗位要求到下一步行动

<table>
  <tr>
    <td width="50%"><img src=".github/assets/screenshots/desktop-planning.png" alt="上传简历并配置目标岗位与求职类型" /></td>
    <td width="50%"><img src=".github/assets/screenshots/desktop-planning-result.png" alt="简历能力画像与真实岗位匹配" /></td>
  </tr>
  <tr><td align="center">简历上传与求职目标</td><td align="center">能力画像与岗位来源</td></tr>
</table>

![岗位技能覆盖度：已覆盖、待提升与待确认](.github/assets/screenshots/desktop-skill-coverage.png)

### 模拟面试：固定练习与自适应挑战

<table>
  <tr>
    <td width="50%"><img src=".github/assets/screenshots/desktop-practice-mode.png" alt="练习模式选择弹窗" /></td>
    <td width="50%"><img src=".github/assets/screenshots/desktop-session.png" alt="逐题作答、关联追问与上一题反馈" /></td>
  </tr>
  <tr><td align="center">选择适合自己的练习强度</td><td align="center">回答、反馈与针对性追问</td></tr>
</table>

### 报告、个人题库与历史记录

<table>
  <tr>
    <td width="50%"><img src=".github/assets/screenshots/desktop-report.png" alt="面试报告与改进建议" /></td>
    <td width="50%"><img src=".github/assets/screenshots/desktop-questions.png" alt="个人收藏题库与搜索" /></td>
  </tr>
  <tr><td align="center">面试报告与逐题复盘</td><td align="center">个人收藏、搜索与参考答案</td></tr>
</table>

<details>
<summary>展开查看历史记录与学习路线</summary>

![历史记录：继续面试与回看职业规划](.github/assets/screenshots/desktop-history.png)
![月度学习路线与资料](.github/assets/screenshots/desktop-learning-plan.png)

</details>

### 个人主页：资料、规划与简历集中管理

<table>
  <tr>
    <td width="65%"><img src=".github/assets/screenshots/desktop-personal-home.png" alt="个人主页：账号、姓名、性别、未来规划与简历管理" /></td>
    <td width="35%"><img src=".github/assets/screenshots/mobile-personal-home.png" alt="手机端个人主页与固定底部导航" /></td>
  </tr>
</table>

点击头像进入个人主页，可维护姓名、性别和未来规划，查看、下载或补充简历；页面底部提供退出登录入口。简历按当前账号隔离。

### 手机浏览器适配

<table>
  <tr>
    <td width="33%"><img src=".github/assets/screenshots/mobile-home.png" alt="手机端成长首页" /></td>
    <td width="33%"><img src=".github/assets/screenshots/mobile-session.png" alt="手机端模拟面试" /></td>
    <td width="33%"><img src=".github/assets/screenshots/mobile-questions.png" alt="手机端个人题库" /></td>
  </tr>
  <tr><td align="center">成长首页</td><td align="center">面试练习</td><td align="center">个人题库</td></tr>
</table>

手机底部五项导航固定在可视区域底端，滚动页面时仍可切换模块。

## 五个模块，两条核心路径

| 模块 | 用户可以做什么 |
| --- | --- |
| **成长首页** | 从职业规划或模拟面试开始，快速进入个人题库与历史记录 |
| **职业规划** | 上传 PDF/DOCX 简历，选择目标岗位与实习／校招／社招，对照岗位 JD 生成技能差距与学习计划 |
| **模拟面试** | 选择 HR、技术或混合面试，以固定难度或自适应方式进行练习，获得评分、追问与复盘报告 |
| **个人题库** | 主动收藏值得再练的题目，按分类、难度或关键词检索，点击题目回看参考答案 |
| **历史记录** | 回看职业规划和面试报告，继续未完成的面试或恢复中断的规划 |

```mermaid
flowchart LR
    A[目标岗位] --> B[职业规划]
    B --> C[简历分析 + 国内岗位 JD]
    C --> D[技能差距]
    D --> E[学习路线与资料]
    A --> F[模拟面试]
    F --> G[逐题回答与反馈]
    G --> H[关联追问 / 下一题]
    H --> I[面试报告]
    G --> J[主动收藏]
    J --> K[个人题库与复习]
    E --> L[历史记录]
    I --> L
```

两条路径各自围绕目标岗位执行：规划帮助明确提升重点，面试帮助检验表达与发现回答缺口。

## 关键设计

### 岗位与能力对照有来源、有统一口径

- 通过 **job_radar MCP** 查询国内岗位数据快照，保留岗位名称、招聘类型、JD 与原始链接。
- 候选按相关度排序，再按规范化企业名称去重，每家企业保留一条岗位。
- **岗位相关度**与**个人技能覆盖度**分别展示。技能覆盖度按每项 `min(当前等级 / 岗位要求等级, 1)` 的等权平均值计算，图表使用同一组等级。
- 缺少简历依据的技能标记为“待确认”，与已经确认的能力差距区分展示。

### 模型生成语义内容，程序控制面试推进

**出题来源**支持复习巩固与进阶提升；**练习强度**支持固定练习与自适应挑战，两组设置独立。

| 基础题评分 | 处理方式 |
| --- | --- |
| **1–2 分** | 跳过追问，进入下一题或结束；有下一题时优先切换考点 |
| **3–6 分** | 有明确回答依据与有效候选时，尝试一次关联追问 |
| **7–10 分** | 直接进入下一道基础题，或结束并生成报告 |

追问候选需提供可核查的回答原文短语和缺口说明，并经过程序检查；每道基础题最多追问一次。评分统一为 **1–10 整数**。 候选缺失或依据校验不通过时，最多补生成一次并重新校验；仍不合格则进入下一题或结束。

新题生成后进行完全重复和高度近似检查，命中时重新生成，最多生成 3 次。回答提交携带题目 ID，发生旧题冲突时同步最新会话；评分或出题中断后，可从已保存的工作流节点继续处理。

自适应挑战从中等难度开始，以一道基础题及其可选追问的**原始平均分**调整下一题：`< 3` 降一档，`3 ≤ 均分 < 7` 保持，`≥ 7` 升一档；固定练习全程保持用户选定的难度。

### 个人题库按查询特点选择检索路径

```text
简短、明确且关键词全部命中 → 关系库关键词检索快速返回
自然语言或关键词未充分命中 → 关键词 + Chroma 语义召回 → RRF 融合 → 有界 BGE 精排
```

SQLite 使用 FTS5 / BM25，PostgreSQL 使用分词后的 ILIKE 召回与词项覆盖度排序。检索范围限定为当前账号的收藏；关系库保存题目内容与个人参考答案，向量库用于召回。启动预加载、CPU INT8 与精排候选数量控制用于降低本地推理等待。

## 技术架构

```mermaid
flowchart TB
    UI[Vue 3 · Element Plus · 响应式页面] -->|JSON / 文件上传 / SSE| API[FastAPI]
    API --> S[业务服务与事务]
    S --> A[LangGraph 职业规划工作流]
    S --> B[LangGraph 模拟面试工作流]
    S --> SQL[(SQLite / PostgreSQL 业务数据)]
    A --> CP[(SQLite / PostgreSQL Checkpoint)]
    B --> CP
    A --> JOB[job_radar MCP]
    A --> SEARCH[Tavily 学习资料]
    A --> LLM[模型 API]
    B --> LLM
    S --> RAG[BM25 · Chroma · RRF · BGE]
```

| 层次 | 技术与职责 |
| --- | --- |
| 前端 | Vue 3、Vite、Element Plus、Pinia、Vue Router |
| API 与业务 | FastAPI、Pydantic、AsyncIO、SQLAlchemy Async |
| 工作流 | LangGraph：节点编排、条件路由、`interrupt` / `Command` 与 checkpoint |
| 模型 | DashScope OpenAI 兼容接口；模型由环境变量指定 |
| 检索 | SQLite FTS5 / BM25 或 PostgreSQL 关键词召回、ChromaDB、RRF、BGE Reranker |
| 数据与交付 | 本地 SQLite WAL；阿里云 ECS 上使用 PostgreSQL，业务数据与 Checkpoint 分库；Docker Compose、Nginx、SSE 阶段反馈 |

## 运行环境

- **Python 3.11+**：后端服务与 AI 工作流。
- **Node.js 20+、npm**：前端开发与构建。
- **数据库**：本地默认 SQLite，首次启动时自动创建；也支持 PostgreSQL 保存业务数据和工作流状态。

## 项目运行

### 目录介绍

```text
CareerMind/
├── frontend/          # Vue 3 网页端
├── backend/
│   ├── app/           # API、业务服务与 Agent 工作流
│   ├── scripts/       # 数据迁移与 MCP 桥接工具
│   └── requirements.txt
├── scripts/           # 岗位快照下载与展示截图工具
└── .github/assets/    # README 封面与界面截图
```

### 运行准备

- 准备自己的阿里云百炼／DashScope API Key，并开通所用对话模型和 Embedding 模型。
- 职业规划使用 **job_radar 国内岗位快照**；外部学习资料搜索使用 **Tavily API Key**。
- BGE 用于本地候选精排，已有权重可通过 `BGE_RERANK_MODEL_DIR` 指定路径。

### 1. 克隆项目

```bash
git clone https://github.com/lxz456/CareerMind.git
cd CareerMind
```

### 2. 配置并启动后端

创建虚拟环境：

```bash
python -m venv backend/venv
```

激活环境，按操作系统选择一条命令：

```powershell
# Windows PowerShell
.\backend\venv\Scripts\Activate.ps1
```

```bash
# Linux / macOS
source backend/venv/bin/activate
```

安装依赖。仅使用 CPU 时，建议先安装 CPU 版 PyTorch：

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.2.0"
python -m pip install -r backend/requirements.txt
```

在 `backend` 目录新建 `.env` 文件，填写自己的配置：

```dotenv
DATABASE_URL=sqlite+aiosqlite:///./data/careermind.db
CHECKPOINT_DB_PATH=./data/langgraph_checkpoints.db

JWT_SECRET_KEY=replace-with-your-own-random-secret

DASHSCOPE_API_KEY=your-dashscope-api-key
DASHSCOPE_MODEL=qwen-plus
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_ENABLE_THINKING=false
LLM_JSON_MODE=true
EMBEDDING_MODEL=text-embedding-v3

# 使用职业规划的资料搜索时填写
TAVILY_API_KEY=your-tavily-api-key
JOBRADAR_HOME=./data/jobradar
```

模型名称填写账号实际可用的模型；JWT 密钥可通过 `python -c "import secrets; print(secrets.token_urlsafe(48))"` 生成。

如使用 PostgreSQL，先准备业务库 `careermind` 和工作流库 `careermind_checkpoints`，并为应用账号授予建表及读写权限。将 `.env` 中的数据库配置替换为：

```dotenv
DATABASE_URL=postgresql+psycopg://YOUR_USER:YOUR_PASSWORD@YOUR_HOST:5432/careermind
CHECKPOINT_DATABASE_URL=postgresql://YOUR_USER:YOUR_PASSWORD@YOUR_HOST:5432/careermind_checkpoints
```

替换为自己的连接信息，启动时会创建所需表；本地使用 SQLite 时保持原配置即可。

启动后端：

```bash
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

接口文档：`http://localhost:8010/docs`；健康检查：`http://localhost:8010/health`。

### 3. 启动前端

另开一个终端，在项目根目录执行：

```bash
cd frontend
npm ci
npm run dev
```

打开 `http://localhost:5173`，注册账号后即可进入应用。前端通过 Vite 将 `/api/v1` 请求代理到后端。

### 4. 准备职业规划的岗位数据

首次使用职业规划时，在项目根目录为 [job_radar](https://github.com/lijiaqi-AI-Product-Manager/job_radar) 建立独立环境并下载快照。Windows PowerShell 示例：

```powershell
python -m venv backend/.venv-jobradar
.\backend\.venv-jobradar\Scripts\python.exe -m pip install -r backend/requirements-jobradar.txt
.\backend\.venv-jobradar\Scripts\python.exe scripts/download_jobradar_snapshot.py
```

Linux / macOS 将后两条命令中的 Python 路径改为 `backend/.venv-jobradar/bin/python`。后端默认查找该独立环境；使用其他路径时，在 `.env` 中设置 `JOBRADAR_PYTHON`。快照存放于 `backend/data/jobradar`，准备完成后重启后端。

## 使用许可与数据来源

项目原创代码采用 [PolyForm Noncommercial License 1.0.0](LICENSE) 许可。在许可规定的用途下，允许使用、修改和分发；许可范围之外的商业用途需另行获得授权。分发时须附带许可条款及适用声明。第三方组件、模型及数据仍遵循各自的许可，本许可不替代或限制其既有授权。岗位查询使用 [job_radar](https://github.com/lijiaqi-AI-Product-Manager/job_radar)，招聘内容与外部学习资料保留原始来源，使用时遵循对应数据源的许可与要求。
