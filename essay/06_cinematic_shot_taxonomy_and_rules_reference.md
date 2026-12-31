# 电影摄影运镜实战规则手册（Cinematography Rulebook for VLM Knowledge Injection）

本文档将电影摄影师与虚拟摄影专家的**隐性经验（Tacit Craft Knowledge）**提炼为结构化、无歧义的 **If-Then 推理规则**。在迭代 VLM System Prompt 时，可以直接从本手册按需抽取条目注入，让 VLM 的输出既符合学术理论，又具备一线摄影指导（DoP）的专业判断力。

---

## 一、空间与物理合法性规则（Spatial & Affordance Rules）

| 编号 | 规则名称 | 触发条件（If） | 专业摄影与几何推理（Then） | 反例 / 禁忌 |
| :--- | :--- | :--- | :--- | :--- |
| **R-01** | **独立体环绕优先** | 笔触围绕四周开阔的独立物体（雕像、柱子、独栋建筑）形成大弧/闭环/螺旋 | 判为 `Orbit + Aim`，锚点锁定主体视觉重心，保持安全环绕半径 | 禁止穿透实体或误判为 `Truck + Lock` |
| **R-02** | **浅弧与环绕消歧** | 笔触仅在主体单侧划过平缓浅弧（方位角变化 $<60^\circ$，未绕至侧面/背面） | 判为 `Truck + Aim`（视差跟拍），而非 `Orbit` | 禁止把轻微弯曲的横移过度解释为环绕 |
| **R-03** | **贴墙封闭禁忌** | 笔触覆盖实心墙面、挂画、建筑立面、桌面等背后封闭物体 | 仅允许 `Truck` / `Pedestal` / 正面 `Dolly` | **严禁 `Orbit` 或 `Weave`** |
| **R-04** | **孔洞穿行优先** | 笔触明确穿过拱门、门框、桥洞、窗框或明显柱间缝隙 | 判为 `Weave`（横向掠过用 `Lock`，纵深钻入用 `Forward`），居中通过 | 禁止降级为普通贴面平移 |
| **R-05** | **连续多物体拆分** | 一条长笔触连续绕过多棵树/多根柱子或连续穿过多个拱门 | **每完成一个独立主体的交互必须切出新段**，逐一指定 `targetSubject` 与 `targetAnchor` | 禁止把多个独立主体的交互合并成一段、锚点取在中间空白处 |

---

## 二、构图、朝向与镜头语言规则（Composition & Lens Rules）

![6-DoF 合法动作空间与构图法则速查](./figures/diagram_02_composition_and_action_space.svg)

> **速查说明**：本手册中 `R-06` 至 `R-11` 的构图、留白与地平线锁定规则，以及 `R-12` 至 `R-18` 的速度节奏曲线，可对照上图与 [03_kinematic_pacing_and_perceptual_dynamics.md](./03_kinematic_pacing_and_perceptual_dynamics.md) 中的速度曲线图快速查阅。

| 编号 | 规则名称 | 触发条件（If） | 专业摄影与几何推理（Then） | 对应理论 |
| :--- | :--- | :--- | :--- | :--- |
| **R-06** | **中心构图 vs 三分留白** | `Orbit` 展示独立主体或 `Weave` 对称穿拱门 → `Center`；`Truck/Path Follow + Aim` 侧向跟拍地标 → `RuleOfThirds` + 保留行进方向 `Lead Room` | 兼顾主体庄重感与运动方向呼吸感 | Lino & Christie (2015) / Mascelli |
| **R-07** | **视觉重心锚定** | `Orientation == Aim` | `targetAnchor` 必须落在主体显著语义特征上（如雕像中上部、建筑立面中心、门洞远端焦点），预留 8%–15% `Headroom` | Toric Space / Grammar of the Shot |
| **R-08** | **地平线绝对锁定** | 除明确要求 FPV 特技滚转外的所有运镜 | 强制 `Roll = 0°`（相机 Up 向量对齐世界 Z 轴） | Rest Frame Hypothesis / 经典摄影公理 |
| **R-09** | **前景揭示与遮挡处理** | 笔触路径前方存在遮挡物（树干、门框柱） | 短时掠过允许作为 **Foreground Wipe（前景擦除转场）** 增强纵深；长时遮挡则微调机位高度/半径保证 Line-of-Sight | Christie Visibility Constraints |
| **R-10** | **景别与焦段自适应** | `Weave` / `Path Follow`（穿行巡游）→ 广角 `24–35mm`；`Orbit` / `Dolly` / 立面 `Truck` → 标准中焦 `35–50mm` | 穿行放大纵深速度感，环绕/建筑减少边缘透视畸变 | Lens Semantics |
| **R-11** | **仰俯视角情绪匹配** | 高大纪念碑/塔楼的 `Pedestal` 升起或低位 `Orbit` → 微仰拍（Low Angle）突出宏伟；广场/街道全局巡航 → 平视（Eye-Level）或微俯拍（High Angle）展示格局 | 让机位高度与场景空间叙事一致 | Katz *Shot by Shot* |

---

## 三、速度、节奏与观感舒适度规则（Pacing & Perceptual Rules）

| 编号 | 规则名称 | 触发条件（If） | 专业摄影与几何推理（Then） | 对应理论 |
| :--- | :--- | :--- | :--- | :--- |
| **R-12** | **环绕视觉驻留降速** | `Orbit + Aim`（尤其是近距离小半径环绕或主体细节丰富时） | 速度档位设为 `Slow`（$K_{\text{rel}} \approx 0.55\text{–}0.70$），留足视觉驻留时间看清立体结构，防止背景 Judder | ASC 7-Second Rule + Two-Thirds Power Law |
| **R-13** | **三维螺旋双重降速** | 笔触在环绕同时伴随明显上下升降（3D Helical Orbit，同时具高曲率 $\kappa$ 与高挠率 $\tau$） | 比平面环绕进一步降速（$K_{\text{rel}} \approx 0.45\text{–}0.60$），避免水平+垂直双轴同时剧变引发眩晕 | One-Sixth Power Law ($v \propto \kappa^{-1/3}|\tau|^{-1/6}$) |
| **R-14** | **孔洞近景光流减速** | `Weave / Piercing` 穿过拱门、门框或窄隙 | 采用 `DipAtAperture_EaseOut`：入孔前缓减速、过最窄截面稳速低光流、穿出至开阔区后平滑加速舒展 | Optical Flow ($v/Z$) + Warren & Whang 1987 |
| **R-15** | **直道巡航提速对比** | 开阔广场/道路上的 `Path Follow` 或长直 `Truck` | 速度档位设为 `Medium` 至 `MediumFast`（$K_{\text{rel}} \approx 0.90\text{–}1.15$），与前后的慢速重点段形成“慢看—快移—慢穿”的电影呼吸节奏 | Cutting et al. (2010) $1/f$ Rhythm + Two-Thirds Power Law |
| **R-16** | **起幅稳、落幅定（Hold & Ease）** | 整条轨迹首端（$t=0$）与末端（$t=T$） | 起点 `Ease-Out` 柔和启动，终点 `Ease-In` 渐停并保留短暂落幅定格（Settle），杜绝机械匀速启停 | Disney 12 Principles + Minimum-Jerk/Snap |
| **R-17** | **段间阻尼衔接** | 相邻两段发生 `Position` 或 `Orientation` 切换（如 `Orbit+Aim` $\rightarrow$ `Path Follow+Forward`） | 在段交界 10%–15% 区间内保持位置/速度 $C^2$ 连续，朝向使用临界阻尼 SLERP 提前平滑过渡，模拟 Steadicam/云台惯性 | Minimum-Snap + Laban Flow / Damping |
| **R-18** | **推拉聚焦与揭示节奏** | `Dolly-In`（推近主体）→ 末端渐慢聚焦情绪；`Dolly-Out`（拉远揭示环境）→ 初段稳起、中段舒展展示全景 | 让加速度方向服务于叙事重心（聚焦 vs 揭示） | Film Directing Pacing |

---

## 四、复合长镜头的经典组合范式（Multi-Segment Idioms）

在单图 3D 场景中，用户的长笔触常呈现以下经典多段电影语法，VLM 可优先识别并赋予整体节奏弧线：

1. **建立—展示—穿越（Establish → Inspect → Reveal）**：
   - `Path Follow (MediumFast)` $\rightarrow$ `Orbit (Slow)` $\rightarrow$ `Weave (Slow-Dip → EaseOut)`
   - 节奏弧线：**中快推进 → 慢速细看主体 → 稳穿拱门豁然开朗**。
2. **主体揭示—全景展开（Inspect → Pull-Back Reveal）**：
   - `Orbit (Slow)` $\rightarrow$ `Dolly-Out / Pedestal-Up (Slow-to-Medium)`
   - 节奏弧线：**先近距环绕细节 → 再缓升/后拉展示主体与周边环境关系**。
3. **立面巡览—转角聚焦（Slide → Corner Wrap）**：
   - `Truck + Lock (Medium)` $\rightarrow$ `Orbit + Aim (Slow)`
   - 节奏弧线：**平稳横移扫景 → 遇到独立转角建筑自然减速环绕**。
