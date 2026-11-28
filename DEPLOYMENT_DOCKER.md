# CareerMind AI Docker 部署说明

本方案将 Web 应用封装为两个 Linux 容器，采用单实例部署并保留完整业务流程：

```text
浏览器 → 宿主机 8080 → web（Nginx，容器 8080）
                         ├─ Vue 构建后的静态页面
                         └─ /api/* → backend（FastAPI，容器 8010）
                                           ├─ SQLite / checkpoint
                                           ├─ Chroma / 上传文件
                                           └─ DashScope / job_radar MCP / Tavily
```

只发布 web 端口；backend 通过 Compose 内网访问。后端使用一个 Uvicorn Worker，
适配现有进程内会话锁、后台任务和 SQLite。此配置不包含多实例高可用、持久任务队列
或公网 HTTPS，这些属于后续生产化工作。

## 1. 环境准备

- Windows：安装并启动 Docker Desktop，使用 Linux containers；按安装向导启用 WSL 2。
- Linux 服务器：安装 Docker Engine 和 Compose 插件。
- 在项目根目录运行 `docker version` 和 `docker compose version`，确认客户端及服务端可用。
- 构建需要访问 Docker 镜像仓库、npm、PyPI、PyTorch CPU wheel 源；
  精排模型首次下载需要访问 Hugging Face；AI 功能需要能连接对应外部 API。
- 本地 BGE 精排占用较多内存，预留数 GB 可用内存并根据运行情况调整批量大小。
  此镜像使用 CPU PyTorch；GPU 部署需要另行配置 CUDA 镜像和设备访问。

## 2. 填写 Docker 专用配置

PowerShell：

```powershell
Copy-Item .env.docker.example .env.docker
```

Linux：

```bash
cp .env.docker.example .env.docker
```

编辑根目录 `.env.docker`：

| 变量 | 用途 |
| --- | --- |
| JWT_SECRET_KEY | 至少 32 字符的随机密钥，启动会拒绝示例占位值 |
| DASHSCOPE_API_KEY | 真实 DashScope Key，启动会拒绝空值与示例占位值 |
| DASHSCOPE_MODEL | 账号可用的对话模型，示例为 qwen-plus |
| JOBRADAR_MAX_RESULTS / JOBRADAR_TIMEOUT_SECONDS | 国内岗位候选数量和 MCP 查询超时 |
| TAVILY_API_KEY | 实时学习资源采集 |
| BIND_ADDRESS / WEB_PORT | 宿主机监听地址和端口，默认 127.0.0.1:8080 |

本机已有 Python 时，可生成 JWT 密钥：

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

`.env.docker` 仅供 Compose 注入后端环境变量，已由 Git 忽略；它与本地开发使用的
`backend/.env` 是两份独立配置。不要把真实密钥写入 Dockerfile、前端 VITE 变量或镜像。
国内岗位查询使用持久化快照，无需岗位搜索 API Key；缺少快照时会明确提示先准备数据。
空的 Tavily Key 不影响 Web 服务启动，但无法实时补充学习资料。

## 3. 构建和启动

在项目根目录执行：

```powershell
docker compose --env-file .env.docker config --quiet
docker compose --env-file .env.docker up -d --build
docker compose --env-file .env.docker ps
docker compose --env-file .env.docker logs --tail 100 backend web
```

打开 `http://localhost:8080`。首次需要下载 Python/Node 基础镜像和 PyTorch 等依赖，
构建时间及磁盘占用明显大于普通 CRUD 应用。

前端通过 Node 构建、由 Nginx 提供静态文件；容器中不运行 Vite 开发服务器。
Vite 在构建时固定使用 `/api/v1`。浏览器不访问 Compose 服务名 `backend`，也不请求
访问者电脑的 `localhost:8010`。Nginx 将 API 原始路径和查询参数转发给后端。

Compose 等待 backend 健康后启动 web。健康检查只表示进程和基础初始化可用，
不会调用付费模型，也不保证 API Key、外部服务或精排模型可用。

## 4. 精排模型预下载

模型不会打包进镜像。首次知识检索可能触发下载与加载；建议启动后预下载：

```powershell
docker compose --env-file .env.docker exec backend python -c "from huggingface_hub import snapshot_download; from app.config import get_settings; s=get_settings(); snapshot_download(repo_id=s.BGE_RERANK_MODEL, local_dir=s.BGE_RERANK_MODEL_DIR)"
```

下载到持久卷 `/models/bge-reranker-v2-m3`。后续重建镜像或重建容器仍可复用。
网络不通时应先解决模型源访问问题；仅提高超时时间无法完成下载。
更换 BGE_RERANK_MODEL 时，同步将 BGE_RERANK_MODEL_DIR 改为 /models 下的独立目录，
重新创建 backend 并预下载，避免复用旧权重。

## 5. 数据持久化与本地旧数据

| 命名卷 | 容器路径 | 内容 |
| --- | --- | --- |
| business_data | /app/backend/data | 业务 SQLite 与 LangGraph checkpoint |
| uploads | /app/backend/uploads | 用户上传的简历 |
| vector_data | /app/backend/chroma_db | Chroma 向量索引 |
| model_cache | /models | BGE 权重与 Hugging Face 缓存 |

卷的默认实际名称以 `careermind_` 开头。普通 `docker compose ... down` 不删除命名卷；
带 `-v` 的 down 会删除这些数据，因此日常停止和更新使用下面不带 `-v` 的命令。

首次容器部署使用新的空数据卷，不会自动读取 Windows 上 backend/data、uploads 或
chroma_db，也不会把这些目录打包进镜像。迁移旧数据前先做备份，停止写入，并核对
SQLite 记录中的简历路径：Windows 反斜杠或绝对盘符路径需要适配 Linux。
Chroma 数据也应核对版本兼容性，必要时从业务库重新构建向量索引。

数据库保存在持久卷中不等于已经有备份。备份应停止写入或使用可靠的数据库备份方法，
同时保存简历文件并记录索引版本；不要仅拷贝仍在写入的 .db 文件而遗漏 WAL 数据。

## 6. 提供给其他人访问

在服务器 `.env.docker` 设置：

```dotenv
BIND_ADDRESS=0.0.0.0
WEB_PORT=8080
```

重新执行 `docker compose --env-file .env.docker up -d`，并在云安全组 / 防火墙允许对应
Web 端口，然后访问 `http://服务器公网IP:8080`。同一局域网试用则使用宿主机局域网 IP。

正式公网访问应配置域名与 HTTPS：可以在宿主机或云负载均衡器终止 TLS，转发到 web。
若采用宿主机反向代理，Compose 可以继续绑定 127.0.0.1；前置代理也需关闭 SSE 缓冲，
并设置足够的读取超时。后端端口、数据库和模型缓存不需要发布到公网。

## 7. 验证部署

```powershell
# web 的静态健康检查
curl.exe -f http://localhost:8080/healthz

# 后端容器内健康检查
docker compose --env-file .env.docker exec backend python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8010/health').read().decode())"

# API 代理验证：未登录应返回 401 JSON，而不是 index.html
curl.exe -i http://localhost:8080/api/v1/users/me
```

Linux 把 `curl.exe` 换为 `curl`。再在浏览器完成：

1. 注册、登录，刷新 /interview 等页面能正常显示，不能出现静态 404。
2. 完成一次短面试，检查 SSE 阶段消息及时出现、报告可查看。
3. 按 [国内岗位部署说明](DEPLOYMENT_JOBRADAR.md) 准备快照，上传简历并选择求职类型，检查规划结果与历史中的岗位名称、类型和原始链接。
4. 退出后重新登录并重启容器，验证历史和可恢复状态。
5. 执行知识搜索，观察精排加载情况与内存。外部 API 业务验证会产生实际调用费用。

## 8. 更新和停止

```powershell
# 更新代码后的构建与容器替换；复用已有命名卷
docker compose --env-file .env.docker up -d --build

# 仅停止容器
docker compose --env-file .env.docker stop

# 删除容器和项目网络，保留命名卷
docker compose --env-file .env.docker down
```

生产使用前应固定镜像和依赖版本、做好备份与回滚。当前依赖清单仍包含版本范围，
新构建可能解析到更新版本，不能视为已经实现完全可复现构建。

## 9. 常见问题

- 找不到 docker 或无法连接 daemon：先安装 / 启动 Docker Desktop 或 Engine。
- 刚安装后 IDE 终端仍找不到 docker：重新打开终端，必要时重启 IDE，让新 PATH 生效。
- backend 反复重启：看日志，先检查 JWT 和 DashScope 占位值，再检查存储权限和依赖错误。
- 页面打开但 API 报 502：查看 backend 健康状态和日志；确认请求路径以 /api/ 开头。
- 面试阶段消息积压：检查前置代理是否仍在缓冲，或代理超时是否短于模型操作。
- 上传返回 413：Nginx 默认请求体上限为 12 MB，预留 multipart 开销；调整后端上传大小时，
  同步修改 frontend/nginx/default.conf 并重建 web。
- 模型首次下载慢或超时：预下载权重并检查网络；模型缓存独立于镜像。
- 数据看起来丢失：先检查是否换了 Compose 项目名或删除了命名卷；容器不会自动导入本地数据。
- 不要通过增加 Uvicorn workers 或复制 backend 容器扩容当前版本；进程锁、SQLite 和
  任务注册仍有单进程边界。容器化不改变此前讨论的生产化改造要求。

### 使用本机代理构建

如果镜像认证或依赖下载连接失败，而本机已有可用 HTTP 代理，可仅为当前 PowerShell
会话设置代理；将下面的 `7890` 换为实际代理端口。容器访问宿主机需使用
`host.docker.internal`，不是容器自己的 `127.0.0.1`。代理也需要接受来自 Docker 的连接。

```powershell
$env:HTTP_PROXY = 'http://127.0.0.1:7890'
$env:HTTPS_PROXY = $env:HTTP_PROXY
docker compose --env-file .env.docker build --build-arg HTTP_PROXY=http://host.docker.internal:7890 --build-arg HTTPS_PROXY=http://host.docker.internal:7890 --build-arg http_proxy=http://host.docker.internal:7890 --build-arg https_proxy=http://host.docker.internal:7890
docker compose --env-file .env.docker up -d
```

这里使用 Docker 预定义的代理构建参数，不把代理写入应用镜像的 ENV。
该设置用于本次镜像构建，不会自动配置运行时模型请求或全局系统代理。

## 10. 本次实际验证记录（2026-10-26）

已在 Windows Docker Desktop 的 Linux/amd64 引擎上完成：

- 前后端镜像构建成功，后端应用导入检查通过，两个容器均为 healthy。
- Nginx 以非 root 用户运行，Vue history 路由可刷新，缺失静态资源返回 404。
- API 转发、未登录 401、注册、登录和用户资料读取通过。
- 示例 PDF 上传与解析通过；重建后端容器后文件仍可读取。
- 使用真实模型完成 1 道基础题、1 次追问、评分和归档报告；SSE 阶段事件正常返回。
- 保留命名卷并重建后端容器后，账号、简历记录和面试报告均可读取，Nginx 可重新连接。
- 已将本机现有 BGE 权重复制到模型卷，CPU 精排加载和相关性排序检查通过。

测试使用新建的验证账号与合成简历，不导入本地原有用户数据。
云端更新后还需验收岗位 MCP / Tavily 链路；本说明不代表已完成高并发和故障恢复验收。
首次干净环境启动发现 SQLAlchemy 异步依赖缺少 greenlet，已将依赖声明修正为
`sqlalchemy[asyncio]`，并添加构建阶段应用导入检查。

参考：[Docker Compose 启动顺序](https://docs.docker.com/compose/how-tos/startup-order/)、
[Nginx 代理缓冲](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering)、
[Vite 环境变量](https://vite.dev/guide/env-and-mode)。
