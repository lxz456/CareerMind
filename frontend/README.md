# CareerMind AI 前端

> Vue 3 + Element Plus + Pinia + vue-router + axios + Vite

## 运行

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

后端保持运行在 `8010` 端口。本地请求统一使用 `/api/v1`，由 Vite 转发至后端。

手机与电脑连接同一 Wi-Fi 时，可这样启动前端：

```bash
npm run dev -- --host 0.0.0.0
```

在手机浏览器打开 `http://电脑的局域网IP:5173`，不要填 `localhost`。若系统询问网络访问权限，允许当前专用网络即可。Vite 配置或 `.env.development` 修改后需要重新启动前端。

界面使用同一套响应式页面：桌面侧边导航、手机底部导航；手机布局在 `767px` 及以下启用。已检查 320～1440px 下的规划、面试、题库、历史记录、报告与账户页面。浏览器自动化使用模拟接口，不代表真实手机设备或模型效果评测。

## 目录

```
src/
├── main.js            # 入口：挂载 app + Element Plus + Pinia
├── App.vue
├── router/index.js    # 路由 + 登录守卫
├── stores/user.js     # 登录态（token + 用户信息）
├── styles/            # 主题变量、组件样式与手机适配
├── api/               # 后端接口封装（统一走 index.js 拦截器）
│   ├── index.js       # axios 实例：baseURL 读取 VITE_API_BASE_URL、自动附 token、401 跳登录
│   ├── auth.js  user.js  resume.js
│   ├── interview.js  workflow.js  knowledge.js
├── components/
│   ├── Layout.vue      # 桌面侧边导航 / 手机底部导航
│   ├── BrandMark.vue  PageHeading.vue
│   ├── PlanTimeline.vue  SkillGapChart.vue  InterviewResult.vue
└── views/
    ├── Login.vue  Home.vue
    ├── Planning.vue          # 路径A：上传简历 → AI 分析（轮询进度）→ 结果
    ├── Interview.vue  InterviewSession.vue  InterviewResult.vue   # 路径B
    ├── PersonalQuestionBank.vue # 个人收藏题、搜索、参考答案
    ├── Profile.vue           # 历史记录（面试历史 / 职业规划历史）
    └── PersonalProfile.vue   # 个人资料查看与编辑
```

## 说明

- API 地址由 `VITE_API_BASE_URL` 控制；本地 `frontend/.env.development` 默认为 `/api/v1`，通过 Vite 代理访问 `http://127.0.0.1:8010`。
- `.env.development` 是本机配置且不会提交；新增环境时可复制 `.env.example`。生产环境未配置该变量时使用同域 `/api/v1`，并由网关反向代理。
- 浏览器访问 `http://localhost:5173` 或 `http://127.0.0.1:5173` 均可（后端 CORS 已放行）。
- 后端流程详见 [架构与状态恢复](../docs/ARCHITECTURE.md)，接口可在运行后访问 `http://localhost:8010/docs`。
