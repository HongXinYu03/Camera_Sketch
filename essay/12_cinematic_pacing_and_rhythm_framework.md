# 运镜节奏与运动学美学系统理论框架（Cinematic Pacing & Rhythm Framework）

> **本文档目的**：将此前分散在 [03_kinematic_pacing...md](./03_kinematic_pacing_and_perceptual_dynamics.md)、[06_rules_reference.md](./06_cinematic_shot_taxonomy_and_rules_reference.md)、[07_directorial_aesthetics.md](./07_cinematic_artistry_and_directorial_aesthetics.md) 以及多篇本地论文中的运镜速度、缓动、光流、风格与宏观节奏知识，整合为一个**四层递进的完整理论框架**——既可直接作为 SIGGRAPH 论文 Method 章节的理论依据，也为下一阶段编写模块化 **Pacing Skill** 提供清晰、无冲突的参数词典。

---

## 一、核心总览：四层运镜节奏理论框架（Four-Level Pacing Architecture）

为什么一条空间路径完全正确的 3D 轨迹，匀速播放时却像“无人机巡检/监控探头”？因为电影级运镜的节奏不是单一的“快或慢”，而是由 **4 个由微及宏的层次**共同雕塑而成的：

```text
Level 4 · 宏观叙事弧线层（Macro-Rhythm）        → 整条多段长镜头的快慢对比（1/f 律、DIRSPEED、慢看—快移—慢穿）
   ↑ 调制段间对比与时长分配
Level 3 · 段内修辞与质感层（Expressive Pacing）  → 单段的呼吸感与情绪质感（Disney 缓动/定格/阻尼、Laban 四维风格）
   ↑ 注入导演风格与叙事重心
Level 2 · 视觉感知与舒适层（Perceptual Envelope）→ 人眼看得清且不晕的安全包络（光流 v/Z、ASC 7s、视觉驻留、晕动症红线）
   ↑ 设定生理与感知速度上限
Level 1 · 生物运动与几何层（Micro-Kinematics）   → 贴合人类自然运动与物理防抖的数学底线（2/3 & 1/6 幂律、Min-Snap、LP 优化）
```

> **学术严谨说明**：上述“四层运镜节奏框架”并非某一本既有教科书的固定术语，而是我们综合**生物运动学（2/3 & 1/6 幂律）、视觉感知心理学（光流/ASC 7s/晕动症）、电影剪辑与动画理论（内部节奏 Internal Rhythm / 宏观节奏 Macro-Rhythm / Disney & Laban）及机器人分层控制栈**所提出的跨学科统一架构。
>
> **框架设计的核心优势（对标分段可编辑中间层）**：
> 遵循 [10_camera_trajectory_modeling_survey.md](./10_camera_trajectory_modeling_survey.md) 确立的分段可编辑中间层 $\mathcal{M} = [S_1(\bar{u}_1), J_{1,2}, \dots, S_K(\bar{u}_K)]$，**节奏（Timing）与空间路径（Path）彻底解耦**——每段 $S_k$ 拥有独立的局部进度 $\bar{u}_k \in [0, 1]$ 与缓动/速度曲线，调整任何一段的快慢节奏都不会拽歪空间路线或引发下游段漂移。

---

## 二、支撑本框架的 10 篇本地核心对标论文（全部归档 + 配精裁原图）

除生物运动学与心理学经典文献外，我们本地 [papers/](./papers/README.md) 已完整收集 **10 篇直接研究相机速度曲线、时间重分配、隐式变焦、$L_1$ 稳像朝向与电影节奏**的跨学科顶会论文：

### 1. Argelaguet & Andújar (SmartGraphics 2010) — *Automatic Speed Graph Generation for Predefined Camera Paths*
- **本地 PDF**：[Argelaguet_Andujar_2010_Automatic_Speed_Graph_SmartGraphics.pdf](./papers/03_kinematics_and_trajectory_optimization/Argelaguet_Andujar_2010_Automatic_Speed_Graph_SmartGraphics.pdf)（Sec. 3–5, pp. 117–125）
- **核心依据（直接支撑 Level 2 光流减速 + 视觉显著性）**：系统对比了在固定相机路径上自动生成速度曲线的三种策略——纯深度调速、**视网膜光流（Optical Flow）调速**、以及**光流 + 视觉显著性联合调速**，并用用户实验证明：结合光流与显著性后，用户在漫游中能辨识出的场景细节显著增加，且观感平滑度最优。

![Argelaguet & Andújar (2010) Fig. 1 — 预定义路径上的自动速度曲线对比：纯深度（左）、光流（中）、光流+显著性联合（右）](./figures/argelaguet2010_fig1_speed_graph.png)

> **看图理解（Argelaguet 2010 Fig. 1）**：路径上颜色越冷 = 速度越快，越暖 = 速度越慢。上排拐弯处，纯深度法 `(a)` 完全不管转弯导致猛甩头；而光流法 `(b)(c)` 在急转弯与近距离逼近时自动平滑减速——这正是我们 `Weave` 穿拱门 `Dip-at-Aperture` 与 `Orbit` 降速的直接图形学实证！

---

### 2. Roberts & Hanrahan (SIGGRAPH 2016) — *Generating Dynamically Feasible Trajectories for Quadrotor Cameras*
- **本地 PDF**：[Roberts_Hanrahan_2016_Feasible_Quadrotor_Trajectories_SIGGRAPH.pdf](./papers/03_kinematics_and_trajectory_optimization/Roberts_Hanrahan_2016_Feasible_Quadrotor_Trajectories_SIGGRAPH.pdf)
- **核心依据（直接支撑 Level 1 路径与时间解耦优化）**：证明了在**完全保持空间路线与视觉构图不变**的前提下，仅通过优化**时间重分配（Time-Allocation / Progress Curve）**即可将物理抖动、不可行的生硬轨迹转化为高阶平滑（$C^4$ / Minimum-Snap）的电影级运镜。

![Roberts & Hanrahan (SIGGRAPH 2016) Fig. 1 — 保持空间路径不变，通过时间重分配优化出平滑可行轨迹](./figures/roberts2016_fig1_feasible_spline.png)

---

### 3. Galvane, Christie, Lino & Ronfard (MIG 2015) — *Camera-on-Rails*
- **本地 PDF**：[Galvane_Christie_2015_Camera_on_Rails_MIG.pdf](./papers/01_cinematography_and_christie/Galvane_Christie_2015_Camera_on_Rails_MIG.pdf)（Sec. 5.2, pp. 155–157）
- **核心依据（直接支撑 Level 1 轨道速度线性规划 + 提前预判）**：将相机绑定在光滑轨道上后，以起止速度为 0、最大速度 $v_{\max}$ 与最大加速度 $a_{\max}$ 为约束，用**线性规划（LP）全局优化轨道进度曲线**。

![Galvane & Christie (MIG 2015) Fig. 9 — 轨道进度曲线对比：全局优化速度（绿）能提前平滑预判，而反应式控制（红）明显滞后](./figures/galvane2015_fig9_rail_timing.png)

> **看图理解（Camera-on-Rails Fig. 9）**：蓝线是理想目标进度，红线是普通反应式平滑（总是慢半拍、来不及加速），绿线是全局速度优化结果——起止丝滑且能**提前预判加减速**，完美贴合电影摄影师的“预备与提前量”。

---

### 4. Joubert, Roberts, Truong, Berthouzoz & Hanrahan (SIGGRAPH Asia 2015) — *HORUS*
- **本地 PDF**：[Joubert_2015_Interactive_Quadrotor_Camera_Shots_SIGGRAPH_Asia.pdf](./papers/02_sketch_and_interactive_navigation/Joubert_2015_Interactive_Quadrotor_Camera_Shots_SIGGRAPH_Asia.pdf)（Sec. 3–4 & 7）
- **核心依据（直接支撑 Level 3/4 独立可编辑缓动曲线）**：通过采访 6 位专业电影航拍摄影师提炼出核心设计原则——**必须把时间节奏（Easing Curve）从空间路径中完全剥离出来**，允许用户分别编辑 `Look-From Progress` 与 `Look-At Progress` 两条独立缓动曲线实现精准的 `Ease-In / Ease-Out`。

![Joubert et al. (SIGGRAPH Asia 2015) Fig. 1 — 左下角独立的 Look-From / Look-At Progress Easing 缓动曲线](./figures/joubert2015_fig1_horus_interface.png)

---

### 5. Zhou, Yuan & Sevilla-Lara (2026) — *Unveiling the Value of Motion for Cinematic Camera Trajectories*
- **本地 PDF**：[Zhou_2026_Unveiling_Value_of_Motion_Camera_Trajectories.pdf](./papers/05_understanding_and_evaluation/Zhou_2026_Unveiling_Value_of_Motion_Camera_Trajectories.pdf)
- **核心依据（直接支撑 Level 4 宏观节奏与电影质感归因）**：提出 **DIRSPEED（方向-速度解耦）** 表征并在大规模真实电影数据上实证——**真正决定一段运镜是否具备“导演风格与电影质感”的核心信号，不是绝对坐标，而是速度与方向的动态节奏变化**。

![Zhou 2026 Fig. 5 — 方向与速度解耦带来的电影质感与导演风格提升](./figures/zhou2026_fig5_qualitative.png)

---

### 6. Igarashi & Hinckley (ACM UIST 2000) — *Speed-Dependent Automatic Zooming*（HCI 跨界经典）
- **本地 PDF**：[Igarashi_Hinckley_2000_Speed_Dependent_Zooming_UIST.pdf](./papers/02_sketch_and_interactive_navigation/Igarashi_Hinckley_2000_Speed_Dependent_Zooming_UIST.pdf)（Sec. 2–3, p. 3）
- **核心依据（直接支撑我们的「隐式连续变焦 `implicit_zoom_continuous`」）**：首次在 HCI 领域提出将**运动速度与镜头缩放自动耦合**——高速移动时自动拉广视角（Zoom Out）以保持视网膜光流恒定不迷失，慢速驻留时自动推近（Zoom In）看清细节。

![Igarashi & Hinckley (UIST 2000) Fig. 2 — 空间-尺度图对比：手动折线变焦（左）与速度自适应平滑自动变焦（右）](./figures/igarashi2000_fig2_space_scale_zoom.png)

> **看图理解（Igarashi 2000 Fig. 2）**：横轴是空间位移 $xy$，纵轴是缩放尺度 $v$。传统做法 `(a)` 需要用户先停下来手动缩放再平移，轨迹呈生硬折线；速度自适应自动变焦 `(b)` 随速度自然划出一条光滑的“先拉广巡航 → 再推近落焦”弧线——这正是我们在广场巡航段拉广、环绕细看段推近的 HCI 理论祖师爷！

---

### 7. Pueyo et al. (2024) — *CineMPC: Incorporating Zoom, Focus, Pose, and Scene Composition*（机器人控制跨界经典）
- **本地 PDF**：[Pueyo_2024_CineMPC_Zoom_Focus_Pose.pdf](./papers/03_kinematics_and_trajectory_optimization/Pueyo_2024_CineMPC_Zoom_Focus_Pose.pdf)（Sec. V, Fig. 4, p. 5）
- **核心依据（直接支撑「焦距内参 + 6-DoF 外参联合优化」）**：突破传统相机轨迹规划只管位置朝向的局限，在模型预测控制（MPC）目标函数中将**景深 $J_{\text{DoF}}$、艺术构图 $J_{\text{im}}$、相对位姿 $J_p$ 与焦距 $J_f$** 联合优化。

![CineMPC (2024) Fig. 4 — 将景深、艺术构图、位姿与焦距四项代价函数联合纳入 MPC 控制框架](./figures/cinempc2024_fig4_mpc_intrinsics.png)

> **看图理解（CineMPC Fig. 4）**：看中间的 `Cost Function` 框——$J_{\text{DoF}} + J_{\text{im}} + J_p + J_f$，它用机器人控制论证明了把**光学场（焦距/景深）**与**路径/朝向场**统一纳入优化器是实现电影级变焦（含 Dolly Zoom）的标准工程路径。

---

### 8. Dehghanian et al. (arXiv 2025) — *Camera Trajectory Generation: A Comprehensive Survey*
- **本地 PDF**：[Dehghanian_2025_Camera_Trajectory_Generation_Survey.pdf](./papers/05_understanding_and_evaluation/Dehghanian_2025_Camera_Trajectory_Generation_Survey.pdf)（66p 最新全景综述）
- **核心依据**：全面梳理了规则式、优化式与学习式相机轨迹生成方法，汇总了 PTZ 焦距联合控制与主流评测指标体系，适合作为本框架 Related Work 的最新参考文献。

---

### 9. Grundmann, Kwatra & Essa (IEEE CVPR 2011) — *Auto-Directed Video Stabilization with Robust $L_1$ Optimal Camera Paths*（CV 跨界经典）
- **本地 PDF**：[Grundmann_2011_L1_Optimal_Camera_Paths_CVPR.pdf](./papers/03_kinematics_and_trajectory_optimization/Grundmann_2011_L1_Optimal_Camera_Paths_CVPR.pdf)（Sec. 3–4, Fig. 8, p. 6）
- **核心依据（直接支撑「起落幅定格 + 匀速推进 + 平滑过渡」的分段电影感）**：YouTube 官方防抖的核心算法。证明专业电影机运动/朝向不应只做软绵绵的 $L_2$ 均值平滑，而应通过三阶导联合 $L_1$ 优化自动分解为**「静止定格（一阶导=0）+ 匀速摇移（二阶导=0）+ 抛物线过渡（三阶导=0）」**。

![Grundmann et al. (CVPR 2011) Fig. 8 — 不同导数权重下的 L1 最优相机路径对比，(d) 呈现电影级“定格+匀速+平滑过渡”](./figures/grundmann2011_fig8_l1_optimal_path.png)

> **看图理解（Grundmann 2011 Fig. 8）**：蓝线是抖动原始路径，红线是优化结果——只压一阶导 `(a)` 变成生硬阶梯，只压二阶导 `(b)` 出现尖折角，只压三阶导 `(c)` 停不下来；只有三阶联合 $L_1$ 优化 `(d)` 才同时具备**“起幅稳、中段匀、转折柔、落幅定”**的真实电影机手感。

---

### 10. Kunz & Stilman (RSS 2012) — *Time-Optimal Trajectory Generation for Path Following with Bounded Acceleration and Velocity*（机器人学跨界经典）
- **本地 PDF**：[Kunz_Stilman_2012_Time_Optimal_Trajectory_RSS.pdf](./papers/03_kinematics_and_trajectory_optimization/Kunz_Stilman_2012_Time_Optimal_Trajectory_RSS.pdf)（Sec. IV–VII, Fig. 2, p. 5）
- **核心依据（直接支撑「路径几何 $P(s)$ 与时间速度曲线 $\dot{s}(s)$ 彻底解耦」）**：机器人运动规划领域的黄金时间重参数化算法——先对折线拐角做圆弧倒角平滑，再在 $(s, \dot{s})$ 相平面上严格受速度上限与加速度上限包络约束，求解时间重分配曲线。

![Kunz & Stilman (RSS 2012) Fig. 2 — 路径弧长 s 与速度 ṡ 相平面上的速度上限、加速度上限与最优速度曲线](./figures/kunz2012_fig2_phase_plane.png)

> **看图理解（Kunz & Stilman Fig. 2）**：横轴是路径进度 $s$、纵轴是沿轨速度 $\dot{s}$。红线是曲率/加速度决定的速度安全包络（急弯处大幅下凹），绿线是在安全包络内自动算出的平滑速度曲线——这正是我们把空间路径与速度场解耦、在急弯与窄口自动减速的机器人学数学范本。

---

### 二·B、核心算法与实施过程通俗拆解（速度分配 / 朝向控制 / 变焦控制）

为了让上述论文不止停留在“引用名字”，下面按 **速度分配、朝向控制、变焦与光学控制** 三条线，把最核心的 **7 个具体算法与实施步骤** 用直白的方式拆清楚，方便直接借鉴写进代码和论文 Method：

#### 1. 速度分配与时间重映射（3 大经典算法）

##### 算法 A · 光流 + 视觉显著性自动调速（Argelaguet & Andújar, SmartGraphics 2010, Sec. 4）
- **核心思路**：不要按“米/秒”恒速走，而是让观众每帧感受到的**「有效视觉信息变化量」基本恒定**——画面细节多、靠墙近、急转弯时自动放慢，空旷或刚看过的区域自动加快。
- **4 步实施过程**：
  1. **算逐像素光流图 $M_F(x,y,\Delta t)$**：把相邻两帧 $P(u_{i-1}), P(u_i)$ 的 3D 表面点分别投影到屏幕，算出每个像素的屏幕位移 $(\Delta x, \Delta y)$，换算成视网膜角速度 $\omega = k\sqrt{\Delta x^2 + \Delta y^2}/\Delta t$（**天然同时包含平移和转头带来的画面流动**）；
  2. **算视觉显著图 $M_I$ 与新奇度图 $M_H$**：用高斯金字塔色差 + Canny 边缘算出哪块画面“有看头”（$M_I$），再用熟悉度衰减图给“刚看过很久的老物体”降权、给“新入画的物体”加权（$M_H$）；
  3. **合成有效感知变化量（Eq. 2）**：$M(x,y,\Delta t) = M_F(x,y,\Delta t)\cdot\big[(1-\alpha)M_I(x,y) + \alpha M_H(x,y)\big]$（原文取 $\alpha = 0.2$），对所有可见像素求平均得到该小段的感知变化值 $F(u_{i-1}, u_i, \Delta t)$；
  4. **反解每段耗时 $\Delta t_i$**：求解每段耗时 $\Delta t_i$ 让 $F$ 尽量等于目标舒适常量，再做加速度平滑限幅，就得到整条路径的自适应速度曲线 $V = \{v_i\}$。

##### 算法 B · 轨道线性规划 LP 全局速度优化（Galvane & Christie, MIG 2015 *Camera-on-Rails*, Sec. 5.2）
- **核心思路**：已知总时长 $d$（共 $N$ 帧）、轨道长度 $L$ 和每帧理想轨道位置 $x_i \in [0, 1]$，直接解一个**线性规划（LP）**求优化后的轨道进度序列 $x'_0, \dots, x'_N$。
- **具体优化公式（Eq. 1–8）**：
  - **目标函数**：$\min \sum_{i=0}^{N} |x'_i - x_i|$（尽量贴近每帧理想构图位置）；
  - **5 条硬约束**：
    1. 始终在轨道内：$0 \le x'_i \le 1$；
    2. 固定起终点：$x'_0 = 0,\; x'_N = 1$；
    3. **速度上限**：$|x'_i - x'_{i-1}| \le v_{\max}\Delta t / L$；
    4. **加速度上限**：$|2x'_{i-1} - x'_i - x'_{i-2}| \le a_{\max}\Delta t^2 / L$；
    5. **起止零速（稳起稳停）**：首尾一阶步长 $\le a_{\max}\Delta t^2 / L$。
- **实施亮点**：因为是全局一次求解，它能**提前预判**前方的急弯或终点，提前柔和加减速（Fig. 9 绿线），完全没有普通低通滤波“慢半拍”的滞后感。

##### 算法 C · $(s, \dot{s})$ 相平面前向-后向积分（Kunz & Stilman, RSS 2012, Sec. IV–VI）
- **核心思路**：空间路径 $f(s)$ 完全锁死，把高维轨迹问题降成 **1 维标量问题**——只求每个弧长 $s$ 处能跑多快 $\dot{s}(s)$。
- **4 步实施过程（对照 Fig. 2）**：
  1. **拐角圆弧倒角（Sec. IV）**：折线拐点处插入相切圆弧，消除方向不连续（否则拐角必须刹死到 0）；
  2. **算两条限速天花板（Sec. V）**：由路径曲率 $f''(s)$ 与最大加速度推导出**加速度限速红线 $\dot{s}_{\max}^{\text{acc}}(s)$**（急弯处大幅下凹），再由各轴最大速度推导出**速度限速线 $\dot{s}_{\max}^{\text{vel}}(s)$**；
  3. **前向最大加速积分**：从起点 $(s=0, \dot{s}=0)$ 开始，一路用最大加速度 $\ddot{s}_{\max}$ 往前推；碰到天花板就贴着天花板走或跳到弯道切换点（Switching Point）；
  4. **后向最大减速积分**：从终点 $(s=s_f, \dot{s}=0)$ 或弯道切换点出发，用最大减速度 $\ddot{s}_{\min}$ **倒推积分**，直到与前向曲线相交替换——最终拼出的下方绿色包络线就是全局最快且严格不超限的速度曲线。

---

#### 2. 朝向控制与电影稳像（2 大经典算法）

##### 算法 D · 三轴解耦 LP 朝向平滑（Galvane & Christie, MIG 2015, Sec. 5.3）
- **实施过程**：先用构图流形（如 Toric Space）算出每帧理想相机朝向 $\theta_i$（Pan / Tilt / Roll 三个轴），再对每个轴分别跑一个与轨道位置完全同构的线性规划（Eq. 9–15）：
  - **目标**：$\min \sum_{i=0}^{N} |\theta'_i - \theta_i|$；
  - **约束**：固定起止朝向 $\theta'_0 = \theta_0,\; \theta'_N = \theta_N$；限制角速度 $|\theta'_i - \theta'_{i-1}| \le \dot{\theta}_{\max}\Delta t$；限制角加速度 $|2\theta'_{i-1} - \theta'_i - \theta'_{i-2}| \le \ddot{\theta}_{\max}\Delta t^2$；且起止角速度为 0。

##### 算法 E · 三阶导联合 $L_1$ 最优电影路径（Grundmann, Kwatra & Essa, CVPR 2011, Sec. 2）
- **核心思路**：普通 $L_2$（平方和）平滑会把抖动抹成“一直在软绵绵晃动”的曲线；而 **$L_1$（绝对值）稀疏优化**会强迫绝大多数帧的导数**严格等于 0**，自然长出真实电影机的分段手感！
- **具体优化公式（Eq. 3 & Algorithm 1）**：
  $$\min_{P}\;\; w_1 \|D(P)\|_1 \;+\; w_2 \|D^2(P)\|_1 \;+\; w_3 \|D^3(P)\|_1$$
  - **一阶导 $\|D(P)\|_1 = 0$** → **完全静止定格**（三脚架起落幅定格感）；
  - **二阶导 $\|D^2(P)\|_1 = 0$** → **严格匀速摇移**（轨道车/重型云台匀速感）；
  - **三阶导 $\|D^3(P)\|_1 = 0$** → **光滑抛物线启停过渡**；
- **实施细节**：给每帧的三阶差分引入非负松弛变量 $e^1_t, e^2_t, e^3_t \ge 0$（$-e_t \le R_t \le e_t$），整道题就变成一个标准线性规划（LP）秒级求解；同时可加入**显著主体留画内软约束（Saliency Constraint, Sec. 2.2）**，在保证丝滑的同时把主角稳稳留在构图框内。

---

#### 3. 变焦与光学内参控制（2 大经典算法）

##### 算法 F · 速度自适应自动变焦 SDAZ（Igarashi & Hinckley, UIST 2000, Sec. 3）
- **核心公式（Eq. 1）**：为保证高速移动时屏幕视觉光流恒定不迷失，令画面缩放尺度与运动速度成反比：
  $$\text{scale} = \frac{\text{constant}}{\text{speed}} \quad (\text{当 } \text{speed} < v_0 \text{ 时保持 } \text{scale} = 1)$$
- **两个最关键的工程防抖实施技巧（Fig. 3–5）**：
  1. **指数映射替代直接反比（Eq. 2）**：直接算 $1/\text{speed}$ 会导致刚开始提速时画面“啪”地猛缩一大截；改用指数映射 $\text{scale} = s_0^{(d - d_0)/(d_1 - d_0)}$ 让视觉缩放变化速率均匀自然；
  2. **不对称滞后防“扑脸放大”（Zoom-In Delay，Fig. 5）**：提速拉广（Zoom Out）**零延迟**立刻响应（否则高速瞬间就会晕）；但减速/掉头/停下时的推近（Zoom In）**必须加最大变焦速率上限**，缓慢推回，防止相机一停下来画面突然“胀大扑脸”——这正是我们连续光学场里限制 $|\dot{f}(t)| \le 4\text{ mm/s}$ 的直接理论依据！

##### 算法 G · 外参 + 内参联合模型预测控制（Pueyo et al., 2024 *CineMPC*, Sec. IV–V）
- **核心状态建模（Eq. 1–7）**：把相机内参状态 $\mathbf{x}_{c,k} = (f_k, F_k, A_k)$（焦距、对焦距离、光圈）与 6-DoF 外参 $(\mathbf{p}_{d,k}, \mathbf{v}_{d,k}, \mathbf{R}_{d,k})$ 放进同一个状态向量。**关键防抖技巧**：不直接控制焦距绝对值，而是控制**变焦速度 $v_{f,k}$（mm/s）**，用单积分器推进 $f_{k+1} = f_k + \Delta T \cdot v_{f,k}$，天然避免焦距突变。
- **四项联合代价函数（Eq. 12–20）**：在未来 $N$ 步预测窗口内，用非线性优化器（Ipopt）同步最小化：
  $$J_k = \underbrace{J_{\text{DoF},k}}_{\text{景深近/远清晰边界 } D_n, D_f} \;+\; \underbrace{J_{\text{im},k}}_{\text{三分法投影构图 } \|\text{im}_t - \text{im}^*_t\|^2} \;+\; \underbrace{J_{p,k}}_{\text{相机-主体相对距离与视角}} \;+\; \underbrace{J_{f,k}}_{\text{目标焦距跟踪 } (f_k - f^*_k)^2}$$
- **协同涌现效应**：因为焦距 $f_k$ 同时出现在相机内参投影矩阵 $K$（决定主角在画面的大小与三分法位置 $J_{\text{im}}$）和超焦距公式（决定虚化景深 $J_{\text{DoF}}$）里，优化器就能自动协调「位置后退 + 焦距拉长」，自然涌现出 **Dolly Zoom（希区柯克变焦）** 等专业电影镜头。

---

## 三、四层理论框架详述（可直接映射为论文 Method 与后续 Skill 规则）

### Level 1 · 生物运动与几何约束层（Micro-Kinematics）
> **回答问题**：给定一条空间曲线，怎样走才符合人类自然运动直觉且物理不抖？

![2D 三分之二幂律与 3D 六分之一幂律直觉图](./figures/diagram_03b_power_law_intuition.svg)

1. **2D 三分之二幂律（Lacquaniti, Terzuolo & Viviani, 1983）**：
   - 自然运动线速度随转弯半径的三次方根缩放：$v \propto R^{1/3} = \kappa^{-1/3}$。
   - **含义**：直道（$\kappa \to 0$）自然提速；急弯或紧环绕（$\kappa$ 大）自动降速。
2. **3D 六分之一幂律（Pollick, Maoz & Flash, 2009）**：
   - 推广至真 3D 空间曲线，引入挠率 $\tau$（曲线离开平面扭转/爬升的程度）：$v \propto \kappa^{-1/3} |\tau|^{-1/6}$。
   - **含义**：3D 螺旋上升环绕（同时存在显著 $\kappa$ 和 $\tau$）必须比纯平面环绕**再慢一档**。
3. **高阶连续性与无抖动约束（Flash & Hogan 1985; Mellinger & Kumar 2011; Roberts & Hanrahan 2016）**：
   - 通过最小化加加速度（Minimum-Jerk）或四阶导（Minimum-Snap），确保线加速度与角加速度光滑连续，段间交界保持 $C^2$ 速度连续。

---

### Level 2 · 视觉感知与生理舒适层（Perceptual & Physiological Envelope）
> **回答问题**：速度上限和局部减速点应该设在哪里，观众才能看清细节且绝不晕眩？

1. **视网膜光流稳定性与过孔减速（Argelaguet & Andújar 2010; Warren & Whang 1987）**：
   - 周边视网膜光流 $\|\mathbf{u}_{\text{flow}}\| \propto v / Z$（速度除以到障碍表面的景深 $Z$）。
   - **规则映射（`R-14`）**：`Weave` 穿过拱门/双树窄隙时，两侧 $Z$ 骤降，必须执行 **`Dip-at-Aperture`（入孔前缓减速 → 窄口稳速居中 → 出孔后平滑加速舒展）**。
2. **ASC 7 秒法则、Judder 频闪抑制与视觉驻留时间（Visual Dwell Time）**：
   - 在 24fps 电影标准下，水平横扫完整画幅时间 $\ge 7\text{s}$（角速度约 $6^\circ\text{–}10^\circ/\text{s}$），避免高对比边缘像素跳变引发频闪（Judder）。
   - **规则映射（`R-12`）**：`Orbit + Aim` 环绕主体时，背景角速度极高且人脑需时间融合主体三维细节，必须显著降速留足视觉驻留时间。
3. **晕动症感官冲突红线（Reason & Brand 1975; Prothero et al. 1999）**：
   - 展示型 Yaw 角速度上限 $\le 15^\circ\text{–}25^\circ/\text{s}$（平滑环绕推荐 $8^\circ\text{–}18^\circ/\text{s}$）；Pitch 角速度上限 $\le 10^\circ\text{–}15^\circ/\text{s}$；
   - 默认保持 `Roll = 0°` 水平先验防前庭冲突（仅在显式风格意图如荷兰角或动感穿行压弯时受控开放）。

---

### Level 3 · 段内电影修辞与质感层（Intra-Segment Expressive Pacing）
> **回答问题**：同样是“慢”或“快”，如何赋予镜头真实的摄影器材惯性与导演情绪？

1. **Disney 动画 12 原则的运镜映射（Thomas & Johnston, 1981）**：
   - **Slow In & Slow Out（`R-16`）**：禁止匀速启停，全部采用 S 型缓动曲线；
   - **Hold / Settle（起幅稳、落幅定，`R-16`）**：轨迹首尾保留 `0.3s–0.8s` 极慢滑行或定格呼吸感，供观众建立与消化构图；
   - **Anticipation（预备蓄力）**：在大幅 `Dolly-In` 或钻入暗拱门前极轻微减速，制造戏剧张力；
   - **Follow-Through & Critically Damped Tracking（`R-17`）**：朝向旋转采用临界阻尼跟踪，模拟真实 Steadicam / 重型云台的物理惯性收尾。
2. **叙事加速度方向（`R-18`）**：
   - **推近聚焦（`Dolly-In`）**：中段稳推、**末端渐慢（Ease-In）**，引导情绪向主体核心聚焦；
   - **拉远揭示（`Dolly-Out` / `Crane-Up`）**：**初段稳起定格**确立主体，中后段舒展加速展开全局空间。
3. **Laban 动作分析四维空间（Laban Effort Theory）→ 4 种导演风格调制**：

| 导演风格（Style） | Laban Effort 特征 | 速度基线与缓动曲线 | 起落幅与器材隐喻 |
| :--- | :--- | :--- | :--- |
| **`Contemplative`（静谧建筑）** | Sustained + Heavy + Bound | 偏慢平滑（$0.75\times$），长 S 型缓动，严格限角速度 | 长起落幅定格（`0.6–0.8s`），重型轨道车 |
| **`Epic`（史诗宏大）** | Sustained + Heavy + Direct | 稳重蓄力后舒展加速（`0.85\times`），强调仰升/拉远展开 | 稳起宏大收尾，大型电影摇臂（Technocrane） |
| **`Intimate`（叙事亲密）** | Sustained + Light + Indirect | 柔和推近、末端明显 Ease-In（`0.70\times`），轻柔云台呼吸感 | 柔和临界阻尼跟焦，手持云台 / Steadicam |
| **`Exploratory`（灵动探索）** | Sudden + Light + Free | 中快流畅（`1.10\times`）配窄口 `Dip-at-Aperture` 急收急放 | 短起落幅、响应灵敏，电影穿越机 / FPV |

---

### Level 4 · 多段宏观节奏与叙事弧线层（Macro-Rhythm & Narrative Beat Taxonomy）
> **回答问题**：用户一笔画出的多段复合轨迹（如 `Orbit → Path Follow → Weave → Orbit`），如何避免全程匀速单调，并让**同一运镜原语在不同叙事位置拍出不同节奏与呼吸感**？

![复合长镜头速度重映射对比曲线](./figures/diagram_03_kinematic_pacing_curves.svg)

#### 4.1 四大跨学科理论支柱（支撑「分段叙事节拍」设计）

1. **视觉强度曲线与对比/亲和律 — Bruce Block (2008), *The Visual Story: Creating the Visual Structure of Film, TV and Digital Media* (2nd ed., Focal Press / Routledge, Ch. 9: "Story and Visual Structure")**：
   - **核心原理（Contrast & Affinity）**：Block 提出所有视觉要素（*Space, Line, Shape, Tone, Color, Movement, Rhythm*）都服从同一规律——**对比度越大（Contrast），视觉强度越高；相似度越高（Affinity），视觉强度越低**。
   - **Visual Intensity Graph（视觉强度曲线）**：哪怕是单支连续长镜头，视觉强度也必须与叙事结构对齐，沿 **Exposition（起幅低强度/高亲和，便于观众吸收空间信息）→ Conflict / Rising Action（视觉对比逐步爬升，制造张力蓄力）→ Climax（最高视觉对比与节奏峰值，完成戏剧揭示）→ Resolution（视觉强度骤降回归平静亲和，提供心理收尾）** 演化，绝不能平铺直叙或喧宾夺主。
2. **好莱坞电影节奏的 $1/f$ 粉红噪声律 — Cutting, DeLong & Nothelfer (*Psychological Science*, 2010, 21(3): 432–439, DOI: `10.1177/0956797610361679`)**：
   - **研究方法与实证**：作者对 1935–2005 年间 **150 部好莱坞电影**做逐镜头时长自回归与功率谱分析，证明现代电影节奏的统计结构逐步逼近 **$1/f$ 粉红噪声**——与人类自然注意力起伏曲线高度契合。
   - **对本系统的启示**：观众最排斥全程恒速（单调催眠）或无规律随机变速（眩晕杂乱），而天然偏好“长周期起伏 + 局部连贯”的段间快慢交替；为每段赋予叙事节拍角色，正是将抽象的 $1/f$ 律操作化到具体轨迹段上的机制。
3. **3D 相机导航认知三态 — Jankowski & Hachet (CGF 2015, 本地已归档)** & **声明式镜头文法 — Christianson et al. (SIGGRAPH '96, *DCCL*) / Ronfard et al. (2015, *PSL*, 本地已归档)**：
   - **Jankowski & Hachet ('15)** 将 3D 空间观看任务划分为 **Exploration（探索）/ Search-Approach（趋近）/ Inspection（审视）** 三大认知原语，直接补齐了“围绕清晰可见主体做精细环视（`Inspect`）”的理论定位；
   - **DCCL ('96) & PSL ('15)** 确立了「先在离散符号层为每段赋予叙事功能/节拍，再由底层编译连续相机参数」的经典两层虚拟摄影范式。
4. **方向-速度解耦电影感实证 — Zhou et al. (2026, *DIRSPEED*, 本地已归档)**：
   - 在大规模真实电影轨迹上证明，决定运镜“导演风格与电影质感”的核心信号不是绝对空间坐标，而是**分段间的速度对比与方向-速度耦合变化**。

#### 4.2 完备六类笔触叙事节拍词表（6-Class Narrative Beat Taxonomy）

综合 **Bruce Block (2008) 视觉强度曲线（叙事轴）× Jankowski & Hachet (2015) 3D 导航认知三态（认知轴）× Cutting et al. (2010) $1/f$ 节奏律**，我们将 `Director Agent` Stage 2 对每段笔触赋予的离散叙事角色定稿为 **6 类互斥且完备的节拍词表**：

| 叙事节拍（Beat） | 理论映射 | 典型适用运镜与场景条件 | 速度档位与镜头修辞 |
| :--- | :--- | :--- | :--- |
| **`Establish`**（起幅建立） | Block *Exposition* · Jankowski *Explore* | 长镜头开场首段；全景或开场主体交代空间基准与氛围 | 偏慢稳起（`0.65–0.80×`）、高亲和低对比，便于观众建立空间地图 |
| **`Transit`**（巡航过渡） | $1/f$ 快慢对比“快段” · *Explore* | 广场、街道、走廊等连接不同兴趣区的过渡段（`Follow` / `Truck`） | 中高速流畅巡航（`0.95–1.15×`）、广角呼吸、叠加前景视差 |
| **`Build-up`**（穿隙蓄力） | Block *Rising Action* · *Approach* | 穿过双树/拱门窄隙（`Weave`）、贴近遮挡或逼近转角 | 遇孔洞按光流 $v/Z$ 减速（`Dip-at-Aperture`），制造悬念与张力爬升 |
| **`Reveal`**（戏剧揭示） | Block *Climax* · *Motivated Reveal* | 穿出遮挡后主角登场，或 `Dolly-Out` / `Pedestal` 展开宏大空间 | 视觉对比达到峰值：穿出后舒展加速或慢环主角并微推焦（Hero Zoom） |
| **`Inspect`**（凝视环视） | Jankowski *Inspection* · 2/3 & 1/6 幂律 | 围绕已可见的核心主体做精细观察（如单段或多段中的 `Orbit` 环绕） | 低速高精度驻留（`0.50–0.70×`）、遵循幂律降速、三分法锁定主体细节 |
| **`Settle`**（无主体淡出收尾） | Block *Resolution* · `R-16` Hold/Settle | 轨迹末段**无特定交互主体**、向开阔空间缓缓滑行/拉远淡出收尾 | 视觉强度平缓回落、长 `Ease-Out` 阻尼减速至静止，留白消化构图 |

> **为什么同时保留 `Inspect` 与 `Settle`？**
> - **`Inspect`** 精准覆盖“以主体为中心的环视/细看（如 `Orbit` 环绕雕塑或路灯）”，避免单段环绕被迫硬贴 `Establish` 或 `Reveal`；
> - **`Settle`** 精准覆盖“末段没有任何交互物体、仅做柔和滑出/淡出收尾”的笔触段（而当末段本身围绕主角揭示时，则标为 `Reveal` 并由 Level 3 的段尾阻尼定格完成收尾）。

#### 4.3 经典多段复合运镜的宏观节奏弧线与量化指标
- **探索 → 驻留 → 揭示（`Follow → Inspect/Orbit → Weave → Reveal`）**：中快巡航“略读”（`0.95–1.15`） → 环绕主体慢速“精读”（`0.55–0.70`） → 入拱门减速蓄力、穿出加速豁然开朗（`Dip → EaseOut`）；
- **近景凝视 → 淡出收尾（`Inspect → Settle`）**：近距慢环看细节 → 向开阔空间缓升/后拉柔和淡出；
- **量化衡量指标（衔接 `08_evaluation_survey_and_metrics.md`）**：
  - **Pacing Contrast Index（PCI，节奏对比度）**：重点展示段与过渡巡航段的有效速度比值（理想区间 `1.5–2.8`，匀速基线为 `1.0`）；
  - **Jerk / Snap 平滑度**、**峰值角速度合规率**、**过孔光流峰值抑制比**。

---

## 四、`Director Agent` 三阶段工作流架构（从离散分段定标到连续三场编译）

在三 Agent 系统（`Surveyor` → `Navigator` → `Director`）中，**`Director Agent` 负责把上游的「场景语境」与「离散分段路径」升维为具备电影节奏与艺术质感的后三个表达场（朝向视线 `o`、运动学速度 `v`、连续光学 `f`）**。

遵循真实摄影指导（DoP）**「先定全局基调 → 再按离散段把叙事与物理准则全部定死 → 最后编译为光滑连续场」**的工作逻辑，`Director Agent` 采用严密的 **3 阶段工作流**：

```text
Inputs:
  • 来自 Surveyor Agent：G_scene（氛围风格 atmosphere、视角模式、Occlusion 遮挡边、Aperture/Corridor 宽度）
  • 来自 Navigator Agent：M_path JSON [S_1..S_K]（每段 position 原语、粗朝向 Forward/Aim/Lock、targetSubject）
  │
  ▼  Stage 1 · 视觉基调与导演风格锚定（Global Style & Skill Routing）
     • 读取 Surveyor 的场景氛围与画面风格，确立整支镜头的导演风格先验
       （Laban 四维风格：Contemplative / Epic / Intimate / Exploratory，基准速度、基准焦段、默认 Roll=0° 先验）
     • 动态挂载对应的模块化 Skills（Style Skill / Motion Rhetoric Skills / Optical Zoom Skill）
     → 输出：Global Style Profile
  │
  ▼  Stage 2 · 离散分段导演编排与物理感知定标（Discrete Per-Segment Choreography & Grounding）
     • 读取 Navigator 的分段路线 JSON [S_1..S_K] + Surveyor 的空间拓扑与几何尺度
     • 在离散分段层面，把「宏观叙事弧线」与「物理运动学/感知约束」前置绑定、一次性定死：
       1. 宏观叙事弧线（Level 4）：给每段赋予 6 类叙事节拍角色（Establish / Transit / Build-up / Reveal / Inspect / Settle），
          依据 Bruce Block 视觉强度曲线、1/f 律与 DIRSPEED 分配段间快慢对比与时长权重；
       2. 物理与感知准则前置按段绑定（Level 1 & Level 2）：
          - Orbit 缠绕段      ──▶ 绑定 2/3 & 3D 1/6 幂律 + 视觉驻留降速
          - Weave 穿孔段      ──▶ 绑定光流 v/Z 过孔减速（Dip-at-Aperture，读 Surveyor 门宽）
          - Path/Truck 巡航段 ──▶ 绑定 ASC 7 秒法则 & 角速度舒适上限
          - Occlusion 遮挡段  ──▶ 绑定前景运动视差 / 前景擦除揭示（读 Surveyor 遮挡边）
       3. 段内修辞意图定标（Level 3）：确定每段的三分法构图偏移、Disney 缓动形态、起落幅定格与焦距呼吸方向
     → 输出：离散分段导演决策表（Discrete Beat & Constraint Spec）
  │
  ▼  Stage 3 · 离散到连续的三场编译（Discrete-to-Continuous 3-Field Synthesis）
     • 将 Stage 2 敲定的离散分段决策 + 段间衔接点 J_{k,k+1}，确定性编译为 3 条光滑无跳变的连续场：
       ├─ ② 连续朝向与视线场 o(u_k)：细化粗朝向 → 三分法构图、视线提前量、临界阻尼 SLERP 过渡、默认 Roll=0° 先验
       ├─ ③ 连续运动学速度场 v(u_k)：在 Stage 2 设定的幂律/光流速度包络内，用 Disney 缓动 / L1 定格 / Minimum-Snap 合成连续速度曲线
       └─ ④ 连续光学焦距场 f(u_k)：耦合速度场与情绪重心（Igarashi SDAZ + CineMPC），合成呼吸感连续变焦曲线
     → 输出：完整的连续三场导演表征 M_directed（交给下游 3D / Blender 编译 7 参数）
```

### 各阶段职责与决策边界对照

| 阶段 | 主导机制 | 输入依赖 | 核心决策内容 | 阶段产物 |
| :--- | :--- | :--- | :--- | :--- |
| **Stage 1**<br>全局风格锚定 | VLM + Style Skill 路由 | `Surveyor` 的 `atmosphere` 与画面风格 | 确立全局情绪底色、Laban 风格档位、基准焦段/速度与模块化 Skill 挂载清单 | `Global Style Profile` |
| **Stage 2**<br>离散分段编排与物理定标 | VLM + Pacing / Rhetoric Skills | `Navigator` 的 `[S_1..S_K]` + `Surveyor` 的拓扑/门宽 | ① 分配宏观起承转合与段间时长/速度对比；<br>② **前置绑定每段必须服从的 2/3 幂律、光流减速、ASC 7s、前景遮挡美学** | `Discrete Beat & Constraint Spec`（离散分段完整蓝图） |
| **Stage 3**<br>离散→连续三场编译 | 确定性数学 / 样条与优化求解 | Stage 2 离散决策表 + 段间衔接 $J_{k,k+1}$ | 将离散分段约束编译为 $C^2$ 光滑、零跳变的连续视线场 $o(\bar{u}_k)$、速度场 $v(\bar{u}_k)$、光学场 $f(\bar{u}_k)$ | `M_directed`（直接对接下游 3D/Blender） |

> **核心架构亮点（为什么物理约束放 Stage 2 而不是事后修补？）**：
> 2/3 幂律、过孔光流减速、视觉驻留并非“画完曲线再事后限幅的补丁”，而是决定每段时长权重与呼吸感的**前置设计约束**。**Stage 1–2（离散推理层）**把风格、叙事与物理准则按段全部对齐定死后，**Stage 3（连续编译层）**再统一把离散段缝合为连续光滑的 `o / v / f` 三场——既保证了 VLM 不必硬算连续浮点数，又保证了最终输出天然满足电影质感与物理舒适度。

---

## 五、统一节奏参数词典（为下一阶段编写 Pacing Skill 预留的干净接口）

> *注：本节仅定义理论到参数的映射规范，供确认后再正式落地编写模块化 `pacing` Skill。*

| 运镜原语（Position） | 默认速度档位 (`speedTier`) | 相对增益 $K_{\text{rel}}$ | 默认段内缓动曲线 (`easingProfile`) | 核心驱动理论层 |
| :--- | :--- | :---: | :--- | :--- |
| **`Orbit`（平面 / 螺旋）** | `Slow`（螺旋 `VerySlow`） | `0.55–0.70`（螺旋 `0.45–0.60`） | `EaseInOut_CurvatureSlowdown` | L1 幂律 + L2 ASC 7s & 驻留时间 |
| **`Weave`（穿孔 / 绕障）** | `SlowToMedium` | `0.60–0.80` | `DipAtAperture_EaseOut` | L2 光流 $v/Z$ + L3 蓄力揭示 |
| **`Dolly`（推近 / 拉远）** | `SlowToMedium` | `0.65–0.85` | 推近 `EaseIn_Focus` / 拉远 `EaseOut_Reveal` | L3 叙事加速度方向 + Hold/Settle |
| **`Pedestal`（升降）** | `SlowToMedium` | `0.65–0.80` | `EaseInOut_Symmetric` | L2 Pitch 红线 + L3 摇臂惯性 |
| **`Truck`（横移）** | `Medium` | `0.80–0.95` | `SmoothCruise_Parallax` | L2 7s 法则 + 前景三层视差 |
| **`Path Follow`（跟随）** | `MediumToFast` | `0.90–1.15` | `CurvatureAdaptive_Cruise` | L1 2/3 幂律 + L4 $1/f$ 节奏对比 |

---

## 六、`Director Agent` Stage 3 数学建模：离散分段到三大连续场的确定性编译

本节专门给出 `Director Agent` **Stage 3** 的精确数学建模方案——如何在**不改动空间路径 $P_k(\bar{u}_k)$** 的前提下，将 Stage 2 产出的离散分段导演决策表，按因果顺序确定性编译为三条 $C^1/C^2$ 光滑连续场，最终输出 7 参数电影轨迹 $(p(t), q(t), f(t))$。

### 6.1 因果编译依赖（先速度场，再视线场与光学场）

```text
Stage 2 离散分段决策（每段速度档位 K_k、幂律/光流包络、构图偏移、变焦意图）
        │
        ▼
  [③ 速度场 v(u_k)] ──▶ 沿路径弧长积分得到全局时钟 t(u_k)
        │                      │
        ├──────────────────────▼
        │               [② 视线场 o(u_k) → q(t)]（注视点轨迹 + 临界阻尼 + 默认 Roll=0°）
        ▼
  [④ 光学场 f(u_k) → f(t)]（耦合速度 v、曲率 κ 与导演意图，速率限幅平滑）
        │
        ▼
  输出 7 参数连续电影轨迹：( p(t), q(t), f(t) )
```

---

### 6.2 场 ③：连续运动学速度场 $v(\bar{u}_k) \to$ 时间重映射 $t(\bar{u}_k)$

遵循 **Kunz & Stilman (RSS '12)** 的相平面速度包络思想与 **Roberts & Hanrahan (SIGGRAPH '16)** 的路径-时间解耦范式，分三步构建：

1. **物理与感知速度上限包络 $v_{\text{env}}(\bar{u}_k)$**：
   对每段局部进度 $\bar{u}_k \in [0, 1]$，取 Stage 2 前置绑定的三条约束的逐点最小值：
   $$v_{\text{env}}(\bar{u}_k) = \min\!\Big(\underbrace{v_{\text{base}} \cdot K_k}_{\text{导演风格与宏观档位}},\;\; \underbrace{c_1\,\kappa(\bar{u}_k)^{-1/3}|\tau(\bar{u}_k)|^{-1/6}}_{\text{3D 1/6 生物运动幂律}},\;\; \underbrace{\alpha_{\text{flow}}\, Z_{\min}(\bar{u}_k)}_{\text{过孔光流 } v/Z \text{ 安全上限}}\Big)$$
   - 直道巡航（$\kappa \to 0$、$Z_{\min}$ 大）走导演档位速度；`Orbit` 缠绕/螺旋上升段由幂律项自动压低速度；`Weave` 穿孔段因 $Z_{\min}$ 骤降自动形成 `Dip-at-Aperture` 减速谷。
2. **段内缓动与段间 $C^2$ 光滑缝合**：
   - 整条镜头的首段起点（$S_1$）与末段终点（$S_K$）乘上 Disney S 型起落幅缓动（保留 `0.3–0.8s` 的 $L_1$ 定格呼吸感）；
   - 在段间交界点 $J_{k, k+1}$ 处，利用三次 Hermite 样条（或 Minimum-Snap 二次规划）强制满足速度连续 $v_k(1) = v_{k+1}(0)$ 与加速度连续，彻底消除换段顿挫。
3. **弧长积分得到时间重映射 $t(\bar{u}_k)$**：
   $$t(\bar{u}_k) = t_{k-1} + \int_0^{\bar{u}_k} \frac{\|P_k'(u)\|}{v(u)}\,\mathrm{d}u$$
   直接映射为任意时刻 $t$ 的相机空间位置 $p(t)$（在 Blender 中对应写入路径 `eval_time` F-Curve）。

---

### 6.3 场 ②：连续朝向与视线场 $o(\bar{u}_k) = (\mathbf{d}(\bar{u}_k), \rho(\bar{u}_k)) \to q(t)$

**核心原则**：不直接对欧拉角插值（易将主体甩出画面），而是先构造连续的**虚拟注视点轨迹（Look-At Target Field）$\mathbf{g}(\bar{u}_k)$**，再解算四元数：

1. **段内理想注视点 $\mathbf{g}_k(\bar{u}_k)$**（细化 `Navigator` 粗朝向）：
   - **`Aim` 模式**（如 `Orbit` 路灯/水果车）：$\mathbf{g}_k(\bar{u}_k) = \mathbf{p}_{\text{subject}} + \boldsymbol{\delta}_{\text{RoT}}(\bar{u}_k)$（锁定主体锚点 + 三分法构图偏移）；
   - **`Forward` 模式**（如 `Path Follow` / `Weave`）：$\mathbf{g}_k(\bar{u}_k) = P_k(\bar{u}_k + \Delta u_{\text{lead}})$（**视线提前量 Look-Ahead**，提前看向前方弯道）；
   - **`Lock` 模式**（如 `Truck` 横移）：保持固定参考朝向向量 $\mathbf{d}_k$。
2. **段间云台惯性转头（$J_{k, k+1}$ 衔接）**：
   - 在段间过渡窗 $[1-\epsilon, 1] \cup [0, \epsilon]$ 内，对注视点轨迹 $\mathbf{g}(t)$ 施加**临界阻尼弹簧（Critically Damped Tracking）**或 **Minimum-Jerk 多项式过渡**，模拟真实 Steadicam 云台的无过冲平顺转头。
3. **零横滚基准姿态 + 独立横滚场 $\rho(t)$ + 角速度限幅**：
   - 由 $p(t)$ 与光滑注视点 $\mathbf{g}(t)$ 唯一解算零横滚基准四元数 $q_0(t)$（`Roll = 0°` 为默认水平先验）；
   - 叠加独立标量横滚场 $\rho(t)$（稳重风格 $\rho(t) \equiv 0$；动感穿行风格允许 $\rho(t) \propto \kappa(t)v(t)$ 产生自然压弯角）；
   - 在时间轴上施加角速度舒适软限幅（展示型 Yaw $\le 20^\circ/\text{s}$，Pitch $\le 15^\circ/\text{s}$），得到最终连续四元数 $q(t)$。

---

### 6.4 场 ④：连续光学焦距场 $f(\bar{u}_k) \to f(t)$

遵循 **Igarashi & Hinckley (UIST '00)** 的速度自适应自动变焦（SDAZ）与 **CineMPC (2024)** 的内参联合建模思想，实现**零硬编码帧号**的连续呼吸感变焦：

$$f(\bar{u}_k) = \text{Clip}\!\Big(\underbrace{f_{\text{base}}}_{\text{风格基准焦段}} \;+\; \underbrace{w_v \cdot \big(\bar{v}_{\text{ref}} - v(\bar{u}_k)\big)}_{\text{SDAZ：快移拉广、慢看推近}} \;+\; \underbrace{w_\kappa \cdot \hat{\kappa}(\bar{u}_k)}_{\text{高曲率环绕微推焦}} \;+\; \underbrace{w_{\text{intent}} \cdot \psi_k(\bar{u}_k)}_{\text{导演叙事变焦意图}},\;\; f_{\min},\, f_{\max}\Big)$$

- 最后在时间轴上对 $f(t)$ 施加**变焦速率平滑约束**（例如 $|\dot{f}(t)| \le 4\text{ mm/s}$），避免焦距突变引起视觉疲劳；
- **局部编辑零维护**：因为三条连续场均定义在分段局部参数 $\bar{u}_k \in [0, 1]$ 与连续物理量之上，用户微调任意一段草图后，速度、视线与焦距呼吸曲线均自动重算且保持段间连续。

---

## 七、直接可用的论文 Method 论证模板（中英对照）

> **中文论文 / 汇报话术**：
> 为克服匀速轨迹播放带来的机械感与眩晕问题，我们构建了由微及宏的**四层电影节奏理论框架**：在微运动学层引入生物运动 2/3 与 3D 1/6 幂律及高阶平滑优化（Roberts & Hanrahan '16, Galvane '15）；在视觉感知层结合光流稳定性（Argelaguet '10）、ASC 7 秒法则与晕动症角速度包络实现环绕驻留降速与过孔减速；在段内表达层融合 Disney 缓动/定格/阻尼原则与 Laban 四维风格质感；在宏观层依据好莱坞 $1/f$ 节奏律（Cutting '10）与 DIRSPEED 动力学洞见（Zhou '26），在多段可编辑中间层中独立雕塑段间快慢对比，使速度调整与空间路径完全解耦。

> **English Paper Snippet (Ready for SIGGRAPH Method Section)**:
> *To transform geometrically valid paths into expressive cinematographic motion, we organize camera timing into a **four-level cinematic pacing framework** decoupled from spatial geometry: (1) **micro-kinematics**, governed by the 2D two-thirds and 3D one-sixth biological power laws alongside high-order smoothness optimization (Galvane et al. 2015; Roberts & Hanrahan 2016); (2) **perceptual envelopes**, enforcing optical-flow stability at apertures (Argelaguet & Andújar 2010), visual dwell time during orbits (ASC 7-second rule), and angular-velocity comfort bounds; (3) **intra-segment expressive dynamics**, mapping Disney easing/settle/damping principles and Laban Effort dimensions onto directorial styles; and (4) **macro-rhythm**, allocating inter-segment pacing contrast inspired by Hollywood $1/f$ temporal structure (Cutting et al. 2010) and decoupled motion dynamics (Zhou et al. 2026).*
