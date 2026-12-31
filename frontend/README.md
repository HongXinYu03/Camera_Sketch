# `frontend/` — Camera Sketch 交互式前端工作台

基于 **Vue 3 + TypeScript + Vite + Three.js** 的 2D 手绘运镜与 3D 白模轨迹实时联动前端。支持在单张场景图上自由绘制 2D 笔触 $S_{\text{raw}}$、调用 VLM 进行语义分段与代理绑定、联动后端 `<50 ms` 混合优化器，并在 2D 重投影手柄与 3D 白模舞台之间实时同步编辑。

## 目录结构

```text
frontend/
├── index.html                 # 应用入口页面
├── package.json               # 依赖与脚本 (Vue 3, Three.js, Vite 6, Vitest)
├── vite.config.ts             # 开发服务器配置 (5174 端口 + /api/backend, /api/navigator, /api/vlm 代理)
├── .env.example               # VLM API 环境变量模板（复制到 .env.local 后填写）
└── src/
    ├── main.ts                # Vue 应用挂载入口
    ├── App.vue                # 主工作台布局与前后端状态联动
    ├── style.css              # 全局样式
    ├── components/
    │   ├── TopBar.vue         # 顶部场景/模型切换与状态栏
    │   ├── Toolbar.vue        # 左侧绘图、编辑手柄与视图切换工具栏
    │   ├── CanvasStage.vue    # 核心 2D 手绘与遮挡感知重投影画布（支持手柄拖拽/局部重绘）
    │   ├── AssetPanel.vue     # 场景 Proxy 资产与分段信息面板
    │   └── DevPanel.vue       # 调试面板（VLM JSON、优化能量项与参数检查）
    ├── domain/
    │   ├── types.ts           # 核心数据结构定义（笔触、分段、Proxy、轨迹参数）
    │   ├── smooth.ts          # 笔触平滑与重采样
    │   ├── bezier.ts          # 贝塞尔 / 样条几何工具
    │   ├── canonical.ts       # 4+1 运镜原语规范化表示
    │   ├── infer.ts           # 前端几何先验与分段辅助推理
    │   ├── regularize.ts      # 笔触规整与约束投影
    │   ├── composite.ts       # 多段复合轨迹拼接
    │   └── domain.test.ts     # 领域几何与原语单元测试
    └── experiment/
        ├── prototype/         # 早期交互原型实验
        └── whitebox3d/        # Three.js 3D 白模 Proxy 舞台与轨迹实时渲染模块
```

## 环境准备与启动

### 1. 安装依赖

```bash
cd frontend
npm install
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env.local`（已被 `.gitignore` 忽略，不会提交到仓库），填入兼容 OpenAI 格式的 VLM 接口信息：

```bash
cp .env.example .env.local
```

```env
API_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
API_KEY=sk-your-api-key
API_MODELS=qwen-vl-max
```

### 3. 启动前后端联调

前端默认运行在 `http://localhost:5174`，并通过 Vite 代理将 `/api/backend` 与 `/api/navigator` 转发至后端 `http://127.0.0.1:8105`：

```bash
# 终端 1：在仓库根目录启动统一后端 (8105)
./backend/run.sh

# 终端 2：启动前端开发服务 (5174)
cd frontend
npm run dev
```

## 常用命令

```bash
# 启动开发服务器 (端口 5174)
npm run dev

# TypeScript 类型检查 + 生产构建
npm run build

# 运行前端领域逻辑单元测试 (Vitest)
npm test
```
