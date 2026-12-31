# SIGGRAPH '27 — 项目全局记忆库（Project Memory Hub）

> **硬性目录约定**：
> - **`/Users/heric/workspace/git_project/siggraph27/agent/`（本目录）**：本项目的**唯一项目记忆存储目录**。后续所有项目决策、进度记录、实验日志、交接上下文、前端规范与踩坑记忆**一律存档于此**。
> - **`/Users/heric/workspace/git_project/siggraph27/Camera_Trajectory/agent/`**：**仅存放给系统内部 VLM 模型运行时读取的内容**（`prompts/`、`skills/`），**严禁存放项目记忆或协作文档**。

---

## 1. 工作区目录结构总览

```text
siggraph27/
├── agent/                          # 【项目记忆库】全局记忆、架构决策、开发规范、服务器交接文档
│   ├── MEMORY.md                   #   本文件：项目主记忆与决策日志
│   ├── Camera_Trajectory_context.md#   前端工程上下文与禁止回退项
│   ├── Agent.md                    #   前端交互与动效心智模型设计规范
│   ├── qwen-vl-handoff.md          #   千问 VL 服务器接口交接说明
│   ├── qwen-prompt-handoff.md      #   千问 VL 动态 prompt 字段交接说明
│   └── surveyor-experiment-handoff.md # Surveyor Agent 端到端服务器实验交接说明
├── Camera_motion/                  # 【理论与评测库】理论支柱 + 实战规则 + 论文库 + 建模与分类论证
│   ├── README.md
│   ├── 01_gibson_ecological_affordance.md
│   ├── 02_christie_camera_control_and_composition.md
│   ├── 03_kinematic_pacing_and_perceptual_dynamics.md
│   ├── 04_vlm_system_prompt_and_blender_schema.md
│   ├── 05_sketch_hci_and_mixed_initiative.md
│   ├── 06_cinematic_shot_taxonomy_and_rules_reference.md
│   ├── 07_cinematic_artistry_and_directorial_aesthetics.md
│   ├── 08_evaluation_survey_and_metrics.md
│   ├── 09_literature_experimental_designs.md
│   ├── 10_camera_trajectory_modeling_survey.md
│   ├── 11_motion_taxonomy_and_theoretical_foundations.md
│   ├── 12_cinematic_pacing_and_rhythm_framework.md
│   ├── 13_surveyor_spatial_affordance_and_scene_grounding.md
│   ├── 14_navigator_proxy_lifting_and_joint_optimization.md
│   ├── figures/                    #   原创 SVG 原理图 + 论文原图高清精裁
│   └── papers/                     #   47 篇顶会 PDF（6 大主题子目录）+ README.md 速查索引 + sync_to_gdrive.py 增量同步脚本
└── Camera_Trajectory/              # 【前端系统 + 论文草稿 + 运行时模型资产】
    ├── agent/                      #   仅放系统 VLM 模型资产（非记忆！）
    │   ├── prompts/                #     系统提示词（由 src/domain/infer.ts 读取）
    │   └── skills/                 #     标准 Skill 目录
    │       └── camera_control_skill/
    │           ├── SKILL.md        #       主入口：两阶段路由 + 子技能注册表
    │           ├── motion/         #       镜头运动修辞子技能 (hero_orbit / aperture_reveal / foreground_parallax)
    │           ├── optical/        #       隐式光学变焦子技能 (implicit_zoom，可插拔消融)
    │           └── styles/         #       导演风格子技能 (directorial_styles)
    ├── paper/                      #   SIGGRAPH 学术化框架、摘要、Related Work 与方法论
    └── src/                        #   Vue 3 + TypeScript + Vite 前端代码
```

---

## 2. 项目核心定位与论文主线（2026-12-18 确立）

- **目标会议**：SIGGRAPH '27
- **项目核心定位**：**把 AI 变成运镜艺术家（From Geometric Stroke to Cinematic Artistry / Virtual DoP）**。
- **核心洞见**：
  - 现代 VLM 已经能够把单张 2D 图上的手绘笔触的**空间几何形态**推断得大差不差，但仅按几何直译得到的 3D 轨迹只是机械匀速的“无人机/监控漫游”。
  - 真正有价值的是在不篡改用户 2D 笔触拓扑的前提下，利用 2D 投影留下的**隐藏电影自由度（高度与仰俯、前景视差、框式构图、焦段、视觉驻留降速、穿孔光流减速、段间呼吸节奏对比）**完成**导演级艺术升维**。
- **核心架构（2026-12-23 确立三 Agent 工作流）**：
  - **`Surveyor Agent`（测绘师）**：调 SAM 等视觉分割工具分析单图场景，识别所有可交互对象 Proxy ID、Gibson 生态可供性原型（独立体 / 孔洞 / 表面 / 通道）与场景氛围。
  - **`Navigator Agent`（领航师）**：结合 Proxy 标注（SoM）与用户 2D 手绘笔触，完成切段并输出结构化 JSON，负责第 1 个场——**空间路径场 `P`**（含前端 `Redrawn Stroke ↔ User Edit` 人机闭环）。
  - **`Director Agent`（导演）**：拿到确认后的空间路径骨架，动态挂载模块化电影美学与节奏 Skills，专门负责后 3 个场——**朝向与视线 `o`、运动学速度 `v`、连续光学 `f`**，最后编译为 Blender 7 参数 `(p(t), q(t), f(t))`。
  - *（后续可扩展轻量级 `Critic / Verifier Agent` 做物理穿模/遮挡/角速度诊断反馈闭环。）*
- **下游验证平台**：单图生成的 3D 场景导入 **Blender** 渲染，用无头模式脚本批量渲染对比视频并直接计算 3D 轨迹/运动学/视线遮挡/碰撞等量化指标。

---

## 3. 关键环境与约束备忘

- **VLM 推理服务**：原公网端口 `5503` 已因服务器统一管理回收；现通过容器 SSH 端口 **`50042`**（`~/.ssh/config` 中 `Host SSCI-server-cloud-hxy`）做 SSH 端口转发（`ssh -N -L 5503:127.0.0.1:5503 SSCI-server-cloud-hxy` 或 VS Code Ports 转发），Mac 侧统一访问 `http://127.0.0.1:5503/v1/infer`（支持 `image`、`overlay`、`points` 与单次覆盖 `prompt` 字段，详见 [qwen-prompt-handoff.md](./qwen-prompt-handoff.md) 与 [surveyor-experiment-handoff.md](./surveyor-experiment-handoff.md)）。
- **前端工程**：Vue 3 + TypeScript + Vite（端口 `5174`），详细代码状态与**严禁自行加回的历史功能**见 [Camera_Trajectory_context.md](./Camera_Trajectory_context.md)。
- **本机环境**：Mac 已安装 **Blender 5.3.1**（`/Applications/Blender.app/Contents/MacOS/Blender`），可在无头命令行模式下运行 `bpy` 脚本与渲染。
- **实验场景**：`experiments/scenes/scene.blend`（来自用户桌面 `scene.blend`，场景名 `Les Lanternes • Gouache`，共 320 个对象、290 个 Mesh，含 `Camera` 20mm 与 `Vue générale` 46mm 两个机位，默认 Cycles 1920×1080 @ 24fps），结构元数据已导出至 `experiments/scenes/scene_info.json`。
- **Google Workspace 云端资产（账号 `xinyu.eric.hong@gmail.com`）**：
  - **论文库云端同步目录**：`SIGGRAPH27_Camera_Motion_Papers`（ID: `1aTNwpPCukpGbXbZyLu1KFlNHf5yCHg-i`，URL: `https://drive.google.com/drive/folders/1aTNwpPCukpGbXbZyLu1KFlNHf5yCHg-i`）。**长期约定：以后每次更新本地 `Camera_motion/papers/`（增删 PDF 或改 `README.md`）后，须运行 `python3 Camera_motion/papers/sync_to_gdrive.py` 自动增量同步至云盘**。
  - **导师诊断汇报 Google Slides（20 页）**：`Content-Aware Sketch：相机运镜理论、建模与实验设计诊断汇报`（ID: `1-GaGAFKq08GlP58pTasfFk5tDTxDB2ip7x14rQ512E4`，URL: `https://docs.google.com/presentation/d/1-GaGAFKq08GlP58pTasfFk5tDTxDB2ip7x14rQ512E4/edit`）。
  - **整合 PDF 报告（56 页）**：`Camera_Motion_Theory_and_Experiments_Report.pdf`（ID: `1tt8KLQxcO1--jRqGAIM7xl0VH6-2N1qg`）。
- **核心设计硬约束（严禁回退）**：
  - **`Orbit` 合法朝向**：`Orbit` **不强绑定 `Aim`**，合法配对为 **`['Aim', 'Forward']`**（仅排除 `Lock`），全仓代码、Prompt、Skill 与文档/配图须保持一致。
  - **`Roll = 0°` 定位**：仅作为稳重镜头的**默认先验**，不得写死在中间层表征中，须保留显式横滚角 $\rho$ 以支持荷兰角或动态压弯。

---

## 4. 记忆更新日志

- **2026-12-18**：
  - 确立论文三层→五支柱完整理论体系（Gibson 生态可供性 + Christie 虚拟摄影与构图 + 2/3 & 3D 1/6 幂律运动学节奏 + Sketch HCI 混合主动闭环 + 导演级艺术升维美学），归档于 `Camera_motion/`。
  - 确立“模块化美学 Skill 增强型 VLM 导演”架构，在 `Camera_Trajectory/agent/skills/` 设计首批 5 份可插拔 Skill 文件。
  - 确立四层量化评测协议（规划层、Blender 3D 轨迹与 $\text{FD}_{\text{CLaTr}}$ 层、DOVER/VBench/光流视频层、人类 2AFC/NASA-TLX 研究），归档于 `Camera_motion/08_evaluation_survey_and_metrics.md`。
  - 在 `Camera_Trajectory/paper/` 撰写学术化定位、中英文摘要、Related Work 与方法论数学表述。
  - 完成目录治理：将原 `Camera_Trajectory/agent/` 中的 4 份项目记忆/交接文档迁移至本目录 `siggraph27/agent/`，保留 `Camera_Trajectory/agent/` 仅存放运行时模型资产（`prompts/`、`skills/`）。
- **2026-12-19**：
  - 完成 **Route 1（水果车环绕 → 广场大弧穿双树巡航 → 中央路灯 3D 螺旋上升）** 美学 Skill 版（`skill_hero_orbit` + `skill_foreground_parallax` + `style_contemplative`）在 `scene.blend`（`Les Lanternes • Gouache`）中的复现与完整 720p HD 视频渲染：`experiments/outputs/route1_skill/route1_skill_directorial.mp4`（576 帧 / 24s @ 24fps），对应工程文件 `scene_route1_skill.blend` 与指标 `metrics.json`（总长 71.79m，速度对比 PCI=2.51，Roll 误差 2e-6°）。
  - 确立**隐式光学变焦设计决策（Implicit Optical Zoom）**：不强迫用户在 2D 画布上手动控制焦距，而是将 `Zoom In / Zoom Out` 作为隐藏在笔触意图中的 Latent Optical DoF 由独立美学 Skill 自动触发；保留原有全部 Skill 文件不变，新增 `Camera_Trajectory/agent/skills/skill_implicit_zoom.md`（支持 `focalStartMm → focalEndMm` 与 `zoomIntent` 输出，方便后续做消融对比）。
  - 完成 **Route 1 + `skill_implicit_zoom` 分段版**视频渲染：`experiments/outputs/route1_skill_zoom/route1_skill_zoom.mp4`（576 帧 / 24s / 720p），并完成**零硬编码帧号的连续焦距场版**视频渲染：`experiments/outputs/route1_continuous_zoom/route1_continuous_zoom.mp4`（由曲率 $\kappa(s)$、目标距离 $d(s)$ 与弧长权重 $w_m(s)$ 自动连续驱动 $f(s) \to f(t)$，均焦 `33.5 → 26.3 → 33.1mm`，平均变焦速率 `1.46 mm/s`）。
  - 搭建实验效果对比展示网页 `experiments/showcase/index.html` + `data.js`（支持三视频帧级同步播放、实时焦距 HUD、可点击 576 帧焦距对比曲线、同帧快跳、3D 轨迹俯瞰图与 Tier-2 指标表，后续新增 Route 2/3 直接追加 `data.js` 即可自动展示）。
  - 完成 **Route 2 – Route 9 × 3 组实验（V1 无 Zoom / V2 分段强对比 Zoom / V3 连续场强对比 Zoom）共 24 份 `.blend` + 24 条 MP4 视频 + 8 张 3D 轨迹全局俯瞰图**的批量编译与渲染（按路径长度自适应分配 12s–15s 时长，960×540 Cycles 8 samples 降噪），现 `experiments/showcase/index.html` 已上线 **全部 9 条路线共 27 条对照视频**。
  - 完成早期基线（`reference_and_video`，仅轨迹控制无视角控制）的像素级顺序对齐并归档至 `experiments/outputs/baseline_traj_only/`（映射：`route1←00, route2←01, route3←02, route4←03, route5←04, route6←08, route7←07, route8←05, route9←06`，详见 `alignment_map.json`），同时已作为 `V0 · Baseline` 接入 `experiments/showcase/index.html`（现支持 4 路 2×2 / 4 列按进度比例同步对比，共 36 条视频）。
  - 完成 `Camera_Trajectory/agent/skills/` 标准 Skill 规范重构（`camera_control_skill/SKILL.md` + `motion/` + `optical/{implicit_zoom,implicit_zoom_continuous}.md` + `styles/`），并将 `experiments/showcase/` 打包为 100% 自包含离线展示包（392MB，含全部 36 条视频、9 张 3D 俯瞰图、9 张 2D 输入草图，默认 4 列并排对比）。
  - Firebase Hosting 部署预备完成：`firebase-tools` 已登录 `xinyu.eric.hong@gmail.com`，GCP 项目 `siggraph27-camera-showcase` 已建好，`experiments/showcase/{firebase.json,.firebaserc}` 已配置完毕；下次只需在 Firebase Console 勾选一次条款后执行 `npx firebase-tools deploy --only hosting` 即可上线 `https://siggraph27-camera-showcase.web.app`。
- **2026-12-26**：
  - 完成严格控制变量的 **6 组完整消融实验矩阵（9 条路线 × 6 变体 = 54 条同轨视频）**：在完全相同的 3D 空间轨迹 $P(s)$ 与帧数时长下，补齐渲染全部 27 条新基线视频——`B0`（同轨纯轨迹 · 固定朝向 Lock · 匀速）、`B1'`（无分段语义 · 全局 Forward + 纯几何 3D 幂律）、`B1`（有分段语义 Aim/Forward · 硬切换 · 匀速），替换掉了原来轨迹不一致的旧 `V0`。
  - 全部 54 条视频已同步归集至自包含目录 `experiments/showcase/assets/videos/`，`experiments/showcase/index.html` 与 `data.js` 已升级为默认 `3×2` 六路帧级同步对比（附 6 行完整 Tier-2 量化消融指标表）。
- **2026-12-27**：
  - 按严格双盲隔离标准重做 `B0 / B1' / B1` 三组原生基线实验：将共享 3D 路径物理拆分为 3 份独立输入（`experiments/blind_inputs/input_{b0,b1p,b1}.json`），并启动 **3 个完全独立、互不知晓、零上下文的子 Agent**（禁止读取 `Camera_motion/`、`camera_control_skill/`、`MEMORY.md` 及历史脚本）分别生成各自的 9 份 `.blend`（共 27 份，位于 `experiments/outputs/native_baselines/`，脚本为 `blind_agent_{b0,b1p,b1}.py`）。
  - 全部 27 条原生子 Agent 基线视频已渲染完毕并全量替换同步至自包含目录 `experiments/showcase/assets/videos/` 与 `experiments/showcase/data.js`（`index.html` 同步显示全部 6 路真实实时焦距 HUD 与 Tier-2 指标）。
- **2026-12-20 ~ 2026-12-21**：
  - 核验 **Christie, Olivier & Normand (CGF 2008)** 原文 PDF，将 `02_christie_camera_control_and_composition.md` 及论文定位修正为原文严谨的**两大主干（Sec. 4 交互式 vs Sec. 5 自动/声明式）× 七子类 + Fig. 11（Discrete↔Continuous × Constraint Solving↔Optimization）**，明确本项目核心归属为 **Sec. 5 自动与声明式控制，瞄准 Fig. 11 右上象限（更连续、更可优化）**，并以 2D 草图降低声明式输入门槛。
  - 新增 `09_literature_experimental_designs.md`（逐篇拆解 Galvane '18 / Joubert '16 / E.T. '24 / GenDoP '25 / Director3D '24 / FilmFlow '26 / Zhou '26 / SketchPlan '25 真实实验设计与 User Study 问卷）与 `10_camera_trajectory_modeling_survey.md`（9 大轨迹建模方式与 4 大 Related Work 阵营）。
  - 为 `01–10` 全部理论文档补齐高清原图精裁与原创 SVG 原理图，生成 56 页整合 PDF 报告并上传 Google Drive，同时制作完成 **20 页导师诊断汇报 Google Slides**（含演讲备注）。
- **2026-12-22**：
  - **中间层架构重大演进（更新至 `10_camera_trajectory_modeling_survey.md`、`diagram_10b` 及 PPT 第 12 页）**：
    - 反思纯全局弧长连续场 $s \in [0, L]$ 在用户局部编辑笔触时的全局漂移痛点，精读 **Christie '02 (*Hypertubes*)**、**Joubert '15 (*HORUS*)**、**Galvane '15 (*Camera-on-Rails*)**、**Burtnyk '02 (*StyleCam*)** 四篇可编辑中间层论文（均已逐篇配精裁原图拆解）；
    - 确立 **「四层解耦 × 分段可编辑中间层」** 可行架构：`第 1 层 2D 笔触刻度锚定（1D Stroke-Tick SoM）+ 曲率拐点吸附 + 分段三次 Bézier 重绘` → `第 2 层 分段可编辑语义原语序列 M = [S_1(u_1), J_{1,2}, ..., S_K(u_K)]（段内局部进度 u_k ∈ [0,1]，四维稀疏手柄，局部编辑零漂移）` → `第 3 层 2D→3D 射线锚定语义升维 + 分块连续优化` → `第 4 层 Blender 确定性编译 7 参数`。
  - **运镜分类理论支撑归档**：新建 `11_motion_taxonomy_and_theoretical_foundations.md`，收录 **9 篇本地核心对标论文（全部配精裁原图：CameraBench Fig. 3、Christie '02 Fig. 3、PSL Fig. 1 & Fig. 14 AND-OR 树、E.T. Fig. 3、FilmFlow Table 1、GenDoP Fig. R3、Jankowski '15 Fig. 1、Bonatti '20 Fig. 13、Christianson '96 Fig. 4）** + 四大跨学科支柱，完整论证 `6 Position × 3 Orientation` 分类完备性。
  - **全仓统一 `Orbit` 朝向规则**：全仓同步修复 `Orbit` 合法朝向为 `['Aim', 'Forward']`（覆盖 `canonical.ts`、`infer.ts`、`Qwen_system_prompt.md`、`drawable.md`、`02_`、`11_` 及 `diagram_02_composition_and_action_space.svg`）。
  - **运镜节奏系统框架归档**：新建 `12_cinematic_pacing_and_rhythm_framework.md`，将分散在 `03_`/`06_`/`07_` 及 5 篇节奏论文（Argelaguet '10、Roberts '16、Galvane '15、Joubert '15、Zhou '26）中的内容系统整合成「四层运镜节奏理论框架」（Micro-Kinematics → Perceptual Envelope → Expressive Pacing → Macro-Rhythm）与统一节奏参数词典（暂未直接改动 Skill，待理论确认后再注入）。
  - **论文库治理与 Google 云盘增量同步**：将 `Camera_motion/papers/` 全部 **44 篇 PDF** 重组为 6 个主题子目录并建立速查索引 `papers/README.md`，编写增量同步脚本 `sync_to_gdrive.py` 并完成全量同步至 Google Drive。
- **2026-12-23**：
  - 确立三 Agent 命名与工作流：**`Surveyor Agent` → `Navigator Agent` → `Director Agent`**，并新建学术版 Figma 系统总览图（`https://www.figma.com/design/6T0hYNOphAMXb8krbY0nL0`），嵌入 *Les Lanternes* Demo 与全场景 SAM 代理图、分段可编辑重绘线、Director 三场波形及 User-in-the-Loop 交互图标。
  - 新建并定稿 `13_surveyor_spatial_affordance_and_scene_grounding.md` 与 `papers/06_scene_graphs_and_spatial_affordance/`（共 **10 篇**，含 3 篇经典先驱 Hoiem SIGGRAPH '05 / Gupta CVPR '11 / Grabner CVPR '11 + 7 篇 2024 顶会，本地总计 **47 篇** 全部同步云盘并配精裁原图）；确立 **「VLM 语义推理生成初始 $\mathcal{G}_{\text{scene}}^{\text{sem}}$（Camera Workspace 四维公理：视角模式 + 4 类视角不变空间拓扑边 $\mathcal{E}$ + 节点一对多 Gibson/Lynch 几何原型 → 一对多运镜可供性槽位）→ 定向 Prompted SAM 像素级分割与确定性几何手柄回填」** 的 Semantic-First 架构（不在 Surveyor 的 VLM 阶段喂原始深度图/遮挡图），并完成 `qwen4-max` vs `glm-5.4` 与 SAM3 `/predict` vs `/predict_text` 的 4 场景端到端对照实验（`experiments/surveyor_eval/`）。
- **2026-12-24**：
  - 定稿 **`Director Agent` 三阶段工作流架构**并更新至 `12_cinematic_pacing_and_rhythm_framework.md`：`Stage 1 视觉基调与导演风格锚定（读 Surveyor 氛围 + Skill 路由）` → `Stage 2 离散分段导演编排与物理感知定标（读 Navigator JSON，前置按段绑定叙事弧线与 2/3 幂律 / 光流过孔减速 / ASC 7s / 前景遮挡）` → `Stage 3 离散到连续三场编译（确定性合成连续视线场 o、速度场 v、光学场 f）`。
- **2026-12-28**：
  - 新建 **`14_navigator_proxy_lifting_and_joint_optimization.md`**，深度融合 `Sketch2Flight` 第 6–7 节技术内核，将 `Navigator Agent` 正式建模为**「交互条件化 5 类 3D 局部物体坐标系 $\mathcal{P}_k$ + 6 原语低维参数化 $\Theta_k$ + 全局联合能量优化 $E(\Theta)$（重投影/遮挡/净空/过渡段/保真编辑 $E_{\text{preserve}}$）+ 2D 重投影重绘闭环」**，全面补强 SIGGRAPH 图形学技术深度。
