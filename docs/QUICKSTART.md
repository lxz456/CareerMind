# 本地启动指南

CareerMind 的前端和后端分别启动。默认后端端口为 `8010`，前端为 `5173`；前端使用同域 `/api/v1`，由 Vite 代理到后端。

## 环境与外部能力

| 项目 | 用途 |
| --- | --- |
| Python 3.11+ | FastAPI、LangGraph、SQLite、检索与模型调用 |
| Node.js 20+、npm | Vue 开发与生产构建 |
| DashScope API Key | 对话模型与 Embedding；配置账号实际可用的模型 |
| job_radar 独立环境与快照 | 职业规划中的国内岗位查询 |
| Tavily API Key | 职业规划中的外部学习资料补充 |
| BGE 本地模型 | 语义搜索的候选精排，支持 CPU |

先体验模拟面试时，可以先配置对话模型；岗位快照与资料采集在体验职业规划前准备。完整功能使用时，按需补齐上表能力。

## Windows / PowerShell

在仓库根目录执行：

```powershell
python -m venv backend/venv
& .\backend\venv\Scripts\python.exe -m pip install --upgrade pip

# 仅需 CPU 时先安装 CPU 版 PyTorch，避免安装不需要的 CUDA 依赖
& .\backend\venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.2.0"
& .\backend\venv\Scripts\python.exe -m pip install -r backend/requirements.txt

# 首次配置
Copy-Item backend/.env.example backend/.env
```

编辑 `backend/.env`，至少填写以下配置：

```dotenv
DATABASE_URL=sqlite+aiosqlite:///./data/careermind.db
CHECKPOINT_DB_PATH=./data/langgraph_checkpoints.db
JWT_SECRET_KEY=replace-with-your-own-random-secret
DASHSCOPE_API_KEY=your-dashscope-api-key
DASHSCOPE_MODEL=qwen-plus
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_ENABLE_THINKING=false
LLM_JSON_MODE=true
```

`DASHSCOPE_MODEL` 填写账号已开通的模型。可通过下面的命令生成随机 JWT 密钥，再写入配置：

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

在后端目录启动服务：

```powershell
Set-Location backend
& .\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

另开终端，在仓库根目录启动前端：

```powershell
Set-Location frontend
npm ci
npm run dev
```

打开 `http://localhost:5173`，创建账号后即可进入成长首页。API 文档：`http://localhost:8010/docs`；健康检查：`http://localhost:8010/health`。

## Linux

```bash
python3 -m venv backend/venv
source backend/venv/bin/activate
python -m pip install --upgrade pip
python -m pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.2.0"
python -m pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
# 编辑 backend/.env
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

前端在另一个终端执行 `cd frontend && npm ci && npm run dev`。

## 准备国内岗位数据

岗位查询通过独立 Python 环境中的 stdio MCP 完成。它和业务后端的虚拟环境分开，避免依赖相互影响。快照准备完成后，用户查询读取本地数据，不会在每次请求时下载全量数据。

按 [国内岗位 MCP 指南](../DEPLOYMENT_JOBRADAR.md) 安装、更新快照并设置 `JOBRADAR_HOME`。职业规划支持实习、校招、社招三种类型，不提供城市筛选。

## BGE 预加载与 CPU

默认启动时会预加载检索资源；BGE 预热只加载已经存在的本地权重，缺失时跳过。首次查询走到精排时可能需要下载模型，可在日志中查看各阶段状态。离线运行时将 `BGE_RERANK_MODEL_DIR` 指向完整模型目录。

```dotenv
BGE_RERANK_DEVICE=cpu
BGE_RERANK_CPU_INT8=true
KNOWLEDGE_STARTUP_PRELOAD=true
```

先验证基础接口时，可以临时设置 `KNOWLEDGE_STARTUP_PRELOAD=false`。这只关闭启动预热；查询实际走到精排时仍会尝试加载模型。向量或精排不可用时，搜索会按既有策略返回可用的关键词或候选结果。

## 手机浏览器访问

手机和电脑连接同一局域网，在前端目录执行：

```bash
npm run dev -- --host 0.0.0.0
```

手机打开 `http://电脑当前的局域网IPv4:5173`。请求仍由电脑上的 Vite 代理到后端，不需要把前端 API 地址改成手机的 `localhost`。按需要允许本机端口的局域网访问；开发服务仅用于受信任的开发网络。

## 常见问题

| 现象 | 检查方式 |
| --- | --- |
| 页面能打开，AI 调用失败 | 检查后端模型 Key、模型名称、开通状态与网络；查看后端日志 |
| 职业规划提示岗位数据未准备 | 核对独立 MCP 环境、`JOBRADAR_HOME` 与已激活快照 |
| 无法补充学习资料 | 检查 Tavily Key 与外部网络；可选资料补充失败会保留已生成的规划 |
| 首次启动较慢 | 查看 BGE 下载和预热日志；先用上述配置关闭预热验证基础服务 |
| 复习模式生成了新题 | 当前用户没有符合分类、难度和相关度条件的收藏时，使用模型补题 |
| 页面刷新后要继续练习 | 登录后到历史记录进入未完成会话，以服务端状态恢复 |

容器运行、服务更新与备份见 [Docker 部署指南](../DEPLOYMENT_DOCKER.md)。
