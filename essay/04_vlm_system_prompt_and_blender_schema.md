# 工程落地：理论驱动的 VLM System Prompt 蓝图与 Blender 映射协议

本文档打通工作流图中的核心链路：
$$\text{Support Theory (Gibson + Christie + Pacing)} \longrightarrow \text{VLM System Prompt} \longrightarrow \text{Structured JSON} \longrightarrow \text{Blender } p(t), q(t)$$

![端到端理论注入与 Blender 编译架构](./figures/diagram_00_overall_framework.svg)

> **图解**：VLM 只做高层语义与审美决策（Stage 1 空间路由 + Stage 2 美学 Skill 编排），底层硬数学（防穿模样条、1/6 幂律积分、地平线锁定）全部交由 Blender 确定性编译器执行，实现“审美想象力 + 物理精确性”兼得。

---

## 1. 为什么 System Prompt 必须结构化注入三大理论？

普通提示词只让 VLM“看图猜运镜名称”，容易出现三类典型失败：
1. **穿模与空间误判**：把贴墙横线猜成 `Orbit`，或把穿拱门的线猜成普通 `Truck`（缺 **Gibson Affordance**）。
2. **朝向与构图粗糙**：不知道 `Aim` 应该盯着主体的哪个视觉重心、该不该留三分法前置空间、该用什么焦段（缺 **Christie Composition**）。
3. **无节奏感**：只输出空间分段，不告诉下游每段该慢看还是快走，导致 Blender 渲染出来像监控探头匀速扫过（缺 **Kinematic Pacing**）。

因此，新一代 **Theory-Grounded System Prompt** 应按**四阶段推理链（4-Stage Cinematographic CoT）**组织，让 VLM 在输出每个 Segment 时显式走完“物理可供性 → 动作空间 → 构图视效 → 节奏动态”四步推理。

---

## 2. 理论驱动的 System Prompt 核心模块结构

在现有 [drawable.md](../Camera_Trajectory/agent/prompts/drawable.md) 的基础上，建议按以下模块组织正式版 System Prompt：

1. **Module A — Role & Dual-Image Protocol（角色与双图分工）**
   - 明确 `Scene Img`（无遮挡物理结构、物体尺度、负空间、主体特征点）与 `Sketch Img`（2D 笔触拓扑与节点编号）的分工。
2. **Module B — Gibson Affordance Priors（空间可供性先验）**
   - 4 类原型（Detached Object / Aperture / Attached Surface / Path）的正向交互原语（`Wrapping`/`Piercing`/`Follow`/`Slide`）与负向物理禁忌。
   - 分段切分规则（交互物体切换、几何形态突变、朝向意图变化、连续同类物体逐一拆分）。
3. **Module C — Christie Camera Control & Composition Priors（动作空间与构图规范）**
   - `Position (6)` × `Orientation (3)` 动作空间、合法组合表、浅弧/穿孔消歧规则。
   - **新增构图先验**：
     - `framingRule`：`Center`（独立主体环绕、对称穿孔） vs. `RuleOfThirds`（横移/跟随并注视侧方地标，保留 Lead Room）。
     - `targetAnchor`：必须精确落在主体的视觉显著特征点上，而非笔触中心。
     - `recommendedFocalLengthMm`：穿行/跟随偏广角（`24–35mm`），环绕/立面偏标准中焦（`35–50mm`）。
4. **Module D — Kinematic Pacing Priors（运动学节奏与感知动力学先验）**
   - 显式写入三大规律：
     - **Two-Thirds Power Law**：曲率越大（紧环绕、急转弯）速度越慢；开阔直线段速度适度加快。
     - **Visual Dwell Time & 7-Second Rule**：`Orbit` 必须降速（`slow`），以保证观众有足够视觉驻留时间看清主体三维形态并避免背景 Judder。
     - **Optical Flow Stability**：`Weave` 经过窄孔洞/拱门瞬间需平稳降速（`dip_at_aperture`），穿出后平滑恢复。
     - **Transition Continuity**：整条路径首尾缓动，段间保证速度与朝向平滑过渡（`smooth_blend`）。

---

## 3. 升级版 VLM 输出 JSON Schema

该 Schema 向下兼容现有前端（保留 `startIndex`、`endIndex`、`position`、`orientation`、`targetSubject`、`targetAnchor`），同时新增 `interaction`、`composition` 和 `pacing` 三个理论驱动块，供用户交互微调与 Blender 脚本直接读取：

```json
{
  "strokeOverview": "先慢速环绕中心纪念碑展示其立体形态，随后沿广场中轴线流畅推进，最后减速平稳穿过街道拱门并在穿出后舒展视野，共 3 段。",
  "recommendedTotalDurationSec": 10.0,
  "segments": [
    {
      "segmentId": 1,
      "startIndex": 0,
      "endIndex": 12,
      "interaction": "Wrapping",
      "proxy": "Central Monument",
      "objectMorphology": "Detached Object",
      "affordancePrior": "四周存在开放空间，支持 360° 环绕，严禁穿透纪念碑实体。",
      "position": "Orbit",
      "orientation": "Aim",
      "targetSubject": "Central Monument",
      "targetAnchor": { "x": 0.48, "y": 0.56 },
      "composition": {
        "framingRule": "Center",
        "shotScale": "Medium",
        "focalLengthMm": 40,
        "occlusionPolicy": "MaintainLineOfSight"
      },
      "pacing": {
        "speedTier": "Slow",
        "relativeSpeedGain": 0.6,
        "curveProfile": "EaseInOut_CurvatureSlowdown",
        "durationRatio": 0.42,
        "pacingRationale": "环绕独立纪念碑曲率高，依据三分之二幂律与 7 秒法则需显著降速，为观众提供充足视觉驻留时间且避免背景频闪。"
      },
      "rationale": "节点 0–12 围绕纪念碑形成明显闭合弧线，属典型 Orbit + Aim 展示镜头。"
    },
    {
      "segmentId": 2,
      "startIndex": 12,
      "endIndex": 20,
      "interaction": "Follow",
      "proxy": "Plaza Ground",
      "objectMorphology": "Path / Ground Layout",
      "affordancePrior": "广场开阔通道具备清晰线性引导，支持沿中轴线向前巡航并保持地面净空。",
      "position": "Path Follow",
      "orientation": "Forward",
      "targetSubject": null,
      "targetAnchor": null,
      "composition": {
        "framingRule": "Center",
        "shotScale": "Wide",
        "focalLengthMm": 32,
        "occlusionPolicy": "AvoidObstacle"
      },
      "pacing": {
        "speedTier": "MediumFast",
        "relativeSpeedGain": 1.05,
        "curveProfile": "CurvatureAdaptive_Cruise",
        "durationRatio": 0.28,
        "pacingRationale": "广场路径平直、曲率极低，可适度提速形成快慢节奏对比，并使画面中心与光流扩张焦点重合。"
      },
      "rationale": "节点 12–20 沿广场地面直线推进，与前段环绕形成清晰过渡。"
    },
    {
      "segmentId": 3,
      "startIndex": 20,
      "endIndex": 28,
      "interaction": "Piercing",
      "proxy": "Street Arch",
      "objectMorphology": "Aperture",
      "affordancePrior": "拱门存在可通行负空间，支持居中穿行，禁止按实心墙面处理。",
      "position": "Weave",
      "orientation": "Forward",
      "targetSubject": null,
      "targetAnchor": null,
      "composition": {
        "framingRule": "Center",
        "shotScale": "Wide",
        "focalLengthMm": 28,
        "occlusionPolicy": "CenterInAperture"
      },
      "pacing": {
        "speedTier": "SlowToMedium",
        "relativeSpeedGain": 0.72,
        "curveProfile": "DipAtAperture_EaseOut",
        "durationRatio": 0.30,
        "pacingRationale": "穿越拱门时近景门柱深度骤降导致周边光流增大，需在穿孔截面处平滑减速防眩晕，穿出后柔和舒展。"
      },
      "rationale": "节点 20–28 沿纵深钻入街道拱门空隙，判定为 Weave + Forward。"
    }
  ]
}
```

---

## 4. Blender 下游实验验证映射表（JSON → Blender Python API）

当用户在前端完成确认（`Satisfy`）后，单图重建的 3D 场景与该 JSON 一起进入 Blender，按如下协议生成最终动画：

| JSON 字段 | Blender 对应对象 / API | 实现逻辑 |
| :--- | :--- | :--- |
| 3D 升维后的路径控制点 | `bpy.data.curves` (NURBS / Bezier Curve) | 结合单图深度/网格代理与 Gibson 安全净空约束（防穿模、孔洞居中、地面净空）生成 $C^2$ 平滑 3D 样条 $P(s)$ |
| `pacing.relativeSpeedGain` + `curveProfile` + 局部曲率 $\kappa(s)$ | Curve `eval_time` F-Curve（或逐帧 Camera `location` Keyframes） | 按支柱三公式积分 $t(s) = \int \frac{1}{v(\xi)}d\xi$ 生成非均匀时间重映射 $s(t)$，段边界处平滑混合 |
| `orientation == "Aim"` + `targetAnchor` | Empty Target + `DAMPED_TRACK` / `TRACK_TO` Constraint | 将 2D `targetAnchor` 射线投射到 3D 代理表面作为 Empty 位置；若 `framingRule == "RuleOfThirds"` 则施加轻微屏幕空间偏移 |
| `orientation == "Forward"` | `FOLLOW_PATH` (`use_curve_follow=True`) | 相机光轴顺切线方向前进，并在段切换处用四元数 SLERP 平滑过渡 |
| `orientation == "Lock"` | 固定旋转四元数 Keyframe | 保持该段初始世界朝向不变 |
| `composition.focalLengthMm` | `camera.data.lens` F-Curve | 在段过渡区内平滑插值焦距（避免突兀变焦跳变） |

---

## 5. 论文实验与消融设计建议（面向 SIGGRAPH 审稿人）

有了这套三元理论体系，在 Blender 场景中可以非常自然地设计 **Ablation Study（消融实验）** 与 **User Study（用户研究）**：
1. **w/o Gibson Affordance**：去掉物理可供性先验 → 对比穿模率（Collision Rate）、穿孔失败率、2D→3D 意图分类准确率。
2. **w/o Christie Composition**：去掉构图与朝向约束（如仅用 `Forward` 或笔触中心点盯梢）→ 对比主体出画率（Subject Out-of-Frame Ratio）、视线遮挡率（Occlusion Rate）。
3. **w/o Kinematic Pacing（Uniform Speed）**：去掉三分之二幂律与运镜节奏曲线，改用 Blender 默认匀速播放 → 对比视觉舒适度、频闪/光流峰值（Peak Optical Flow / Angular Velocity）、以及用户主观评分（自然度、电影感、对主体的看清程度）。
