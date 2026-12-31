# 运镜原语分类体系的理论依据与文献支撑（Taxonomy Justification）

> **本文档目的**：专门回答 SIGGRAPH / CHI 审稿人一定会问的核心问题——**“你们把运镜拆成这 6 种位移原语（`Truck / Pedestal / Dolly / Orbit / Path Follow / Weave`）× 3 种朝向模式（`Forward / Aim / Lock`），是不是拍脑袋凑的？背后的理论与文献依据是什么？”**
>
> 对应前端代码实现见：[Camera_Trajectory/src/domain/canonical.ts](../Camera_Trajectory/src/domain/canonical.ts) 与 [types.ts](../Camera_Trajectory/src/domain/types.ts)。

---

## 一、本项目的运镜分类全景（`6 Position × 3 Orientation`）

我们在系统中将任意单图自由笔触运镜解耦为**两个正交维度**，并通过合法配对约束（`LEGAL_ORIENTATIONS`）过滤反直觉组合：

| 维度 | 分组 | 具体原语 | 物理/视觉直觉 | 合法配对朝向（`LEGAL_ORIENTATIONS`） |
| :--- | :--- | :--- | :--- | :--- |
| **空间位移<br>(`PositionType`)** | **`linear`<br>三轴正交平动** | **`Truck`** | 左右水平横移（相机局部 $X$ 轴） | `Lock`, `Aim` |
| | | **`Pedestal`** | 上下垂直升降（相机局部 $Y$/世界 $Z$ 轴） | `Lock`, `Aim` |
| | | **`Dolly`** | 前后纵深推拉（沿镜头光轴） | `Forward`, `Aim`, `Lock` |
| | **`radial`<br>主体径向环绕** | **`Orbit`** | 围绕单个目标主体的圆弧/螺旋环绕 | `Forward`, `Aim` |
| | **`organic`<br>场景拓扑耦合** | **`Path Follow`** | 贴合道路、广场、走廊等场景通道的自由跟随 | `Forward`, `Aim`, `Lock` |
| | | **`Weave`** | 在树干、柱列、拱门等多障碍物间穿插绕行（S 形） | `Forward`, `Lock`, `Aim` |
| **镜头朝向<br>(`OrientationType`)** | **三大参考系** | **`Forward`** | 沿轨迹切线朝前看（主观探索 / 穿行） | — |
| | | **`Aim`** | 持续锁定某个 3D 语义主体（Look-at） | — |
| | | **`Lock`** | 保持初始世界朝向恒定不变（平行滑轨 / 视差扫视） | — |

---

## 二、支撑本分类体系的 9 篇本地核心对标论文（全部配原图）

我们本地 [papers/](./papers/README.md) 现已完整收录 **9 篇直接定义或实证分析相机运镜分类原语**的顶会工作（均配原文精裁图解），共同构成我们 `6 Position × 3 Orientation` 分类体系的完整文献谱系：

### 1. Lin et al. (2025) — *CameraBench: Towards Understanding Camera Motions in Any Video*
- **本地 PDF**：[Lin_2025_CameraBench.pdf](./papers/05_understanding_and_evaluation/Lin_2025_CameraBench.pdf)（Sec. 4, pp. 4–6）
- **核心依据**：由计算机视觉研究者与**拥有 10 年以上经验的中美专业电影摄影师联合制定**的现代运镜原语分类标准。

![CameraBench (2025) Fig. 3 — 与专业摄影师联合制定的运镜原语与三大参考系分类总览](./figures/camerabench2025_fig3_taxonomy.png)

> **看图理解（CameraBench Fig. 3）**：
> - **顶部「Reference Frames of Motion」**：明确指出人类理解运镜依赖三大参考系——**`Camera`（相机系）、`Ground`（地面/世界系）、`Object`（物体系）**，直接支撑我们朝向维度的 `Forward / Lock / Aim` 三分法！
> - **中左「Translation」**：精确定义为 **`Dolly`（前后）、`Pedestal`（上下）、`Truck`（左右）**——与我们 `linear` 组的三个原语**一字不差完全重合**；
> - **底部「Object-Centric Movements」**：核心正是 **`Arcing / Orbiting`（CW/CCW 环绕）** 与各类 **Tracking / Follow（跟随）**，直接支撑我们的 `Orbit` 与 `Path Follow`。

---

### 2. Christie, Languénou & Granvilliers (CP 2002) — *Modeling Camera Control with Constrained Hypertubes*
- **本地 PDF**：[Christie_2002_Constrained_Hypertubes_CP.pdf](./papers/01_cinematography_and_christie/Christie_2002_Constrained_Hypertubes_CP.pdf)（Sec. 3.1, pp. 621–623）
- **核心依据**：经典虚拟摄影中首次将复杂长镜头形式化为**基本电影运动原语序列（Hypertubes）**：`Traveling`（直线推进/横移）、`Panoramic`（摇镜）、`Zoom`（变焦）、`Arcing`（绕主体环绕）。

![Christie et al. (CP 2002) Fig. 3 — 经典电影摄影基本运动原语](./figures/christie2002_fig3_elementary_movements.png)

> **对我们的支撑与增量**：Christie '02 奠定了“**用有限个电影原语串联复杂轨迹**”的范式，但其原语只面向开阔场景的刚体滑轨（对应我们的 `linear` + `radial`）；我们面向单图复杂 3D 场景漫游，在其基础上自然扩充了**场景拓扑耦合组 `organic`（`Path Follow` + `Weave`）**。

---

### 3. Ronfard, Gandhi & Boiron (2015) — *The Prose Storyboard Language (PSL)*
- **本地 PDF**：[Ronfard_2015_Prose_Storyboard_Language.pdf](./papers/01_cinematography_and_christie/Ronfard_2015_Prose_Storyboard_Language.pdf)
- **核心依据**：基于电影语法（Arijon 1976, Katz 1991）提出形式化分镜语言，证明**“相机空间移动”与“主体构图/朝向追踪”必须作为独立正交属性书写**，而不是把每一种组合都硬编码成新名词（否则会产生组合爆炸）。

![Ronfard 2015 Fig. 1 — PSL 形式化分镜文法将复杂长镜头拆解为正交的运动与构图属性](./figures/ronfard2015_fig1_psl_complex_shot.png)

![Ronfard 2015 Fig. 14 — PSL 电影语法完整 AND-OR 决策树](./figures/ronfard2015_fig14_and_or_grammar.png)

> **看图理解（PSL Fig. 14）**：整套电影语法被组织成一棵 `AND-OR` 决策树——红字 `AND` 表示必须并列组合的正交属性（如 `Composition` = 俯仰角 `Angle` × 主体 `Figure` 的景别/主体/朝向/屏幕位置），红字 `OR` 表示互斥枚举选项；镜头演进 `Development` 严格分为 **`Continuation`（`CameraWith`：`Pan / Dolly / Crane` 维持原构图跟拍）** 与 **`Recomposition`（`CameraTo`：`Hold / Zoom / Pan / Dolly / Crane` 主动重构图）**，直接呼应我们 `Aim`（锁定构图）与 `Forward / Lock`（主动探索/扫视）的设计逻辑。

---

### 4. Courant, Christie et al. (ECCV 2024) — *E.T. the Exceptional Trajectories*
- **本地 PDF**：[Courant_Christie_2024_ET_Exceptional_Trajectories_ECCV.pdf](./papers/04_generative_and_agentic_camera/Courant_Christie_2024_ET_Exceptional_Trajectories_ECCV.pdf)（Sec. 3, pp. 7–9）
- **核心依据**：在构建大规模电影轨迹标注集时，明确将相机连续轨迹切分为**纯基础运动段（Pure Motion Tags）**：除静止外，基础平移严格沿 **3 个正交自由度（lateral 左右 `Truck`、vertical 上下 `Pedestal`、depth 前后 `Dolly`）**划分，再通过多段拼接构成复杂混合轨迹（Mixed Trajectories）。

![E.T. (ECCV 2024) Fig. 3 — 将连续电影相机轨迹切分为分段基础运镜标签（truck right → push-in）](./figures/et2024_fig3_motion_tagging.png)

> **看图理解（E.T. Fig. 3）**：中间的 `Motion tagging` 模块直接把一段连续 3D 相机轨迹拆成离散的语义分段——`Frames 0-95: truck right`（绿段）+ `Frames 96-124: push-in`（橙段），再分别对齐角色朝向与语义描述，这正是我们「多段自由笔触 → 分段基础运镜标签」的直接现代对标。

---

### 5. FilmFlow (2026) — *Agentic System for 3D Virtual Film Cinematography*
- **本地 PDF**：[FilmFlow_2026_Agentic_3D_Virtual_Film_Cinematography.pdf](./papers/04_generative_and_agentic_camera/FilmFlow_2026_Agentic_3D_Virtual_Film_Cinematography.pdf)（Sec. 3.1, Table 1, p. 5）
- **核心依据**：目前最新的 Blender 3D 虚拟电影摄影 Agent 系统，**几乎一模一样地采用了 `Position` × `Orientation` × `Framing` 的正交原子操作分解**！

![FilmFlow (2026) Table 1 — 22 个原子相机操作按 Position / Orientation / Framing 正交划分](./figures/filmflow2026_table1_atomic_operations.png)

> **看图理解（FilmFlow Table 1）**：
> - **`Position` 行**：明确列出 `Dolly In / Out`、`Truck`、`Pedestal Up / Down`、`Orbit`、`Path Follow`——与我们前端 6 类位移原语的 **5 类完全同名重合**！
> - **`Orientation` 行**：明确拆分出 `Aim Follow`、`Screen Position Lock`、`Horizon Lock`、`Roll`——与我们 `OrientationType`（`Aim / Lock / Forward`）+ 独立横滚角的设计高度一致；
> - **我们的差异化补充**：FilmFlow 面向文本剧本生成，没有单图草图交互入口，也没有专门针对多障碍穿插的 **`Weave`** 原语；我们补充了 `Weave` 以响应单图场景中的柱列/树林/拱门可供性。

---

### 6. Zhang et al. (2025) — *GenDoP: Auto-regressive Camera Trajectory Generation as a Director of Photography*
- **本地 PDF**：[Zhang_2025_GenDoP.pdf](./papers/04_generative_and_agentic_camera/Zhang_2025_GenDoP.pdf)（Appendix B, Fig. R3, p. 12）
- **核心依据（反面实证：为什么不能直接枚举 6-DoF 运动标签！）**：GenDoP 在构建 DataDoP 电影数据集时，把相机的三轴平移（`left/right/up/down/forward/backward`）与三轴旋转（`pan/tilt/roll`）直接两两组合做 Motion Tagging，结果产生了**超过 100 种稀疏的长尾组合标签**。

![GenDoP (2025) Fig. R3 — 原始平移×旋转直接组合导致超过百种长尾标签](./figures/gendop2025_figR3_tag_distribution.png)

> **看图理解（GenDoP Fig. R3）**：如果直接用低层 6-DoF 方向组合去建分类体系，标签空间立刻发生组合爆炸（上百个细碎类别），既不适合 VLM 做零样本选择题，也不适合人类在前端编辑。这从反面强力证明了：**把位移收束为 6 个高层电影原语、朝向收束为 3 个参考系模式（共 14 个合法组合），是兼顾表达力与人机可控性的最优紧凑空间。**

---

### 7. Jankowski & Hachet (CGF 2015) — *Advances in Interaction with 3D Environments*
- **本地 PDF**：[Jankowski_Hachet_2015_Advances_3D_Interaction_CGF.pdf](./papers/02_sketch_and_interactive_navigation/Jankowski_Hachet_2015_Advances_3D_Interaction_CGF.pdf)（39p 权威综述，Sec. 2, p. 3）
- **核心依据**：3D 交互领域权威综述，将 3D 相机基础操作归结为 **Rotate（绕主体环视 `Orbit`）/ Pan（平面横移 `Truck/Pedestal`）/ Dolly（沿光轴推拉）** 三大核心动作，并将 3D 导航任务系统划分为 `Exploration`（探索）、`Search`（搜寻）与 `Inspection`（端详）。

![Jankowski & Hachet (CGF 2015) Fig. 1 — 几乎所有 3D 建模与交互环境通用的三大基础相机运动（Rotate / Pan / Dolly）](./figures/jankowski2015_fig1_primary_movements.png)

> **看图理解（Jankowski & Hachet Fig. 1）**：左图 `(a) Rotate` 对应我们 `radial` 组的 **`Orbit`**；中图 `(b) Pan`（在 3D 软件语境中指沿相机 $x,y$ 平面平移）对应 **`Truck / Pedestal`**；右图 `(c) Dolly` 对应 **`Dolly`**。

---

### 8. Bonatti et al. (JFR 2020) — *Autonomous Aerial Cinematography in Unstructured Environments with Learned Artistic Decision-Making*
- **本地 PDF**：[Bonatti_2020_Autonomous_Aerial_Cinematography_JFR.pdf](./papers/02_sketch_and_interactive_navigation/Bonatti_2020_Autonomous_Aerial_Cinematography_JFR.pdf)（CMU 团队，Sec. 7.3, Fig. 13, p. 20）
- **核心依据**：面向真实复杂障碍环境的自主电影无人机规划，将艺术镜头参数形式化为 **景别尺度 $\rho$ + 相对方位角 $\psi_{\text{rel}}$（环绕/侧拍/前后跟拍）+ 俯仰角 $\theta_{\text{rel}}$**，并结合非结构化场景避障规划，直接支撑我们在复杂障碍场景下引入 `Weave` 与 `Orbit`。

![Bonatti et al. (JFR 2020) Fig. 13 — 自主电影摄影的三大艺术镜头参数：景别尺度、水平相对方位角与俯仰角](./figures/bonatti2020_fig13_shot_parameters.png)

> **看图理解（Bonatti Fig. 13）**：把电影运镜的艺术目标清晰拆成 `(a)` 景别距离（决定环绕/推进半径）、`(b)` 水平相对方位角（决定 `Orbit` / 侧跟 / 前后跟）、`(c)` 俯仰机位角（高机位 / 低机位），非常适合作为我们后续 3D 优化的艺术代价项参考。

---

### 9. Christianson, He, Cohen & Salesin (AAAI 1996) — *Declarative Camera Control for Automatic Cinematography*
- **本地 PDF**：[Christianson_He_Cohen_Salesin_1996_Declarative_Camera_Control_AAAI.pdf](./papers/01_cinematography_and_christie/Christianson_He_Cohen_Salesin_1996_Declarative_Camera_Control_AAAI.pdf)（Sec. DCCL, Fig. 4, p. 4；与 SIGGRAPH '96 *The Virtual Cinematographer* 同源姊妹篇）
- **核心依据**：提出声明式相机控制语言（DCCL）与有限电影镜头原语（Film Idioms），奠定了“用有限个高层摄影片段（Fragments）串联表达复杂电影运镜”的开山范式。

![Christianson et al. (AAAI 1996) Fig. 4 — DCCL 定义的 5 类经典声明式相机运动片段](./figures/christianson1996_fig4_dccl_fragments.png)

> **看图理解（Christianson 1996 Fig. 4）**：早在 1996 年就用 5 种离散片段（`Static`、`Go-by`、`Panning`、`Tracking`、`POV`）把相机运动抽象成声明式积木——其中 `Tracking`（平行跟拍）与 `POV`（主观视角）正对应我们的 `Path Follow / Truck` 与 `Forward` 朝向。

---

## 三、四大跨学科理论支柱（可直接写进论文 Method 的论证逻辑）

如果只引用上面 4 篇论文还不够，把以下 **4 个跨学科支柱**串起来，审稿人几乎无法质疑你这套分类的完备性与合理性：

### 支柱 ①：经典电影摄影实践（Cinematography Grammar）
- **文献**：Arijon (1976) *Grammar of the Film Language*、Katz (1991) *Film Directing Shot by Shot*、CameraBench (2025)。
- **论证点**：`Dolly / Truck / Pedestal` 是真实片场摄影机轨道/摇臂（Dolly / Crane）的三轴基础动作，`Orbit` 是经典的环绕揭示镜头（Arc Shot），术语完全对齐真实摄影师工作流，不存在自造概念。

### 支柱 ②：微分几何与参考系完备性（Kinematic & Frame Completeness）
- **位移三组为什么不重不漏？**
  1. **`linear`（`Truck / Pedestal / Dolly`）**：张成相机局部三维欧氏空间 $\mathbb{R}^3$ 的**三个正交平移基向量**，完备覆盖所有无障碍直线平动；
  2. **`radial`（`Orbit`）**：对应围绕**单点语义中心**的极坐标/柱坐标旋转群 $SO(2)$（含螺旋升降），完备覆盖所有单主体环视；
  3. **`organic`（`Path Follow` / `Weave`）**：对应受场景几何与障碍物拓扑约束的自由曲线——`Path Follow` 是**沿 1D/2D 场景通道流形（道路/地面/走廊）的贴合跟随**，`Weave` 是**在多障碍物之间穿插绕行的同伦避障运动（Slalom）**。
- **朝向三种为什么完备？**
  在 3D 刚体运动中，决定镜头朝向的参考系天然只有三种：
  1. **`Forward`（轨迹切线系 / Frenet Frame）**：顺路径前进方向看；
  2. **`Aim`（物体中心系 / Object-Centric Frame）**：锁定目标 3D 主体；
  3. **`Lock`（世界固定系 / World-Fixed Frame）**：朝向恒定不变。
  > 这三种参考系在数学上构成完整划分，且与 **CameraBench (2025) Fig. 3** 提出的三大参考系高度呼应。

### 支柱 ③：Gibson 生态可供性理论（Ecological Affordance）
- **文献**：James J. Gibson (1979) *The Ecological Approach to Visual Perception*、Warren & Whang (1987)（详见 [01_gibson_ecological_affordance.md](./01_gibson_ecological_affordance.md)）。
- **论证点**：解释**为什么单图笔触运镜不能只靠电影滑轨，而必须引入 `Path Follow` 和 `Weave`**：
  - 看到**独立凸起物体**（雕塑、水果车、路灯）→ 激发环视可供性 → **`Orbit`**；
  - 看到**开阔地面/街道/走廊** → 激发通道通行可供性 → **`Path Follow`**；
  - 看到**成排立柱/树干/门洞障碍群** → 激发绕障穿插可供性 → **`Weave`**；
  - 看到**建筑立面/纵深街道/高度落差** → 激发轴向扫视可供性 → **`Truck / Pedestal / Dolly`**。
  > 这也直接赋予了前端数据结构中 `objectMorphology` 与 `affordancePrior` 字段扎实的认知心理学依据。

### 支柱 ④：HCI 3D 相机导航任务分类学（3D UI Navigation Taxonomy）
- **文献**：Bowman et al. *3D User Interfaces*、Khan et al. (I3D 2005, [HoverCam](./papers/02_sketch_and_interactive_navigation/Khan_2005_HoverCam_I3D.pdf))、Burtnyk et al. (UIST 2002, [StyleCam](./papers/02_sketch_and_interactive_navigation/Burtnyk_2002_StyleCam_UIST.pdf))。
- **论证点**：HCI 将人类在 3D 场景中的相机控制意图归纳为三类核心任务，与我们的合法配对表（`LEGAL_ORIENTATIONS`）一一对应：
  1. **Inspection（主体端详）** → `Orbit + Aim`（绕主体多角度观察细节）；
  2. **Exploration / Wayfinding（空间探索穿行）** → `Path Follow / Weave + Forward` 以及 **`Orbit + Forward`**（沿环绕或螺旋切线朝前看，环视周边空间全景）；
  3. **Staging / Parallax Reveal（构图调度与视差揭示）** → `Truck / Pedestal / Dolly + Lock / Aim`。

---

## 四、直接可用的论文 Method 论证模板（中英对照）

> **中文汇报 / 论文初稿话术**：
> 受经典电影摄影文法（Arijon '76、Christie '02、CameraBench '25）、生态可供性理论（Gibson '79）与 HCI 3D 导航分类学（Bowman、HoverCam '05）共同启发，我们将单图笔触运镜解耦为正交的 **6 类空间位移原语**（正交平动 `linear` × 主体径向 `radial` × 场景耦合 `organic`）与 **3 类参考系完备的朝向模式**（切线系 `Forward` × 物体系 `Aim` × 世界系 `Lock`）。相较于仅考虑刚体滑轨的传统原语体系（如 Hypertubes '02），我们引入的场景耦合原语（`Path Follow` 与 `Weave`）使自由手绘笔触能够直接响应单图场景的通道与障碍物可供性。

> **English Paper Snippet (Ready for SIGGRAPH Method Section)**:
> *Grounded in classical cinematography grammar (Arijon 1976; Christie et al. 2002; Lin et al. 2025), ecological affordance theory (Gibson 1979), and 3D navigation taxonomies (Khan et al. 2005), we factorize freehand sketch-driven camera motions into two orthogonal axes: **6 spatial displacement primitives** spanning camera-axis translations (`Truck`, `Pedestal`, `Dolly`), object-centric radial motion (`Orbit`), and scene-coupled organic paths (`Path Follow`, `Weave`); and **3 reference-frame-complete orientation modes** (`Forward` in the path-tangent frame, `Aim` in the object-centric frame, and `Lock` in the world-fixed frame).*
