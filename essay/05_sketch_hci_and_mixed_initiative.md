# 支柱四：草图交互、心智模型与人机混合主动协同（Sketch-Based Camera HCI & Mixed-Initiative Co-Creation）

你工作流图的右半部分（`JSON → system Redrawn Stroke → Satisfy / No satisfy → User Edit → Edited Stroke → Blender Scene`）不是附属的 UI 工程，而是 **SIGGRAPH / CHI 非常看重的交互系统贡献**。本章整理这一交互闭环背后的核心 HCI 与图形学理论支撑。

---

## 1. 草图驱动与交互式 3D 相机导航的经典理论谱系（按时间脉络 + 图文一一对应）

| 序号 | 代表论文 | 核心交互思想 | 对应配图 |
| :--- | :--- | :--- | :--- |
| **1.1** | **Gleicher & Witkin (SIGGRAPH 1992)**<br>*Through-the-Lens Camera Control* | 直接在 2D 像平面拖拽/固定画面特征点，反求 3D 相机运动 | 文字说明（无配图） |
| **1.2** | **Igarashi et al. (1998)**<br>*Path Drawing for 3D Walkthrough* | 首次在 2D 画面上直接画一条草图路径，投影到 3D 地面漫游 | 文字说明（无配图） |
| **1.3** | **Burtnyk et al. (UIST 2002 / SIGGRAPH 2006)**<br>*StyleCam* & *ShowMotion* | 用创作者预定义的 2D 相机约束曲面（Camera Surfaces）+ 电影节奏控制引导漫游 | **下方图 1.3**（`stylecam2002_fig2_camera_surfaces.png`） |
| **1.4** | **Khan et al. (I3D 2005)**<br>*HoverCam* | 自动贴合 3D 物体表面等距巡游，并在拐角处平滑转向 | **下方图 1.4**（`hovercam2005_fig1_proximal_path.png`） |
| **1.5** | **Galvane, Lino & Christie (SIGGRAPH 2018)**<br>*Directing Cinematographic Drones*（草图模式） | 用户在俯视图画 2D 红色草图 + 手调高度，系统生成绿色无碰撞 3D 航线 | **下方图 1.5**（`galvane2018_fig9_sketch_path.png`） |
| **1.6** | **Norelius, Feldman & Schwager (2025)**<br>*SketchPlan* | 在 3DGS 第一视角图上画 2D 草图，结合深度图用扩散模型规划 3D 避障路径 | **下方图 1.6**（`sketchplan2025_fig4_5_sketches_to_3d.png`） |

---

### 1.1 Gleicher & Witkin (SIGGRAPH 1992) — *Through-the-Lens Camera Control*
- **核心思路**：确立了“**在结果画面（2D 像平面）里直接操作，而不是在抽象 3D 视口里调关键帧曲线**”的交互鼻祖范式——用户拖动画面的特征点，后台微分求解器反推 3D 相机位移。
- **与我们系统的差异**：它只支持拖拽几何特征点，不懂场景语义；我们用一笔自由草图 + VLM 语义推理完成了从“几何拖拽”到“内容感知运镜”的跨越。

### 1.2 Igarashi, Kadobayashi, Mase & Tanaka (1998) — *Path Drawing for 3D Walkthrough*
- **核心思路**：**2D 草图控 3D 漫游的开创性工作**——用户在 3D 渲染画面的 2D 视口上画一条线，系统把它直接投影到 3D 地面上，相机就沿着这条地面线往前走。
- **与我们系统的差异**：它基于纯几何的“贴地假设”，画在墙上、柱子上、拱门上都没法理解“环绕”或“穿行”；我们引入 **Gibson 生态可供性 + VLM**，让 2D 笔触真正具备空间语义消歧能力。

### 1.3 Burtnyk et al. (UIST 2002) — *StyleCam* & (SIGGRAPH 2006) — *ShowMotion*

![图 1.3 · 对应论文：Burtnyk et al. (UIST 2002) StyleCam Fig. 2 — 围绕物体的 2D 相机约束曲面](./figures/stylecam2002_fig2_camera_surfaces.png)

> **图 1.3 对应论文讲解（StyleCam, UIST 2002）**：
> - **图里看什么**：创作者提前在 3D 汽车周围铺好了一块块平滑的 **2D 相机约束曲面（Camera Surfaces）**，并绑定了电影式速度节奏；普通用户只能在这些曲面上滑动，因此怎么滑都不会穿模、永远好看。后来的 *ShowMotion* (2006) 进一步把离散静态视角升级成了小段电影运镜（Motion Shots）的平滑拼接。
> - **与我们系统的差异**：StyleCam 需要专家**提前手工制作相机曲面**，每换一个场景都得重做；而我们用**一笔草图 + VLM 自动分段与美学 Skill**，免去了繁琐的曲面预制。

### 1.4 Khan et al. (I3D 2005) — *HoverCam: Proximal 3D Object Inspection*

![图 1.4 · 对应论文：Khan et al. (I3D 2005) HoverCam Fig. 1 — 自动等距贴面巡游与拐角平滑转向轨迹](./figures/hovercam2005_fig1_proximal_path.png)

> **图 1.4 对应论文讲解（HoverCam, I3D 2005）**：
> - **图里看什么**：展示相机紧贴着复杂 3D 物体表面自动巡游——遇到平面保持恒定法向距离，遇到拐角自动画光滑弧线绕过去，始终让镜头正对着物体表面。
> - **与我们系统的差异**：HoverCam 是纯几何的“贴面观察工具”，没有高层电影叙事、构图法则与节奏对比；我们借鉴了它的**安全法向净空思想**，但通过 VLM 赋予了不同段落丰富的导演美学。

### 1.5 Galvane, Lino & Christie (SIGGRAPH 2018) — *Directing Cinematographic Drones*（Sketching Mode）

![图 1.5 · 对应论文：Galvane et al. (SIGGRAPH 2018) Fig. 9 — 2D 红色草图 + 手调高度 → 绿色无碰撞 3D 路径](./figures/galvane2018_fig9_sketch_path.png)

> **图 1.5 对应论文讲解（Galvane et al., SIGGRAPH 2018）**：
> - **图里看什么**：(a) 用户在 3D 俯视地图上画红色草图；(b) 手动拉高路径高度；(c) 系统自动绕开白色柱子算出绿色无碰撞 3D 路径。
> - **与我们系统的差异**：他们需要在完整 3D 俯视图上画线并手调高度，且用户研究中明确抱怨**“画完不能局部修改形状，只能重画”**；而我们直接在**单张 2D 原图**上画线，由 VLM 自动推断高度、构图与速度，并在前端提供 `Redrawn Stroke → User Edit` 局部纠偏闭环。

### 1.6 Norelius, Feldman & Schwager (2025) — *SketchPlan*

![图 1.6 · 对应论文：Norelius et al. (2025) SketchPlan Fig. 4 & 5 — 2D 人类草图输入与 3DGS 场景避障 3D 路径](./figures/sketchplan2025_fig4_5_sketches_to_3d.png)

> **图 1.6 对应论文讲解（SketchPlan, 2025）**：
> - **图里看什么**：最新的“2D 人类草图 → 3D 路径”工作。上图展示草图越弯、3D 路径偏移越大；下图展示**画完全相同的 2D 草图、换不同场景障碍物，系统会自动弯曲避障**。
> - **与我们系统的差异**：SketchPlan 面向的是**无人机避障导航**（只关心“不撞墙、飞过去”），完全不涉及电影构图、凝视朝向、焦段语义与运镜节奏；我们则面向**电影级虚拟摄影**，把粗糙草图升维成具有导演美学的长镜头。

---

## 2. 为什么需要“重绘反馈 + 局部编辑”闭环？（核心 HCI 理论）

![草图交互心智模型与 Mixed-Initiative 人机协同闭环](./figures/diagram_05_mixed_initiative_loop.svg)

> **图解**：一笔 2D 草图跨越了传统 3D 关键帧的**执行鸿沟**；AI 主动完成 80% 的分段/可供性/美学推理后，通过 `Redrawn Stroke` 把内部意图外显到原图上，跨越了黑盒 AI 的**评估鸿沟**；而底部红色反馈环（`No Satisfy → 局部编辑`）直接解决了 Galvane (SIGGRAPH 2018) 用户研究中“草图不能局部修改、只能重画”的痛点。

### 2.1 心智模型与执行/评估鸿沟（Mental Models & Gulfs of Execution / Evaluation）
- **Donald Norman (1988)**, *The Design of Everyday Things*：
  - **执行鸿沟（Gulf of Execution）**：传统 3D 软件（如 Blender）要求用户在三个正交视图里手调 Bezier 控制点、Graph Editor F-Curve 和 Track-To 约束，与人类脑海中“绕着雕像转一圈再穿过那个拱门”的直觉心智模型割裂极大。→ **一笔 2D 手绘草图**极大跨越了执行鸿沟。
  - **评估鸿沟（Gulf of Evaluation）**：如果 VLM 直接把草图塞进 Blender 渲染，用户不知道模型有没有误解自己的意图（比如把拱门穿行误判成了平移），试错成本极高。→ 系统先在原图上渲染 **`Redrawn Stroke`（可视化分段边界、交互标签、凝视锚点）**，把 VLM 的内部推理结果“外化”到用户熟悉的 2D 画面上，让用户一眼判断是否 `Satisfy`，跨越评估鸿沟。

### 2.2 混合主动人机协同（Mixed-Initiative User Interfaces）
- **Eric Horvitz (CHI 1999)**, *"Principles of Mixed-Initiative User Interfaces"*：
  - 当 AI 面对存在歧义的用户输入（如 2D 粗略草图）时，最佳范式既不是“全自动黑盒”，也不是“全手动微调”，而是**混合主动（Mixed-Initiative）**：
    1. **AI 主动承担 80% 繁重推理**：自动切分长笔触、匹配场景代理、推断运镜类型、构图与节奏；
    2. **不确定性外显与低成本纠偏**：允许用户在 `No satisfy` 时，通过**直接操纵（Direct Manipulation, Shneiderman 1983）**修改笔触形状、调整分段节点或微调运镜意图，而不必推倒重来；
    3. **人机最终确认门控（Human-in-the-Loop Gate）**：只有用户明确 `Satisfy` 后才触发昂贵的 3D 轨迹生成与 Blender 渲染。

### 2.3 双向草图语义保真（Stroke-Intent Fidelity）
- **草图平滑与保形原则**：用户手绘存在高频手抖（Hand Tremor），需要平滑去噪（如前端的曲率自适应贝塞尔拟合），但**绝不能擅自把用户画的自由曲线暴力替换成生硬的标准圆弧或直线**（这会违背用户对笔触走势的掌控感与心智预期，与 [Agent.md](../Camera_Trajectory/agent/Agent.md) 的交互规范完全一致）。
- 只有当系统忠实保留用户笔触的拓扑与意图，同时用清晰的视觉隐喻（分段标记、锚点、速度提示）反馈语义理解时，才能建立高信任度的人机协同体验。
