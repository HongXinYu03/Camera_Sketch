# 真实顶会运镜控制论文实验设计逐篇拆解（Paper-by-Paper Reference）

本文档**完全基于已下载到本地 [papers/](./papers) 的 8 篇顶会论文原文**，逐篇提取它们真实做过的实验设置（数据集/测试场景、对比 Baseline、量化指标、消融实验、User Study 人数与问卷维度），供我们直接对标与借鉴。

---

## 一、本地已下载论文 PDF 清单（[Camera_motion/papers/](./papers)）

| 本地 PDF 文件 | 论文标题与发表 | 页数 | 最值得参考的章节 |
| :--- | :--- | :--- | :--- |
| [Galvane_Christie_2018_Directing_Cinematographic_Drones_SIGGRAPH.pdf](./papers/02_sketch_and_interactive_navigation/Galvane_Christie_2018_Directing_Cinematographic_Drones_SIGGRAPH.pdf) | *Directing Cinematographic Drones* (Galvane, Lino, Christie et al., **SIGGRAPH / TOG 2018**) | 17p | **Sec. 6.2 草图运镜**、**Sec. 8.1 12人用户研究**、**Sec. 8.2 专家反馈** |
| [Joubert_2016_Drone_Cinematographer.pdf](./papers/01_cinematography_and_christie/Joubert_2016_Drone_Cinematographer.pdf) | *Towards a Drone Cinematographer: Guiding Quadrotor Cameras using Visual Composition Principles* (Joubert, Hanrahan et al., 2016) | 10p | **Sec. 9 Results**（构图、轴线、安全过渡、Failure Cases） |
| [Ronfard_2015_Prose_Storyboard_Language.pdf](./papers/01_cinematography_and_christie/Ronfard_2015_Prose_Storyboard_Language.pdf) | *The Prose Storyboard Language: A Tool for Annotating and Directing Movies* (Ronfard, Gandhi, Boiron, 2015) | 15p | 形式化镜头文法设计（对标我们的 JSON Schema） |
| [Courant_Christie_2024_ET_Exceptional_Trajectories_ECCV.pdf](./papers/04_generative_and_agentic_camera/Courant_Christie_2024_ET_Exceptional_Trajectories_ECCV.pdf) | *E.T. the Exceptional Trajectories: Text-to-camera-trajectory generation with character awareness* (Courant, Christie et al., **ECCV 2024**) | 23p | **Sec. 4.2 CLaTr 指标**、**Sec. 5 Experiments**（Pure vs Mixed 子集） |
| [Zhang_2025_GenDoP.pdf](./papers/04_generative_and_agentic_camera/Zhang_2025_GenDoP.pdf) | *GenDoP: Auto-regressive Camera Trajectory Generation as a Director of Photography* (Zhang et al., 2025) | 16p | **Sec. 5 Experiments**（**27位专家 AUR 用户研究** + CLaTr 指标 + 消融表） |
| [Li_2024_Director3D_NeurIPS.pdf](./papers/04_generative_and_agentic_camera/Li_2024_Director3D_NeurIPS.pdf) | *Director3D: Real-world Camera Trajectory and 3D Scene Generation from Text* (Li et al., **NeurIPS 2024**) | 19p | **Sec. 5 Experiments**（T3Bench 画质 BRISQUE/NIQE/CLIP-Score） |
| [Wu_2023_DOVER_ICCV.pdf](./papers/05_understanding_and_evaluation/Wu_2023_DOVER_ICCV.pdf) | *Exploring Video Quality Assessment on User Generated Contents from Aesthetic and Technical Perspectives* (**DOVER**, Wu et al., **ICCV 2023**) | 11p | 解耦视频美学分（Aesthetic）与技术画质分（Technical） |
| [Lin_2025_CameraBench.pdf](./papers/05_understanding_and_evaluation/Lin_2025_CameraBench.pdf) | *Towards Understanding Camera Motions in Any Video* (**CameraBench**, Lin et al., 2025) | 37p | 运镜原语分类体系与 VLM 运镜理解评测基准（被 FilmFlow 直接用作 Probe 指标） |
| [Zhou_2026_Unveiling_Value_of_Motion_Camera_Trajectories.pdf](./papers/05_understanding_and_evaluation/Zhou_2026_Unveiling_Value_of_Motion_Camera_Trajectories.pdf) | *Unveiling the Value of Motion for Cinematic Camera Trajectories* (Zhou, Yuan, Sevilla-Lara, 2026) | 25p | **Sec. 5 Experiments**（DIRSPEED 速度-方向表征、FCD / AlignScore / R@1 / 电影属性 Era/Genre/Director Macro-F1） |
| [FilmFlow_2026_Agentic_3D_Virtual_Film_Cinematography.pdf](./papers/04_generative_and_agentic_camera/FilmFlow_2026_Agentic_3D_Virtual_Film_Cinematography.pdf) | *FilmFlow: Agentic System for 3D Virtual Film Cinematography* (2026) | 25p | **Sec. 4 Experiments**（**150 个 Blender 场景 CinemaBench**、VideoReward + DOVER + CameraBench Probe、Zero-shot VLM 对比、Agent 消融） |
| [Seeing_Without_Pixels_2025_Perception_From_Camera_Trajectories.pdf](./papers/05_understanding_and_evaluation/Seeing_Without_Pixels_2025_Perception_From_Camera_Trajectories.pdf) | *Seeing without Pixels: Perception from Camera Trajectories* (Xue, Grauman, Damen, Zisserman, Han, CVPR 2026 / arXiv 2025) | 19p | CamFormer 轨迹-语言对比表征（证明仅靠相机轨迹本身即可承载高层视觉语义） |
| [Norelius_2025_SketchPlan_Diffusion_Drone_Planning_Human_Sketches.pdf](./papers/02_sketch_and_interactive_navigation/Norelius_2025_SketchPlan_Diffusion_Drone_Planning_Human_Sketches.pdf) | *SketchPlan: Diffusion Based Drone Planning From Human Sketches* (Norelius, Feldman, Schwager, 2025) | 9p | **2D 人类草图 → 3DGS 场景 3D 路径规划**（任务完成率、避障成功率、草图意图消融） |

> *注：本地 [papers/](./papers) 现已完整收录 **24 篇**核心顶会 PDF（含此前标注的 Springer 2010 `Argelaguet_Andujar_2010_Automatic_Speed_Graph_SmartGraphics.pdf`，以及 `Lino 2015`、`Gleicher 1992`、`StyleCam 2002`、`HoverCam 2005`、`Mellinger 2011`、`Roberts 2016`、`Jiang 2020`、`CCD 2024`、`MotionCtrl 2024`、`CameraCtrl 2024` 等全部相机建模代表作，完整图解见 [10_camera_trajectory_modeling_survey.md](./10_camera_trajectory_modeling_survey.md)）。*

---

## 二、真实论文实验设计逐篇拆解

### 1. Galvane, Lino & Christie et al. (SIGGRAPH 2018) — *Directing Cinematographic Drones*
> **最贴近我们“交互草图控相机”的 SIGGRAPH 标杆实验范式**（见原文 Sec. 8, pp. 12–14）

- **实验环境**：Unity 5 仿真与真实 30×20m 室内动捕场景（多个静态障碍物配置 + 3D 场景网格）。
- **对比基线（Baseline）**：传统手动双摇杆控制（Manual Piloting） vs. 论文的 **Framing Tool（像平面构图操纵）** vs. **Sketching Tool（草图画线运镜）**。
- **用户研究设计（Sec. 8.1）**：
  - **被试**：**12 名新手用户**（无摄影与无人机操控背景）；演示后每种模式给 **10 分钟练习**。
  - **3 个核心任务**（每项任务分别用手动 M 与工具 T 完成）：
    1. 给定目标构图截图，操控相机匹配该构图；
    2. 角色移动时保持既定构图；
    3. **草图任务**：完成一组经典运镜（`zoom in`, `traveling`, `turn around the actors` 环绕），同时保持镜头朝向角色。
  - **量化问卷（1–5 Likert 量表，6 个固定维度）**：
    `Familiarity`（熟悉度）、`Ease of use`（易用性）、`Fluidity`（运镜流畅度）、`Framing`（构图保持难度）、`Precision`（意图精准度）、`Satisfaction`（结果满意度）+ 口头反馈。
  - **专家反馈（Sec. 8.2）**：另请专业人士试用并收集定性意见。
- **对我们极具价值的原文发现**：
  - 原文 p.13 明确记录了用户对草图模式的痛点：*“in the sketching mode a complaint was that... it is not possible to make modifications on its shape. Users must re-draw a new path.”* —— 这恰好可以直接在我们的论文里引用，用来论证我们 **`Redrawn Stroke → User Edit → Edited Stroke`** 局部编辑闭环的设计动机！

**关键论文截图（草图运镜机制 + 12 人用户研究 6 维对比柱状图）**：

![Galvane 2018 Fig. 9 — 2D 红线草图转 3D 避障运镜轨迹](./figures/galvane2018_fig9_sketch_path.png)

> **截图讲解（Galvane Fig. 9）**：
> - **看什么**：左图 (a) 是用户在俯视图上随手画的红色草图（完全不考虑白色柱子障碍）；中图 (b) 手动调高度；右图 (c) 是系统自动算出来的绿色无碰撞 3D 飞行轨迹（蓝线是起点衔接）。
> - **对我们的启发**：他们只能在俯视 3D 地图上画线、再手动拉高度，而且只能纯几何避障；而我们的系统直接在**单张 2D 原图**上画一笔，靠 **VLM + Gibson 可供性 + 美学 Skill** 自动理解该绕柱子还是穿拱门、自动决定高度和速度，交互门槛低得多。

![Galvane 2018 Fig. 12 — 12 名新手用户在 6 个维度上的 Likert 1-5 对比结果](./figures/galvane2018_fig12_user_study.png)

> **截图讲解（Galvane Fig. 12）**：
> - **看什么**：这是 SIGGRAPH 最标准的 **User Study 箱线图（Box Plot）** 画法。横轴对比 3 种模式：`Controller`（传统手动）、`Sketching`（草图模式）、`Framing`（构图模式）；纵轴是 1–5 分。
> - **核心结论**：虽然用户在 (a) *Familiarity* 上最熟悉传统手柄，但在 (b) 易用性、(c) 运镜流畅度、(e) 精准度、(f) 满意度上，**草图模式全面碾压手动控制**（中位数几乎都在 4–5 分）。
> - **对我们的启发**：我们后期做 Blender 手动 K 帧 vs 纯几何草图 vs 我们系统的 User Study 时，**完全可以直接照搬这 6 个维度和这种箱线图排版**，SIGGRAPH 审稿人一眼就认得且认可。

---

### 2. Joubert & Hanrahan et al. (2016) — *Towards a Drone Cinematographer*
> **经典 SIGGRAPH 风格系统验证范式：多场景定性展示 + 物理精度定量 + 失败案例分析**（见原文 Sec. 9, pp. 8–9）

- **测试场景**：多种真实/编排场景（自拍、两人传球、编排舞蹈、脚本化毕业典礼多机位剪辑）。
- **评估方法**：
  1. **构图与语法验证（定性+帧图展示）**：展示静态构图严格遵守三分法（Rule of Thirds）与动作轴线（Line of Action，人物左右相对位置一致）；展示过渡镜头中人物在屏幕空间的尺寸与位置平滑变化。
  2. **物理/控制精度定量（Table 1）**：对比自研 RTK-GPS 与常规 GPS+IMU（5 次 5 分钟试验，测水平 `CEP95`、高度标准差 `Altitude Std. Dev.`、闭环误差 `Loop Closure` 及悬停漂移）。
  3. **坦诚展示 Failure Cases（Fig. 10）**：专门分析安全约束与构图目标冲突时（如远距离拍特写导致裁切失准）的失败案例。

---

### 3. Courant, Christie et al. (ECCV 2024) — *E.T. the Exceptional Trajectories*
> **现代学习类相机轨迹生成的黄金量化评测基准**（见原文 Sec. 5, pp. 12–15）

- **测试集划分（双子集设计，非常值得学）**：
  1. **Pure subset**：仅含单一基础运镜（如单纯向左平移）；
  2. **Mixed subset**：剔除过多静止镜头后的**复合多段运镜**（专门检验复杂多段轨迹能力，正好对应我们的多段长笔触！）。
- **对比基线**：`CCD`（前序相机控制方法）与 `MDM`（人体运动扩散模型迁移）。
- **两套自动化量化指标（Sec. 5.1）**：
  1. **轨迹分布质量（Trajectory Quality）**：基于对比学习空间 **CLaTr** 计算 **$\text{FD}_{\text{CLaTr}}$**（类似 FID，$\downarrow$）、`Precision`、`Recall`、`Density`、`Coverage`。
  2. **语义-轨迹一致性（Text-Camera Coherence）**：**CLaTr-Score**（类似 CLIP-Score，$\uparrow$）+ 用动作标注器对生成轨迹反推标签计算 **Classifier Precision / Recall / F1**。
- **消融实验**：对比 3 种条件注入架构（In-context / AdaLN / Cross-Attention）+ 绘制 `FD_CLaTr` vs `CLaTr-Score` 的 Pareto 权衡曲线（Fig. 6）。

**关键论文截图（CLaTr 质量-一致性 Pareto 曲线 + 生成 3D 轨迹定性可视化）**：

![E.T. 2024 Fig. 6 — FD_CLaTr 与 CLaTr-Score 权衡曲线](./figures/et2024_fig6_clatr_pareto.png)

> **截图讲解（E.T. Table 2 & Fig. 6）**：
> - **看什么**：左表 Table 2 把评测分成了 **`E.T. pure`（单段简单运镜）** 和 **`E.T. mixed`（复合多段运镜）** 两块，左边测轨迹真实度（`FD_CLaTr` 越低越好），右边测语义一致性（`CLaTr-Score`、`C-F1` 越高越好）；右图 Fig. 6 画的是质量与一致性的权衡曲线，**越靠近右下角越好**。
> - **核心结论**：在复杂的 `mixed` 多段轨迹上，简单基线（CCD）的 `C-F1` 暴跌到 `0.17`，说明**多段复合长镜头才是真正拉开差距的试金石**。
> - **对我们的启发**：我们测美学 Skill 时，也应该把测试集拆成**单段笔触**与**多段复合笔触**（如环绕→广场→穿拱门）分别汇报，复合笔触最能体现我们的优势。

![E.T. 2024 Fig. 7 — 生成的 3D 相机轨迹与场景对应可视化](./figures/et2024_fig7_qualitative.png)

> **截图讲解（E.T. Fig. 7）**：
> - **看什么**：用颜色深浅表示时间先后（越深代表越靠后的帧），把 3D 相机视锥（Frustum）叠加在 3D 场景里，直观展示 (a) 可控性、(b) 多样性、(c) 多段复杂性、(d) 角色感知。
> - **对我们的启发**：我们论文里画 Blender 3D 轨迹可视化图时，也可以采用这种**“渐变色相机视锥序列”**，一眼就能看出相机在环绕段变密（慢速驻留）、在直道段变疏（快速巡航）！

---

### 4. Zhang et al. (2025) — *GenDoP: Auto-regressive Camera Trajectory Generation as a Director of Photography*
> **最新“AI 摄影指导”定位论文的完整评测范式**（见原文 Sec. 5, pp. 6–8）

- **测试集与范式**：从 29K DataDoP 数据集中随机划分 **3,000 条样本**作测试集；分别测试 `Motion Caption`、`Directorial Caption` 和 `RGBD & Text` 三种条件模式。
- **对比基线**：`CCD (Pre-trained)`、`E.T. (Pre-trained)`、`Director3D (Pre-trained)`、`Director3D (DataDoP-trained)`。
- **量化指标（Sec. 5.2）**：复用 **CLaTr** 评测体系 —— `CLaTr-CLIP`（$\uparrow$）、`Classifier F1-Score`（$\uparrow$）、`CLaTr-FID`（$\downarrow$）、`Coverage`（$\uparrow$）。
- **领域专家 User Study（Sec. 5.2, p.7 — 非常规范！）**：
  - **被试**：**27 名领域专家（Domain Experts）**；
  - **任务量**：每个任务随机抽 **10 个样本**，并排评估 **5 个竞争模型**；
  - **评分机制**：采用 **Average User Ranking（AUR，1–5 排名分，越高越好）**，而非容易漂移的绝对打分；
  - **三大评估维度**：
    1. **Alignment**：轨迹与输入意图的吻合度；
    2. **Quality**：平滑度、逻辑连贯性、相邻动作段衔接自然度；
    3. **Complexity**：约束下的运动学丰富度与专业感。
- **消融表（Table 4）**：逐项开关核心模块（Encoder 训练、Canonical Normalization）报告全套 4 个量化指标变化。

**关键论文截图（文本条件对比 + RGBD 多模态对比与消融表）**：

![GenDoP 2025 Fig. 4 — 文本驱动相机轨迹与 Director3D/CCD/E.T. 对比](./figures/gendop2025_fig4_text_comparison.png)

> **截图讲解（GenDoP Fig. 4）**：
> - **看什么**：左侧用**彩色高亮文字**标出多段运镜指令（红→绿→黄），右侧 5 列把 3D 轨迹按**相同颜色分段**并排对比。
> - **核心结论**：其他基线（Director3D / CCD / E.T.）要么轨迹剧烈抖动，要么漏掉某一段动作；GenDoP 轨迹最平滑且与分段颜色一一对应。
> - **对我们的启发**：这种**“文字/草图分段颜色与 3D 轨迹分段颜色一一映射”**的配色画法非常清晰，极适合用来展示我们的 `Segment 1 (Wrapping) → Segment 2 (Follow) → Segment 3 (Piercing)`！

![GenDoP 2025 Fig. 5 & Table 4 — RGBD+Text 场景适配效果与消融实验表](./figures/gendop2025_fig5_rgbd_ablation.png)

> **截图讲解（GenDoP Fig. 5 & Table 4）**：
> - **看什么**：上图 Fig. 5 对比了“只给文本” vs “给 RGBD 图 + 文本”在同一个场景里的区别——加入场景视觉/深度信息后，相机轨迹能精准贴合真实走廊与人物位置，不再盲目漂移；下表 Table 4 是标准消融表，用 `✓ / ×` 逐项去掉模块看 4 个指标掉多少。
> - **对我们的启发**：直接印证我们“Content-Aware（必须结合原图语义与物理可供性）”的必要性；Table 4 的 `✓ / ×` 消融表格版式可直接用于我们的 `w/o Affordance / w/o Composition / w/o Pacing` 消融表。

---

### 5. Li et al. (NeurIPS 2024) — *Director3D*
> **3D 场景 + 轨迹联合渲染结果的图像质量评测范式**（见原文 Sec. 5.3–5.4, pp. 8–9）

- **测试集**：`T3Bench` 中的 `Single-Object-with-Surroundings` 子集。
- **定量指标（Table 1）**：针对渲染视图计算无参考画质指标 `BRISQUE`（$\downarrow$）、`NIQE`（$\downarrow$）与语义对齐 `CLIP-Score`（$\uparrow$）。
- **定性对比（Fig. 7）**：多视角渲染网格图并排对比 4 个基线（GRM / GaussianDreamer / DreamScene / LucidDreamer）。

---

### 6. FilmFlow (2026) — *Agentic System for 3D Virtual Film Cinematography*
> **与我们下游（Blender 3D 渲染 + Agent/VLM 虚拟摄影）最直接对标的最新实验范式！**（见原文 Sec. 4, pp. 6–8）

- **基准场景库（CinemaBench）**：包含 **150 个 Blender 场景**（73 个动态 + 77 个静态），50 个开发场景用于构建 ICL 示例库，**100 个测试场景**（500 个 T2V 任务 + 40 个 V2V 任务）用于正式评测。
- **反自评偏置原则（External Off-the-Shelf Evaluators）**：明确要求评测器与自身 Critic 零共享权重/提示词，采用 **4 个外部客观视频指标**（Table 2，越高越好）：
  1. **VideoReward — Text Alignment**：衡量渲染视频与文本/运镜指令的语义一致度；
  2. **DOVER Composite Score [0–100]**：衡量视频整体美学 + 技术质量；
  3. **VideoReward — Motion Quality**：衡量视频镜头运动本身的质量；
  4. **CameraBench Probe (VQAScore)**：直接调用 **CameraBench (Lin et al.)** 专业运镜模型，评判渲染视频是否真正做出了目标运镜动作！
- **对比基线**：T2V 对比 `LAMP`、`GenDoP`、`CinemaTraj`；V2V 对比 `Zero-shot VLM`、`LingBot-Map`、`VGGT-Ω`。
- **消融实验（Sec. 4.2）**：逐一拿掉 Agent 子模块（如起始机位搜索 `w/o Scout`、并发原子操作、迭代审视 Critic、In-Context 示例库）验证每个模块的增益，再配合 **Sec. 4.3 User Study** 交叉验证。

**关键论文截图（Agentic 3D 摄影架构 + Blender 渲染帧与 GenDoP / Zero-shot VLM 对比）**：

![FilmFlow 2026 Fig. 2 — Agentic 3D 虚拟电影摄影系统架构](./figures/filmflow2026_fig2_system.png)

> **截图讲解（FilmFlow Fig. 2）**：
> - **看什么**：这是 2026 年最新的 **Agentic 3D 虚拟摄影架构**，把任务拆成 4 个分工明确的 Agent：`Interpreter`（理解场景与意图）→ `Scout`（挑选起始机位）→ `Director`（编排并行原子运镜时间轴，如 `Dolly Out + Pedestal Up + Horizon Lock + Screen Position Lock`，并检索 **ICL 示例库**）→ `Shared Critic`（硬约束检查碰撞 + 视觉构图评分 + 时间平滑评估，循环迭代修改）。
> - **对我们的启发**：**这张图和你的“模块化美学 Skill”思路高度共鸣！** 注意它把 `Horizon Lock`（地平线锁定）、`Screen Position Lock`（构图锁定）和 `ICL 检索`（类似我们的 Skill 挂载）做成了显式模块，再配一个 Critic 检查。不同的是，FilmFlow 输入是冗长文字剧本、全自动迭代，而我们用**一笔 2D 草图 + 人机交互微调**解决了纯文字难以精确指定复杂空间路径的痛点。

![FilmFlow 2026 Fig. 3 & 4 — Blender 场景关键时间戳渲染帧与基线对比](./figures/filmflow2026_fig3_4_blender_comparison.png)

> **截图讲解（FilmFlow Fig. 3 & 4）**：
> - **看什么**：这是 **Blender 渲染实验最直观、杀伤力最强的对比图画法**！最左边放输入指令/参考图与 3D 场景总览，右边每一行是一种方法，每一列是**对齐的归一化时间戳（如 0.4s / 2.7s / 5.1s / 7.5s）**渲染出来的相机画面。
> - **核心结论**：基线方法（LAMP / GenDoP / CinemaTraj / Zero-shot VLM）要么一头撞墙只拍到黑乎乎的墙面，要么在后半段把目标主体彻底跟丢出画；而 FilmFlow 始终稳稳框住目标并完成揭示。
> - **对我们的启发**：我们后期在 Blender 里跑完 `Geometric Projection`、`Vanilla VLM`、`Monolithic Prompt`、`Ours (Epic / Contemplative)` 后，**一定要画这种对齐时间戳的 4–5 帧渲染对比图**，审稿人不用看视频就能一眼看出“艺术升维”和“防穿模/稳构图”的巨大差距！

---

### 7. Zhou, Yuan & Sevilla-Lara (2026) — *Unveiling the Value of Motion for Cinematic Camera Trajectories*
> **专门证明“速度与方向（Motion）比单纯静态位姿（Pose）更有电影价值”的最新评测范式**（见原文 Sec. 5, pp. 8–9）

- **对比基线（Table 3）**：对比 `CCD`、`E.T.`、`GenDoP`（分别测官方预训练权重与在 CineScript 上重训版本）。
- **三组量化指标（DIRSPEED 对比空间）**：
  1. **Trajectory Quality**：`F1` ($\uparrow$)、`FCD` ($\downarrow$)、`Coverage` ($\uparrow$)；
  2. **Text–Trajectory Alignment**：`AlignScore` ($\uparrow$)、检索 `R@1` ($\uparrow$)、中位排名 `MedR` ($\downarrow$)；
  3. **Macro Movie Attributes（宏观电影风格属性探针）**：用独立电影划分训练的分类器，测生成轨迹能否保留电影的 **Era（年代）、Genre（类型）、Director（导演风格）** 宏平均 F1！——这为评估我们的 **导演美学风格 Skill** 提供了极佳的量化灵感。

**关键论文截图（Table 3 定量总表 & Fig. 5 复合轨迹对比 + Fig. 7 24 人双盲评测）**：

![Zhou 2026 Table 3 — 定量指标总表（含轨迹质量、语义对齐与电影风格属性）](./figures/zhou2026_table3_quant.png)

> **截图讲解（Zhou 2026 Table 3）**：
> - **看什么**：注意最右侧的 **`Movie Attributes`（Era / Genre / Director）** 三列！这是这篇论文最聪明的地方——它不只是测“路径像不像、对不对”，还专门用分类器去测生成的相机轨迹**能不能被认出属于哪种电影类型/导演风格**。
> - **对我们的启发**：我们做 **导演美学 Style Skill**（如 `Epic` vs `Contemplative` vs `Dynamic`）实验时，完全可以借鉴这种思路，测“同一条草图切换不同风格 Skill 后，外部 VLM/分类器能否高准确率识别出对应的导演风格”。

![Zhou 2026 Fig. 5 — 复合相机轨迹定性对比](./figures/zhou2026_fig5_qualitative.png)

> **截图讲解（Zhou 2026 Fig. 5）**：
> - **看什么**：把“带速度与方向表征（Ours）”与纯位姿基线（GenDoP / E.T. / CCD）在复合运镜（如 `Dolly-in + left truck → forward`）上并排可视化。纯位姿模型经常拐弯僵硬或飘移，而显式建模**速度与方向**后，复合轨迹明显更平滑连贯。

![Zhou 2026 Fig. 7 — 30 段视频、24 名参与者的双盲人类评测柱状图](./figures/zhou2026_fig7_human_eval.png)

> **截图讲解（Zhou 2026 Fig. 7）**：
> - **看什么**：24 名被试在 30 段盲测视频（共 720 次评判）上的结果，同时报告了两个极具说服力的指标：左图 **Selection rate（被选中率，允许多选，Ours 达 70.1%）** 和右图 **Sole-selection rate（唯一最佳选中率，Ours 达 30.1%，是第二名 GenDoP 6.2% 的近 5 倍）**，并用双侧符号检验给出 $p < 10^{-6}$。
> - **对我们的启发**：这种 **“选中率 + 唯一最佳率”双柱状图** 比单纯的 1–5 打分更具冲击力，非常适合作为我们论文 User Study 的主图！

---

### 8. Norelius, Feldman & Schwager (2025) — *SketchPlan* & Xue et al. (2025/CVPR 2026) — *Seeing without Pixels*
- **SketchPlan (2025)**：在 3DGS 场景中用 **2D 人类手绘草图 + FPV 深度图** 生成 3D 无人机路径，核心评测是不同障碍密度（Low / Medium / Unseen High Clutter）下的**无碰撞任务完成率（Success Rate）**与**模块化架构消融**（证明解耦“2D 草图理解”与“3D 路径规划”比端到端强 20%–60%）。
- **Seeing without Pixels (2025)**：通过对比学习训练 `CamFormer`，证明**仅看相机 3D 轨迹本身（不看像素）就能识别场景动作与叙事内容**——从侧面强力佐证了我们论文“相机运动轨迹本身携带高层导演语义与意图”的核心论点。

**关键论文截图（SketchPlan 2D 手绘草图 → 3DGS 场景 3D 轨迹结果）**：

![SketchPlan 2025 Fig. 4 & 5 — 2D 人类草图输入与对应生成的 3D 飞行路径](./figures/sketchplan2025_fig4_5_sketches_to_3d.png)

> **截图讲解（SketchPlan Fig. 4 & 5）**：
> - **看什么**：上图 Fig. 4 展示了“同一张背景图、改变 2D 草图弯曲程度 → 3D 轨迹横向偏移随之响应”；下图 Fig. 5 展示了**“画完全相同的 2D 草图、换不同的场景障碍物 → 生成的 3D 轨迹会自动根据场景避障弯曲”**！
> - **对我们的启发**：Fig. 5 这种**“控制变量法：同一条 2D 草图贴到不同场景图上，展示 Content-Aware 响应差异”**的实验设计极其巧妙！我们可以如法炮制：画一条完全相同的直线，贴在“实心墙”上输出 `Truck`，贴在“拱门”上输出 `Weave + 过孔减速`，审稿人一眼秒懂什么叫 Content-Aware！

![SketchPlan 2025 Table II — 路径距离误差与碰撞率消融实验表](./figures/sketchplan2025_table2_ablation.png)

> **截图讲解（SketchPlan Table II）**：
> - **看什么**：精简硬核的双指标定量消融表——只列 **`PD`（Path Distance 路径误差）** 和 **`Collision Rate`（碰撞率）**，证明把 2D 草图适配（`SketchAdapter`）与 3D 路径规划解耦后，碰撞率从 `27.8%` 骤降到 `10.7%`。
> - **对我们的启发**：验证了“**两阶段解耦架构**（我们是 Stage 1 空间路由 + Stage 2 美学 Skill）比端到端黑盒更稳”的共同规律。

---

## 三、横向总结：我们这篇论文应该如何直接对标这些顶会实验？

从上面 5 篇真实论文可以看出，**SIGGRAPH 交互/虚拟摄影类**（Galvane 2018, Joubert 2016）和 **ECCV/CVPR 生成式轨迹类**（E.T. 2024, GenDoP 2025）的实验各有侧重，而我们的项目横跨二者，最稳妥的做法是**“双轨对齐”**：

1. **直接复用 Galvane (SIGGRAPH 2018) 的交互评测模板**（面向 SIGGRAPH 审稿人）：
   - 招募 **12–20 名用户**，完成 **3 类典型任务**（单主体环绕、穿拱门/障碍、多段复合长镜头），对比 **传统 Blender 手动 K 帧** vs **纯几何草图** vs **我们的系统**；
   - 直接采用 Galvane 的 **6 维 1–5 Likert 量表**（Familiarity / Ease of Use / Fluidity / Framing / Precision / Satisfaction）+ 补充“可编辑性”评估（回应 Galvane 原文痛点）。
2. **直接复用 GenDoP (2025) + E.T. (2024) 的专家排名与轨迹量化模板**（面向视觉/生成审稿人）：
   - **专家盲测 AUR（1–5 排名）**：邀请影视/动画/图形学背景评审，按 GenDoP 的三大维度（**Alignment / Quality / Complexity & Artistry**）对 `Geometric Projection`、`Vanilla VLM`、`Monolithic Prompt`、`Ours (Modular Skills)` 做盲测排序；
   - **自动化指标**：
     - 轨迹分布对齐：直接借用 E.T. 开源的 **CLaTr** 计算 $\text{FD}_{\text{CLaTr}}$ 与 `Classifier F1`（分 Pure 单段 vs Mixed 复合多段两组报告）；
     - 渲染视频美学：用本地已下载的 **DOVER** 开源模型跑 `DOVER-Aesthetic`；
     - 几何物理与运动学安全：碰撞率、出画率、遮挡率、Jerk/Snap、3D 幂律拟合度 $R^2$ 与 7 秒法则合规率。
