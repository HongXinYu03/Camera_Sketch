# Camera Motion Theoretical Framework（相机运镜与控制完整理论库）

本目录为 **Content-Aware Sketch**（单图草图驱动的 3D 相机运镜生成与交互系统，面向 **Blender 3D 场景渲染验证**）提供系统的学术理论支撑与 VLM 知识注入规范。

这套理论体系覆盖一条 2D 草图变成专业 Blender 3D 电影运镜 $p(t), q(t)$ 的全部四个维度：
1. **空间物理合法性**（能不能这么走？）—— 生态心理学与空间感知
2. **构图与镜头语法**（该怎么看、用什么镜头？）—— 虚拟摄影与经典电影语法
3. **运动学节奏与舒适度**（该多快走、怎么变速？）—— 生物运动幂律、光流动力学与电影节奏
4. **草图人机协同闭环**（用户如何高效表达与纠偏？）—— Sketch-Based HCI 与混合主动交互

---

## 四大理论支柱 + 实战规则库总览

![理论架构与系统闭环总览](./figures/diagram_00_overall_framework.svg)

> **图解**：整套理论不是零散概念堆砌，而是一条端到端数据链路——用户的 2D 粗略笔触依次经过 **Gibson 空间物理层**（消歧防穿模）、**Christie 构图与导演美学层**（释放隐藏电影自由度）、**运动学节奏层**（2/3 & 3D 1/6 幂律与过孔光流减速），在 **Mixed-Initiative 前端闭环**经用户确认后，进入 **Blender 确定性编译器**生成无碰撞、$C^2$ 平滑的 3D 相机轨迹 $p(t), q(t)$。

| 模块文件 | 核心理论与代表文献 | 解决的核心问题 | 落地去向 |
| :--- | :--- | :--- | :--- |
| **[01_gibson_ecological_affordance.md](./01_gibson_ecological_affordance.md)** | Gibson (1979) *Ecological Affordance*；Warren & Whang (1987) 孔洞临界比 $A/S=1.30$；Rogers & Graham (1979) 运动视差；Wallach & O'Connell (1953) 动态深度效应；Khan et al. (I3D 2005) *HoverCam* | **2D→3D 空间消歧与物理合法性**<br>识别独立体、孔洞、平面、路径与前景框架，防穿模、定安全净空 | VLM 可供性推理先验 + Blender 避障/居中约束 |
| **[02_christie_camera_control_and_composition.md](./02_christie_camera_control_and_composition.md)** | Gleicher & Witkin (SIGGRAPH 1992) *Through-the-Lens*；He et al. (SIGGRAPH 1996) *Virtual Cinematographer*；Christie et al. (2008) 综述；Ronfard & Christie *Prose Storyboard Language (PSL)*；Lino & Christie (SIGGRAPH 2015) *Toric Space*；Mascelli / Katz / Bowen 经典电影语法 | **6-DoF 解耦、构图与镜头语义**<br>`Position(6) × Orientation(3)` 合法组合、三分法/留白、地平线锁定、视线防遮挡、焦段匹配 | VLM 动作空间与构图输出 + Blender 朝向约束与 FOV |
| **[03_kinematic_pacing_and_perceptual_dynamics.md](./03_kinematic_pacing_and_perceptual_dynamics.md)** | Lacquaniti & Viviani (1983) **2/3 幂律**；Pollick, Maoz & Flash (2009) **3D 1/6 幂律**（曲率 $\kappa$ + 挠率 $\tau$）；ASC 7-Second Rule；光流 $v/Z$；Minimum-Jerk/Snap；Disney 12 原则；Cutting et al. (2010) **$1/f$ 节奏**；Laban Effort；晕动症/角速度红线 | **时间重映射 $p(t)$ 与观感节奏**<br>环绕/螺旋降速看清细节、穿孔光流减速、直道提速对比、起落幅定格、段间阻尼衔接 | VLM 节奏意图输出 + Blender `eval_time` F-Curve 积分公式 |
| **[05_sketch_hci_and_mixed_initiative.md](./05_sketch_hci_and_mixed_initiative.md)** | Igarashi et al. (1998) *Path Drawing*；Burtnyk et al. (UIST 2002) *StyleCam* & (SIGGRAPH 2006) *ShowMotion*；Norman (1988) 心智模型与执行/评估鸿沟；Shneiderman (1983) 直接操纵；Horvitz (CHI 1999) *Mixed-Initiative UI* | **前端草图重绘反馈与交互编辑闭环**<br>论证 `Redrawn Stroke → Satisfy / User Edit → Edited Stroke` 的 HCI 合理性 | 论文 System Design / User Study 理论依据 |
| **[06_cinematic_shot_taxonomy_and_rules_reference.md](./06_cinematic_shot_taxonomy_and_rules_reference.md)** | 电影摄影实战规则汇编（**R-01 至 R-18**）+ 复合长镜头经典范式 | **可检索的摄影指导（DoP）规则百科**<br>把隐性影视经验转为 If-Then 结构化规则 | 按需直接抽取注入 VLM System Prompt |
| **[07_cinematic_artistry_and_directorial_aesthetics.md](./07_cinematic_artistry_and_directorial_aesthetics.md)** | Blain Brown *Cinematography*；Bruce Block *The Visual Story*；Bordwell *Film Art*；Mercado *The Filmmaker's Eye* | **从“几何直译”到“导演级艺术升维”**<br>动机驱动运镜、三层前景景深、戏剧揭示、光影氛围感知、4 种导演风格预设 | 论文核心故事线（Core Insight）+ VLM 导演审美注入 |
| **[04_vlm_system_prompt_and_blender_schema.md](./04_vlm_system_prompt_and_blender_schema.md)** | 理论 → Prompt → JSON → Blender 完整工程协议与 SIGGRAPH 三组消融实验设计 | **端到端系统落地与实验验证** | VLM System Prompt 编写 + Blender Python 脚本接口 |
| **[08_evaluation_survey_and_metrics.md](./08_evaluation_survey_and_metrics.md)** & **[09_literature_experimental_designs.md](./09_literature_experimental_designs.md)** | 顶会运镜评测体系（CLaTr / DOVER / CameraBench / User Study）与逐篇实验拆解 | **量化评测与实验对标协议** | 论文 Evaluation 章节与消融基准 |
| **[10_camera_trajectory_modeling_survey.md](./10_camera_trajectory_modeling_survey.md)** | 9 大相机轨迹建模范式 + 4 篇可编辑中间层论文拆解（Hypertubes / HORUS / Camera-on-Rails / StyleCam）+ 本项目四层可行建模架构 | **相机参数化建模与可编辑中间层设计** | 论文 Related Work + Method 中间层设计 |
| **[11_motion_taxonomy_and_theoretical_foundations.md](./11_motion_taxonomy_and_theoretical_foundations.md)** | `6 Position × 3 Orientation` 分类体系的 9 篇本地核心对标论文（全部配精裁原图）与四大跨学科理论支柱 | **运镜分类完备性与理论依据论证** | 论文 Method 分类合理性论证与审稿人防御 |
| **[12_cinematic_pacing_and_rhythm_framework.md](./12_cinematic_pacing_and_rhythm_framework.md)** | 由微及宏「四层运镜节奏理论框架」（生物幂律 → 感知光流 → Disney/Laban 风格 → $1/f$ 宏观弧线）+ 10 篇跨学科节奏/变焦论文精裁图 + Skill 参数词典 | **运镜节奏系统理论与 Skill 注入蓝图** | 论文 Method 节奏论证 + 下一阶段 Director Pacing Skill 设计 |
| **[13_surveyor_spatial_affordance_and_scene_grounding.md](./13_surveyor_spatial_affordance_and_scene_grounding.md)** | `Surveyor Agent` 定稿方案：4 大跨学科理论支柱（Gibson / Lynch / Hoiem '05 / Gupta '11 + 7 篇 2024 顶会）+ 视角无关场景图 $\mathcal{G}_{\text{scene}}=(\mathcal{V},\mathcal{E})$（空间拓扑边 + 一对多几何原型与运镜槽位）+ Semantic-First Prompted SAM 流水线 | **Surveyor Agent 空间拓扑与可供性推理定稿** | 论文 Method Phase 1 论证 + 三 Agent 衔接契约与前端交互 |
| **[14_navigator_proxy_lifting_and_joint_optimization.md](./14_navigator_proxy_lifting_and_joint_optimization.md)** | `Navigator Agent` 进阶数学建模（4 + 1 极简拓扑完备集 `Orbit / Spiral / Follow / Weave + Transition` × 类型化 3D 白模代理与解析 SDF × 全局联合能量优化 $E(\Theta)$ 与 2D 遮挡感知重投影闭环） | **Navigator Agent 4+1 白模优化建模定稿** | 论文 Method Phase 2 核心技术深度（Technique Strength）与求解器实现 |
| **[08_evaluation_survey_and_metrics.md](./08_evaluation_survey_and_metrics.md)** | 四层量化评测指标体系（Plan / 3D Trajectory / Rendered Video / User Study） | **量化评估“美学 Skill”好坏的完整公式与协议** | 美学 Skill A/B 实验与 Blender 自动评测脚本 |
| **[09_literature_experimental_designs.md](./09_literature_experimental_designs.md)** | 基于本地 **[papers/](./papers)** 8 篇真实 PDF 逐篇拆解的顶会实验设计（Galvane 2018 / Joubert 2016 / E.T. 2024 / GenDoP 2025 / Director3D 2024 等） | **真实顶会论文实验范式直接对标** | 论文 Experiments 章节设计、User Study 问卷与 Baseline 选择 |

---

## 论文写作中的使用建议（面向 SIGGRAPH）

- **Introduction & Related Work**：直接引用 `01`（生态可供性与空间深度感知）、`02`（从 *Through-the-Lens* 到 *Toric Space* 与 *PSL* 的虚拟摄影谱系）、`05`（从 *Path Drawing* / *StyleCam* 到人机混合主动草图控相机）。
- **Method — Theory-Grounded VLM Reasoning**：以 `01 + 02 + 03 + 06` 构建三元理论知识注入（Affordance + Composition + Pacing），解释为何不是“随便写一段 Prompt”，而是有严格认知与摄影学基础的**领域知识编译（Domain-Knowledge Grounding）**。
- **Method — Blender Trajectory Synthesis**：直接采用 `03` 中的 3D 六分之一幂律 + 孔洞光流权重积分公式生成 $p(t)$，结合 `02` 的地平线锁定与临界阻尼 SLERP 生成 $q(t)$。
- **Evaluation & Ablation Study**：采用 `04` 中的三组消融（`w/o Affordance`、`w/o Composition`、`w/o Pacing`）在 Blender 单图重建场景中进行定量指标（穿模率、出画率、遮挡率、峰值光流/角速度）+ 主观用户研究验证。
