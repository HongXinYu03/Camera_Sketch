# 支柱一：生态心理学、空间可供性与深度感知理论（Ecological Affordance & Spatial Perception）

## 1. 学术谱系与核心支柱

1. **生态可供性理论（Ecological Affordance）**
   - **James J. Gibson (1979)**, *The Ecological Approach to Visual Perception*, Houghton Mifflin.
   - 核心观点：环境布局（Detached Objects、Apertures、Enclosures/Surfaces、Paths）直接向行动者提供“可执行的动作可能性”。在单图 2D 草图驱动 3D 运镜中，可供性是将**病态 2D 曲线（Ill-posed 2D Stroke）消歧为物理合法 3D 轨迹**的第一性原则。
2. **身体/机身尺度可供性临界比（Body-Scaled Affordance Ratio）**
   - **William H. Warren Jr. & Suzanne Whang (1987)**, *"Visual guidance of walking through apertures: body-scaled information for affordances"*, J. Exp. Psychol. Hum. Percept. Perform.
   - 核心发现：人类判断一个孔洞（Aperture）能否直行通过，不是看绝对尺寸，而是看**孔洞宽度 $A$ 与自身宽度 $S$ 的无量纲比值**，其临界阈值为：
     $$\pi_c = \frac{A}{S} \approx 1.30$$
   - **对虚拟相机穿行（`Weave / Piercing`）的定量指导**：将虚拟相机的近裁剪包络/安全球直径记为 $W_{\text{cam}}$，只有当场景孔洞的净宽 $W_{\text{aperture}} \ge 1.30 \cdot W_{\text{cam}}$ 时，才允许相机直行居中穿过；若比值偏小，则必须降速、缩小近裁剪面或改道绕行，避免穿模与视觉压迫。
3. **运动视差与动态深度效应（Motion Parallax & Kinetic Depth Effect）**
   - **Rogers & Graham (1979)**, *"Motion parallax as an independent cue for depth perception"*, Perception.
   - **Wallach & O'Connell (1953)**, *"The kinetic depth effect"*, J. Exp. Psychol.
   - 核心意义：在**单图生成的 3D 场景**中，静态画面容易显得扁平或暴露重建瑕疵；而相机通过 `Truck`（横向视差）与 `Orbit`（多视角动态深度效应）运动，会激活人脑从连续形变中重建三维结构的机制，极大增强画面立体感。
4. **近距表面贴合导航理论（Proximal Surface-Hugging Navigation）**
   - **Azam Khan, Ben Komalo, Jos Stam, George Fitzmaurice & Gordon Kurtenbach (2005)**, *"HoverCam: Interactive 3D Navigation for Proximal Object Inspection"*, ACM I3D 2005.
   - 核心启示：当相机贴近大型物体表面或拐角浏览时，应自动维持与物体表面的安全法向距离（Constant Offset Distance），并在遇到几何凸角时自动减速平滑转向，避免丢失主体或撞入表面。

---

## 2. Gibson 环境布局原型 → 相机运镜交互映射矩阵

![Gibson 4 类空间原型如何消除 2D 笔触的 3D 歧义](./figures/diagram_01_gibson_affordance.svg)

> **图解**：同样是一条在 2D 画面上横向或向前延伸的笔触，落在这 4 类 Gibson 空间原型上会映射出完全不同的 3D 合法轨迹——独立体触发 360° 环绕（严禁穿透中心），孔洞按 Warren & Whang $A/S \ge 1.30$ 临界比居中穿行，实体墙面严禁环绕或穿墙，路径则沿引导线保持地面净空巡航。

| 序号 | Gibson 空间原型 | 典型场景代理（Proxy） | 正向可供性（Positive Affordance） | 负向物理禁忌（Negative Constraint） | 生态交互原语 | 运镜动作（Position） |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **P1** | **Detached Objects**<br>（独立物体 / 柱状体） | 纪念碑、雕塑、路灯、树干、独立建筑、人物 | 四周存在 360° 开放介质（Open Medium），支持围绕观察、多角度激活 Kinetic Depth Effect，或沿竖轴升降 | **严禁穿透实体包络**；禁止无理由进入背光死角 | `Wrapping` / `Ascending` | `Orbit`<br>`Pedestal` |
| **P2** | **Apertures**<br>（孔洞 / 拱门 / 间隙） | 街道拱门、桥洞、门框、窗框、树林间隙 | 存在可通行**负空间（Negative Space）**，当 $A/W_{\text{cam}} \ge 1.3$ 时支持居中穿行，制造空间转场揭示（Reveal） | 笔触明确跨过空隙时**禁止降级为贴面平移**；严禁贴边擦碰门柱 | `Piercing` / `Threading` | `Weave` |
| **P3** | **Attached Surfaces & Enclosures**<br>（实体平面 / 封闭边界） | 建筑立面、实心墙、壁画、室内边界、桌面 | 背后封闭、前方半空间开放，支持 HoverCam 式等距平行横移、垂直扫描或正面推拉 | **严禁 `Orbit` 或 `Weave`**（无法穿墙或绕到贴墙物背面） | `Sliding` / `Approaching` | `Truck`、`Pedestal`、`Dolly` |
| **P4** | **Paths & Ground Layout**<br>（连续线性引导体 / 地面通道） | 广场地面、山路、河流、走廊、街道中轴线 | 具备连续导向几何（Leading Lines）与开放走廊，支持贴合路径巡航 | **禁止无视路径延伸趋势**产生无依据深度跳变或坠入地面以下 | `Follow` / `Cruising` | `Path Follow` |
| **P5** | **Foreground Occluders**<br>（前景遮挡框架） | 垂柳、拱门前景柱、前景栏杆、侧方人群 | 可作为电影中的**前景框式构图（Frame-within-a-Frame）**或短时前景掠过转场（Foreground Wipe） | 禁止在 `Aim` 模式下长时间遮挡核心主体（遮挡时长超过阈值需抬升或微调轨迹） | `Framing` / `Wiping` | 辅助约束（配合 `Truck`/`Dolly`/`Weave`） |

---

## 3. Gibson 光流理论与视觉导航朝向（Optic Flow & FOE）

- **扩张焦点（Focus of Expansion, FOE）**：观察者沿路径向前移动时，环境光流从视野中的一点向外辐射。
  - 在 `Path Follow` 或纵深 `Weave (Piercing)` 中采用 `Orientation = Forward`，使相机光轴与 FOE 重合，符合人类行走/飞行的自然视觉预期，沉浸感最强。
- **层状剪切光流（Shear Optic Flow）**：在 `Truck` 或横向穿过孔洞时采用 `Orientation = Lock`，近景与远景产生不同速度的水平滑移，最大化运动视差（Motion Parallax），突出空间景深层次。

---

## 4. 转化为 VLM 推理链与 Blender 物理约束

### 4.1 VLM 的“Chain-of-Affordance”四步推理
1. **Proxy 实体/负空间识别**：对照干净原图（Scene Img）识别当前段接触的场景代理及其 Gibson 原型（P1–P5）。
2. **尺度与可通行性检验**：若为 P2（Aperture），依据 Warren & Whang 临界比估算孔洞相对尺度是否足以安全穿行。
3. **禁忌剪枝**：先排除物理非法动作（如 P3 排除 `Orbit`/`Weave`），再结合笔触 2D 形态确定唯一 `Position`。
4. **拓扑切分**：凡发生可供性原型切换、或连续交互多个同类独立物体（如连续绕两棵树）时，强制切出新段。

### 4.2 Blender 端的几何安全约束
- **实体安全包络**：$d(p(t), \mathcal{O}_{\text{solid}}) \ge r_{\text{safe}}$（防止穿模及近裁剪面裁切）。
- **孔洞居中通道**：对 `Weave / Piercing` 段，沿孔洞中轴线施加向心吸引势场，保证两侧净空均衡。
- **地面最小净空**：$z(t) \ge z_{\text{ground}}(x, y) + h_{\min}$（避免贴地巡航擦地）。
