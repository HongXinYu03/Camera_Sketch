# 支柱二：虚拟摄影控制、构图理论与经典电影镜头语法（完整图文精讲版）

> **本文定位**：系统梳理计算机图形学（SIGGRAPH / TOG / Eurographics）过去近 40 年在“虚拟相机控制与电影摄影”上的完整技术脉络，以及电影学院经典镜头语法。每一篇核心工作都会讲清三个问题：**① 它当时想解决什么痛点？ ② 核心思路直观上是怎么做的？ ③ 怎么直接用到我们的 `2D 草图 → VLM → Blender` 项目里？**

---

## 一、全局鸟瞰：Christie et al. (CGF 2008) 原文真实分类体系

在 2008 年的领域权威综述（**Christie, Olivier & Normand, CGF 2008**, *Camera Control in Computer Graphics*, Vol. 27, No. 8, pp. 2197–2218；原文已归档至 [Christie_Olivier_Normand_2008_Camera_Control_CGF.pdf](./papers/01_cinematography_and_christie/Christie_Olivier_Normand_2008_Camera_Control_CGF.pdf)）中，作者将图形学中的相机控制方法严谨划分为 **两大主干（Sec. 4 交互式 vs Sec. 5 自动/声明式）× 七个子类**，并在第 6 节专门讨论了贯穿全领域的 **Occlusion（视线遮挡管理）**：

![Christie, Olivier & Normand (CGF 2008) 原文真实分类体系：两大主干 × 七个子类](./figures/diagram_02b_christie_paradigms.svg)

#### 原文支撑截图：Figure 11（第 15 页 / p. 2211）

![Christie et al. (CGF 2008) Fig. 11 — 声明式/自动相机控制方法的二维分类象限](./figures/christie2008_fig11_classification.png)

> **原文 Figure 11 讲解（p. 2211）**：
> 在总结完第 5 节的自动/声明式（Declarative）相机控制方法后，Christie 等人给出了这张经典的**二维分类坐标图**：
> - **横轴（Discrete 离散 ↔ Continuous 连续）**：离散方法通过规则网格或随机采样测试候选机位以降低 7-DoF 搜索复杂度；连续方法则在连续空间域中直接求解所有可行配置；
> - **纵轴（Constraint Solving 硬约束求解 ↔ Optimization 软目标优化）**：纯优化方法属于软求解（最小化违背程度的损失函数，可能陷入局部最优）；纯约束满足属于硬求解（穷举可行域，保证给出满足全部条件的解集或证明无解）。

#### 从 Christie (2008, Sec. 7, p. 2213) 原文三大瓶颈，如何自然引出我们的方法？

![Christie (CGF 2008, p. 2213) 原文三大核心瓶颈引出本文架桥方法](./figures/diagram_02d_bridging_two_branches.svg)

> **原文直接引证（Christie et al., CGF 2008, Sec. 7 Conclusion, p. 2213）**：
> 原文总结了当时交互式（Sec. 4）与自动/声明式（Sec. 5）共同面临的三大未解难题，恰好直接指向了本文的架构设计：
> 1. **停留在纯几何、缺乏路径电影质感**：*"Higher-level problems include the **cinematographic nature of the path** and the narrative goals... both in interactive and automated approaches."*
> 2. **亟需基于物体功能与关系的高层语义控制**：*"Indeed, properties need to be specified at a **(higher) semantic level, i.e. based on the nature of the functionality and the relationship between the objects**."*（直接呼应我们的 **Gibson 生态可供性**！）
> 3. **电影词库必须用语义信息增强几何数据**：*"The successful exploitation of such a lexicon requires the **augmentation of geometric data with semantic information**."*（直接呼应我们的 **VLM + 导演美学 Skill**！）
>
> 因此，本文在入口继承 **Sec. 4** 的 2D 草图交互掌控力，中间用 **VLM + Affordance + 美学 Skill** 完成原文呼吁的“语义增强几何”，出口继承 **Sec. 5.4** 的连续约束优化在 Blender 中编译出电影级轨迹。

---

## 二、图形学相机控制的四大先驱基石（1988–1996）

在 Marc Christie 集大成之前，SIGGRAPH 领域有 4 篇奠基性工作确立了“虚拟相机不是普通几何物体，而是摄影机”的底层思维。理解这 4 篇，就能看懂后面所有论文的源头：

### 1. Blinn (1988) — *Where Am I? What Am I Looking At?*（航天器构图问题）
- **当时遇到什么痛点**：1980 年代 Jim Blinn 给 NASA 做旅行者号飞越土星的科学动画，需要把土星和探测器同时漂亮地框在画面里。当时动画师只能盲调相机的 $(x, y, z)$ 和旋转角，调一下跑偏一次，极其痛苦。
- **核心思路**：Blinn 提出了一个反直觉的**逆向思维**——不要先猜相机在哪，而是**先规定“土星在 2D 屏幕上应该占多大、放在哪个像素位置”**，再由数学公式反推出相机应该停在 3D 空间的哪里。
- **对我们的启发**：确立了虚拟摄影的第一条铁律——**屏幕空间构图（Screen-Space Framing）优先于世界坐标**。这也是为什么我们让 VLM 输出 2D 原图上的 `targetAnchor`、`Center / RuleOfThirds` 和景别，而不是让 VLM 去猜抽象的 3D 世界坐标。

### 2. Gleicher & Witkin (SIGGRAPH 1992) — *Through-the-Lens Camera Control*

![Gleicher & Witkin (SIGGRAPH 1992) Fig. 1–2 — 在 2D 镜头画面里直接约束角点反解 3D 相机运动与变焦](./figures/gleicher1992_fig1_2_through_the_lens.png)

- **当时遇到什么痛点**：Blinn 只解决了静态单帧构图，如果用户在动态交互时想把画面里的物体从左边拖到右边，怎么让 3D 相机跟着自然移动？
- **核心思路**：让用户**直接透过镜头看到的 2D 画面（Through-the-Lens）去拖拽或固定画面上的特征点**。系统利用相机投影的微分关系（雅可比矩阵），自动算出“要让这些 2D 点按用户希望的方式移动，3D 相机最少需要怎么平移和旋转”（最小二乘解），就像用手直接捏着画面在操控背后的 3D 摄影机。
- **对我们的启发**：**这篇论文是“在 2D 图像平面上直接控 3D 相机”的绝对鼻祖！** 区别在于 1992 年只能拖几个几何控制点、不懂场景语义；而我们的系统允许用户在 2D 原图上随手画一条长草图，由 VLM 结合场景语义与物理可供性，把 2D 交互升级到了“内容感知（Content-Aware）”的新阶段。

### 3. Drucker & Zeltzer (1994/1995) — *CamDroid: Intelligent Camera Control*
- **当时遇到什么痛点**：真实 3D 场景里有很多障碍物（柱子、墙壁），如果只管构图不管避障，相机很容易撞墙，或者目标走到柱子后面被挡住。
- **核心思路**：把相机控制拆成一个个**可自由组合的“行为模块（Camera Modules）”**——比如“保持和主角距离 3 米”、“避开场景障碍”、“视线不能被挡住”，然后把它们放进统一的约束优化器里一起求解。
- **对我们的启发**：直接启发了我们的**模块化思想**——VLM 端用模块化美学 Skill 表达不同意图，Blender 端把这些意图拆解成独立的约束模块（防穿模净空、孔洞居中、视线防遮挡、地平线锁定）来执行。

### 4. He, Cohen & Salesin (SIGGRAPH 1996) — *The Virtual Cinematographer*
- **当时遇到什么痛点**：前面三篇都只管“单个镜头怎么算对”，但真实电影是由一套套成熟套路（比如对话时的过肩反打、人物走动时的跟拍切换）组成的。
- **核心思路**：微软研究院的团队直接把电影教材里的经典拍法，编码成了有限状态机——他们称之为 **Film Idioms（电影惯用镜头范式）**。每个 Idiom 内部封装了该用什么景别、机位放哪、什么时候切换，像搭积木一样根据剧情自动拼接。
- **对我们的启发**：**这就是我们把一条连续长笔触切分成多个有序 `Segments`（如 `Orbit → Path Follow → Weave`）的经典先例！** 电影长镜头从来不是一团杂乱的数值曲线，而是若干经典运镜 Idiom 的有序衔接。

---

## 三、Marc Christie 团队的现代虚拟摄影体系（2008–2024）

Marc Christie 团队把上述零散思想系统化、数学化，并一路推进到了交互助手、无人机摄影和现代深度学习/数据集时代。下面逐个拆解他最核心的 **6 大机制与成果**：

### 机制一：Toric Space（环形构图流形）—— Lino & Christie (SIGGRAPH 2015)

![Galvane & Christie 2018 Fig. 3 — Drone Toric Space 参数化流形](./figures/galvane2018_fig3_toric_space.png)

> **核心原理与图解**：
> - **解决什么痛点**：3D 相机有 6 个自由度 $(x, y, z, \text{yaw}, \text{pitch}, \text{roll})$，但你想“绕着主角 $A, B$ 转一圈、同时保持两人在屏幕上的构图位置不变”时，这 6 个数必须复杂地非线性联动，优化极容易卡死或算得很慢。
> - **直观几何直觉**：给定两个关注目标 $A, B$（或单个主体的左右边界），所有能把它们正好投影到期望屏幕位置上的 3D 相机点，在空间里恰好组成一个**苹果/甜甜圈形状的 2D 曲面（Toric Manifold，见上图顶部）**！
> - **展开成 2D 语义地图（见上图底部）**：把曲面按水平角 $\theta$ 和俯仰角 $\varphi$ 铺平，按电影的 **180° 轴线（180° line）** 清晰切成 3 种经典机位区：绿色 `External`（过肩外反拍）、橙色 `External-Apex`（斜侧视角）、黄色 `Apex`（正面中立全景）。只要在这个 2D 平面上移动一个点，对应的 3D 相机位姿就唯一确定且构图永远不乱。
> - **怎么用到本项目**：证明了**绝不要让 VLM 直接输出裸的 3D 坐标 $(x,y,z)$**，而应让 VLM 在高层的构图与视角语义空间（`Orbit + Aim`、`Center / RuleOfThirds`、`LowToEye`）做决策，再交给下游几何求解器落地。

---

### 机制二：$C^1$ 连续安全流形替换 —— Galvane, Lino & Christie (SIGGRAPH 2018)

![Galvane & Christie 2018 Fig. 4 — 红色危险区自动替换为绿色 C1 连续安全曲面](./figures/galvane2018_fig4_safety_surface.png)

> **核心原理与图解**：
> - **解决什么痛点**：如果只按理想的 Toric 构图曲面走（黑线），相机有时会离目标太近，闯入实体内部（穿模）或贴脸导致严重畸变。
> - **直观做法**：围绕目标画一个**安全距离球（浅红色禁区，半径 $d_S$）**。凡是原始黑线闯进红区的地方，系统自动把它替换成**与原曲面 $C^1$ 切线光滑相切的绿色外包络球面（Green Safe Surface）**。这样既绝对不会撞上物体，又不会在绕开瞬间出现生硬的折角抖动。
> - **怎么用到本项目**：完美打通了 **支柱一（Gibson 防穿模安全半径 $r_{\text{safe}}$）** 与 **支柱二（Christie 构图）**——Blender 端把 2D 草图升维成 3D 轨迹时，凡是靠近纪念碑/柱子过近的控制点，直接光滑外推到安全包络面上。

---

### 机制三：地平线零滚转（Roll = 0°）与地面/高度禁区 —— Galvane et al. (SIGGRAPH 2018)

![真实场景还原：蓝区歪地平线 vs 红区水平构图 vs 紫区撞地撞顶](./figures/diagram_02c_roll_and_height_intuition.svg)

> **先看上面这张场景还原图，再对照下面原论文的热力图 Fig. 6，瞬间秒懂**：
> - **左格（对应 Fig. 6 蓝色区域）**：相机为了把 $A, B$ 塞进指定屏幕坐标，被迫歪头拍，**拍出来的画面地平线斜了 18°**，看两秒就头晕；
> - **中格（对应 Fig. 6 红色窄带）**：只有站在这些机位，相机才能**端平拍摄（`Roll = 0°`）且同时把 $A, B$ 稳稳放在三分线上**；
> - **右格（对应 Fig. 6(c) 紫色禁区）**：数学上算出来的 Toric 曲面有高有低，低于 `0.5m` 会钻进地板，高于 `4.5m` 会撞天花板，必须把紫色禁区抠掉。

![Galvane & Christie 2018 Fig. 6 — Toric 空间中的零滚转（红色）优化与地面/高度约束](./figures/galvane2018_fig6_roll_minimization.png)

> **核心原理与图解（3 步看懂这张热力图）**：
> - **① 什么是 Roll？** 想象横屏拿手机拍照：左右转是 Yaw，抬头低头是 Pitch，**把手机歪斜过来导致地平线倾斜就是 Roll（滚转角）**。专业电影除特技外必须保持 `Roll = 0°`（地平线水平）。
> - **② 为什么不能随便设 `Roll = 0°`，还要画热力图找红线？** 因为一旦你硬性要求“两个目标 $A, B$ 必须严丝合缝地落在屏幕指定位置”，相机站到 Toric 曲面上的某一点 $(\theta, \varphi)$ 时，它的朝向就被几何关系锁死了——在**蓝色区域**的机位虽然能满足构图，但相机被迫严重歪头（`|Roll|` 很大）；只有落在**红色窄带**的机位，才能**同时满足“构图完美”和“地平线水平（`Roll ≈ 0°`）”**。
> - **③ 图 (c) 的紫色禁区是什么？** 立体曲面有高有低：底部紫色圈 `< 0.5m` 代表机位太低会**擦地/穿地**，顶部紫色区 `> 4.5m` 代表太高会**撞天花板**。所以最终合法机位必须**踩在红线上，同时绕开紫色禁区**。
> - **怎么用到本项目**：直接支撑我们 Blender 端的两条硬底线——相机 `Up` 向量强制锁死对齐世界 $Z$ 轴（`Roll = 0°`），且所有轨迹点必须保持在地面安全净空（$z(t) \ge z_{\text{ground}} + h_{\min}$）与顶部边界之内。

---

### 机制四：视线遮挡检测与提前预判 —— Galvane (2018) & Burg, Lino, Christie (2020)

![Galvane & Christie 2018 Fig. 10 — 3D Toric 空间中的视锥与构图区域遮挡冲突检测](./figures/galvane2018_fig10_visibility_conflicts.png)

> **核心原理与图解**：
> - **看什么**：浅蓝色扇形是相机的 3D 视锥（Frustum），橙色/绿色扇区是合法的构图机位区。系统检测视锥与障碍/其他机位是否相交，第一时间发现遮挡冲突。
> - **2020 年进阶版（*Real-time Anticipation of Occlusion*）**：Burg & Christie 进一步提出**提前预判遮挡**——如果按当前速度走，1 秒后主角会被前面那根柱子挡住，相机就**提前平滑抬高或外绕**，而不是等主角已经消失在柱子后面了才手忙脚乱地猛拐。
> - **怎么用到本项目**：对应我们美学 Skill 里的 `occlusionPolicy`：环绕展示段用 `MaintainLineOfSight`（Blender 端 Raycast 持续检测并微调高度避遮挡）；横向平移段若只是极短时掠过前景树干，则用 `AllowForegroundWipe` 刻意保留为电影感极强的前景擦除转场。

---

### 机制五：形式化镜头文法 —— Prose Storyboard Language (PSL, Ronfard & Christie 2015)

![Ronfard & Christie 2015 Fig. 1 — 经典电影长镜头在 PSL 中的层次化语法树](./figures/ronfard2015_fig1_psl_complex_shot.png)

> **核心原理与图解**：
> - **解决什么痛点**：导演和程序员之间存在语言鸿沟——导演说“先高位全景交代街景，再左摇跟拍主角走过报亭”，计算机听不懂。
> - **核心思路**：PSL 设计了一套**人机都能读懂的上下文无关镜头语法**。上图把一段经典电影长镜头解析成了清晰的语法树：`Composition（构图状态）→ CameraTo（运镜转移）→ Composition → CameraTo → Composition`。
> - **怎么用到本项目**：**这就是我们让 VLM 输出多段结构化 JSON（`segments: [Seg 1, Seg 2, Seg 3]`）的形式语言学直接源头！** 每一段 JSON 就是一个现代 VLM 版的 PSL 节点。

---

### 机制六：从“智能助手”到“风格与控制的平衡” —— Christie 团队的演进三部曲
除了上面 5 个几何与文法机制，Marc Christie 还有 3 项直接启发我们**产品形态与美学 Skill** 的重要工作：
1. ***The Director's Lens* (Lino, Christie et al., ACM MM 2011)**：
   - 提出“**AI 虚拟摄影助手**”理念——不是让 AI 取代人，而是让导演手持一台**带 7 寸触摸取景屏与 3-DoF/6-DoF 动作追踪的手持虚拟摄像机（Handheld Motion-Tracked Camera Rig）**，像扛真摄像机一样在空间里走动取景，同时 AI 后台按电影构图与连续性规范实时推荐多个候选机位供导演挑选与微调。

![Lino & Christie 2011 Fig. 1 — Director's Lens 智能摄影助手的候选机位建议界面](./figures/lino2011_fig1_directors_lens.png)

> **图解（*Director's Lens* Fig. 1）**：界面按**景别（Extreme Long → Extreme Close-Up）× 机位仰俯角（High / Medium / Low）**实时把 AI 计算出的专业机位摆成矩阵，右侧还能勾选电影规则过滤器（如 180° 轴线 `line of interest`），用户选中后再微调——这与我们“用户画草图 + AI 给出导演级 `Redrawn Stroke` 建议 + 用户确认/微调”的人机共创模式一脉相承。
2. ***Camera-on-Rails* (Galvane, Christie, Lino & Ronfard, MIG 2015)**：
   - 发现虚拟相机如果完全自由飞，画面往往轻飘飘的像游戏视角；真实电影之所以有“质感”，是因为摄影机架在**物理轨道（Rails / Dolly）**上，受光滑几何约束与惯性限制。

![Galvane & Christie 2015 Fig. 1 — 从粗糙红色原始轨迹拟合出蓝色三次贝塞尔摄影轨道并优化速度与朝向](./figures/galvane2015_fig1_camera_on_rails.png)

> **图解（*Camera-on-Rails* Fig. 1）**：图中**红线**是粗糙的原始理想机位序列，**蓝线**是系统用**三次贝塞尔曲线（Cubic Bézier）**拟合出来的光滑虚拟摄影轨道，再在蓝色轨道上单独优化**速度与朝向**——这和我们前端“红线手绘 → 平滑三次贝塞尔曲线”以及 Blender 端“空间路径 $P(s)$ 与时间速度 $s(t)$ 解耦优化”的工程哲学完全一致！
3. ***Example-Driven Virtual Cinematography* (SIGGRAPH 2020) & *Camera Keyframing with Style and Control* (SIGGRAPH Asia 2021)**：
   - 这两篇直面虚拟摄影最核心的矛盾：**既要保留真实电影的艺术风格（Style），又要严格听从用户的空间/时间约束（Control）**。

![Jiang & Christie 2020 Fig. 1 — 从 3 段真实电影提取不同运镜风格并迁移到同一 3D 场景](./figures/jiang2020_fig1_example_driven.png)

> **图解（SIGGRAPH 2020 Fig. 1）**：左边输入 3 段不同风格的真实电影片段（黄、红、蓝），中间是在**完全同一个 3D 场景**里自动生成的 3 条截然不同的相机轨迹，右边是渲染出的 4 个关键帧——直观展示了“同一个场景，可以拍出完全不同的导演风格”。

![Jiang & Christie 2021 Fig. 1 — 左侧电影风格 + 中间红色用户关键帧约束 → 右侧可控风格化镜头](./figures/jiang2021_fig1_style_control.png)

![Jiang & Christie 2021 Fig. 2 — Gating LSTM 风格编码 + 关键帧与速度约束的生成架构](./figures/jiang2021_fig2_architecture.png)

> **图解（SIGGRAPH Asia 2021 Fig. 1 & Fig. 2）**：在 2020 版基础上，2021 版加入了**红色关键帧（User-defined Keyframes）和速度约束（Velocity）**——用 Gating LSTM 把参考电影压缩成 `Style Code`，再和用户的空间/速度约束一起喂给自回归生成器，让生成的轨迹**既忠实于用户的约束，又带着电影风格**。
> - **与我们项目的核心演进对比**：他们需要用户**先去找参考电影片段**、还要在 3D 里**手动摆放红色关键帧**；而我们用 **2D 单图一笔草图（极简 Control）+ 模块化导演美学 Skill（可解释、免参考视频的 Style）**，用完全不同的路径解决了同一个核心矛盾！

---

## 四、斯坦福无人机摄影（Joubert & Roberts 2015–2016）与经典电影语法

### 1. Joubert, Roberts & Hanrahan (SIGGRAPH 2015 / 2016) — *Drone Cinematographer*

![Joubert et al. 2016 Fig. 4 — 四类经典电影构图与安全距离约束](./figures/joubert2016_fig4_shot_composition.png)

> **核心原理与图解（本科/研究生必懂的两个巧思）**：
> - **四类经典镜头模板**：直接把 He et al. (1996) 的电影语法搬到真实无人机上，实现 `Apex`（正面双人全景）、`Close Apex`（中景）、`Internal`（单人近景特写）、`External`（过肩反打）四种标准构图，并严格遵守 **1/3 与 2/3 三分线** 和 **180° 动作轴线**（保证画面中人物的左右相对位置在镜头切换时不乱跳）。
> - **安全距离的焦距补偿（看图第 2 行 vs 第 3 行）**：为了防止无人机撞人，系统必须把相机往后退到安全球之外；但一退远，人就变小了！他们的解决办法非常聪明——**退远的同时收窄视场角（加大焦距 / 裁切），让人物在画面里的占屏比（Shot Scale）保持完全不变**。
> - **平滑过渡优化**：在两个镜头切换之间，采用 **Minimum-Snap（最小四阶导数）** 轨迹规划，让画面中人物的屏幕尺寸和位置线性柔和变化，绝不突兀跳变。
> - **怎么用到本项目**：在我们的单图重建 Blender 场景里，如果某个主体表面重建粗糙或安全距离必须拉大，也可以直接借鉴这种**“拉远机位 + 适当增加焦距（如 35mm→50mm）”**的策略，既防穿模，又保持主体饱满的画面占比！

---

### 2. 经典电影摄影语法与 6-DoF 动作空间（Mascelli / Arijon / Katz / Bowen）

把电影学院四大经典教材——Mascelli《电影摄影的五个 C》、Arijon《电影语言的语法》、Katz《电影导演的镜头设计》、Bowen & Thompson《镜头语法》——提炼成计算机和 VLM 都能严格执行的 **5 条实战法则**：

![6-DoF 合法动作空间矩阵与电影构图法则](./figures/diagram_02_composition_and_action_space.svg)

#### 法则 1：6-DoF 正交解耦（`Position × Orientation`）与合法组合
把复杂的 6D 相机运动拆成**“机身怎么走（Position, 6 选 1）”**和**“镜头往哪看（Orientation, 3 选 1）”**：
- **Position（6 类）**：`Dolly`（沿纵深推拉）、`Truck`（平行画面横移）、`Pedestal`（平行画面升降）、`Orbit`（绕主体环绕）、`Path Follow`（沿道路/引导线跟随）、`Weave`（穿过孔洞或在障碍间 S 形穿行）。
- **Orientation（3 类）**：`Aim`（始终凝视目标锚点）、`Lock`（锁定朝向纯平移）、`Forward`（顺着前进切线朝前看）。
- **为什么有些组合是非法的（见左图矩阵）**：例如 `Orbit` 合法支持 **`Aim`**（锁定中心主体多角度展示）与 **`Forward`**（沿环绕/螺旋切线朝前看，环视周边空间全景），但禁止 **`Lock`**（整圈环绕过程中朝向死锁不变，既失去主体聚焦又违背前进视角）；同理 `Truck / Pedestal` 禁止 `Forward`（侧移或升降时强行朝位移切线看会退化为推进或垂直俯仰）。
- **关键边界消歧（浅弧 vs 环绕）**：只在主体一侧轻轻划过浅弧（方位角变化 $<60^\circ$）判为 `Truck + Aim`（弧形视差跟拍）；明显绕到侧面/背面或形成闭环/螺旋才判为 `Orbit + Aim`。

#### 法则 2：构图重心、三分法与呼吸留白（Framing, Headroom & Lead Room）
- **Center（中心构图）**：适合 `Orbit` 展示纪念碑/雕塑，或 `Weave` 对称穿过拱门，强化庄重感与仪式感。
- **Rule of Thirds + Lead Room（三分法 + 前置留白）**：适合 `Truck + Aim` 或 `Path Follow + Aim`。把主体放在左/右 1/3 线上，在**相机前进方向（或主体朝向）留出约 2/3 的宽敞空间（Lead Room）**，避免主体“脸贴画面边缘”的憋屈感。
- **Headroom（顶部留白）与占屏比**：主体高度占画面 30%–65% 最舒适，头顶保留约 8%–15% 留白，既不切顶也不显空旷。
- **Frame-within-a-Frame（框式构图）**：穿过拱门、门框、树洞前，有意识地用门框当天然前景画框框住远景，大幅增强纵深层次。

#### 法则 3：仰俯视角心理学（Camera Elevation Semantics）
机位高低直接决定观众对场景的情绪感受：
- **平视（Eye-Level）**：客观平等、代入感强（步行 `Path Follow` 默认）；
- **微仰拍（Low Angle）**：赋予主体宏伟、崇高、敬畏感（拍高大纪念碑、教堂、雕塑的 `Hero Orbit` 首选）；
- **微俯拍（High Angle / Crane）**：上帝视角，交代广场布局、道路动线与空间全貌（长镜头尾段 `Crane-Up` 诗意收尾首选）。

#### 法则 4：空间连续性与 180° 轴线意识（Spatial Continuity）
一镜到底（Long Take）最核心的体验是让观众在脑海里建立清晰的**空间地图**。在多段衔接处（如从“环绕纪念碑”切到“沿广场向前走”），绝不能突然 180° 甩头跳切，而要通过连续的朝向过渡（阻尼 SLERP），让观众自然感知空间方位的变化。

#### 法则 5：焦距 / 视场角语义（Lens Psychology — 直接映射到 Blender `camera.data.lens`）
不同焦距不只是“放大缩小”，而是直接改变**空间透视感与情绪距离**：
- **偏广角（24mm–35mm）** → 推荐用于 `Weave`（穿拱门）与 `Path Follow`（巡游）：视野开阔、近大远小透视强烈，能放大穿越时的纵深速度感，缓解窄通道压迫；
- **标准至中焦（35mm–50mm）** → 推荐用于 `Orbit`（环绕主体）、`Dolly + Aim` 与建筑立面 `Truck`：透视最接近人眼自然观感，能抑制近距离广角畸变，让建筑竖直线条保持笔直、雕塑比例端庄真实。
