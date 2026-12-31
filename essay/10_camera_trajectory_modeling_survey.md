# 图解相机轨迹建模：9 种主流参数化方式与 SIGGRAPH Related Work 全景梳理

> **「相机轨迹建模」**：
> 同样是“让相机绕水果车转一圈再飞过广场”，你在电脑里**用哪几个数字来描述这段运动**，就叫轨迹建模（Parameterization）。本文档已补齐图形学、机器人学与视觉生成领域的 **全部 9 种经典与前沿建模方式**，并按 **SIGGRAPH Related Work 的 4 大阵营**组织。

---

## 一、论文常用的 9 种相机建模方式

![九大主流相机轨迹建模方式一图看懂](./figures/diagram_10a_nine_paradigms_visual.svg)

1. **几何与物理优化**：原始 7-DoF（MotionCtrl / Director3D）、多项式样条与 Minimum-Snap（Mellinger 2011 / Roberts & Hanrahan 2016）
2. **构图与约束流形**：像平面逆向约束（Gleicher 1992）、相机轨道与曲面（StyleCam 2002 / HoverCam 2005 / Camera-on-Rails 2015）、Toric Space（Lino 2015 / Galvane 2018）
3. **数据驱动学习**：相对增量 6-DoF（E.T. 2024 / CCD 2024 / GenDoP 2025）、DIRSPEED 动力学（Zhou 2026）、Plücker 像素射线（CameraCtrl 2024）
4. **声明式与 Agentic 摄影**：PSL（Ronfard 2015）、CameraBench（Lin 2025）、SketchPlan（2025）、FilmFlow（2026）→ **自然引出本文的 Skill 增强 + 四场解耦弧长表征**。

下面用**最通俗的大白话 + 论文原图**，把这 9 种方式逐个讲清楚（所有原文 PDF 均已归档在 [Camera_motion/papers/](./papers)）：

---

### 1. 原始 7 参数 / 外参矩阵（记账本模式）
- **用人话说**：每一帧直接记下 7 个绝对数字——相机在世界里的位置 `(x, y, z)`、三个旋转角 `(rx, ry, rz)`、以及镜头焦距 `f`。
- **代表论文**：[Wang_2024_MotionCtrl_SIGGRAPH.pdf](./papers/04_generative_and_agentic_camera/Wang_2024_MotionCtrl_SIGGRAPH.pdf)（把 3×4 外参矩阵摊平成 12 个数喂给视频生成模型）、[Li_2024_Director3D_NeurIPS.pdf](./papers/04_generative_and_agentic_camera/Li_2024_Director3D_NeurIPS.pdf)。

![MotionCtrl (SIGGRAPH 2024) Fig. 2 — 将 12D 相机外参矩阵序列注入视频扩散模型](./figures/motionctrl2024_fig2_framework.png)
- **优缺点**：
  - ✅ **优点**：Blender / Unity / 3DGS 全都原生认这 7 个数，是最通用的“机器语言”。
  - ❌ **缺点**：7 个数死死绑在一起，VLM 根本算不准，而且稍微避个障挪一下位置，主体就偏出画面了。

---

### 2. Toric Space 圆环构图空间（“以主体为中心”模式）
- **用人话说**：别管相机在世界坐标的 `(x, y, z)` 是多少，直接围着主体（比如中央路灯）套一个虚拟圆环，只需要说：**“离路灯 3 米远、在它右前方 45°、把它稳稳放在画面三分线上、而且镜头绝不歪头（Roll = 0°）”**，系统自动反算出相机坐标。
- **代表论文**：[Lino_Christie_2015_Toric_Space_SIGGRAPH.pdf](./papers/01_cinematography_and_christie/Lino_Christie_2015_Toric_Space_SIGGRAPH.pdf)（SIGGRAPH 2015 原版）、[Galvane_Christie_2018_Directing_Cinematographic_Drones_SIGGRAPH.pdf](./papers/02_sketch_and_interactive_navigation/Galvane_Christie_2018_Directing_Cinematographic_Drones_SIGGRAPH.pdf)。

![Galvane 2018 Fig. 3 — Toric Space 主体构图圆环流形原图](./figures/galvane2018_fig3_toric_space.png)
> **看图理解**：两个红蓝目标之间天然撑起一个类似“甜甜圈/圆环面”的合法机位区域，相机只要在这个曲面上滑动，就能严格保证目标始终留在你想要的屏幕构图位置里。

- **优缺点**：
  - ✅ **优点**：拍独立主体环绕（水果车、路灯）构图稳如泰山，天然 `Roll = 0°` 不晕。
  - ❌ **缺点**：**没有明确中心主体就抓瞎**——比如我们 Route 2 穿街巷、Route 9 冲天看屋顶，压根没有单一环绕中心，纯 Toric 坐标系会直接失效。

---

### 3. 相对增量 6-DoF（“一步一步挪”模式）
- **用人话说**：不记绝对坐标，而是把第 1 帧当成原点 `(0, 0, 0)`，之后每一帧只记**“比上一帧往前挪了 5 厘米、往左转了 1 度”**（$(\Delta \mathbf{p}_t, \Delta R_t)$）。
- **代表论文**：[Courant_Christie_2024_ET_Exceptional_Trajectories_ECCV.pdf](./papers/04_generative_and_agentic_camera/Courant_Christie_2024_ET_Exceptional_Trajectories_ECCV.pdf)、[Jiang_Christie_2024_CCD_Camera_Diffusion.pdf](./papers/04_generative_and_agentic_camera/Jiang_Christie_2024_CCD_Camera_Diffusion.pdf)、[Zhang_2025_GenDoP.pdf](./papers/04_generative_and_agentic_camera/Zhang_2025_GenDoP.pdf)。

![CCD (EG/CGF 2024) Fig. 2 — 角色中心规范坐标系下的相机扩散生成管线](./figures/ccd2024_fig2_pipeline.png)
- **优缺点**：
  - ✅ **优点**：数值范围小、分布集中，**非常适合拿几万条电影轨迹去训练 Diffusion / Transformer 神经网络**，也是 CLaTr 评测的标准输入。
  - ❌ **缺点**：完全是给神经网络训练用的黑盒格式，人看不懂、没法局部修改，而且连着积分几十秒容易越走越偏（漂移）甚至穿墙。

---

### 4. DIRSPEED 方向-速度解耦（“路线和油门分开”模式）
- **用人话说**：把运镜拆成两件独立的事——**方向盘（往哪走 $\hat{\mathbf{d}}_t$）**和**油门刹车（走多快 $v_t$）**。
- **代表论文**：[Zhou_2026_Unveiling_Value_of_Motion_Camera_Trajectories.pdf](./papers/05_understanding_and_evaluation/Zhou_2026_Unveiling_Value_of_Motion_Camera_Trajectories.pdf)、[Seeing_Without_Pixels_2025_Perception_From_Camera_Trajectories.pdf](./papers/05_understanding_and_evaluation/Seeing_Without_Pixels_2025_Perception_From_Camera_Trajectories.pdf)。

![Zhou 2026 Fig. 5 — 方向与速度解耦带来的电影质感提升](./figures/zhou2026_fig5_qualitative.png)
> **核心发现**：这篇 2026 最新论文证明，**真正让一段运镜显得“像好莱坞导演拍的”而不是“无人机乱飞的”，核心在于速度与方向的节奏变化**。这也正好印证了我们为什么要在环绕段降速、广场段提速！

---

### 5. Plücker 像素级射线嵌入（“每个像素射激光”模式）
- **用人话说**：把相机的位置、朝向、**以及镜头缩放（Zoom In / Zoom Out）**全部合在一起，转化成**穿过画面每一个像素的 3D 射线** $(\mathbf{o} \times \mathbf{d}, \mathbf{d})$。
- **代表论文**：[He_2024_CameraCtrl_Plucker.pdf](./papers/04_generative_and_agentic_camera/He_2024_CameraCtrl_Plucker.pdf)（*CameraCtrl*, ICLR 2025）。

![CameraCtrl (ICLR 2025) Fig. 2 — 将外参 E 与内参 K 编码为像素级 Plücker 射线嵌入](./figures/cameractrl2024_fig2_plucker.png)
- **优缺点**：
  - ✅ **优点**：能把外参位移和内参变焦完美融合并精确对齐视频生成模型的每个像素。
  - ❌ **缺点**：数据量巨大（每个像素 6 个数），**只适合喂给视频生成扩散模型**，既不能给 VLM 推理，也不能直接拿来驱动 Blender 相机。

---

### 6. 声明式镜头文法（“导演写分镜本”模式）
- **用人话说**：不碰任何数字，像导演给摄影师下指令一样，用结构化文字/JSON 写清楚：**“第 1 段：慢速环绕水果车，中景居中；第 2 段：中快穿过双树间隙，广角推进”**。
- **代表论文**：[Ronfard_2015_Prose_Storyboard_Language.pdf](./papers/01_cinematography_and_christie/Ronfard_2015_Prose_Storyboard_Language.pdf)（*PSL*）、[FilmFlow_2026_Agentic_3D_Virtual_Film_Cinematography.pdf](./papers/04_generative_and_agentic_camera/FilmFlow_2026_Agentic_3D_Virtual_Film_Cinematography.pdf)、[Lin_2025_CameraBench.pdf](./papers/05_understanding_and_evaluation/Lin_2025_CameraBench.pdf)。

![Ronfard 2015 Fig. 1 — PSL 形式化分镜文法描述复杂长镜头](./figures/ronfard2015_fig1_psl_complex_shot.png)
> **看图理解**：一段包含“起身 → 横移跟拍 → 镜头拉远”的复杂长镜头，用声明式文法只需短短几行结构化描述就能说清全部导演意图——这正是我们 `camera_control_skill/` 的设计灵感来源。

---

### 7. 多项式样条与微分平坦建模（Polynomial Splines & Minimum-Snap）
- **用人话说**：把相机轨迹写成几段光滑拼接的高阶多项式曲线 $(x(t), y(t), z(t), \psi(t))$，专门去最小化加加速度（Minimum-Jerk）或四阶导数（Minimum-Snap），再通过**时间重分配（Time-Allocation）**保证相机/无人机物理上绝不抖动。
- **本地代表论文**：[Mellinger_Kumar_2011_Minimum_Snap_ICRA.pdf](./papers/03_kinematics_and_trajectory_optimization/Mellinger_Kumar_2011_Minimum_Snap_ICRA.pdf)（ICRA 2011）、[Roberts_Hanrahan_2016_Feasible_Quadrotor_Trajectories_SIGGRAPH.pdf](./papers/03_kinematics_and_trajectory_optimization/Roberts_Hanrahan_2016_Feasible_Quadrotor_Trajectories_SIGGRAPH.pdf)（SIGGRAPH 2016）、[Argelaguet_Andujar_2010_Automatic_Speed_Graph_SmartGraphics.pdf](./papers/03_kinematics_and_trajectory_optimization/Argelaguet_Andujar_2010_Automatic_Speed_Graph_SmartGraphics.pdf)（自动速度曲线生成）。

![Roberts & Hanrahan (SIGGRAPH 2016) Fig. 1 — 保持空间路线不变，通过时间重分配将不可行轨迹优化为平滑可行轨迹](./figures/roberts2016_fig1_feasible_spline.png)
- **优缺点**：✅ 物理平滑度天花板，杜绝高频抖动；❌ 纯物理优化，不懂电影构图和画面语义。

### 8. 像平面逆向约束建模（Through-the-Lens & Visual Servoing）
- **用人话说**：不在 3D 空间里写死路径，而是直接在**透过镜头看到的 2D 画面上**钉住“这个角点要往左移、那个主体要钉在中间”，再用图像雅可比矩阵反解出 3D 相机应该怎么动。
- **本地代表论文**：[Gleicher_Witkin_1992_Through_the_Lens_SIGGRAPH.pdf](./papers/02_sketch_and_interactive_navigation/Gleicher_Witkin_1992_Through_the_Lens_SIGGRAPH.pdf)（SIGGRAPH 1992 开山之作 — **已下载**）。

![Gleicher & Witkin (SIGGRAPH 1992) Fig. 1–2 — 在 2D 镜头画面里直接钉住角点反解 3D 相机运动与变焦](./figures/gleicher1992_fig1_2_through_the_lens.png)
- **优缺点**：✅ “用 2D 画面直接控 3D 相机”的理论鼻祖；❌ 只擅长局部微调，无法从一笔自由草图推断全局跨场景 3D 拓扑与导演审美。

### 9. 相机轨道与约束曲面建模（Camera-on-Rails / Camera Surfaces）
- **用人话说**：先把自由 6-DoF 空间压成一条预制的 **1D 虚拟铁轨**或 **2D 约束曲面**，相机只能沿着轨道滑行，把 6 个自由度直接降成 1–2 个滑动参数。
- **本地代表论文**：[Burtnyk_2002_StyleCam_UIST.pdf](./papers/02_sketch_and_interactive_navigation/Burtnyk_2002_StyleCam_UIST.pdf)（*StyleCam*, UIST 2002）、[Galvane_Christie_2015_Camera_on_Rails_MIG.pdf](./papers/01_cinematography_and_christie/Galvane_Christie_2015_Camera_on_Rails_MIG.pdf)（*Camera-on-Rails*, MIG 2015）、[Khan_2005_HoverCam_I3D.pdf](./papers/02_sketch_and_interactive_navigation/Khan_2005_HoverCam_I3D.pdf)（*HoverCam*, I3D 2005）。

![StyleCam (UIST 2002) Fig. 2 — 预制围绕物体的 2D 相机约束曲面](./figures/stylecam2002_fig2_camera_surfaces.png)
![HoverCam (I3D 2005) Fig. 1 — 自动等距贴面绕行与拐角平滑转向](./figures/hovercam2005_fig1_proximal_path.png)
- **优缺点**：✅ 交互门槛极低、能保证专业构图与节奏；❌ **必须靠专家提前手工搭好轨道/曲面**，无法面对一张全新的图实时动态生成。

---

<!-- ## 二、写进 SIGGRAPH Related Work 的四大阵营归类法

真写论文时不用平铺 9 小节，直接把这 9 种归进 **4 个清晰阵营**，审稿人挑不出任何文献盲区：
1. **几何与物理优化派**：原始 7-DoF（MotionCtrl / Director3D）、多项式样条与 Minimum-Snap（Mellinger 2011 / Roberts & Hanrahan 2016）
2. **构图与约束流形派**：像平面逆向约束（Gleicher 1992）、相机轨道与曲面（StyleCam 2002 / HoverCam 2005 / Camera-on-Rails 2015）、Toric Space（Lino 2015 / Galvane 2018）
3. **数据驱动学习派**：相对增量 6-DoF（E.T. 2024 / CCD 2024 / GenDoP 2025）、DIRSPEED 动力学（Zhou 2026）、Plücker 像素射线（CameraCtrl 2024）
4. **声明式与 Agentic 摄影派**：PSL（Ronfard 2015）、CameraBench（Lin 2025）、SketchPlan（2025）、FilmFlow（2026）→ **自然引出本文的 Skill 增强 + 四场解耦弧长表征**。

--- -->

## 二、为什么不能“直接用 7 参数”也不能“全盘换纯 Toric”？

![为什么原始 7 参数和纯 Toric 都不够](./figures/diagram_10c_why_not_raw7dof_or_pure_toric.svg)

---

## 三、可编辑中间层相关论文分析与本项目可行建模架构

### 3.1 反思：为什么「全局弧长连续场 $s \in [0, L]$」在交互编辑时不够好用？

早期草稿曾考虑直接用一条全局弧长 $s \in [0, L]$ 串联四个连续场（路径、视线、速度、光学），但结合我们前端 **`Redrawn Stroke ↔ User Edit`** 的人机修改闭环来看，纯全局连续场有两个明显痛点：
1. **牵一发动全身（全局 $s$ 漂移）**：一旦用户把第 1 段的环绕笔触拉宽或缩短，整条路径的总长 $L$ 就会变化，导致第 2、3 段原本按全局 $s$ 对齐的速度、朝向和焦距全部错位；
2. **人类不编辑“连续函数”，人类编辑的是“分段积木 + 稀疏手柄”**：用户希望直接拖拽某一段的曲线形状、滑动段与段之间的断点、或单独调慢某一段的节奏，而不是去调一个耦合在一起的全局连续场。

> *注：此外，朝向维度的 `Roll = 0°` 也不应写死在中间层表征里，而应作为**默认先验（平稳不歪地平线）**，同时保留显式横滚角 $\rho$ 的可控能力，以支持荷兰角或动感穿行压弯等导演表达。*

---

### 3.2 「可编辑相机中间层」4 篇核心对标论文逐篇拆解

为了解决“**既要分段好编辑，又要最终连续光滑可优化**”的矛盾，下面逐篇拆解图形学里最直接对口的 **4 篇经典论文**（原文 PDF 均已归档在 [papers/](./papers/README.md)）：

---

#### 3.2.1 Christie, Languénou & Granvilliers (CP 2002) — *Modeling Camera Control with Constrained Hypertubes*
- **本地 PDF**：[Christie_2002_Constrained_Hypertubes_CP.pdf](./papers/01_cinematography_and_christie/Christie_2002_Constrained_Hypertubes_CP.pdf)
- **核心思路**：把一整段长镜头拆成一串**基本电影动作原语（Hypertubes）**——`Traveling`（直线推进）、`Panoramic`（原地摇镜）、`Zoom`（变焦）、`Arcing`（绕主体环绕），再在相邻两段之间插入 **衔接块（Intertubes）** 保证平滑连续：
  $$H_1 \;\to\; I_{1,2} \;\to\; H_2 \;\to\; I_{2,3} \;\to\; \dots \;\to\; H_p$$

![Christie 2002 Fig. 2 — 传统关键帧插值（左）与 Hypertube 分段语义原语（右）对比](./figures/christie2002_fig2_hypertube_vs_interp.png)
> **看图理解（Fig. 2）**：左图用传统 3 个关键帧（Key 1 → Key 2 → Key 3）做插值，中间过程经常跑偏把主角丢出画面；右图拆成「`Travelling`（平推跟拍）+ `Arcing`（绕人环绕）」两个语义管段，每段自带构图约束，全程稳稳框住角色。

![Christie 2002 Fig. 9 — 段间衔接机制：Point Intertube（左）与 Box Intertube（右）](./figures/christie2002_fig9_intertubes.png)
> **看图理解（Fig. 9）**：这是论文最值钱的“段间拼接”设计——左图 `Point Intertube` 直接在交点处用方程把两段的半径、切角严格对齐；右图 `Box Intertube` 在两段之间塞入一小段过渡缓冲区，专门用来柔化方向和速度切换。

- **对本项目的启发**：✅ **天然对接 VLM 输出的分段 JSON！** `Travelling / Arcing` 正好对应我们的 `Follow / Wrapping`，且 `Intertube` 接缝机制让每段可以独立编辑、互不破坏。
- **原方法局限**：❌ 采用区间约束硬求解，速度几乎默认匀速，不支持自由手绘任意弯曲的复杂路径。

---

#### 3.2.2 Joubert, Roberts, Truong, Berthouzoz & Hanrahan (SIGGRAPH Asia 2015) — *An Interactive Tool for Designing Quadrotor Camera Shots*（HORUS）
- **本地 PDF**：[Joubert_2015_Interactive_Quadrotor_Camera_Shots_SIGGRAPH_Asia.pdf](./papers/02_sketch_and_interactive_navigation/Joubert_2015_Interactive_Quadrotor_Camera_Shots_SIGGRAPH_Asia.pdf)
- **核心思路**：斯坦福 Pat Hanrahan 团队专为**“让用户反复拖拽修改相机轨迹”**打造的交互式设计工具。它把中间层拆成三件独立可编辑的东西：① **Look-from（相机位置）分段曲线**；② **Look-at（注视点）分段曲线**；③ **独立可拖拽的时间缓动曲线（Easing Curve）**。每段多项式只用自己的**段内局部归一化参数 $\bar{u}_i \in [0, 1]$**，后台用四阶导最小化（Minimum-Snap）自动把相邻段缝得 $C^4$ 光滑。

![Joubert et al. (SIGGRAPH Asia 2015) Fig. 1 — HORUS 交互式相机轨迹设计界面与独立缓动曲线](./figures/joubert2015_fig1_horus_interface.png)
> **看图理解（Fig. 1）**：重点看左下角 **(d) `Look-From Progress`（绿线）与 `Look-At Progress`（蓝线）**——空间路线在上方 (a)(b) 视图里用稀疏关键帧定好之后，用户只需直接拖动下方两条 2D 缓动曲线就能精准调节每段的快慢节奏，完全不会把空间路线拽歪；右侧 (e) 控焦距、(f) 实时检测物理可行性并报警。

- **对本项目的启发**：✅ **彻底解决“全局弧长 $s$ 修改漂移”问题！** 用段内局部进度 $\bar{u}_i \in [0, 1]$ + 独立缓动曲线，让用户改第 1 段时第 2、3 段纹丝不动。
- **原方法局限**：❌ 纯几何关键帧工具，不懂单图画面语义（不知道“绕雕塑”还是“穿拱门”），仍需用户在 3D 地图里逐个摆关键帧。

---

#### 3.2.3 Galvane, Christie, Lino & Ronfard (MIG 2015) — *Camera-on-Rails: Automated Computation of Constrained Camera Paths*
- **本地 PDF**：[Galvane_Christie_2015_Camera_on_Rails_MIG.pdf](./papers/01_cinematography_and_christie/Galvane_Christie_2015_Camera_on_Rails_MIG.pdf)
- **核心思路**：把“画光滑路线”和“算专业运镜”彻底拆成两步——第一步把歪歪扭扭的原始轨迹（红线）用最小二乘法拟合为**仅 4 个控制点的三次 Bézier 虚拟滑轨（蓝线）**；第二步把相机绑在滑轨上，用**线性规划（LP）**分别独立优化沿轨速度与三轴朝向（Pan / Tilt / Roll）。

![Galvane & Christie (MIG 2015) Fig. 1 — 粗糙原始轨迹（红）拟合为三次 Bézier 虚拟滑轨（蓝）再解耦优化速度与朝向](./figures/galvane2015_fig1_camera_on_rails.png)
> **看图理解（Fig. 1）**：红线是逐帧算出的抖动原始轨迹，蓝线是拟合出来的光滑电影滑轨。原文论证过：三次 Bézier 既有足够表现力（能画环绕与 S 弯），又只有 4 个控制点，既保证真实电影滑轨般的曲率美感，又极其方便前端拖拽编辑。

- **对本项目的启发**：✅ **完美适配前端 2D `Redrawn Stroke` 重绘与后端解耦优化！** 前端直接把每段笔触拟合成 4 控制点三次 Bézier 给用户拖拽，后端直接借鉴其 LP 解耦优化速度与三轴朝向。
- **原方法局限**：❌ 原文输入要求已知完整的 3D 角色动画与首尾 3D 构图，不涉及 2D 单图与草图理解。

---

#### 3.2.4 Burtnyk, Khan, Fitzmaurice, Balakrishnan & Kurtenbach (UIST 2002) — *StyleCam*
- **本地 PDF**：[Burtnyk_2002_StyleCam_UIST.pdf](./papers/02_sketch_and_interactive_navigation/Burtnyk_2002_StyleCam_UIST.pdf)
- **核心思路**：为了让普通用户不会在 6-DoF 3D 空间里迷路，把复杂场景的相机运动拆成**若干受控的局部 2D 约束曲面（Camera Surfaces）**和**段间自动平滑过渡动画（Transitions）**，用户只需要在受控自由度里微调即可获得电影级运镜。

![StyleCam (UIST 2002) Fig. 2 — 围绕物体的受控 2D 相机约束曲面与段间过渡](./figures/stylecam2002_fig2_camera_surfaces.png)
> **看图理解（Fig. 2）**：围绕汽车四周预制了不同视角与构图的局部相机曲面（灰色网格），用户在不同局部段之间切换时，系统自动接管过渡曲线与节奏，避免生硬跳切。

- **对本项目的启发**：✅ 证明了**“受控局部段 + 自动过渡”**能把非专业用户的交互门槛降到最低。
- **原方法局限**：❌ 所有约束曲面和过渡动画都必须由专家提前针对特定 3D 模型手工预制，无法面对一张全新的单图实时生成。

---

#### 3.2.5 四篇论文核心设计速查总结表

| 论文 | 核心中间层数据结构 | 对本项目的直接启发（借什么） | 原方法局限 |
| :--- | :--- | :--- | :--- |
| **Christie '02 (*Hypertubes*)** | 分段语义原语 $H_k$ + 接缝 $I_{k,k+1}$ | **分段语义积木 + 显式接缝**，天然对接 VLM JSON | 硬区间约束、默认匀速、不支持自由手绘 |
| **Joubert '15 (*HORUS*)** | 双分段曲线（局部参数 $\bar{u}_k \in [0,1]$）+ 独立 Easing | **局部进度无漂移 + 独立缓动曲线**，极易反复拖拽编辑 | 纯几何关键帧，不懂画面语义 |
| **Galvane '15 (*Camera-on-Rails*)** | 4 控制点三次 Bézier 滑轨 + 轨道上 LP 优化 | **前端 2D 滑轨重绘 + 速度/三轴朝向解耦优化** | 需已知 3D 角色动画与 3D 构图 |
| **Burtnyk '02 (*StyleCam*)** | 局部受控相机段 + 段间过渡弧 | **低门槛受控局部段 + 自动平滑过渡** | 必须由专家提前手工预制 |

---

### 3.3 本项目可行的完整建模架构：「四层解耦 × 分段可编辑中间层」

综合上面 4 篇论文的精华，我们将**“编辑态中间层（分段语义积木 + 稀疏手柄）”**与**“编译求值态（连续优化与 Blender 7 参数）”**彻底分离，同时保留**路径 / 朝向 / 速度 / 光学**四个正交职责维度：

![四个解耦职责维度与高层到底层的转换概览](./figures/diagram_10b_decoupled_arclength_ours.svg)

#### 第 1 层 · 前端视觉锚定与 VLM 语义编排（2D Stroke-Tick SoM → JSON）
- **解决“VLM 不准猜像素、缠绕末尾难定位”**：前端在发图给 VLM 前，沿用户原始红线按弧长均匀打上编号刻度点（`0, 1, ..., N`，即 **1D Stroke-Tick SoM**），配合画面物体 Proxy 锚点；
- **VLM 只做选择题**：输出每段的 `interaction`（`Wrapping / Follow / Piercing / Ascend`）、绑定 `proxy`、起止刻度 `start_tick / end_tick`，以及导演美学与节奏档位；
- **2D 断点精修与重绘（`Redrawn Stroke`）**：前端在 `end_tick` 小窗口内用 **2D 曲率拐点吸附**精确定位缠绕出口，再借用 *Camera-on-Rails* 的**分段三次 Bézier 最小二乘拟合**，直接在 2D 画面上秒出带分段颜色、可拖拽控制点与可滑动断点的重绘线。

#### 第 2 层 · 核心中间层：分段可编辑语义原语序列（Editable Piecewise IR，引擎无关）
融合 **Christie '02（Hypertubes + Intertubes）** 与 **Joubert '15（段内局部参数 $\bar{u}_k \in [0, 1]$ + 独立 Easing）**，将整条运镜建模为分段序列：

$$\mathcal{M} = \big[\, S_1(\bar{u}_1),\; J_{1,2},\; S_2(\bar{u}_2),\; \dots,\; S_K(\bar{u}_K) \,\big]$$

- **每个语义段 $S_k(\bar{u}_k)$ 独立自治**（$\bar{u}_k \in [0, 1]$ 为段内局部进度，互不牵连），内部按 **4 个解耦维度**存放稀疏可编辑参数：
  1. **路径维度**：段内 4 控制点三次 Bézier 手柄 + 绑定 Proxy 锚点（只管走哪条线）；
  2. **朝向维度**：注视目标 / 切线跟随策略 + 显式横滚角 $\rho_k$（默认 $0^\circ$ 平稳，按需倾斜）；
  3. **速度维度**：段内独立 Easing 缓动曲线 / 快慢档位（改节奏不影响路径）；
  4. **光学维度**：段起止焦距与连续缩放趋势（隐式 Zoom 呼吸感）。
- **段间衔接 $J_{k,k+1}$**：显式维护相邻两段的切线连续、速度衔接与平滑过渡区；
- **局部编辑零副作用**：用户在 `User Edit` 中拖拽某段控制点、滑动断点或调整快慢时，**只需局部更新该段与相邻接缝，其余段纹丝不动**。

#### 第 3 层 · 2D → 3D 语义升维与分块连续优化（Semantic Lifting & Optimization）
当用户确认满意（`Satisfy`）进入 3D 阶段时（上游 3D 场景随附原图初始相机参数 $K, [R|t]$）：
1. **射线投射锚定 3D 几何**：从原图相机向 3D 场景发射射线，获取绑定物体的 3D 中心、包围盒尺寸、地面高度与孔洞中心；
2. **按语义段赋 3D 深度（Semantic Depth Lifting）**：`Follow` 投射地面并抬升机位高度；`Wrapping` 以物体 3D 中心为圆心按景别距离生成绕到背面的 3D 环绕控制点；`Piercing` 对准孔洞中心与法向生成前后贯通控制点；
3. **分块连续优化（对应 Christie '08 Fig. 11 右上象限：Continuous × Optimization）**：将贴合草图、防穿模、主体可见、运动平滑与美学目标写成软能量项，按「路径 → 朝向 → 速度 → 光学」依次低维求解，避免 7-DoF 强耦合难收敛。

#### 第 4 层 · 底层确定性编译与 Blender 执行（Backend Compiler）
- 引擎侧负责最终几何安全兜底（如 Blender 原生 `BVHTree` 微调防穿模）、将各段局部进度与速度曲线统一时间积分映射为全局帧时间 $t$，导出标准 7 参数关键帧：
$$\mathcal{M} \;\xrightarrow{\text{3D 升维 + 分块优化 + 时间编译}}\; \big(p(t),\, q(t),\, f(t)\big) \in \mathbb{SE}(3) \times \mathbb{R}^+$$
- 零兼容成本，直接驱动 Blender 渲染视频并无缝对接 CLaTr / DOVER / CameraBench 等外部客观评测基准。

---

## 四、全部 9+1 种建模方式速查对比表

| 建模方式 | 所属阵营 | 一句话直觉 | Roll 控制 | 支持 Zoom | 路径/节奏解耦 | 交互局部编辑 | 适合 VLM | 直通 Blender |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. 原始 7-DoF** | 几何物理派 | 逐帧记世界绝对数字 | 自由（易歪） | 是 | 否 | 差 | 差 | **原生** |
| **2. 多项式 / Min-Snap** | 几何物理派 | 高阶多项式专压抖动 | 可选 | 否 | 中（时间分配） | 中（拖关键帧） | 差 | 需采样 |
| **3. 像平面逆向约束** | 构图流形派 | 在 2D 画面钉点反求 3D | 可选 | 可选 | 否 | 中（局部微调） | 差 | 需迭代解 |
| **4. 相机轨道 / 曲面** | 构图流形派 | 预制 1D/2D 虚拟铁轨 | 可控 | 可选 | 中 | 中 | 差（需预制） | 需预制轨 |
| **5. Toric Space** | 构图流形派 | 围着主体画构图圆环 | 锁 0° | 间接 | 否 | 弱（无主体失效） | 中 | 需逆解 |
| **6. 相对增量 6D** | 数据学习派 | 逐帧记比上帧挪了多少 | 自由 | 可选 | 否 | 差（黑盒） | 差（需训练） | 需积分 |
| **7. DIRSPEED** | 数据学习派 | 方向盘和油门彻底分开 | 可选 | 否 | **强** | 弱 | 中 | 需积分 |
| **8. Plücker 射线** | 数据学习派 | 每个像素射 3D 激光线 | 自由 | **强** | 否 | 不可 | 不可 | 不可 |
| **9. 声明式文法** | 声明 Agent 派 | 用 JSON/分镜本指挥 | 依赖下游 | 依赖下游 | 可选 | 中（改文本） | **极佳** | 需编译器 |
| **10. 本文（分段可编辑四维解耦）** | **神经-符号混合** | **分段语义积木 + 稀疏手柄 → 编译 7 参数** | **默认 0°（按需可控）** | **是（连续）** | **强** | **极佳（局部无漂移）** | **极佳** | **一键编译** |

---
