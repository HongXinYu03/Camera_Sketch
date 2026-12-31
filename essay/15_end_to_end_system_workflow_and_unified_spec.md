# 全系统端到端流程与统一概念规范（Unified Pipeline & Variable Spec · 定稿版）

> **本文档目的**：作为全系统的**唯一权威流程与命名规范（Single Source of Truth）**，统一整合 [文档 12（Director 节奏与三场编译）](./12_cinematic_pacing_and_rhythm_framework.md)、[文档 13（Surveyor 场景图）](./13_surveyor_spatial_affordance_and_scene_grounding.md) 与 [文档 14（Navigator 3D 代理与联合优化）](./14_navigator_proxy_lifting_and_joint_optimization.md)，消除跨阶段重复命名与职责越界，供后续同步更新流程图与论文 Method。

---

## 一、核心架构定稿决策（5 项终局收口）

| 决策项 | 最终定稿规则 | 收益 |
| :--- | :--- | :--- |
| **1. 统一 5 类 Proxy（2D+3D 一体）** | 将原 `Path / Corridor` 与 `Perimeter Edge` 合并为 **`Guide Path`**，全系统严格收敛为 **5 类 Proxy**；且 **3D 参数化 Proxy 抬升前移至 `Surveyor` Step 3**（每场景仅算 1 次） | 彻底消灭“6 类 vs 5 类”割裂；避障覆盖全场景所有物体，Navigator 真正实现 `<50ms` 实时重优化 |
| **2. `affordance_slots` 归属** | 从 `Surveyor` 移出，下沉至 **`Navigator`**（由交互 Proxy 类型确定性派生合法的 `4+1` 运镜槽位） | `Surveyor` 保持纯粹的场景几何与拓扑测绘，大幅缩减 VLM 输出冗余 |
| **3. 朝向归属（彻底 1+3 场解耦）** | 粗朝向 **`Orientation (Aim / Forward / Lock)`** 全部归入 **`Phase 3 · Director`**；**`Phase 2 · Navigator` 100% 专注求解 3D 空间位置路径 $C^*(u; \Theta^*)$** | 职责边界达到极致干净：`Navigator = 场 [1] 位置路径`，`Director = 场 [2][3][4]` |
| **4. 联合优化能量 $E(\Theta)$（4 大类 · 7 项）** | 完整保留文档 14 的 7 项能量，按职责收口为 **4 大类**：**① 意图保真**（$E_{\text{sketch}}^{(t)}$）、**② 场景物理与前后拓扑**（$E_{\text{clearance}} + E_{\text{occlusion}}$）、**③ 几何流畅与多轮编辑稳定**（$E_{\text{continuity}}(G^2) + E_{\text{geom}} + E_{\text{preserve}}^{(t)}$）、**④ 单目防歧义弱先验**（$E_{\text{prior}}$，取代原 `E_interaction`），外加可选消融项 $E_{\text{visual}}$ | 区分「硬结构绑定（4+1 参数化）」与「数值权衡目标」，论文叙事与逐项消融逻辑极其清晰 |
| **5. 全仓命名强制统一** | 淘汰“白模代理 / 几何原型碎片叫法”，全局统一使用：**`Proxy`**（5 类）、**`4+1 Primitives`**、**`6 Narrative Beats`** | 论文、代码、流程图词表 100% 同构 |

---

## 二、极简全局符号表（Single Source of Truth）

整条系统从输入到渲染，核心数据结构收口为 **6 个标准对象**：

| 符号 | 名称 | 产出者 | 消费者 | 精确职责 |
| :--- | :--- | :--- | :--- | :--- |
| **`I_scene`, `S_raw`** | 单图 + 2D 草图 | User | Surveyor (`I_scene`), Navigator (`S_raw`) | 原始输入；Surveyor 不看草图（每场景仅运行 1 次） |
| **`G = (P, E)`** | 全场景 **2D+3D Proxy 舞台** | **Phase 1 · Surveyor** | Navigator, Director | `P` = 全场景 **5 类 2D+3D Proxy**（含 2D 手柄 + 3D 位置/高度/半径/门宽与解析 SDF）；`E` = 4 类空间拓扑边 + 全局视角/氛围 |
| **`P_active ⊆ P`** | 交互 Proxy 索引子集 | **Phase 2 · Navigator** | Navigator 优化器, Director | 从 `Surveyor` 建好的 `P` 中锁定与用户笔触绑定的交互 Proxy（其余 Proxy 继续参与全局 SDF 避障） |
| **`M_seg`** | 离散空间分段骨架 | **Phase 2 · Navigator** | Navigator 优化器, Director | `[S_1, J_{1,2}, ..., S_K]`，每段绑定 1 个 `4+1` 空间原语 + 交互 Proxy ID（不含朝向） |
| **`C*(u; Θ*)` & `B̂(u)`** | 最优 3D 路径 & 2D 遮挡重投影 | **Phase 2 · Navigator** | 前端闭环 (`B̂`), Director (`C*`) | 全局联合优化得到的 0 穿模 $G^2$ 空间路径（**场 ①**），及其透视重投影（前实后虚） |
| **`(p(t), q(t), f(t))`** | 7-DoF 连续电影轨迹 | **Phase 3 · Director** | Blender / 下游 3D | 锁死空间路径，编排**视线场 ② `o`、速度场 ③ `v`、光学场 ④ `f`** 编译出的最终 7 参数轨迹 |

---

## 三、5 类 Proxy 一以贯之的全生命周期（Surveyor → Navigator → Director）

**核心逻辑**：`Surveyor` 一次性完成全场景 5 类 Proxy 的 **2D 测绘 + 轻量 3D 参数化建模**（位置、高度、半径、门宽与解析 SDF），交出完整的 3D Proxy 舞台 $\mathcal{G} = (\mathcal{P}, \mathcal{E})$；`Navigator` 直接在该舞台上筛选与笔触绑定的交互 Proxy、派生 `4+1` 槽位并求解 3D 空间路径；`Director` 读取同一批 Proxy 的尺度与遮挡关系编排朝向、速度与焦距。

| 统一 Proxy 类型（5 类） | Phase 1 · Surveyor（全场景 2D + 3D 建模）<br>2D 手柄 $\to$ 3D 参数化 Proxy & 解析 SDF | Phase 2 · Navigator（场 ① 路径求解）<br>交互绑定与 `4+1` 参数化原语 | Phase 3 · Director（场 ②③④ 调制）<br>绑定的物理 / 构图准则 |
| :--- | :--- | :--- | :--- |
| **1. `Isolated Volume`**<br>*(水果车、广场岛)* | `bounding_ellipse` + `base_pt`<br>$\to$ **3D `Cylinder`** $\{O, \mathbf{u}, r_{\min}, H\}$ | **`Orbit` (4D)**<br>*(定高平面环绕)* | `1/6 Power Law` 曲率降速 + 视觉驻留 (`Inspect / Establish`) |
| **2. `Landmark`**<br>*(路灯、铁塔、树干)* | `vertical_axis` + `base_pt`<br>$\to$ **3D `Pillar`** $\{O, \mathbf{a}, r_{\min}, H\}$ | **`Spiral` (6D)** / `Orbit`<br>*(绕竖直轴螺旋爬升)* | `1/6 Power Law`（曲率+挠率）+ 三分法锁定 (`Reveal / Inspect`) |
| **3. `Guide Path`**<br>*(街道 `corridor` / 路缘 `curb`)* | 统一 2D 引导曲线 $\gamma(s)$<br>$\to$ **3D `Ribbon`** $\{\Gamma(s), \mathbf{t}, \mathbf{n}, \mathbf{u}\}$ | **`Follow` (4D)**<br>*(沿线定距定高跟随)* | `ASC 7s` 巡航 + 广角呼吸 / 前景视差 (`Transit`) |
| **4. `Solid Boundary`**<br>*(建筑立面、实墙)* | `baseline_segment` + 安全法向 $\mathbf{n}_{\text{safe}}$<br>$\to$ **3D `Slab`**（半空间硬避障） | 避障 SDF / 安全侧 **`Follow` (4D)**<br>*(严禁 `Orbit / Weave`)* | 前景视差 / 安全侧横移 |
| **5. `Aperture / Gap`**<br>*(双树间隙、拱门)* | `span_segment` + `portal_center`<br>$\to$ **3D `Portal`** $\{O_p, \mathbf{n}_{\text{pass}}, \mathbf{b}_{\text{span}}, w_p, H_p\}$ | **`Weave` (6D)**<br>*(3 点二次 Bézier 穿孔)* | 光流 $v/Z$ 过孔减速 `Dip-at-Aperture` (`Build-up`) |
| *(自由空间 / 无交互 Proxy)* | *(受全场景全部 3D Proxy SDF 联合避障)* | **`+ Transition` (3–6D)**<br>*($G^2$ 三次 B-Spline 自由过渡)* | 段间平滑衔接 / 无主体柔和淡出 (`Settle`) |

---

## 四、端到端四阶段全流程（严格 1 + 3 场解耦）

```text
  [Clean Scene I_scene]                           [2D Sketch S_raw]
            │                                             │
            ▼                                             │
┌────────────────────────────────────────────┐            │
│ PHASE 1 · Surveyor Agent (Sketch-Agnostic) │            │
│  1. VLM (仅看 RGB，不喂深度):              │            │
│     Global(视角,氛围) → Nodes(5类 Proxy)   │            │
│     → Edges E(连通/包围/间隔/遮挡)         │            │
│  2. Prompted SAM + 确定性 2D 几何手柄提取  │            │
│  3. 轻量 3D Proxy 抬升 (单目 K, D, g):     │            │
│     反投影全场景 5 类 3D 简模与解析 SDF    │            │
│  Output: 2D+3D Proxy 场景舞台 G = (P, E)   │            │
└───────────────────┬────────────────────────┘            │
                    │ G = (P, E)                          │
        ┌───────────┴─────────────────────────┐           │
        │                                     ▼           ▼
        │                         ┌──────────────────────────────────────────────┐
        │                         │ PHASE 2 · Navigator Agent (场 ① 空间路径优化) │
        │                         │  1. 交互 Proxy 绑定 + Affordance 槽位派生:   │
        │                         │     从 G 锁定交互子集 P_active，切分 4+1 段  │
        │                         │  2. 全局联合优化 min_Θ E(Θ) (15–25D, <50ms): │
        │                         │     直接消费 G 中全场景 3D Proxy 解析 SDF:   │
        │                         │     ① 意图保真: E_sketch^(t)                 │
        │                         │     ② 场景物理: E_clearance + E_occlusion    │
        │                         │     ③ 流畅稳定: E_cont(G²)+E_geom+E_pre^(t)  │
        │                         │     ④ 防歧义先验: E_prior (极弱正则)         │
        │                         │  3. 3D→2D 遮挡感知重投影: B̂(u) = π_K(C*)     │
        │                         │     (3D Proxy 前方实线、绕后自动虚线)         │
        │                         └───────────┬─────────────────────▲────────────┘
        │                                     │                     │ 用户在 B̂^(t) 局部重绘/拖拽
        │                                     │                     │ 触发 E_sketch^(t) + E_preserve^(t)
        │                                     │ C*(u; Θ*) + M_seg   │ (未编辑段参数零漂移，<50ms)
        ▼                                     ▼                     │
┌───────────────────────────────────────────────────────────┐       │
│ PHASE 3 · Director Agent (场 ②③④ 电影表达编排与编译)       │       │
│  1. 全局风格与 Skill 路由:                                 │       │
│     读 G 氛围 → Laban 4 风格先验 + 动态挂载 4 类 Skills   │       │
│  2. 离散分段导演编排与物理定标:                            │       │
│     • 分配 6 类叙事节拍 (Establish/Transit/Build-up/      │       │
│       Reveal/Inspect/Settle)                              │       │
│     • 分配每段离散朝向意图 (Aim / Forward / Lock)         │       │
│     • 前置绑定幂律 / 光流 v/Z / ASC 7s / 前景视差约束     │       │
│  3. 确定性连续三场编译 (沿分段局部进度 u_k):               │       │
│     ② 视线场 o(u_k) · ③ 速度场 v(u_k) · ④ 光学场 f(u_k)  │       │
└───────────────────────────┬───────────────────────────────┘
                            │ (p(t), q(t), f(t))
                            ▼
┌───────────────────────────────────────────────────────────┐
│ PHASE 4 · Downstream 3D / Blender 确定性渲染与四层评测     │
└───────────────────────────────────────────────────────────┘
```

---

## 五、全仓统一词表与配色标准（后续画图与写论文的唯一准绳）

### 1. 三套核心枚举词表（严禁混用旧词）
- **5 类 Proxy（`proxy_type`）**：`Isolated Volume` | `Landmark` | `Guide Path` *(subtype: `corridor` / `curb`)* | `Solid Boundary` | `Aperture / Gap`
- **4 类空间拓扑边（`edges[].relation`）**：`Connectivity` | `Containment` | `Separation` | `Occlusion`
- **4 + 1 空间原语（`Navigator`）**：`Orbit (4D)` | `Spiral (6D)` | `Follow (4D)` | `Weave (6D)` + `Transition (3–6D, G² B-Spline)`
- **3 类离散朝向（`Director` Stage 2）**：`Aim` | `Forward` | `Lock`（`Orbit` / `Spiral` 合法朝向为 `["Aim", "Forward"]`，默认 `Roll = 0°` 先验但保留 $\rho(t)$）
- **6 类叙事节拍（`Director` Stage 2）**：`Establish` | `Transit` | `Build-up` | `Reveal` | `Inspect` | `Settle`

### 2. 跨阶段统一视觉配色（供流程图与可视化脚本复用）
| 语义原语 / 对应 Proxy | 主题色 | 说明 |
| :--- | :---: | :--- |
| **`Orbit`** ← `Isolated Volume` | **橙色** `#EA580C` | 平面环绕（如 `S1` 水果车） |
| **`Spiral`** ← `Landmark` | **蓝色** `#2563EB` | 竖直轴螺旋爬升（如 `S4` 中心路灯） |
| **`Follow`** ← `Guide Path` | **绿色** `#16A34A` | 沿路缘 / 街道跟随（如 `S2` 广场） |
| **`Weave`** ← `Aperture / Gap` | **青色** `#0891B2` | 负空间门洞 / 双树穿行（如 `S3` 双树间隙） |
| **`Solid Boundary`**（不可穿透墙面） | **红色** `#DC2626` | 墙脚基线 + 安全法向 / 3D Slab 避障 |
| **`+ Transition`**（自由空间过渡） | **灰虚线** `#64748B` | $G^2$ 三次 B-Spline 段间衔接与无主体淡出 |

---

> **定稿同步清单（待你确认本文件后执行）**：
> - [ ] 按本规范同步更新 Figma 总览图 `v4`（Phase 1 收紧为 5 类 Proxy 含 `Guide Path`、Phase 2 保持纯空间路径优化 + **4 大类 7 项能量**分组展示、Phase 3 Stage 2 显式承接 `Aim / Forward / Lock` + 6 类叙事节拍）；
> - [ ] 视需要同步更新文档 12 / 13 / 14 中对应的旧词（如 `Perimeter Edge` + `Path` → `Guide Path`）。
