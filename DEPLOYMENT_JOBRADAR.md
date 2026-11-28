# 国内岗位 MCP 本地接入与验证

职业规划仅查询国内岗位，不限城市。页面选择实习、校招、社招，通过真实 stdio MCP 调用 `job_radar` 的 `search_jobs`、`get_job`，再进行模型排序、技能差距分析和学习规划。

## 本地运行

岗位查询使用 `backend/.venv-jobradar` 中的 `jobsearchradar[mcp]==2.3.10`，业务后端不需要安装 MCP SDK。独立环境内的桥接进程负责 MCP 连接，避免 MCP 依赖升级影响现有 FastAPI 环境。

首次准备环境，在项目根目录执行：

```powershell
backend\venv\Scripts\python.exe -m venv backend/.venv-jobradar
backend\.venv-jobradar\Scripts\python.exe -m pip install -r backend/requirements-jobradar.txt
$env:JOBRADAR_HOME = Join-Path (Get-Location) 'backend/data/jobradar'
backend\.venv-jobradar\Scripts\jobradar.exe update
```

如 GitHub Release 网页下载超时，而官方 API 可用，可使用本仓库的备用下载器：

```powershell
backend\.venv-jobradar\Scripts\python.exe scripts/download_jobradar_snapshot.py
```

备用方式从 GitHub 官方 Release API 获取同一发布的数据，使用官方 SHA256 验证，再调用上游更新器检查数据库结构、正文关联并切换快照。未关闭 TLS 校验，不需要令牌。脚本与已验证的 2.3.10 版本配套。

重启本地后端、打开前端，在“规划提升”将目标职位填为“AI产品经理”，求职类型选择“实习”。用户简历只由现有分析流程处理，MCP 进程仅接收岗位关键词、招聘类型和结果数量，不传城市。

可选后端配置（写入 `backend/.env`，不提交密钥）：

```dotenv
JOBRADAR_PYTHON=独立虚拟环境中python的绝对路径
JOBRADAR_HOME=./data/jobradar
JOBRADAR_TIMEOUT_SECONDS=90
JOBRADAR_MAX_RESULTS=10
```

未指定 Python 时，自动查找 `backend/.venv-jobradar`；数据相对路径固定相对 backend 解析。CLI 更新与 MCP 查询必须使用同一个 JOBRADAR_HOME。

## 实测与回归

实测数据保存在 `tmp/jobradar_trial/`：查询原始结果、归一化候选和真实模型排序结果。其中评分是模型的匹配度判断，不是人工标注准确率。

```powershell
backend\.venv-jobradar\Scripts\python.exe backend/scripts/jobradar_mcp_bridge.py --probe
cd backend
venv\Scripts\python.exe -m unittest discover -s tests -v
```

请求字段 `recruit_type` 为 `intern`（实习）、`campus`（校招）或 `social`（社招），默认实习。求职类型以独立选项为准；输入标题中的“实习生/实习/校招/社招”等类型词只用于清理关键词，不覆盖选项。无匹配、数据未准备、MCP 失败分别处理。

完成路径 A 后，结果页和历史详情均展示岗位名称、求职类型和可点击原始链接；汇总文本也保留每个岗位的这三项信息。业务记录和 checkpoint 保存求职类型，恢复执行时沿用原选项。旧历史中缺失的类型显示“未提供”。

页面保留原始来源链接、快照时间、来源观测状态与警告；未提供的薪资不推测。快照中有记录不保证当前仍可投递，应回原站核实。关闭或本次来源已明确停用、最新采集未再次观测到的候选不参与推荐。

2026-11-27 本地验证：22 项自动回归通过（覆盖三种类型参数、真实图节点与路由、输入持久化、结果和恢复契约）；生产前端构建通过；6 项浏览器场景检查通过，页面接口使用模拟响应。另以真实 MCP 分别查询三种求职类型，各返回 10 个同类型候选；使用虚构测试简历与真实模型跑通完整路径 A，约 85 秒完成，返回 5 个岗位、6 个月学习规划及 34 条资料，汇总保留全部 5 个岗位原始链接。结果在 `tmp/jobradar_types_20261127/`，这些本地检查不代表云端镜像已更新。

## 云端更新范围

本次代码修改不自动上传新镜像或更改现有 ECS。后端 Dockerfile 已增加 `/opt/jobradar` 独立环境，安装 `requirements-jobradar.txt`；Compose 指定该环境，并将快照目录设为 `/app/backend/data/jobradar`，使用已有 `business_data` 持久卷。更新时需要重新构建、上传并替换应用镜像；旧镜像不会自动包含这些修改。

使用新镜像启动容器后，在服务器的部署目录执行一次快照更新：

```bash
docker compose --env-file .env.docker exec backend /opt/jobradar/bin/jobradar update
```

如果服务器无法访问上游下载地址，可在本机更新后上传 `backend/data/jobradar` 的完整内容（含 `.active.json` 和 `snapshots`），再通过 `docker compose cp` 放入后端的 `/app/backend/data/jobradar` 并确保容器用户 UID 10001 可读写。不要在有用户查询时直接覆盖正在使用的数据库文件；优先使用上游更新器切换快照。

数据快照约数百 MB，更新时需额外暂存空间；本地下载器还保留压缩附件缓存。更新可手动运行；不要在每个用户请求里触发全量下载。

上游：[job_radar](https://github.com/lijiaqi-AI-Product-Manager/job_radar)，[数据使用说明](https://github.com/lijiaqi-AI-Product-Manager/job_radar/blob/main/docs/DATA-LICENSE.md)。代码许可与第三方招聘内容的再分发许可分开核对。
