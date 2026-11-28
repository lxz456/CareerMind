# 验证记录与复现

## 2026-11-28 本地检查

| 检查 | 结果 | 内容 |
| --- | --- | --- |
| 后端自动化 | 143 项通过 | 首次启动、规则、图推进、API、持久化、权限、检索与错误处理等 |
| 前端生产构建 | 通过 | Vue/Vite 生产构建；仍有主包体积大于 500 kB 的提醒 |
| 本轮展示截图 | 16 个桌面／移动页面场景，22 张截图 | 使用当前构建与合成 API 数据，无未捕获页面异常 |
| 真实模型流程 | 完成 | 合成内容，隔离临时数据库；出题、评分、一次追问、报告、收藏参考答案与历史读取 |

浏览器演示数据用于验证界面和交互；模型评分质量通过后续人工标注集单独评估。

本轮还将拟发布源码复制到独立目录，不带本机 `.env`、运行数据库和模型权重，再执行后端测试，143 项全部通过。

## 自动化覆盖

| 范围 | 主要覆盖 | 测试入口 |
| --- | --- | --- |
| 面试策略 | 1–2 / 3–6 / 7–10 档位、均分边界、固定与自适应、低分换考点 | `test_interview_policy.py`、`test_interview_modes.py` |
| 关联追问 | 回答原文锚点、重复问题、未确认技术与版本、改写后复核 | `test_interview_followup.py` |
| 题目与收藏 | 分类、中文与单题检查、显式收藏、用户隔离、私有参考答案 | `test_interview_types.py`、`test_interview_favorites.py`、`test_question_answers.py` |
| 岗位与规划 | 招聘类型、原始链接保留、企业去重、技能覆盖统一口径 | `test_jobradar_integration.py`、`test_career_planning_jobs.py`、`test_planning_consistency.py` |
| 搜索与运行时 | 关键词快速路径、有界语义召回、降级、预加载与 CPU INT8 回退 | `test_knowledge_search.py`、`test_search_runtime.py` |
| 首次运行 | 全新目录自动创建 SQLite 父目录，业务表可用 | `test_first_start.py` |
| 传输与模型格式 | SSE 心跳、旧题重复提交、报告提交事务、JSON 输出模式 | `test_miniprogram.py`、`test_llm_json_mode.py` |

完整文件列表以 [`backend/tests`](../backend/tests) 为准，部分测试会使用多组参数子场景。

## 运行检查

Windows：

```powershell
Set-Location backend
& .\venv\Scripts\python.exe -m unittest discover -s tests -q
& .\venv\Scripts\python.exe -m compileall -q app
```

Linux（已激活虚拟环境）：

```bash
cd backend
python -m unittest discover -s tests -q
python -m compileall -q app
```

前端：

```bash
cd frontend
npm ci
npm run build
```

测试只使用临时库、合成样本和受控的外部能力替身。不要将真实用户数据库作为测试库。

## 重现界面截图

截图脚本 [`scripts/capture_showcase.cjs`](../scripts/capture_showcase.cjs) 在浏览器中打开真实生产前端，拦截 API 并提供合成数据。示例人物、企业、岗位和来源链接都用于演示。

先完成前端构建并运行预览：

```bash
cd frontend
npm run build
npm run preview -- --host 127.0.0.1 --port 4186
```

在另一个临时目录安装 Playwright，然后从仓库根目录调用脚本，第二个参数传入该目录下的 Playwright 模块路径：

```bash
# 在自行选择的临时目录中
npm install playwright
npx playwright install chromium

# 在 CareerMind 仓库根目录中
node scripts/capture_showcase.cjs /absolute/path/to/node_modules/playwright
```

Windows 也可以将环境变量 `SHOWCASE_BROWSER` 设为 `msedge`，使用已安装的 Edge。脚本默认输出到 `docs/assets/screenshots/`，并记录页面尺寸与浏览器异常。展示页使用 1440 × 1000 和 390 × 844 两组视口。

## 评分和检索的效果评测

流程验收关注是否按规则正确推进；下一阶段效果评测将固定输入样本、标注标准和留出集：

1. 为不同质量的回答标注低／中／高档与具体依据。
2. 将模型结果与人工标注对照，记录高估、低估、依据不足或追问偏题等原因。
3. 修改提示词或策略后使用留出样本复测，记录版本、成本和延迟。
4. 检索使用固定查询与相关性标注，分别比较召回、排序质量与耗时。
