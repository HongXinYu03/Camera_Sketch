# SIGGRAPH '27 评测体系与用户研究完整方案（Evaluation & User Study Plan）

> **本文档目的**：面向已定稿的 **SIGGRAPH '27 核心技术路线**（[文档 15](./15_end_to_end_system_workflow_and_unified_spec.md) 与 [文档 16](./16_siggraph_pipeline_and_figure_design.md)：**5 类 2D+3D Proxy + `4+1` 拓扑完备原语 + 混合离散-连续联合优化 $E(\Theta)$ + 3D→2D 遮挡感知重投影与零漂移编辑闭环**），从 [文档 09（顶会实验设计汇编）](./09_literature_experimental_designs.md) 中定向抽取最契合的 SIGGRAPH/顶会评测范式，固化为一套**高信噪比、可直接落地执行**的完整实验设计方案。

---

## 一、从文档 09 中“取精华、做减法”：评测范式映射总览

![SIGGRAPH '27 评测体系总览：3 大基线 × 5 组消融 × 3 大评测板块](./figures/diagram_17_siggraph_evaluation_framework.svg)

> **图解**：整套评测以 **3 大外部 Baseline（Skippy / AI+Blender / Manual Blender）+ 1 朴素单目反投影参照 + 5 组核心消融** 为对象，自上而下通过 **板块 A（全自动定量与消融）**、**板块 B（Galvane '18 风格受控用户研究）** 与 **板块 C（对齐帧渲染对比、双盲排序与局限性分析）** 形成闭环验收。

由于系统已正式**移除 `Director Agent`、去 Agent 化并聚焦 3D 路线建模与交互式联合优化**，我们对文档 09 的文献实验范式做严格筛选：

| 来源论文（均在文档 09） | **定向抽取并复用的核心实验设计** | 在本论文中的落地位置 |
| :--- | :--- | :--- |
| **Galvane, Lino & Christie (SIGGRAPH 2018)**<br>*Directing Cinematographic Drones* | ① 12–16 人组内用户研究 + 热身练习 + 3 类渐进任务；<br>② 经典 **6 维 1–5 Likert 箱线图（Box Plot）**；<br>③ 2–3 位专家定性访谈（Sec. 8.2）；<br>④ 直接引用原文 p.13 “草图无法局部修改”痛点作为我们的设计动机 | **板块 B · 受控用户研究主模板**（新增第 7 维 `Editability` 回应原文痛点） |
| **SketchPlan (2025)**<br>*Diffusion Drone Planning From Sketches* | ① **“同一条 2D 红线 × 不同场景障碍”控制变量图（Fig. 5）**；<br>② 按障碍密度分层统计的 `Path Distance + Collision Rate` 消融表（Table II） | **板块 A 消融表** + **板块 C Content-Aware 控制变量展示图** |
| **E.T. (ECCV 2024)**<br>*Exceptional Trajectories* | ① **Pure（单段原语）vs Mixed（多段复合）双子集拆分汇报（Table 2）**；<br>② 沿轨迹渐变色 3D 相机视锥（Frustum）可视化（Fig. 7） | **板块 A 定量主表分组** + **板块 C 3D 轨迹可视化图** |
| **FilmFlow (2026)**<br>*3D Virtual Film Cinematography* | **对齐归一化时间戳的 4 帧 Blender 渲染并排对比图（Fig. 3 & 4）**（审稿人无需点开视频即可一眼看出基线穿墙/撞树/跑偏） | **板块 C Blender 渲染对比主图** |
| **GenDoP (2025)** & **Zhou et al. (2026)** | ① 盲测视频排名 **AUR（Average User Ranking）** + **选中率 / 唯一最佳率** 双柱状图；<br>② 分段颜色与 3D 轨迹颜色一一映射画法（GenDoP Fig. 4）与 `✓/×` 消融表（Table 4） | **板块 A 消融表排版** + **板块 C 盲测偏好研究** |
| **Joubert & Hanrahan (2016)** | 独立 **Failure Cases（失败案例与局限性）** 展板（Fig. 10） | **板块 C 局限性专节**（提升 SIGGRAPH 评审可信度） |

> **明确舍弃的旧指标（不再分散注意力）**：因已移除 `Director Agent`，文档 09 中偏向影视剪辑与风格分类的 `DOVER-Aesthetic`、Zhou '26 的 `Movie Style / Era / Director F1`、`ASC 7s`、`3D 幂律 R²` **均不再作为主指标**，全部算力与篇幅聚焦于 **2D 重投影保真、GT 3D 零穿模、前后遮挡正确率、$G^2$ 光滑与 `<50ms` 实时性、二轮零漂移编辑与交互效率**。

---

## 二、对比基线矩阵与公平实验协议（3 大外部 Baseline + 1 朴素参照）

| 对比对象 | 定位 | 公平且极具说服力的配置协议 | 参与板块 |
| :--- | :--- | :--- | :---: |
| **1. Skippy** *(Krs et al., SIGGRAPH 2017)* | 经典单视图 2D 草图 → 3D 曲线建模标杆 | 在有 GT 3D 的 Blender 场景里，**直接给 Skippy 喂真实 GT 3D Mesh（给它“开挂上限”）**，而我们仅看单张 RGB 图；测其组合搜索路径在 3D 运镜上的平滑度、穿模率与意图忠实度。 | 板块 A · C |
| **2. AI + Blender 插件** *(BlenderMCP / VLM-Agent + `bpy`)* | 当代大模型直接控 3D 软件范式 | **给它满配真实工程权限**（GT Blender 场景对象清单、3D 包围盒、初始相机参数 + 允许 `bpy` 执行与 1–3 轮自动渲染自检），同时测 **Round 1 首轮生成** 与 **Round 2 局部修改** 的耗时、穿模与未编辑段漂移。 | 板块 A · B · C |
| **3. 人工手动 Blender** *(Manual 3D Bézier / Keyframing)* | 传统专业 3D 制作工具锚点 | 在 User Study 中作为“人工质量上限 / 时间成本下限”参照，对比完成时间、操作步数、NASA-TLX 认知负荷与 7 维 Likert 评分。 | 板块 B |
| **4. Direct Depth Lifting + Spline** *(朴素参照)* | 不做 Proxy 与联合优化的 2D→3D 直接反投影 | 用同一张单目深度图 $D(u,v)$ 将 $S_{\text{raw}}$ 逐点反投影到 3D 再做 B-Spline 平滑（约 15 行代码），专门暴露单图反投影的**跨边界飞点**与**永远无法绕到物体背面**的致命痛点。 | 板块 A · C |

> **渲染控制变量铁律**：在板块 C 将各方法导出的 3D 轨迹导入同一个 Blender 场景渲染视频时，**统一使用完全相同的默认平滑朝向（如 Look-At 主体/沿切线前看 + `Roll=0°`）与恒定/平滑速度重映射**，严格保证只比较**3D 空间轨迹几何本身**。

---

## 三、板块 A：自动化定量基准与 5 组消融实验（Quantitative Benchmark & Ablations）

### 3.1 测试集构建（双场景组 × 双复杂度子集）
- **Set A · GT 3D Blender 场景集（定量主表 + 渲染对比）**：准备 **3–5 个不同构图与障碍密度的 Blender 场景**（如 *Les Lanternes* 街区广场、室内拱门走廊、庭院/雕塑场景等），每场景设计 **4–5 条路线（合计 15–20 条）**，借鉴 **E.T. (2024)** 拆为两组汇报：
  - **`Simple` 子集**：单原语笔触（纯 `Orbit` / 纯 `Spiral` / 纯 `Follow` / 纯 `Weave`）；
  - **`Compound` 子集**：多段复合长笔触（含 `Transition` $G^2$ 衔接与多次绕前/绕后遮挡，最能拉开代差）。
- **Set B · 野生单张 RGB 图片集（泛化展示）**：收集 **6–8 张无 3D 资产的真实照片/插画**（覆盖平视、斜俯视、俯视、室内拱门），证明 AI+Blender 与 Skippy 无法直接运行而本系统可直接出 3D Proxy 舞台与虚实重投影。

### 3.2 五大核心客观量化指标
| 指标类别 | 具体指标 | 方向 | 测量方法与物理意义 |
| :--- | :--- | :---: | :--- |
| **1. 2D 意图忠实度** | **Reproj. Chamfer / Fréchet Error**（归一化图像坐标） | $\downarrow$ | 计算重投影 $\hat{B}(u) = \pi_K(C^*)$ 与手绘 $S_{\text{raw}}$ 的弧长对齐距离，验证未篡改用户构图意图 |
| **2. 3D 物理安全** | **GT Collision Rate (%)** & **Min Clearance (m)** | $\downarrow$ / $\uparrow$ | 在真实 **GT Blender 网格**（非仅在白模上！）逐帧检测穿模比例与最近障碍距离 |
| **3. 深度与遮挡拓扑** | **Occlusion Order Accuracy (%)** | $\uparrow$ | 校验轨迹在绕过前景/目标物体时的真实 3D 前后深度关系是否符合草图与 `Occlusion` 边 |
| **4. 几何流畅与效率** | **Mean 3D Jerk** · **$G^2$ Junction Error** · **Runtime (ms)** | $\downarrow$ | 衡量 3D 路径丝滑度、段间衔接连续性，以及交互级求解延迟（`<50ms` vs AI+Blender `20–90s`） |
| **5. 多轮编辑零漂移** | **Untouched-Segment 3D Drift (m)** *(Round 2)* | $\downarrow$ | 仅局部修改 1 段后，测量其余未编辑段的 3D 位移变化量（验证 $E_{\text{preserve}}^{(t)} \approx 0$） |

### 3.3 定量主表与消融表结构（直接对应论文 Table 1 & Table 2）

**Table 1 · 主基线定量对比（分 `Simple` / `Compound` 两组，在 Set A GT Blender 场景评测）**

| Method | Input Required | 2D Reproj. Err $\downarrow$ | GT Collision (%) $\downarrow$ | Occl. Acc (%) $\uparrow$ | Mean Jerk $\downarrow$ | Untouched Drift (R2) $\downarrow$ | Runtime $\downarrow$ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Direct Depth Lifting | Single RGB + Depth | — | — | — | — | N/A | ~10 ms |
| Skippy *(SIGGRAPH '17)* | **GT 3D Mesh** | — | — | — | — | — | — |
| AI + Blender *(MCP/`bpy`)* | **GT 3D Scene** | — | — | — | — | — | 20–90 s |
| **Ours (Proxy + 4+1 Opt)** | **Single RGB only** | **Best** | **~0%** | **Best** | **Best** | **~0.00 m** | **<50 ms** |

**Table 2 · 自身 5 组核心组件消融表（借鉴 GenDoP Table 4 & SketchPlan Table II 的 `✓/×` 版式）**

| Variant | 4+1 Primitives | $E_{\text{clr}}$ (SDF) | $E_{\text{occ}}$ | Outer Search | $E_{\text{pre}}^{(t)}$ | Reproj. Err $\downarrow$ | GT Coll. (%) $\downarrow$ | Occl. Acc (%) $\uparrow$ | Untouched Drift $\downarrow$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `w/o 4+1 Primitives` *(自由 3D B-Spline)* | $\times$ | $\checkmark$ | $\checkmark$ | $\checkmark$ | $\checkmark$ | — | — | — | — |
| `w/o E_clearance` | $\checkmark$ | $\times$ | $\checkmark$ | $\checkmark$ | $\checkmark$ | — | — | — | — |
| `w/o E_occlusion` | $\checkmark$ | $\checkmark$ | $\times$ | $\checkmark$ | $\checkmark$ | — | — | — | — |
| `w/o Outer Discrete Search` | $\checkmark$ | $\checkmark$ | $\checkmark$ | $\times$ | $\checkmark$ | — | — | — | — |
| `w/o E_preserve^(t)` *(仅 Round 2)* | $\checkmark$ | $\checkmark$ | $\checkmark$ | $\checkmark$ | $\times$ | — | — | — | — |
| **Ours (Full)** | $\checkmark$ | $\checkmark$ | $\checkmark$ | $\checkmark$ | $\checkmark$ | — | — | — | — |

#### 板块 A 可直接借鉴的原论文表格与版式参考

![E.T. (ECCV 2024) Table 2 & Fig. 6 — Pure（单段）vs Mixed（多段复合）双子集评测版式](./figures/et2024_fig6_clatr_pareto.png)

> **借鉴点（E.T. '24）**：把定量主表拆为 **Simple（单原语）** 与 **Compound（多段复合）** 两组汇报，专门暴露基线在多段衔接与多遮挡场景下的断崖式退化。

![SketchPlan (2025) Table II — 极简硬核的 Path Distance + Collision Rate 消融表](./figures/sketchplan2025_table2_ablation.png)

![GenDoP (2025) Fig. 5 & Table 4 — 场景适配对比与 ✓/× 组件消融表版式](./figures/gendop2025_fig5_rgbd_ablation.png)

> **借鉴点（SketchPlan '25 & GenDoP '25）**：采用清晰的 `✓ / ×` 消融开关矩阵配合 `Reproj. Err + GT Collision Rate + Untouched Drift` 硬指标，审稿人一眼就能看清 4+1 原语、解析 SDF、`Occlusion` 边与 $E_{\text{preserve}}^{(t)}$ 各自的独立增益。

---

## 四、板块 B：受控用户研究（直接对标 Galvane & Christie, SIGGRAPH 2018）

### 4.1 实验设计（Within-Subjects 拉丁方轮换）
- **被试规模**：**12–16 名参与者**（建议涵盖无 3D 基础的新手 + 有一定 Blender/3D 经验者，各约半数），另邀 **2–3 名 3D/影视领域专家**做定性深度访谈（对齐 Galvane Sec. 8.2）。
- **对比系统（3 套，拉丁方平衡顺序消除学习效应）**：
  1. **`Manual Blender`**（在 Blender 视口手动放置/调整 3D 路径曲线控制点）；
  2. **`AI + Blender Plugin`**（上传参考图/草图并通过自然语言对话让 AI 调 `bpy` 生成与修改）；
  3. **`Ours`**（在 2D 原图画布直接手绘 + 在前实后虚 3D→2D 重投影线 $\hat{B}(u)$ 上局部拖拽/覆盖重绘）。
- **热身阶段**：每个系统开始前给 **5 分钟** 演示与自由试画练习。

### 4.2 三项渐进任务（每人每系统约 10–12 分钟，总计 ~35–40 分钟）
1. **Task 1 · 基础单段交互运镜**：在给定场景中设计一条干净的环绕（`Orbit`）或穿隙（`Weave`）轨迹，要求无穿模且贴合目标意图。
2. **Task 2 · 复合多段长镜头**：在 *Les Lanternes* 等复杂多障碍场景中，设计一条包含「绕水果车 → 沿广场跟随 → 穿双树间隙 → 绕路灯螺旋上升」的连续多段轨迹。
3. **Task 3 · 局部微调再编辑（直接回应 Galvane '18 p.13 遗留痛点！）**：基于 Task 2 的结果，要求用户**只修改其中某一段**（例如把广场跟随段往外扩宽或调高），同时**保持其余三段位置不变**，专门检验局部修改效率与防漂移体验。

### 4.3 采集指标与 SIGGRAPH 标准图表
- **客观效率指标**：每项任务的**完成时间（Task Completion Time, s）**、**修改/重试轮数（Iterations）**、最终提交轨迹的 **GT 穿模率**。
- **主观负荷与满意度量表**：
  - **NASA-TLX** 认知与操作负荷总分；
  - **7 维 1–5 Likert 箱线图（沿用 Galvane '18 Fig. 12 版式）**：
    1. `Familiarity`（上手熟悉度）
    2. `Ease of Use`（易用性）
    3. `Fluidity`（生成轨迹流畅度）
    4. `Spatial Control`（3D 空间与深度可控感）
    5. `Precision`（意图对齐精准度）
    6. **`Editability`（局部修改流畅度与零漂移感 — 新增核心维！）**
    7. `Overall Satisfaction`（综合满意度）
  - 统计检验：对 3 组配对数据跑 **Friedman Test + Wilcoxon Signed-Rank Post-hoc（Bonferroni 校正）** 汇报 $p$ 值。

#### 板块 B 原论文标杆参考（Galvane, Lino & Christie, SIGGRAPH 2018）

![Galvane et al. (SIGGRAPH 2018) Fig. 9 — 俯视 2D 红线草图转 3D 无碰撞轨迹（需已有 3D 场景且不支持局部修改）](./figures/galvane2018_fig9_sketch_path.png)

> **为什么极适合对标**：Galvane '18 只能在**已有 3D 场景的俯视地图**上画线、再手动二次调高度，且原文 p.13 明确记录了用户抱怨“画完后不能局部改形状，只能重画整条线”；我们直接在**单张 2D 原图**上画线并靠 5 类 Proxy + 联合优化自动求解高度，且通过 **Task 3 局部再编辑** 与 $E_{\text{preserve}}^{(t)}$ 精准解决该痛点。

![Galvane et al. (SIGGRAPH 2018) Fig. 12 — 12 名新手用户在 6 个 1–5 Likert 维度上的标准箱线图](./figures/galvane2018_fig12_user_study.png)

> **直接复用该箱线图版式**：横轴将原图的 `Controller / Sketching / Framing` 替换为我们的 **`Manual Blender` / `AI + Blender` / `Ours`**，纵轴保留 1–5 分并补上第 7 维 **`Editability`**，这是 SIGGRAPH 评审最熟悉、最买账的 User Study 主图样式。

---

## 五、板块 C：定性视觉对比、盲测渲染与局限性分析（论文配图蓝图）

1. **核心视觉对比图 1 · 对齐时间戳 Blender 渲染帧（借鉴 FilmFlow Fig. 3 & 4）**：
   - 左侧展示输入单图 + 2D 红线草图；右侧 4 行分别对应 `Direct Depth Lifting` / `Skippy` / `AI + Blender` / `Ours`，每行展示对齐归一化进度 `t = 0.2, 0.4, 0.6, 0.8` 的 4 张渲染画面，用红框标出基线的穿树/撞墙/偏离位置。

![FilmFlow (2026) Fig. 3 & 4 — 对齐归一化时间戳的 Blender 渲染帧并排对比范式](./figures/filmflow2026_fig3_4_blender_comparison.png)

2. **核心视觉对比图 2 · “同笔触 × 异场景” Content-Aware 控制变量图（借鉴 SketchPlan Fig. 5）**：
   - 将**完全相同的一条 2D 笔触**分别贴在「实心建筑墙面」、「双树/拱门孔洞」、「独立路灯」三张图上，展示系统自动依据 5 类 Proxy 分别生成 `Follow (safe)`、`Weave`、`Spiral` 三种截然不同的合理 3D 轨迹。

![SketchPlan (2025) Fig. 4 & 5 — 同一条 2D 草图贴到不同场景障碍下生成差异化 3D 避障轨迹](./figures/sketchplan2025_fig4_5_sketches_to_3d.png)

3. **核心视觉对比图 3 · 多样化野生单图 Gallery（借鉴 E.T. Fig. 7 & GenDoP Fig. 4）**：
   - 在 Set B 的 6–8 张野生单图（平视、俯视、室内拱门、斜俯视）上，并排展示 **2D 前实后虚重投影 $\hat{B}(u)$** 与 **3D Proxy 舞台 + 4+1 分色相机视锥序列**（橙=`Orbit`、蓝=`Spiral`、绿=`Follow`、青=`Weave`、灰=`Transition`）。

![GenDoP (2025) Fig. 4 — 多段指令与 3D 轨迹分段配色一一对应的清晰对比画法](./figures/gendop2025_fig4_text_comparison.png)

![E.T. (ECCV 2024) Fig. 7 — 3D 场景中的渐变色相机视锥（Frustum）轨迹可视化范式](./figures/et2024_fig7_qualitative.png)

4. **双盲渲染视频偏好评测（借鉴 GenDoP AUR & Zhou '26 Fig. 7）**：
   - 邀请 **20–30 名盲测评委**（在线问卷），观看 Set A 中 10–15 组随机打乱顺序的 4 方法渲染视频（附输入红线图），选出**最佳（Sole-Selection）**并按 **1–4 排序（AUR）**，从「草图意图吻合度」与「3D 空间物理流畅度」两维做统计显著性检验。

![Zhou et al. (2026) Fig. 7 — 盲测人类评测的“选中率 + 唯一最佳率”双柱状图范式](./figures/zhou2026_fig7_human_eval.png)

5. **Failure Cases 与局限性展板（借鉴 Joubert '16 Fig. 10）**：
   - 坦诚展示 2–3 个典型边界失效案例（如单目深度估计严重尺度坍塌、物体被前景完全遮挡不可见、极度潦草产生多重拓扑歧义的笔触），并讨论未来引入多视图先验或轻量交互消歧的改进空间。

![Joubert & Hanrahan (2016) Fig. 10 — 坦诚展示约束冲突下的 Failure Case 展板范式](./figures/joubert2016_fig10_failure_cases.png)
