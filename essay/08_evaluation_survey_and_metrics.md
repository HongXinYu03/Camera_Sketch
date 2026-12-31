# 运镜控制评价体系文献综述与美学 Skill 量化实验协议

本文档回答两个核心实验问题：
1. **顶会怎么评？** 系统梳理图形学（SIGGRAPH / TOG）与视觉/生成领域（ECCV / CVPR / NeurIPS）在相机控制与虚拟摄影论文中公认的评价指标与实验范式，明确我们后期需要对齐的 Baseline 与 Benchmark。
2. **美学 Skill 怎么量化？** 针对“美学是否真的比纯几何直译更好、模块化 Skill 是否优于单一长 Prompt”，设计一套**无需完全依赖主观拍脑袋、从 JSON 规划到 3D 轨迹再到 Blender 渲染视频全链路可量化**的四层评测协议。

---

## 一、图形学与视觉顶会运镜评价方法综述

### 1.1 经典 SIGGRAPH / TOG 虚拟摄影与无人机运镜评测范式

| 代表论文 | 评测维度 | 核心量化指标 | 主观实验设计 |
| :--- | :--- | :--- | :--- |
| **Lino & Christie (SIGGRAPH 2015)**<br>*Toric Space* | 构图精度、交互效率 | 屏幕空间构图误差（Framing Error）、求解耗时 | 任务耗时与用户易用性对比 |
| **Joubert & Roberts (SIGGRAPH 2015/2016)**<br>*Quadrotor Camera Shots* | 动力学可行性、平滑度 | 位置/速度/加速度/Jerk/Snap 范数、物理约束违背率 | 专家与新手镜头质量对比 |
| **Galvane, Lino & Christie (SIGGRAPH 2018)**<br>*Directing Cinematographic Drones* | 构图保持、防遮挡、物理可行性 | Toric 构图误差 $\mathcal{F}$、目标出画率（Out-of-Frame Rate）、视线遮挡率（Occlusion Rate）、碰撞次数 | 新手与专业摄影师双群体 User Study（易用性 + 意图对齐精度） |
| **Jiang, Wang, Christie & Chen (SIGGRAPH 2020)**<br>*Example-Driven Virtual Cinematography* | 风格迁移保真度、泛化鲁棒性 | 预测参数分布损失（Generality Loss）、不同目标距离下的鲁棒性误差 | 风格迁移视频并排视觉对比 + 2AFC 人类偏好测试 |

### 1.2 近年（2024–2026）生成式相机轨迹与 VLM 摄影评测基准

| 代表论文 / 基准 | 评测对象 | 核心量化指标 | 对我们的借鉴意义 |
| :--- | :--- | :--- | :--- |
| **E.T. (Courant et al., ECCV 2024)** & **GenDoP (2025)**<br>*Text-to-Camera-Trajectory* | 3D 相机轨迹分布与语义对齐 | **$\text{FD}_{\text{CLaTr}}$**（轨迹分布 Fréchet 距离，类似轨迹版 FID）、**CLaTr-Score**（文本-轨迹对比对齐分，类似轨迹版 CLIP）、**Motion Classifier F1** | **核心对标基准**：可将我们 Blender 导出的 3D 轨迹转入 CLaTr 空间，直接量化我们的轨迹比“几何直译”更接近真实好莱坞电影轨迹分布！ |
| **DOVER (Wu et al., ICCV 2023)** | 渲染视频客观画质与美学 | **DOVER-Aesthetic**（解耦构图/美学分） vs. **DOVER-Technical**（技术失真分） | 专门评估 Blender 渲染视频的**视觉美学提升**，剥离单图重建本身纹理瑕疵带来的干扰 |
| **VBench / DynamicEval (2024–2025)** | 动态相机视频平滑度与一致性 | **Motion Smoothness**、**Debiased Motion Smoothness**（消除大运镜误判的去偏平滑度） | 衡量镜头运动是否流畅无卡顿/抖动 |
| **ShotBench / CameraBench (2024–2025)** | VLM 镜头语言理解精度 | 景别、视角、构图法则、运镜原语分类准确率 | 衡量美学 Skill 注入后，VLM 自身镜头语言决策准确率的提升 |

---

## 二、面向美学 Skill 实验的四层量化评测协议（Quantitative Evaluation Protocol）

![美学 Skill 四层全链路量化评测金字塔](./figures/diagram_08_four_tier_evaluation.svg)

> **图解**：四层评测自底向上逐级验证——**Tier 1** 跑完千问 VL 即可秒级筛选 Prompt/Skill 优劣；**Tier 2** 在 Blender Python 中毫秒级精确计算防穿模、构图、3D 幂律 $R^2$ 与 `FD_CLaTr`；**Tier 3** 对标 FilmFlow 2026 用外部视频评测器（DOVER / VideoReward / CameraBench Probe）避免自评偏置；**Tier 4** 用双盲人类研究（GenDoP AUR + Galvane 6 维箱线图）完成最终 SIGGRAPH 级别验收。

为了科学证明 **“模块化美学 Skill（Skill-Augmented VLM Director）”** 显著优于 **“纯几何直译（Literal Geometry）”** 和 **“单一长提示词（Monolithic Prompt）”**，我们将评测拆解为由浅入深的 **4 个层级**，每一层都有明确可计算的数学指标：

### Tier 1：VLM 规划层指标（JSON Plan-Level — 跑完千问 VL 即可自动算）
用于快速迭代调试美学 Skill，不需要每次都跑完 Blender 渲染：
1. **结构合规率（Schema & Legal-Combination Validity, $\uparrow$）**：JSON 合法性、合法 `Position × Orientation` 组合率、无非法穿墙/贴墙 `Orbit`（Gibson 禁忌零违背率）。
2. **分段与交互原语准确率（Segment Boundary IoU & Primitive F1, $\uparrow$）**：对照人工标注的 Ground-Truth 分段，计算边界误差与动作分类 F1。
3. **导演自由度激活率（Artistic DoF Utilization, $\uparrow$）**：衡量模型是否真正做出了情境化的美学决策（而非所有段都输出相同的默认焦距 `35mm`、默认匀速 `1.0`、默认 `Center`），包括焦段方差、速度档位对比度、仰俯/构图策略多样性。
4. **风格响应可控性（Style Responsiveness Score, $\uparrow$）**：对**同一张图 + 同一条笔触**分别挂载 `Epic`、`Contemplative`、`Dynamic` Skill 时，输出参数（速度增益、焦段、仰俯角、缓动曲线）是否按预期方向发生显著分化（用组间方差 / Mann-Whitney U 检验验证）。

### Tier 2：Blender 3D 轨迹与运动学层指标（Trajectory-Level — Blender Python 自动算）
在 Blender 生成最终 3D 轨迹 $p(t), q(t)$ 后，全部可由 Python 脚本毫秒级精确计算：

| 指标名称 | 数学定义 / 计算方式 | 方向 | 衡量什么 |
| :--- | :--- | :--- | :--- |
| **2D 草图忠实度（Sketch Projection Fidelity）** | 将 3D 轨迹 $p(t)$ 投影回初始相机像平面，计算与用户原 2D 笔触的归一化 **Chamfer Distance / Fréchet Distance** | $\downarrow$ | 证明艺术升维**没有篡改用户原本的空间意图** |
| **物理碰撞率（Collision Rate）** | 轨迹上与场景网格距离 $d(p(t), \mathcal{M}) < r_{\text{safe}}$ 的帧占比 | $\downarrow$（目标 0%） | 验证 **Gibson Affordance** 防穿模与孔洞安全净空 |
| **目标出画率（Out-of-Frame Rate）** | `Aim` 段中，目标 3D 锚点投影落在画面外或边缘安全框外的帧占比 | $\downarrow$ | 验证 **Christie Framing** 构图稳定性 |
| **构图法则误差（Composition Error, $\mathcal{E}_{\text{comp}}$）** | 目标投影点到目标构图点（中心点或三分线交点）的归一化欧氏距离均值 | $\downarrow$ | 量化构图精准度 |
| **视线遮挡率（Occlusion Rate）** | 从 $p(t)$ 向 `targetAnchor` 发射 Raycast 被非预期物体长时间遮挡的帧占比 | $\downarrow$ | 验证 **Line-of-Sight** 可视性 |
| **地平线稳定性（Horizon Roll Error）** | $\frac{1}{T}\int_0^T |\text{roll}(t)|\,dt$ | $\downarrow$（目标 $\approx 0^\circ$） | 验证专业地平线锁定公理 |
| **轨迹平滑度（Normalized Jerk / Snap）** | 线加加速度 $\overline{\|\dddot{p}(t)\|}$ 与角加加速度 $\overline{\|\dddot{q}(t)\|}$ | $\downarrow$ | 衡量镜头物理惯性与防抖水平（对齐 SIGGRAPH 无人机标准） |
| **生物运动幂律拟合度（$R^2_{\text{PowerLaw}}$）** | $\log v(t)$ 与 $-\frac{1}{3}\log\kappa(t) - \frac{1}{6}\log|\tau(t)|$ 的决定系数 $R^2$ | $\uparrow$ | **核心美学量化指标**：匀速直译 $R^2 \approx 0$，美学 Skill 显著提高自然度 |
| **7 秒法则舒适合规率（Angular Comfort Rate）** | 满足水平角速度 $\omega_{\text{yaw}}(t) \le 20^\circ/\text{s}$ 且俯仰 $\omega_{\text{pitch}}(t) \le 15^\circ/\text{s}$ 的帧占比 | $\uparrow$ | 量化无频闪（No Judder）、无晕动症的视觉舒适度 |
| **节奏对比度（Pacing Contrast Index, PCI）** | 巡航段平均速度 / 环绕展示段平均速度（健康电影区间约 `1.3 – 2.2`） | 落在 `[1.3, 2.2]` | 衡量是否具备“慢看—快移”的呼吸节奏，而非全程死板同速 |
| **真实电影轨迹分布距离（$\text{FD}_{\text{CLaTr}}$）** | 使用 E.T. 开源的 CLaTr 编码器计算生成轨迹与真实电影轨迹库的距离 | $\downarrow$ | **顶会对标核心指标**：直接证明生成轨迹分布逼近真实电影摄影 |

### Tier 3：Blender 渲染视频感知美学指标（Rendered Video-Level — 自动化视觉评估）
对 Blender 渲染出的 MP4 视频直接计算：
1. **DOVER-Aesthetic Score（$\uparrow$）**：客观美学构图质量评分（与 DOVER-Technical 解耦）。
2. **VBench Motion Smoothness / Debiased Smoothness（$\uparrow$）**：视频级时间连贯与运镜平滑度。
3. **光流舒适度（Peak Peripheral Optical Flow, $\downarrow$）**：用 RAFT 计算视频边缘区域的 95 分位光流幅值，重点对比穿拱门（`Weave`）段开启/关闭孔洞减速 Skill 时的光流峰值下降幅度。
4. **盲测 VLM-as-a-Judge（自动化导演评审）**：将两个方法渲染的视频均匀抽帧（或直接输入多模态大模型如 Gemini Pro / GPT-4o）做**盲测成对比较（Blind Pairwise A/B）**，按 *构图美感、节奏自然度、主体清晰度、整体电影感* 四维打分（作为人工 User Study 前的高效代理验证）。

### Tier 4：人类用户研究协议（Human User Study — SIGGRAPH 必备）
- **被试分组**：建议招募 **20–30 名普通用户 + 3–5 名影视/3D 动画专业人士（Expert Cinematographers）**。
- **实验一：盲测 2AFC 成对偏好测试（Perceptual Quality）**
  - 随机打乱顺序并排播放视频，让被试在 4 个维度选择更优项：**整体电影感（Cinematic Quality）**、**视觉舒适度（Visual Comfort）**、**主体观察清晰度（Subject Clarity）**、**与原 2D 草图的意图一致性（Intent Fidelity）**。用二项检验（Binomial Test）或 Bradley-Terry 模型报告统计显著性（$p < 0.01$）。
- **实验二：交互效率与可控性实验（Interactive Authoring Study）**
  - 对比 **Blender 手动 K 帧** vs. **我们的草图 + 美学 Skill + 画布编辑系统**，记录：完成同等质量复合运镜的**任务耗时（Task Completion Time）**、**编辑迭代次数**，以及 **NASA-TLX（认知负荷）** 和 **SUS（系统可用性量表）** 得分。

---

## 三、推荐的实验对比组（Baselines & Ablations）

为了在论文中立住脚，建议设置以下 **5 组对比**：
1. **Baseline 1 — Geometric Projection（纯几何直译）**：类似 Igarashi Path Drawing，直接把 2D 笔触投影到 3D 匀速播放（无 VLM、无美学）。
2. **Baseline 2 — Vanilla VLM（基础 VLM 几何解析）**：只给 VLM 简单提示词让它猜基础运镜，按默认匀速 + 默认 35mm 渲染（验证“VLM 懂几何但不懂艺术”的核心观察）。
3. **Baseline 3 — Monolithic Prompt VLM（单一巨型提示词）**：把所有理论硬塞进一个超长 System Prompt，不做模块化 Skill 路由（验证模块化 Skill 相比 Prompt 堆砌的优势）。
4. **Ablations（消融实验）**：
   - `Ours w/o Affordance`（去掉 Gibson 物理约束）
   - `Ours w/o Composition Skills`（去掉构图/仰俯/焦段 Skill）
   - `Ours w/o Pacing Skills`（去掉幂律与孔洞节奏 Skill，改为匀速）
5. **Ours (Full) — Skill-Augmented AI Cinematographer**：完整两阶段路由 + 模块化美学 Skills + Blender 确定性运动学编译（并额外展示同一笔触切换 `Epic` / `Contemplative` / `Dynamic` Skill 的可控风格结果）。
