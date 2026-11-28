# 架构与状态恢复

CareerMind 使用两个独立的 LangGraph 工作流组织职业规划和模拟面试。API 负责请求与鉴权，Service 处理业务编排与事务，Repository 封装关系数据和向量访问。

```text
api → services → repositories → models / vector_store
        └→ agents → tools → llm / repositories
```

## 路径 A：职业规划

```mermaid
flowchart LR
    S[上传简历与目标岗位] --> R[简历分析]
    S --> J[国内岗位查询与排序]
    R --> G[技能差距]
    J --> G
    G --> P[月度学习计划与资料]
    P --> E[总结与结果保存]
```

简历分析和岗位查询并行进行。岗位由 job_radar 的 `search_jobs`、`get_job` 查询，MCP 只接收岗位关键词、招聘类型与数量，不传入用户简历。学习资料由 Tavily 补充到规划任务中。

岗位排序后通过规范化企业名称去重，每家保留相关度较高的一项。原始岗位名称、招聘类型、JD 与来源链接保留；岗位相关度用于解释推荐排序。

技能覆盖度由程序统一计算，和岗位相关度分开：

```text
单项覆盖度 = min(当前评估等级 / 岗位要求等级, 1)
总体覆盖度 = 全部岗位技能的单项覆盖度平均值
```

待确认项暂不计入已覆盖部分，UI 单独展示待确认状态；岗位要求等级缺失时暂不输出总体百分比。新结果与旧历史读取都使用相同的归一化规则。

### 规划任务与恢复

1. 创建 `workflow_runs` 业务记录，用 `career_planning:<run_id>` 关联 checkpoint。
2. 单进程后台任务执行工作流，前端轮询任务状态和节点进度。
3. 服务重启时，遗留运行中的任务标为 `interrupted`。
4. 用户从历史记录点击继续后恢复：有 checkpoint 则继续，否则尝试使用保存的输入重新启动。
5. 删除运行中的规划会先取消并等待任务，再清理业务记录与 checkpoint。

## 路径 B：模拟面试

```mermaid
flowchart TD
    S[创建会话] --> Q[准备一题]
    Q --> W[展示题目并 interrupt 等待]
    W -->|Command resume| E[模型评分与候选追问]
    E --> C[程序校验与路由]
    C -->|3–6 分且候选有效| F[本题追问一次]
    F --> W
    C -->|继续基础题| D[固定难度 / 自适应调整]
    D --> Q
    C -->|题量已完成| R[生成报告与归档]
```

混合面试在基础题之间交替 HR 与技术类别。复习模式优先检索当前账号收藏中的合适题目，进阶模式由模型生成题目。

### 两类设置分别解决什么问题

| 设置 | 选项 | 作用 |
| --- | --- | --- |
| 出题模式 | 复习巩固、进阶提升 | 决定优先复习个人收藏还是扩展练习范围 |
| 练习方式 | 固定练习、自适应挑战 | 决定整场保持难度还是随表现调整 |

固定模式保存用户选定的简单／中等／困难，自适应模式默认中等起步。对话配置会随会话、报告与历史保存。

### 评分、追问与难度

- 所有展示分数统一为 1–10 整数；历史小数也按统一规则归一化。
- 基础题 1–2 分跳过追问，有下一题时优先切换考点；3–6 分尝试有依据的追问；7–10 分推进。
- 候选追问提供 `anchor_quote` 与 `gap`。程序检查回答原文、候选题锚点、重复问题和部分未确认的技术／版本假设；单一提问改写后再次校验。
- 一道基础题最多追问一次。无有效候选时直接推进，不强制凑齐追问轮次。
- 自适应的轮次平均分保留小数：低于 3 分降档，3 分到不足 7 分保持，7 分及以上升档。固定模式不调整难度。

这些规则控制流程与边界；评分的语义依据仍来自模型，后续通过人工标注样本进行校准。

### 状态与报告

`session_id` 同时关联业务会话和 LangGraph thread。checkpoint 保存当前题与运行状态；`Conversation` / `Message` 保存回答、反馈与长期历史。完成时把完整报告归档到业务记录，历史读取优先使用归档。

SSE 返回评估、路由与下一题生成等阶段事件，包含心跳保活；输出的是业务阶段反馈。移动兼容请求可附带 `question_id`，在会话锁内核对当前题目，避免旧题回答推进到下一题。最终会话事件发出前先提交历史事务。

## 个人题库与检索

用户主动收藏时才建立 `question_favorites` 关联。个人参考答案保存在收藏关联中，不作为全局题目答案共享；权限检查先于详情读取与答案生成。

```mermaid
flowchart LR
    Q[查询规范化与分词] --> K[FTS5 BM25 + 短词补充]
    K --> E{简短查询且关键词充分命中?}
    E -->|是| R[快速返回]
    E -->|否| V[Chroma 语义召回]
    K --> M[RRF 融合与去重]
    V --> M
    M --> H[按 SQL 当前内容与用户收藏校验]
    H --> B[有界 BGE 精排]
    B --> R
```

默认融合候选上限为 50、最终结果不超过 20；CPU 精排默认最多处理 6 个候选。向量检索与精排设置独立超时，失败时使用可用候选降级。参数见 `backend/.env.example`。

启动预加载依次准备分词、Chroma、Embedding 客户端和 BGE；不发送付费的 Embedding 预热请求。CPU 可启用动态 INT8，加载失败时回到 FP32。

## 存储与部署

| 数据 | 本地默认位置 | 生命周期 |
| --- | --- | --- |
| 账号、简历、历史、题目、个人收藏 | `backend/data/careermind.db` | 业务长期数据 |
| 规划与面试运行状态 | `backend/data/langgraph_checkpoints.db` | 工作流 checkpoint |
| 题目与资料向量 | `backend/chroma_db/` | 可由业务元数据重建的检索索引 |
| 上传简历 | `backend/uploads/` | 用户上传内容 |
| BGE 权重 | `BGE_RERANK_MODEL_DIR` | 可复用模型缓存 |

默认数据库路径以 `.env.example` 为准；未配置环境变量时 Settings 也有本地回退值。所有相对路径以 `backend/` 为运行目录。

Docker Compose 提供 Nginx 前端和一个 FastAPI worker，通过命名卷保存上述数据。当前会话锁和规划任务注册表位于进程内；扩展到多实例时，需要对应的分布式并发控制与持久任务执行方案。

## 关键代码入口

| 入口 | 位置 |
| --- | --- |
| 规划流程 | [`agents/graph.py`](../backend/app/agents/graph.py)、[`workflow_service.py`](../backend/app/services/workflow_service.py) |
| 面试流程 | [`interview_graph.py`](../backend/app/agents/interview_graph.py)、[`interview_service.py`](../backend/app/services/interview_service.py) |
| 追问与难度规则 | [`interview_followup.py`](../backend/app/core/interview_followup.py)、[`interview_policy.py`](../backend/app/core/interview_policy.py) |
| 技能覆盖度 | [`skill_coverage.py`](../backend/app/core/skill_coverage.py)、[`skillCoverage.js`](../frontend/src/utils/skillCoverage.js) |
| 岗位 MCP | [`jobradar.py`](../backend/app/tools/jobradar.py)、[`jobradar_mcp_bridge.py`](../backend/scripts/jobradar_mcp_bridge.py) |
| 检索与收藏 | [`knowledge_service.py`](../backend/app/services/knowledge_service.py)、[`question_favorite_service.py`](../backend/app/services/question_favorite_service.py) |
