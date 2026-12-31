# 空间内容推理与 2D+3D Proxy 场景舞台构建（Surveyor Agent 理论与工程定稿方案）

> **本文档目的**：系统梳理 `Surveyor Agent`（三 Agent 工作流第一阶段，**Sketch-Agnostic，每张场景图仅运行一次**）的跨学科理论根基、视角无关的 **2D+3D Proxy 场景舞台 $\mathcal{G} = (\mathcal{P}, \mathcal{E})$**，以及 **「Step 1 VLM 语义、拓扑与非线形几何锚点推理（不喂深度图）→ Step 2 生成式视觉提示增强（Generative Linear Proxy）与确定性 2D 向量曲线提取 → Step 3 轻量单目 3D Proxy 参数化抬升」** 的完整工程方案（与 [文档 14](./14_navigator_proxy_lifting_and_joint_optimization.md) 和 [文档 15 定稿规范](./15_end_to_end_system_workflow_and_unified_spec.md) 100% 对齐），为下游 `Navigator Agent`（场 ① 3D 路径优化）与 `Director Agent`（场 ②③④ 电影表达编排）提供统一底座。

---

## 一、核心痛点与设计边界（为什么弃用纯 SAM 路线、改用「VLM 锚点 + 生成式线性代理」？为什么不喂深度图？）

在单图运镜场景理解中，有三个必须先划清的设计边界：
1. **为什么不跑 SAM Everything，且进一步从 Prompted SAM 升级为「VLM 直接锚定 + 生成式视觉高亮代理」？**
   - SAM Everything 是类别无关的局部过分割，会把建筑切碎成几十块窗户、把路灯切成多截，后处理合并极其脆弱；
   - 即使倒转顺序改用 **Semantic-First + Prompted SAM（含 SAM3 原生文本分割）**，我们在 5 类真实/插画场景上的对照实验表明：**① SAM3 在风格化插画/水墨园林图上的文本召回率极低（0%–10%）；② 曲折延展的道路与路沿（如乡间 S 弯、被树干/行人遮断的广场椭圆）极易被截断或粘连；③ 另一方面，非线形原型（`Isolated Volume` 环绕中心、`Landmark` 竖轴、`Aperture` 门框、`Solid Boundary` 墙脚线）本身只需要低维点/线段锚点，现代强 VLM 已经可以直接精准回归，完全没必要先抠像素掩码再绕一圈算几何。**
   - 因此最终定稿为**按原型分流的混合路线**：**4 类非线形原型由 Step 1 VLM 直接输出 2D 几何锚点**；仅把最难的曲折线形 **`Guide Path`（通道 `corridor` 与路缘 `curb`）** 交给**图像编辑模型生成单张双色霓虹视觉高亮代理（Generative Linear Proxy）**，再通过背景微对齐与像素差分提取出高保真 2D 向量样条。*（原 Prompted SAM / SAM3 路线保留为论文消融实验 Baseline。）*
2. **为什么不在 `Surveyor` 的 Step 1 VLM 阶段输入原始深度图 / 遮挡图？**
   现代 VLM（如 Qwen-VL）在单张 RGB 原图上已经具备很强的定性遮挡与相对空间位置推理能力；硬塞伪彩色 Depth Map / Occlusion Map 反而会引入深度估计噪声与 Token 冗余，分散 VLM 对对象级空间拓扑的注意力。单目深度与相机内参 $(K, D, \mathbf{g})$ **严禁进入 Step 1 VLM 提示词**，而是专门留给 **`Surveyor` Step 3 的确定性 3D Proxy 抬升阶段**，用于把干净的 2D 手柄一次性反投影为 3D 位置、高度、半径与解析 SDF。
3. **为什么不能用「前 / 中 / 远景深分层」一刀切所有场景？**
   「前/中/远景深」只是**平视透视图（Eye-Level Perspective）**下的特例；遇到**俯视图（Top-Down）**、**斜俯视/等轴测（Isometric）**或**静物特写（Object-Centric）**时并不成立。因此必须升级为视角不变的**「视角模式（Viewpoint Regime）+ 定性空间拓扑（Universal Spatial Topology）」**。

---

## 二、四大跨学科理论支柱与核心文献拆解

为了让 `Surveyor Agent` 在 SIGGRAPH 论文中兼具认知科学深度与现代 VLM 工程说服力，其理论支撑由 **4 大跨学科支柱** 构成：

| 理论支柱 | 核心代表著作 / 论文 | 在本系统中的精确支撑点 |
| :--- | :--- | :--- |
| **1. 生态心理学与交互可供性原典**<br>*(Ecological Psychology & HCI)* | • **J. J. Gibson (1979)** — *The Ecological Approach to Visual Perception*<br>• **U. Neisser (1989)** — *Direct Recognition and Perception as Distinct Perceptual Systems*（**Physical Affordances 物理可供性**）<br>• **D. A. Norman (1988 / 2013)** — *The Design of Everyday Things* | • **Gibson (1979)** 定义环境几何布局原型（*Enclosure, Aperture, Obstacle, Edge, Path*），并明确指出**同一物体天然具备多重可供性（1-to-Many Multi-Affordance）**；<br>• **Neisser (1989)** 将可供性收窄为可直接从物理几何结构推导的 **Physical Affordances（物理可供性）**（回应 Palmer 1999 反例），为 `Surveyor` 从空间几何推导相机可通行/可绕行/可贴边槽位提供严格边界；<br>• **Norman (2013)** 区分 *Affordance* 与 *Signifier（意符/视觉提示）*，支撑前端三态渐进式交互反馈。 |
| **2. 建筑与城市空间认知经典**<br>*(Architectural Wayfinding)* | • **Kevin Lynch (1960)** — *The Image of the City* | 提出人类空间导航的 **5 大空间基本要素**：**Paths（路径）、Edges（边缘）、Districts（区域）、Nodes（节点）、Landmarks（地标）**，直接作为节点几何原型的认知词表（广场=Node/District，路缘=Edge，街道=Path，路灯=Landmark）。 |
| **3. 图形学与视觉的单图几何 → 动作可供性先驱**<br>*(CG / CV Affordance Classics)* | • **Hoiem, Efros & Hebert (SIGGRAPH 2005)** — *Automatic Photo Pop-up* *(本地已归档)*<br>• **Gupta, Satkin, Efros & Hebert (CVPR 2011)** — *From 3D Scene Geometry to Human Workspace* *(本地已归档)*<br>• **Grabner, Gall & Van Gool (CVPR 2011)** — *What Makes a Chair a Chair?* *(本地已归档)*<br>• **Burtnyk '02 (*StyleCam*) & Khan '05 (*HoverCam*)** *(本地已归档)* | • **Hoiem ('05)** 证明单张 RGB 图无需稠密深度即可解析可导航表面布局；<br>• **Gupta ('11)** 确立「**单图空间几何 → 可执行动作空间（Workspace / Affordance）**」的经典范式，与我们「几何原型 → 运镜槽位」完全同构；<br>• **Grabner ('11)** 确立按「能怎么交互」而非仅按外观类别理解对象的功能可供性原则。 |
| **4. 现代 VLM 空间场景图与视觉提示**<br>*(Modern VLM Spatial Grounding)* | • **本地已归档 7 篇 2024 顶会论文**：`ConceptGraphs` (ICRA '24)、`HOV-SG` (RSS '24)、`RoboPoint` (CoRL '24)、`MOKA` (RSS '24)、`CoNVOI` ('24)、`SG-Nav` (NeurIPS '24)、`VLMnav` ('24) | 将上述经典理论编译为现代 VLM + Prompted SAM + 视觉标记（SoM / Keypoint / Scene Graph）可执行系统。 |

---

### 经典图形学 / 视觉先驱与 2024 顶会核心论文逐篇拆解（全部归档于 `06_scene_graphs_and_spatial_affordance/`）

#### A. 图形学与视觉经典先驱（精读原文方法论与推理依据）

##### 1. Hoiem, Efros & Hebert (SIGGRAPH 2005) — *Automatic Photo Pop-up*
- **本地 PDF**：[Hoiem_Efros_Hebert_2005_Automatic_Photo_Popup_SIGGRAPH.pdf](./papers/06_scene_graphs_and_spatial_affordance/Hoiem_Efros_Hebert_2005_Automatic_Photo_Popup_SIGGRAPH.pdf)
- **理论依据（Sec. 1.2）**：为什么单张 2D 照片在几何上有无穷多种 3D 解释，人眼却能一眼看懂空间？作者指出自然世界遵循**统计结构先验（Statistical Priors）**——物体受重力约束不会凭空漂浮（接地先验）、表面通常平滑连续、存在统一垂直朝向与地平线/消失点。因此，单图空间理解应建模**面向空间朝向的定性几何类（Geometric Classes）**，而非外观语义类（例如一块平躺在地上的木板和立起来的同一块木板语义相同，但几何类完全不同）。
- **具体做法（Sec. 2–4, Fig. 2, Table 1）**：
  1. **分层结构递进**：`Pixels → Superpixels（过分割均匀块）→ Multiple Constellations（多尺度超像素聚类成候选物理区域）→ Geometric Class Labels`（粗分为 `ground` / `vertical` / `sky`）；
  2. **四大特征线索（Table 1）**：融合颜色（RGB/HSV）、纹理（DOOG / Textons）、图像相对位置与凸度形状（相对于估计地平线的高度）、以及长直线交点分布（隐式捕捉消失点）；
  3. **接地底边立起舞台（Sec. 2 & 5）**：用**竖直区域与地面区域的交界底边**确定每个立面/物体的空间锚定位置，将静态照片折纸式立起为可漫游的 3D 舞台。

![Hoiem et al. (SIGGRAPH 2005) Fig. 1 — 单张 RGB 图像无需稠密深度即可解析出可导航的几何表面布局](./figures/hoiem2005_fig1_popup.png)

> **对 `Surveyor Agent` Step 1 的具体启发**：
> ① 确立**「定性几何原型优先于稠密 3D 重建」**——VLM 无需逐像素深度图，凭借视角/重力/消失点先验即可判别 `viewpoint_regime` 与定性几何原型；② 直接启发我们用**「竖直物体与地面的接触交界带（`ground_contact_band`）」**来提取建筑墙脚线与独立体接地点 `base_pt`。

##### 2. Gupta, Satkin, Efros & Hebert (CVPR 2011, Oral) — *From 3D Scene Geometry to Human Workspace*
- **本地 PDF**：[Gupta_Satkin_Efros_Hebert_2011_Human_Workspace_CVPR.pdf](./papers/06_scene_graphs_and_spatial_affordance/Gupta_Satkin_Efros_Hebert_2011_Human_Workspace_CVPR.pdf)
- **理论依据（Sec. 1.1, p. 1962）**：
  - 批判单纯目标检测（Bounding Box 无法告诉盲人哪里能坐）与纯几何体素估计（脱离人的行为主体），引入 **Ulric Neisser (1989) 的「物理可供性（Physical Affordances）」**修正广义 Gibson 理论（引用 Palmer 1999「邮筒 vs 垃圾桶」反例：社会功能无法只从形状推，但**物理交互可能性可以直接从几何与空间结构推导**）；
  - 将机器人学中的「工作空间（Workspace）」概念迁移为 **Human Workspace（人体可达动作空间）**——定义为「客观场景几何」与「主观动作姿态」的交集。
- **具体做法（Sec. 3–6, Fig. 2–5）**：
  1. **动作的定性几何编码（Sec. 4, Fig. 2）**：把动作离散化为两类体素块——**红色占用块（主体身体占用的 3D 体积）**与**绿色交互支撑块（动作必须接触的水平/竖直支撑面）**；
  2. **两条物理推理公理（Sec. 5, p. 1964）**：一个动作在某空间位置合法，当且仅当同时满足：
     - **自由空间约束（Free-Space Constraint）**：主体占用体积与环境障碍物 3D 相关值为 0（零碰撞）；
     - **支撑/交互约束（Support Constraint）**：交互支撑块与环境表面高度对齐；
  3. **粗几何松弛机制（Sec. 5）**：对环境占用图做**轻度腐蚀（放宽自由空间）与膨胀（放宽支撑面）**，证明无需完美 3D 几何也能可靠推导动作空间；
  4. **拓扑决定可供性（Fig. 4, p. 1964）**：实验证明同一张沙发在茶几移近后会瞬间失去「可坐」可供性——**可供性不是孤立物体的静态标签，而是「对象几何 ∩ 邻接空间拓扑」的联合结果**。

![Gupta et al. (CVPR 2011) Fig. 1 — 从传统目标检测与几何估计跃升为以动作可供性为核心的空间表征](./figures/gupta2011_fig1_workspace.png)

> **对 `Surveyor Agent` Step 1 的具体启发**：
> 直接提供了我们将单图理解形式化为 **「Camera Workspace（相机工作空间）」** 的核心数学骨架——VLM 推导每个对象的合法运镜槽位与禁忌表，本质上就是在联合检验 **「相机自由航道净空（Free-Space）× 运镜几何参照支撑（Support）× 邻接遮挡拓扑（Fig. 4）」**。

##### 3. Grabner, Gall & Van Gool (CVPR 2011) — *What Makes a Chair a Chair?*
- **本地 PDF**：[Grabner_Gall_VanGool_2011_What_Makes_a_Chair_a_Chair_CVPR.pdf](./papers/06_scene_graphs_and_spatial_affordance/Grabner_Gall_VanGool_2011_What_Makes_a_Chair_a_Chair_CVPR.pdf)
- **理论依据（Sec. 1, Fig. 1–2, pp. 1529–1530）**：
  - 引用 Gibson (1982)、Minsky (1986) 与婴幼儿认知发展实验，指出**视觉外观类别 ≠ 功能可供性类别（Fig. 2）**：不同外观（椅子/长凳/沙发）可共享同一功能；**反之，同一物体天然可以拥有多种可供性（*"Equally, the object can have more than one affordance"*, p. 1530）**；
  - 强调**尺度与空间位置决定可供性（Scale & Position Matter）**——如图 1 墙上椅子的投影轮廓极像椅子，但不能坐；成人与儿童的尺度不同，对应的合法可供性也不同。
- **具体做法（Sec. 2.1–2.2, Fig. 3–5, Eq. 5）**：
  1. **核心范式：「虚拟主体交互想象（Imagine Actor-Object Interaction）」**：把功能检测类比为儿童「形状配对积木（Shape Sorting Toy，Fig. 4a）」，不训练外观模板，而是在场景中**主动想象一个虚拟执行者（Virtual Actor）正在执行目标动作**；
  2. **概率几何打分模型（Eq. 5）**：在 3D 空间中枚举执行者的位姿变换 $T$，联合评估两项几何概率：
     - **3D 距离场匹配项 $p_{\text{dist}}(D(T V_j))$**：执行者关键点到物体表面的距离是否落入合法交互分布；
     - **防穿插碰撞项 $p_{\text{inter}}(I_T(T_l))$**：执行者网格与场景物体是否发生非法穿模；
  3. **实验结论（Sec. 3.2, Fig. 6）**：将功能可供性作为外观特征的**并行互补线索**（而非外观检测后的附属过滤），不仅 AP 提升超 10%，且能极强地零样本泛化到未见过的新外观物体。

![Grabner, Gall & Van Gool (CVPR 2011) Fig. 1 — 以功能可供性而非纯外观定义空间交互对象](./figures/grabner2011_fig1_chair_affordance.png)

> **对 `Surveyor Agent` Step 1 的具体启发**：
> ① 为我们的**「一对多 `geometry_prototypes` → 一对多 `affordance_slots`」**提供了最直接的文献依据（p. 1530 原文论断）；② 确立了 VLM Step 1 的核心心智模型——**把「想象人坐下（Virtual Human Actor）」平移为「想象一架虚拟相机围绕对象执行 6 种运镜原语（Virtual Camera Actor）」**，天然过滤掉“长得像门但关着/画在墙上”的假孔洞。

---

#### B. 现代 VLM 空间场景图与视觉提示（7 篇 2024 顶会精读）

##### 4. Gu et al. (ICRA 2024) — *ConceptGraphs: Open-Vocabulary 3D Scene Graphs for Perception and Planning*
- **本地 PDF**：[Gu_2024_ConceptGraphs_ICRA.pdf](./papers/06_scene_graphs_and_spatial_affordance/Gu_2024_ConceptGraphs_ICRA.pdf)
- **理论依据与具体做法（Sec. I–II, Fig. 1–2）**：指出逐像素语义特征网格既冗余又缺乏可分解的关系结构；提出将场景抽象为紧凑的对象级场景图 $\mathcal{M} = \langle \mathcal{O}, \mathcal{E} \rangle$——先用类别无关分割模型（SAM）提取对象实例并融合语义特征，由 VLM 生成对象节点描述（Node Captioning），再通过空间包围盒重叠构建最小生成树（MST）筛选候选邻居，最后由 LLM 显式推断带推理理由（rationale）的空间关系边（如 `a on b`、`b in a`），输出 JSON 化场景图供下游规划器消费（人工评测边准确率达 88%–91%）。

![ConceptGraphs (ICRA 2024) Fig. 1 — SAM + VLM 构建开放词表场景图用于空间关系与可通行性推理](./figures/conceptgraphs2024_fig1_overview.png)

##### 5. Yuan et al. (CoRL 2024) — *RoboPoint: A Vision-Language Model for Spatial Affordance Prediction*
- **本地 PDF**：[Yuan_2024_RoboPoint_Spatial_Affordance_CoRL.pdf](./papers/06_scene_graphs_and_spatial_affordance/Yuan_2024_RoboPoint_Spatial_Affordance_CoRL.pdf)
- **理论依据与具体做法（Sec. 1 & 3, Fig. 1–2）**：从发展心理学「人类通过指点（Pointing）沟通空间意图」出发，指出**纯语言指令与传统 Bounding Box 在透视画面中容易混入大量背景杂物（Fig. 3），且根本无法指代「没有实体的自由空间与两物体间隙」**；因此将空间可供性形式化为图像空间内的精确 2D 锚点集合预测，在训练数据中显式区分 **Object Reference（实体锚点）** 与 **Free-Space Reference（自由空间/负空间间隙锚点）**，直接服务于下游导航与操作。

![RoboPoint (CoRL 2024) Fig. 1 — 单图直接预测负空间空隙与自由区域的可供性锚点](./figures/robopoint2024_fig1_affordance.png)

##### 6. Sathyamoorthy et al. (2024) — *CoNVOI: Context-aware Navigation using Vision Language Models*
- **本地 PDF**：[Sathyamoorthy_2024_CoNVOI_VLM_Navigation.pdf](./papers/06_scene_graphs_and_spatial_affordance/Sathyamoorthy_2024_CoNVOI_VLM_Navigation.pdf)
- **核心做法**：结合场景语义上下文与可通行路面视觉标记，引导 VLM 沿人行道/广场边缘等语义通道规划路线。

![CoNVOI (2024) Fig. 1 — 将可通行路面与边界以编号视觉标记叠回图像，结合语义上下文规划路径](./figures/convoi2024_fig1_visual_marking.png)

##### 7. Werby et al. (RSS 2024) — *HOV-SG: Hierarchical Open-Vocabulary 3D Scene Graphs*
- **本地 PDF**：[Werby_2024_HOV_SG_Hierarchical_Scene_Graphs_RSS.pdf](./papers/06_scene_graphs_and_spatial_affordance/Werby_2024_HOV_SG_Hierarchical_Scene_Graphs_RSS.pdf)
- **核心做法**：按 `Floor → Region → Object` 层级构建开放词表场景图，并结合导航骨架图（Voronoi Graph）高效表达通道拓扑。

![HOV-SG (RSS 2024) Fig. 1 — Floor / Region / Object 分层开放词表场景图与导航骨架](./figures/hovsg2024_fig1_hierarchy.png)

##### 8. Fang et al. (RSS 2024) — *MOKA: Open-World Robotic Manipulation through Mark-Based Visual Prompting*
- **本地 PDF**：[Fang_2024_MOKA_Mark_Based_Visual_Prompting_RSS.pdf](./papers/06_scene_graphs_and_spatial_affordance/Fang_2024_MOKA_Mark_Based_Visual_Prompting_RSS.pdf)
- **核心做法**：在 2D 观测图上叠放物体与路点编号（Visual Marks），把连续空间推理转化为 VLM 极擅长的视觉选择题。

![MOKA (RSS 2024) Fig. 1 — 在 2D 观测图上标注物体与路点 Marks，转化为 VLM 视觉选择题](./figures/moka2024_fig1_marks.png)

##### 9. 其余 2 篇补充对标（均已归档本地）
- **[Yin et al. (NeurIPS 2024) — *SG-Nav*](./papers/06_scene_graphs_and_spatial_affordance/Yin_2024_SG_Nav_Scene_Graph_Prompting_NeurIPS.pdf)**：在线构建层级场景图，用层级思维链（Hierarchical CoT）沿图推理导航目标。
- **[Goetting et al. (2024) — *VLMnav*](./papers/06_scene_graphs_and_spatial_affordance/Goetting_2024_VLMnav_Spatial_Reasoning.pdf)**：将候选可通行方向以编号箭头直接投影至图像，转化为端到端 VQA 问答。

---

#### C. 综合提炼：`Surveyor Agent` Step 1 VLM 推理的四维理论依据（Camera Workspace Reasoning Axioms）

综合精读上述 5 篇核心文献与生态心理学/虚拟摄影经典，**我们让 `Surveyor Agent` Step 1 的 VLM 从单张原图推断 $\mathcal{G}_{\text{scene}}^{\text{sem}}$ 绝不是“让大模型自由发挥”，而是建立在 4 条严密、可写入论文 Method 与 VLM System Prompt 的理论依据之上**——我们将整套推理框架正式命名为 **「Camera Workspace（相机工作空间）」推理公理**：

| 推理依据（Camera Workspace 公理） | 直接学术源头 | 决定 VLM Step 1 必须如何推断？ |
| :--- | :--- | :--- |
| **依据 1 · 定性几何类优先于稠密 3D**<br>*(Qualitative Geometry over Dense 3D)* | **Hoiem et al. (SIGGRAPH '05)** Sec. 1.2 & 2<br>重力/接地/消失点统计先验 | VLM 无需恢复稠密深度，先判别视角坐标系 `viewpoint_regime`，再按空间朝向与接地结构抽象为对象级**定性几何原型**（而非 COCO 外观细分类），并以物体-地面交界锚定空间位置。 |
| **依据 2 · 虚拟相机执行者想象**<br>*(Virtual Camera Actor Hallucination)* | **Grabner et al. (CVPR '11)** Sec. 2.1–2.2, p. 1530<br>虚拟主体交互想象 + 单物体多重可供性 | VLM 将 Grabner 的「想象虚拟人坐下」平移为**「想象一架虚拟相机围绕该对象执行 6 种运镜原语」**：① 天然支持**单对象一对多可供性**；② 结合尺度与空间位置过滤假象（关闭木门/墙上假门/悬空雨棚不给 `Aperture` 或 `Perimeter Edge`）。 |
| **依据 3 · 自由空间 × 几何支撑 × 拓扑可见交集**<br>*(Free-Space ∩ Geometric Support ∩ Topology)* | **Gupta et al. (CVPR '11)** Sec. 4–5 & Fig. 4<br>**Neisser (1989)** 物理可供性 + **Christie (CGF '08)** 视线可见性 | 任何 `(Object, Motion)` 合法槽位必须同时通过三条物理-感知检验：<br>① **自由空间约束（Free-Space）**：相机航道无穿模/有安全净空 → 推导 `Orbit`/`Weave` 与 `forbidden_motions`；<br>② **几何支撑约束（Geometric Support）**：具备可吸附参照的轴/边/中轴 → 决定 `geometry_prototypes`；<br>③ **拓扑与光学可见约束（Topology & Visibility）**：绝不孤立判物体（Gupta Fig. 4），必须联合推断 4 类视角不变拓扑边（`Connectivity / Containment / Separation / Occlusion`）。 |
| **依据 4 · 对象级场景图 + 负空间锚点 + 生成式视觉代理**<br>*(Object-Centric Graph + Free-Space Points + Generative Proxy)* | **ConceptGraphs (ICRA '24)** Sec. II.B<br>**RoboPoint (CoRL '24)** Sec. 1 & 3 | 决定 VLM Step 1 输出紧凑的 JSON 场景图 $\mathcal{G}_{\text{scene}}^{\text{sem}} = (\mathcal{V}, \mathcal{E})$，直接回归**实体锚点**与**负空间穿行门洞（Free-Space Reference）**，并为需要连续曲率建模的 `Guide Path` 生成精简编辑指令 `linear_highlight_brief` 驱动 Step 2 视觉高亮代理。 |

> **写作提示（SIGGRAPH 论文亮点）**：在论文 Method 章节中，可以直接将 **Gupta '11（*Human Workspace*）+ Grabner '11（*Virtual Actor Affordance*）** 共同升维为我们的 **Camera Workspace（相机工作空间）** 形式化定义——即把「人能怎么与场景物理交互」转化为「虚拟相机能怎么在场景中无碰撞、有几何支撑、且符合视线可见性地运镜」，这是极具说服力的顶会理论定位。

---

## 三、最终定型的数据结构：视角无关的 2D+3D Proxy 场景舞台 $\mathcal{G} = (\mathcal{P}, \mathcal{E})$

为了彻底兼容**平视图、俯视图、斜俯视/等轴测、静物特写**等多种输入视角，同时把 `Surveyor` 与 `Navigator`、`Director` 无缝锁死在同一套 **5 类 Proxy 词表** 上，我们将 $\mathcal{G} = (\mathcal{P}, \mathcal{E})$ 定义为：

### 1. 全局上下文：`viewpoint_regime` + `atmosphere`
- **`viewpoint_regime` ∈ `{eye_level, top_down, elevated_isometric, object_centric}`**：
  - 定义「屏幕 2D 坐标 $(u, v)$ 对应真实 3D 空间的哪两个方向」（例如：平视图中向上画线可能对应纵深推进或抬升；俯视图中向上画线则对应地面平面沿路径前行）。
- **`atmosphere`**：场景光影基调与叙事氛围（直接传给 `Director Agent`）。

### 2. 边集合 $\mathcal{E}$：统一且视角不变的 4 类空间拓扑关系（Universal Spatial Topology）
无论输入何种视角，**空间拓扑词表完全统一**（只是不同视角下各关系的 2D 视觉可见度不同）：
1. **`Connectivity / Adjacency`（邻接与连通序）**：谁挨着谁、哪条通道连接哪片区域（如 `Fruit Cart —adjacent→ Plaza —connects→ Recessed Street`）；
2. **`Containment / Enclosure`（包围与内外关系）**：谁在谁内部、谁围合了谁（如 `Lamp Post —inside→ Central Plaza`、`Facades —enclose→ Street`）；
3. **`Separation / Clearance`（间隔与负空间缝隙）**：哪两个实体之间夹出了可通行负空间（如 `Tree_R1 —gap_between→ Tree_R2`）；
4. **`Occlusion / Ordering`（遮挡与叠压序）**：谁在视线方向上挡住了谁（直接驱动下游 `Navigator` 的深度消歧项 $E_{\text{occlusion}}$ 与 `Director` 的前景视差）。

### 3. Proxy 集合 $\mathcal{P}$：统一 5 类 Proxy（2D 手柄 $\to$ 3D 参数化代理 5 对 5 一一对应）

#### 5 类统一 Proxy 的理论适配映射（从 Lynch '60 + Gibson '79 到单图 2D+3D 虚拟摄影）

我们的 **5 类 `proxy_type`** 面向单图 3D 虚拟摄影做了严谨的**领域适配（Domain Adaptation）**，同时与 Step 3 的 5 类 3D 参数化 Proxy 实现严格 5 对 5 一一对应：

| 原著理论来源 | 适配后的统一 Proxy（5 类） | 对应 3D 参数化 Proxy | 适配依据（供论文论证） |
| :--- | :--- | :---: | :--- |
| **Lynch (1960) `Nodes` / 独立体** | **1. `Isolated Volume`**（独立可绕体积） | **3D `Cylinder`** | 独立团块/中心岛，供相机平面环绕（`Orbit`）。 |
| **Lynch (1960) `Landmarks`（地标）** | **2. `Landmark`**（细长竖直地标） | **3D `Pillar`** | 高耸垂直主轴视觉焦点，供相机螺旋爬升（`Spiral`）或环绕。 |
| **Lynch (1960) `Paths` + `Seam Edges`（可贴行缝合边）** | **3. `Guide Path`**（引导路径，含 `corridor` / `curb` 子型） | **3D `Ribbon`** | 统一吸收街道中轴（`corridor`）与广场路缘（`curb`），均抽象为 1D 引导曲线 $\gamma(s) \to$ 3D 路面带供 `Follow`。 |
| **Lynch (1960) `Barrier Edges`（阻隔墙）** | **4. `Solid Boundary`**（不可穿透实体墙面） | **3D `Slab`** | 继承 Lynch 对“阻隔墙”的区分，生成半空间硬避障墙板，严禁穿墙与绕后。 |
| **Gibson (1979) `Aperture`（生态孔洞）** | **5. `Aperture / Gap`**（负空间门洞 / 柱间缝隙） | **3D `Portal`** | 补齐 Lynch（面向地面步行）缺失的 3D 相机穿行维度，生成双柱门框供 `Weave`。 |

> **论文适配话术（中英对照）**：
> - **中文**：受 Lynch (1960) 空间意象五要素与 Gibson (1979) 生态布局原型启发，我们将其收紧适配为面向单图虚拟摄影的 **5 类统一 Proxy**：保留独立可绕体（`Isolated Volume`）与竖直地标（`Landmark`），将可通行的路径与缝合路缘合并为引导路径（`Guide Path`，含 `corridor`/`curb` 子型），将阻隔边抽象为不可穿透边界（`Solid Boundary`），并从 Gibson 生态几何中补入 3D 穿行独有的负空间孔洞（`Aperture / Gap`）。这 5 类 Proxy 在 Step 3 与 5 种参数化 3D 简模（`Cylinder / Pillar / Ribbon / Slab / Portal`）形成严格一一对应。
> - **English**: *Adapting Lynch's (1960) spatial elements and Gibson's (1979) ecological layouts to single-view cinematography, we consolidate scene geometry into **five unified Proxy types**: `Isolated Volume`, `Landmark`, `Guide Path` (unifying navigable corridors and perimeter curbs), impenetrable `Solid Boundary`, and Gibson's `Aperture / Gap`. Each 2D Proxy lifts deterministically into a matching 3D parametric proxy (`Cylinder`, `Pillar`, `Ribbon`, `Slab`, `Portal`) for analytical SDF collision checking and trajectory optimization.*

> **职责边界精简（重要）**：`Surveyor` 阶段**不再让 VLM 重复输出冗长的 `affordance_slots` 与 `forbidden_motions` JSON**；合法的 `4+1` 运镜槽位由下游 `Navigator Agent` 根据每个交互 Proxy 的 `proxy_type` 确定性派生（见 [文档 15](./15_end_to_end_system_workflow_and_unified_spec.md)）。

每个场景 Proxy $P_i \in \mathcal{P}$ 允许挂载**一个或多个 `proxy_type`（1-to-Many）**，并由 Step 2 与 Step 3 依次回填 2D 手柄与 3D 参数化几何（以 *Les Lanternes* 为例）：

| 场景 Proxy $P_i$ | `proxy_types`（可一对多） | Step 2 · 确定性 2D 几何手柄 | Step 3 · 轻量 3D Proxy 参数与 SDF |
| :--- | :--- | :--- | :--- |
| **`O5: 中央广场岛`<br>(Central Plaza)** | • `Isolated Volume`<br>• `Guide Path` (`subtype: curb`) | • `bounding_ellipse` + `base_pt`<br>• `curb_polyline`（借 `Occlusion` 边补平） | • 3D `Cylinder` $\{O, \mathbf{u}, r_{\min}, H\}$<br>• 3D `Ribbon` $\{\Gamma(s), \mathbf{t}, \mathbf{n}, \mathbf{u}\}$ |
| **`O6: 中心路灯`<br>(Lamp Post)** | • `Landmark` | • `vertical_axis` + `base_pt` | • 3D `Pillar` $\{O, \mathbf{a}, r_{\min}, H\}$ |
| **`G1: 右侧双树间隙`<br>*(由 `Separation` 边导出)* | • `Aperture / Gap` | • `span_segment` + `portal_center` | • 3D `Portal` $\{O_p, \mathbf{n}_{\text{pass}}, \mathbf{b}_{\text{span}}, w_p, H_p\}$ |
| **`O1/O2: 左右建筑立面`<br>(Facades)** | • `Solid Boundary` | • `baseline_segment` + $\mathbf{n}_{\text{safe}}$ | • 3D `Slab` $\{\Gamma_{\text{base}}(s), \mathbf{n}_{\text{safe}}, \mathbf{u}, H\}$ |

---

## 四、`Surveyor Agent` 完整三步工程流水线（VLM Anchors → Generative Linear Proxy → 3D Proxy Stage）

整条管线每张场景图**仅运行一次（Sketch-Agnostic）**，将单张 RGB 图一次性编译为可供下游 `Navigator` 毫秒级求解的 2D+3D Proxy 场景舞台：

```text
Clean Scene Image I_scene (RGB)
  │
  ▼  Step 1 · VLM 语义、拓扑与非线形锚点推理（仅看 RGB，不喂深度 → G^sem）
     • Global：视角模式 viewpoint_regime + 氛围 atmosphere
     • Nodes（5 类 Proxy）：对象级清单 {O_1..O_N} + proxy_types（允许一对多）
       （从源头自动过滤窗户、烟囱、雪花等无运镜价值的碎片！）
     • Direct 2D Anchors（非线形原型直接回归，零 SAM 依赖）：
         - Isolated Volume / Landmark ──▶ anchor_pt, base_pt, top_pt, radius_norm
         - Aperture / Gap             ──▶ portals[] / relational_portals[] (left_jamb, right_jamb, portal_center)
         - Solid Boundary             ──▶ baseline (p1, p2) + 安全法向 safe_normal
         - Guide Path (corridor/curb) ──▶ coarse_box + 统一编辑指令 linear_highlight_brief
     • Edges E：4 类统一空间拓扑关系（Connectivity / Containment / Separation / Occlusion）
  │
  ▼  Step 2 · 生成式线性视觉代理与确定性 2D 向量提取（仅针对 Guide Path，1 次生图/场景）
     • Step 2a · 单图双色语义高亮编辑（Image-Editing Model）：
         按 linear_highlight_brief 在原图上仅绘制两类高饱和度霓虹代理层（背景与前景人物/树干保持原样）：
         - Neon Green (#00FF00)：填充可通行通道（Guide Path · corridor）
         - Neon Magenta (#FF00FF)：描边路缘/广场外沿/围栏（Guide Path · curb）
     • Step 2b · 背景微对齐与像素差分掩码（ORB+RANSAC Homography + Differential Mask）：
         - 缩放到原图尺寸 (w,h)，屏蔽高亮区后在纯背景上估计单应矩阵做微对齐（带背景漂移门控回退）；
         - 计算 |aligned - orig| 联合 HSV 门控提取绿/品红掩码（品红细线禁用 MORPH_OPEN 防断线）。
     • Step 2c · 确定性 2D 向量曲线提取（OpenCV / SciPy / Scikit-Image）：
         - Guide Path (corridor) ──▶ centerline_spline + 局部通道半宽 local_radii
         - Guide Path (curb)     ──▶ 闭合/开放 curb_polyline（含被遮断内部闭环补全 & 闭环扣除防串线）
  │
  ▼  Step 3 · 轻量 3D Proxy 参数化抬升（单目先验 K, D, g → 完整 2D+3D 舞台 G = (P, E)）
     借助轻量单目深度 D(u,v)、内参 K 与重力方向 g（仅用于几何反投影，不进 VLM）：
     • 将全场景 5 类 2D Proxy 确定性反投影为极简 3D 参数化代理（Cylinder / Pillar / Ribbon / Slab / Portal），
       直接算出每个对象的 3D 位置 O、高度 H、包络半径 r_min、门宽 w_p 与解析 SDF；
     • 一次性缓存输出 G = (P, E)，下游 Navigator 无论重绘或编辑多少轮均无需重复建模！
```

### 4.1 Step 2 生成式视觉提示增强（Generative Linear Proxy）的三大核心工程机制

为什么「只用图像编辑模型画线形高亮 + 差分提向量」比传统分割（SAM / SAM3）在艺术插画与复杂透视街景上稳得多？关键在于以下三层确定性几何保障（完整参考实现见 `experiments/surveyor_eval/output-antigravity/compile_antigravity.py`）：

1. **背景锁死与像素级微对齐（Step 2b）**：
   - 生图输出可能存在分辨率差异或 1–5 px 的轻微全局偏移。先 `resize` 到原图尺寸 `(w, h)`，屏蔽霓虹绿/品红像素得到纯背景掩码 `bg_mask`，仅在背景上提取 **ORB 特征 + RANSAC 单应矩阵（Homography）**将编辑图 `warpPerspective` 回原图坐标系；
   - 设置**背景漂移门控**：仅当对齐后背景误差 `bg_after ≤ bg_before` 时应用变换，否则保留无形变原图。5 场景实测全部达到 `450/450` RANSAC 内点，背景漂移仅 `5.38–14.03 / 255`。
2. **面状通道与细线边界的差异化差分去噪（Step 2b）**：
   - 绿色通道（`corridor`）为面状带，采用 `diff > 30 & S > 155` + `MORPH_OPEN(3×3)` + `MORPH_CLOSE(7×7)` 滤除杂散噪点；
   - **品红路沿（`curb`）为 2–3 px 极细线**：下采样与 JPEG 4:2:0 色度压缩会使局部核心仅剩 1–2 px 且饱和度略降；因此**必须禁用 `MORPH_OPEN`**（避免腐蚀把连续实线擦成虚线），放宽阈值至 `diff > 20 & S > 95`，仅用 `MORPH_CLOSE(5×5)` + 连通域最小面积过滤杂点。
3. **拓扑感知的防遮挡、防串线向量提取（Step 2c）**：
   - **横向宽带抗行人孔洞**：`corridor` 呈宽横向带（如前景环岛马路、人行道）时，先用大核 `MORPH_CLOSE(25×25)` 填平前景行人剪影孔洞，再按列取**中位数 `median(y)`** + 5 点滑动中值滤波 + B-Spline 平滑，彻底消除锯齿；
   - **曲折通道主干提取**：任意弯曲通道（如乡间 S 弯、林荫步道）先做小遮挡桥接（跨过车辆/行人），计算欧氏距离变换 `distanceTransform` 与中轴骨架 `medial_axis`，在骨架图上以**通道宽度加权执行两次 Dijkstra 最长路径**自动剪枝去毛刺，再拟合三次 B-Spline 并记录各点通道半宽 `local_radii`；
   - **完整空心闭环防塌角**：对喷泉石沿等带尖角的闭环（`filled_ratio < 0.55`），**按弧长均匀重采样稠密点列 + 显式首尾闭合**后再拟合轻度周期 B-Spline（`per=True, s = 0.25n`），彻底避免 `approxPolyDP` 尖角圆化与 `splprep` 未闭合吞首点；
   - **被树干/行人遮断的内部闭环自动补全 + 像素扣除防串线**：对严格位于画面内部、被前景树干切成多段弧的闭环（如广场中央椭圆、园林八角花坛，满足 `≥ 9/12` 极角扇区覆盖且凸包空心），按相对质心的极角分箱循环插值并拟合闭合周期 B-Spline；同时按 `coarse_box` 面积从小到大排序提取，**闭环提取后立刻从剩余品红掩码中扣除已归属像素**，且对开放路沿严格限制桥接阈值（`< 6%` 画面边长），彻底杜绝邻近马路牙子跨空串线。

### 4.2 按 5 类 `proxy_type` 分流的 2D 几何手柄获取总表

| 统一 Proxy 类型 (`proxy_type`) | 获取来源 | 产出的精准 2D 几何手柄 | 关键工程保障 |
| :--- | :---: | :--- | :--- |
| **1. `Isolated Volume`**<br>*(水果车、广场岛、露营车)* | **Step 1 VLM 直出** | `anchor_pt` / `base_pt` + 估算半径 `radius_norm`（→ 透视环绕椭圆） | 无需分割；允许与 `Guide Path (curb)` 共享同一对象（1-to-Many）。 |
| **2. `Landmark`**<br>*(路灯、铁塔、亭子、树干)* | **Step 1 VLM 直出** | `base_pt` + `top_pt`（竖直主轴 `vertical_axis`） | 彻底规避传统掩码受顶部灯头/树冠偏重导致中轴歪斜的问题。 |
| **3. `Guide Path`**<br>*(含 `corridor` 通道 & `curb` 路缘)* | **Step 2 生成式视觉代理 + 确定性提取** | • `corridor`：`centerline_spline` + `local_radii`<br>• `curb`：`curb_polyline` (`closed: true/false`) | ORB+RANSAC 微对齐 → 差异化差分掩码 → 抗遮挡骨架/闭环 B-Spline 拟合 + 闭环扣除防串线。 |
| **4. `Solid Boundary`**<br>*(建筑立面、园林院墙)* | **Step 1 VLM 直出** | 贴地基线端点 `p1, p2` + 安全法向 `safe_normal` | 直接锁定墙脚地面接触线，天然不含屋顶、烟囱与画框边。 |
| **5. `Aperture / Gap`**<br>*(拱门 / 月洞门 / 双树间隙)* | **Step 1 VLM 直出** | 自带多孔洞 `portals[]` + 关系门洞 `relational_portals[]`（`left_jamb, right_jamb, portal_center`） | 支持单物体多孔洞（如埃菲尔铁塔双拱门）与无实体负空间间隙，不分割空气。 |

> **关键设计红利**：① 整套管线每张场景图只需 **1 次 VLM 推理 + 1 次轻量线形高亮编辑**，完全摆脱 SAM 在艺术插画上的跨域失效；② 按 5 类 `proxy_type` 分流，同一对象挂多个类型时互不冲突（如中央广场同时挂 `Isolated Volume` 与 `Guide Path (curb)`，分别产出 3D `Cylinder` 与 3D `Ribbon`）；③ 原 **Prompted SAM / SAM3** 路线保留为论文消融对照 Baseline，用于定量证明生成式线性代理在风格化场景与遮挡路沿上的压倒性精度优势。

---

## 五、三 Agent 严密逻辑闭环：「场景建台 → 路径优化 → 表达调制」（严格 1 + 3 场解耦）

这套数据结构把整个系统的三个 Agent 拧成一条零越界、无断层的决策链（详见 [文档 15 定稿规范](./15_end_to_end_system_workflow_and_unified_spec.md)）：

```text
  [Surveyor Agent]                [Navigator Agent]                [Director Agent]
  全场景 2D+3D Proxy 建台          场 ① 3D 空间路径联合优化         场 ②③④ 电影表达调制
  (Sketch-Agnostic, 1×/Scene)     (4+1 Primitives, <50ms)          (6 Beats + 3 Orientations)
 ┌──────────────────────────┐    ┌──────────────────────────┐     ┌──────────────────────────┐
 │ 输出 G = (P, E)：         │    │ 给定用户 2D 笔触 S_raw：  │     │ 锁死 3D 路径 C*(u) 不动   │
 │ • viewpoint + atmosphere │───▶│ 1. 锁定交互 Proxy 子集，  │────▶│ + 读 G 氛围/遮挡/门宽     │
 │ • E: 4类空间拓扑边        │    │    派生 4+1 槽位切段 M_seg│     │ 1. Style/Skill 路由       │
 │ • P: 全场景 5类 2D+3D     │    │ 2. 联合优化 min_Θ E(Θ)   │     │ 2. 分配 6节拍+3朝向+物理  │
 │      Proxy 与解析 SDF     │    │    求解 3D 路径 C*(u;Θ*) │     │ 3. 编译连续三场 o, v, f   │
 └──────────────────────────┘    │ 3. 重投影 B̂=π_K(C*) 闭环 │     └──────────────────────────┘
                                 └──────────────────────────┘
```

### 前端三态渐进式反馈（Mixed-Initiative User-in-the-Loop）
因为 `Surveyor` 已建好全场景 2D+3D Proxy（Norman *Signifiers* 理论），且 `Navigator` 实时重投影 $\hat{B}(u) = \pi_K(C^*)$：
1. **默认静默态（Ambient Hint）**：画布保持原图清爽，仅在核心 Proxy 节点与孔洞显示极淡微光锚点；
2. **落笔磁吸与虚实反馈（Active Sketch Feedback）**：用户画红线经过某个 Proxy 时，优化器 `<50ms` 求解 3D 轨迹并投回前实后虚的 $\hat{B}(u)$（绕到 3D Proxy 背面自动切虚线）；
3. **局部覆盖重绘与零漂移微调（Mixed-Initiative Refinement）**：用户在 $\hat{B}^{(t)}$ 上局部拖拽或覆盖重绘某段时，仅对编辑段启用 $E_{\text{sketch}}^{(t)}$、对其余段启用 $E_{\text{preserve}}^{(t)}$ 锁死参数，实现真正数学级的局部零漂移交互。

---

## 六、直接可用的论文 Method 论证模板（中英对照）

> **中文论文话术**：
> 受生态可供性理论（Gibson 1979）、物理可供性（Neisser 1989）、建筑空间认知原型（Lynch 1960）、单图几何到动作空间推理（Hoiem et al. 2005; Gupta et al. 2011; Grabner et al. 2011）以及开放词表场景图（ConceptGraphs '24; RoboPoint '24）启发，我们设计了视角无关的前置 **Surveyor Agent**（每张场景图仅运行一次）。它将单图理解形式化为「相机工作空间（Camera Workspace）」测绘：首先由 VLM 仅基于 RGB 原图推断视角模式、氛围、四类视角不变空间拓扑边（连通、包围、间隔、遮挡）以及 5 类统一 Proxy（`Isolated Volume`、`Landmark`、`Guide Path`、`Solid Boundary`、`Aperture / Gap`），并直接回归非线形原型的低维几何锚点（中心、主轴、门框、墙脚线）；随后仅针对曲折延展的 `Guide Path`（通道与路缘），调用图像编辑模型生成单张双色视觉高亮代理（Generative Linear Proxy），经背景 ORB+RANSAC 微对齐与像素差分提取出高保真 2D 向量样条，克服传统分割模型在风格化插画与遮挡路沿上的跨域断裂；最后借助轻量单目先验 $(K, D, \mathbf{g})$ 将全场景 Proxy 一次性抬升为对应的 5 类参数化 3D Proxy（`Cylinder / Pillar / Ribbon / Slab / Portal`）与解析 SDF，构建完整的 2D+3D 场景舞台 $\mathcal{G} = (\mathcal{P}, \mathcal{E})$，供下游 `Navigator Agent` 直接完成毫秒级联合路径优化。

> **English Paper Snippet (Ready for SIGGRAPH Method Section)**:
> *Grounded in ecological and physical affordance theory (Gibson 1979; Neisser 1989), spatial wayfinding prototypes (Lynch 1960), single-view geometry-to-workspace reasoning (Hoiem et al. 2005; Gupta et al. 2011; Grabner et al. 2011), and open-vocabulary scene graphs (Gu et al. 2024; Yuan et al. 2024), our sketch-agnostic **Surveyor Agent** formulates single-image understanding as **Camera Workspace** surveying (executed once per scene). First, a VLM operates purely on the RGB image to infer the viewpoint regime, atmosphere, four universal topological relations $\mathcal{E}$ (connectivity, containment, separation, occlusion), five unified Proxy types (`Isolated Volume`, `Landmark`, `Guide Path`, `Solid Boundary`, `Aperture / Gap`), and direct 2D geometric anchors for non-linear primitives (orbit centers, vertical axes, portals, and facade baselines). Next, specifically for curved linear `Guide Path` primitives (navigable corridors and perimeter curbs) where conventional segmentation models struggle on stylized artwork and occluded boundaries, we introduce a **Generative Visual Proxy** step: a single-pass image-editing model renders dual-color neon proxy overlays, which are micro-aligned back to the original image via background ORB+RANSAC homography and converted via differential masking into smooth, occlusion-repaired 2D vector splines. Finally, lightweight monocular priors $(K, D, \mathbf{g})$ lift all 2D Proxies into matching 3D parametric proxies (`Cylinder`, `Pillar`, `Ribbon`, `Slab`, `Portal`) with analytical SDFs, forming a reusable 2D+3D Proxy stage $\mathcal{G} = (\mathcal{P}, \mathcal{E})$ for downstream real-time trajectory optimization in the **Navigator Agent**.*

---

## 附录：`Surveyor Agent` 端到端实验协议与 Schema 规范

> 本附录用于指导 `Surveyor Agent` 完整实验链路（`VLM Step 1` → $\mathcal{G}^{\text{sem}}$ → `Generative Linear Proxy` 差分向量提取 → `Step 3` 单目 3D Proxy 抬升 → 完整 $\mathcal{G} = (\mathcal{P}, \mathcal{E})$），同时保留原 `SAM3` 服务端路线作为消融 Baseline（交接说明见 [agent/surveyor-experiment-handoff.md](../agent/surveyor-experiment-handoff.md)）。

### A.1 标准输出数据结构：完整 $\mathcal{G} = (\mathcal{P}, \mathcal{E})$ JSON Schema 样例

所有 2D 坐标均采用相对图像宽高的归一化坐标 $x, y \in [0, 1]$（左上角为 `(0, 0)`，右下角为 `(1, 1)`）；`proxy_3d` 采用以初始观察相机为原点的统一相对米制坐标：

```json
{
  "image_meta": {
    "width": 676,
    "height": 854,
    "viewpoint_regime": "elevated_isometric",
    "atmosphere": "Winter dusk Paris square with warm streetlamps and crisp snowy contrast.",
    "alignment_stats": { "bg_drift_before": 9.45, "bg_drift_after": 9.45, "inliers": 450 },
    "linear_mask_areas_pct": { "neon_green_paths": 14.67, "neon_magenta_edges": 2.08 },
    "camera_K": [[1100.0, 0.0, 338.0], [0.0, 1100.0, 427.0], [0.0, 0.0, 1.0]],
    "up_vector": [0.0, 0.98, 0.19]
  },
  "proxies": [
    {
      "id": "O2",
      "label": "central_plaza_island",
      "proxy_types": ["Isolated Volume", "Guide Path"],
      "guide_path_subtype": "curb",
      "vlm_anchor": {
        "coarse_box": [0.21, 0.76, 0.82, 0.87],
        "needs_generative_trace": true
      },
      "handles_2d": {
        "bounding_ellipse": { "center": [0.51, 0.81], "axes": [0.30, 0.06], "angle_deg": 0.5 },
        "guide_curve": { "points": [[0.21, 0.81], [0.35, 0.86], [0.52, 0.87], [0.70, 0.85], [0.82, 0.80]], "closed": true }
      },
      "proxy_3d": {
        "cylinder": { "origin": [0.1, -1.8, 11.2], "radius_min": 3.2, "height": 0.3 },
        "ribbon": { "control_points_3d": [[-3.1, -1.8, 10.5], [0.1, -1.8, 8.9], [3.3, -1.8, 10.6]] }
      }
    }
  ],
  "edges": [
    { "source": "O1", "target": "O2", "relation": "Containment", "detail": "lamp_post stands inside central_plaza_island" },
    { "source": "O2", "target": "O7", "relation": "Connectivity", "detail": "central_plaza connects directly to recessed_street" },
    { "source": "O5", "target": "O6", "relation": "Separation", "detail": "traversable gap between inner_right_tree and outer_right_tree" },
    { "source": "O5", "target": "O13", "relation": "Occlusion", "detail": "inner_right_tree stands in front of right_building_facade" }
  ],
  "relational_portals": [
    {
      "id": "G4",
      "edge_ref": ["O5", "O6"],
      "label": "right_twin_trees_gap",
      "proxy_type": "Aperture / Gap",
      "handles_2d": {
        "portal_center": [0.71, 0.69],
        "left_jamb": [0.67, 0.69],
        "right_jamb": [0.75, 0.69],
        "width_norm": 0.08
      },
      "proxy_3d": {
        "portal": { "origin": [2.4, -0.6, 10.1], "n_pass": [0.2, 0.0, 0.98], "b_span": [0.98, 0.0, -0.2], "width": 1.6, "height": 3.4 }
      }
    }
  ]
}
```

### A.2 合法词表枚举约束（供 VLM System Prompt 与后处理校验）

- **`viewpoint_regime`**：`eye_level` | `top_down` | `elevated_isometric` | `object_centric`
- **`proxy_types`**（5 类统一 Proxy，每节点 1–2 个，允许一对多）：
  - `Isolated Volume` | `Landmark` | `Guide Path` *(子型 `corridor` / `curb`)* | `Solid Boundary` | `Aperture / Gap`
- **`edges[].relation`**（统一 4 类视角不变拓扑）：
  - `Connectivity` | `Containment` | `Separation` | `Occlusion`
- *（注：`4+1` 运镜原语槽位 `Orbit / Spiral / Follow / Weave + Transition` 由下游 `Navigator` 按 `proxy_types` 确定性派生；离散朝向 `Aim / Forward / Lock` 归属 `Director` Stage 2，均不再放入 `Surveyor` VLM 输出。）*

### A.3 端到端实验与可视化验收清单（5 场景实测基准与消融对照）

1. **多风格 / 多视角 5 场景测试集**（位于 `experiments/surveyor_eval/images/{1..5}.png`，编译结果见 `output-antigravity/{1..5}/`）：
   - `1.png`（*Les Lanternes* 巴黎雪日插画广场）：检验 4 棵独立树干、7 个穿行门洞、被树干遮断的中央椭圆闭环补全 + 两侧开放人行道防串线；
   - `2.png`（街角咖啡馆扁平插画）：检验人行道/斑马线横向通道、直路沿、路灯竖轴与 4 个穿行间隙；
   - `3.png`（埃菲尔铁塔实拍对称轴）：检验竖直地标轴、单物体双拱门（`Arch#1/#2`）、带尖角与前弧的喷泉梯形闭环；
   - `4.png`（乡间蜿蜒公路水彩插画）：检验长距离 S 弯道路跨车辆遮挡中轴提取与双段木栅栏；
   - `5.png`（中式古典园林界画）：检验高密度多层次庭院、月洞门/亭拱门、八角花坛闭环与多段院墙基线。
2. **标准可视化调试叠图（6 张/场景）**：
   - `01_gen_linear_highlight.jpg`：Step 2a 图像编辑模型输出的双色霓虹线性高亮图；
   - `02_diff_masks.png`：Step 2b 背景微对齐（ORB+RANSAC）后的绿/品红差分掩码质检图（底部标注 `BG Drift` 与 `inliers`）；
   - `03_geometry_handles.png`：全场景 5 类 2D 几何手柄总览叠图；
   - `03b_handles_2x2_panel.png`：按原型拆分为 4 宫格的清晰验收图（① 体积/地标、② 通道/路缘向量、③ 孔洞/门洞、④ 墙面基线）；
   - `03c_multi_prototype_showcase.png`：一对多复合原型节点逐卡展示（验证单对象挂载多手柄互不冲突）；
   - `04_topology_graph.png`：$\mathcal{G}_{\text{scene}}$ 节点中心与 4 色空间拓扑有向边。
3. **关键量化与消融对比指标**：
   - **背景保真与微对齐**：5 场景实测均为 `450/450` RANSAC 内点，背景漂移 `BG Drift = 5.38–14.03 / 255`；
   - **消融对照（vs `SAM3 Baseline`）**：对比 `runs_5scenes/{v1_glm, v1_qwen4max, v2_glm, v2_qwen4max}` 与 `output-antigravity`，重点评估风格化插画上的线形完整度、遮挡闭环连续性与多原型手柄贴合度。
