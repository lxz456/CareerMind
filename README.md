<p align="center">
  <img src="docs/assets/cover.svg" alt="CareerMind AI — 让努力有方向，让面试有底气" width="100%" />
</p>

<p align="center">
  <strong>从真实岗位出发，找到能力差距；在模拟面试中练习，用反馈推动下一步成长。</strong>
</p>

<p align="center">
  <a href="https://github.com/lxz456/CareerMind"><img alt="Vue 3" src="https://img.shields.io/badge/Vue-3-4f8f68?logo=vuedotjs&logoColor=white" /></a>
  <a href="https://github.com/lxz456/CareerMind"><img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Async-177568?logo=fastapi&logoColor=white" /></a>
  <a href="https://github.com/lxz456/CareerMind"><img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-Workflow-315c4f" /></a>
  <a href="LICENSE"><img alt="GPL-3.0 License" src="https://img.shields.io/badge/License-GPL--3.0-9a8053" /></a>
</p>

<p align="center">
  <a href="#界面预览">界面预览</a> ·
  <a href="#五个模块两条核心路径">功能与流程</a> ·
  <a href="docs/QUICKSTART.md">快速开始</a> ·
  <a href="docs/ARCHITECTURE.md">架构设计</a> ·
  <a href="docs/VALIDATION.md">验证记录</a> ·
  <a href="DEPLOYMENT_DOCKER.md">Docker 部署</a>
</p>

## 项目介绍

CareerMind AI 是一个面向高校学生与初入职场求职者的 AI 职业成长应用。它围绕两个问题展开：**“离目标岗位还差什么？”** 和 **“我的面试回答可以怎样改进？”**

路径 A 将简历与国内真实岗位要求对照，输出能力画像、技能差距和学习路线；路径 B 提供逐题作答、针对性追问与结构化反馈。个人题库与历史记录将练习内容沉淀下来，支持后续复习与继续练习。

目前提供完整 Web 应用，支持桌面与手机浏览器、本地运行及 Docker 单实例部署。

## 界面预览

截图由当前版本的真实前端渲染，使用合成演示数据展示交互与布局。

### 成长首页

![成长首页：职业规划与模拟面试双路径](docs/assets/screenshots/desktop-home.png)

### 职业规划：从岗位要求到下一步行动

<table>
  <tr>
    <td width="50%"><img src="docs/assets/screenshots/desktop-planning.png" alt="上传简历并配置目标岗位与求职类型" /></td>
    <td width="50%"><img src="docs/assets/screenshots/desktop-planning-result.png" alt="简历能力画像与真实岗位匹配" /></td>
  </tr>
  <tr><td align="center">简历上传与求职目标</td><td align="center">能力画像与岗位来源</td></tr>
</table>

![岗位技能覆盖度：已覆盖、待提升与待确认](docs/assets/screenshots/desktop-skill-coverage.png)

### 模拟面试：固定练习与自适应挑战

<table>
  <tr>
    <td width="50%"><img src="docs/assets/screenshots/desktop-practice-mode.png" alt="练习模式选择弹窗" /></td>
    <td width="50%"><img src="docs/assets/screenshots/desktop-session.png" alt="逐题作答、关联追问与上一题反馈" /></td>
  </tr>
  <tr><td align="center">选择适合自己的练习强度</td><td align="center">回答、反馈与针对性追问</td></tr>
</table>

### 报告、个人题库与历史记录

<table>
  <tr>
    <td width="50%"><img src="docs/assets/screenshots/desktop-report.png" alt="面试报告与改进建议" /></td>
    <td width="50%"><img src="docs/assets/screenshots/desktop-questions.png" alt="个人收藏题库与搜索" /></td>
  </tr>
  <tr><td align="center">面试报告与逐题复盘</td><td align="center">个人收藏、搜索与参考答案</td></tr>
</table>

<details>
<summary>展开查看历史记录与学习路线</summary>

![历史记录：继续面试与回看职业规划](docs/assets/screenshots/desktop-history.png)
![月度学习路线与资料](docs/assets/screenshots/desktop-learning-plan.png)

</details>

### 手机浏览器适配

<table>
  <tr>
    <td width="33%"><img src="docs/assets/screenshots/mobile-home.png" alt="手机端成长首页" /></td>
    <td width="33%"><img src="docs/assets/screenshots/mobile-session.png" alt="手机端模拟面试" /></td>
    <td width="33%"><img src="docs/assets/screenshots/mobile-questions.png" alt="手机端个人题库" /></td>
  </tr>
  <tr><td align="center">成长首页</td><td align="center">面试练习</td><td align="center">个人题库</td></tr>
</table>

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

追问候选需提供可核查的回答原文短语和缺口说明，并经过程序检查；每道基础题最多追问一次。评分统一为 **1–10 整数**。

自适应挑战从中等难度开始，以一道基础题及其可选追问的**原始平均分**调整下一题：`< 3` 降一档，`3 ≤ 均分 < 7` 保持，`≥ 7` 升一档；固定练习全程保持用户选定的难度。

### 个人题库按查询特点选择检索路径

```text
简短、明确且关键词全部命中 → FTS5 / BM25 快速返回
自然语言或关键词未充分命中 → BM25 + Chroma 语义召回 → RRF 融合 → 有界 BGE 精排
```

检索范围限定为当前账号的收藏；关系库保存题目内容与个人参考答案，向量库用于召回。启动预加载、CPU INT8 与精排候选数量控制用于降低本地推理等待。

## 技术架构

```mermaid
flowchart TB
    UI[Vue 3 · Element Plus · 响应式页面] -->|JSON / 文件上传 / SSE| API[FastAPI]
    API --> S[业务服务与事务]
    S --> A[LangGraph 职业规划工作流]
    S --> B[LangGraph 模拟面试工作流]
    S --> SQL[(SQLite 业务数据)]
    A --> CP[(LangGraph SQLite Checkpoint)]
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
| 检索 | SQLite FTS5 / BM25、ChromaDB、RRF、BGE Reranker |
| 数据与交付 | SQLite WAL、Docker Compose、Nginx、SSE 阶段反馈 |

实现细节见 [架构与状态恢复](docs/ARCHITECTURE.md)。

## 运行项目

### 本地开发

后端使用 **Python 3.11+**，前端使用 **Node.js 20+**。首次配置模型密钥后，可先体验模拟面试；职业规划的岗位快照和学习资料检索按需准备。

```bash
git clone https://github.com/lxz456/CareerMind.git
cd CareerMind
```

随后按 [本地启动指南](docs/QUICKSTART.md) 安装依赖、填写 `backend/.env` 并启动后端与前端。默认访问 `http://localhost:5173`，API 文档为 `http://localhost:8010/docs`。

### Docker

```bash
cp .env.docker.example .env.docker
# 在 .env.docker 中填写模型 API Key 和随机 JWT 密钥
docker compose --env-file .env.docker up -d --build
```

打开 `http://localhost:8080`。业务数据、会话 checkpoint、上传文件、向量库和模型缓存通过命名卷保存。

详见 [Docker 部署与维护](DEPLOYMENT_DOCKER.md) · [国内岗位 MCP 准备](DEPLOYMENT_JOBRADAR.md)。

## 验证与迭代

2026-11-28 本地验证：**143 项后端自动化测试通过，前端生产构建通过**；另使用合成内容完成真实模型的出题、评分、追问、报告、收藏与历史读取验证。桌面与移动布局也通过浏览器检查，演示截图可由仓库脚本重新生成。

测试覆盖与复现命令见 [验证记录](docs/VALIDATION.md)。后续重点包括评分标准与人工标注集的校准、检索效果评测，以及任务执行与部署能力的持续完善。

## 文档导航

| 文档 | 内容 |
| --- | --- |
| [快速开始](docs/QUICKSTART.md) | Windows / Linux 本地运行、配置与常见问题 |
| [架构设计](docs/ARCHITECTURE.md) | 两条工作流、检索策略、数据与状态恢复 |
| [验证记录](docs/VALIDATION.md) | 自动化测试、模型流程验证与截图复现 |
| [产品迭代](docs/PRODUCT.md) | 用户问题、关键取舍与下一步方向 |
| [Docker 部署](DEPLOYMENT_DOCKER.md) | 构建、持久化卷、模型准备、更新与备份 |
| [岗位数据](DEPLOYMENT_JOBRADAR.md) | MCP 独立环境、快照下载与更新 |
| [贡献指南](CONTRIBUTING.md) | 提交问题、运行检查与改进建议 |

## 开源许可与数据来源

项目代码采用 [GPL-3.0](LICENSE) 许可。岗位查询使用 [job_radar](https://github.com/lijiaqi-AI-Product-Manager/job_radar)，招聘内容与外部学习资料保留原始来源，使用时遵循对应数据源的许可与要求。
