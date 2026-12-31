# `Navigator Agent` 进阶建模：4 + 1 极简运镜原语、3D Proxy 舞台与全局联合优化

> **本文档目的**：承接 `Surveyor Agent` 已一次性构建完成的 **2D+3D Proxy 场景舞台 $\mathcal{G} = (\mathcal{P}, \mathcal{E})$**（详见 [文档 15 定稿规范](./15_end_to_end_system_workflow_and_unified_spec.md)），将 **`Navigator Agent`** 正式建模为一个**极简、硬核的 3D 空间路径联合数值优化问题**（深度融合 `Sketch2Flight` 第 6–7 节技术内核与导师精简建议）：
> - **运镜求解原语收敛为「4 + 1 拓扑完备集」**：`Orbit（环绕）`、`Spiral（缠绕）`、`Follow（跟随）`、`Weave（穿行/穿梭）` + 通用 `Transition（自由过渡）`（`Navigator` 100% 专注求解场 ① 3D 空间位置路径，朝向归入 `Director`）；
> - **3D Proxy 建模前移至 `Surveyor` Step 3（每图仅跑 1 次）**：不再依赖精细 3D 重建，5 类统一 Proxy（`Isolated Volume` / `Landmark` / `Guide Path` / `Solid Boundary` / `Aperture / Gap`）由 `Surveyor` 一次性抬升为 5 类规则 3D 参数化 Proxy（`Cylinder / Pillar / Ribbon / Slab / Portal`），供 `Navigator` 直接做毫秒级解析 SDF 防穿模与遮挡重投影；
> - **2D 重绘本质闭环**：前端展示的 2D 重绘线就是优化后 3D 轨迹的严格相机重投影 $\hat{B}(u) = \pi_K(C^*(u; \Theta^*))$（自动带透视与绕后虚实遮挡）。

---

## 一、为什么收敛为「4 种核心交互 + 1 种通用过渡」？（拓扑完备的最小集合）

在 3D 轨迹优化器里，原语不是越多越好。结合导师建议与几何完备性分析，我们将 `Navigator` 的 3D 求解原语精简定型为 **4 + 1 最小完备集**：

| 原语类别 | 空间交互本质 | 对应 3D 白模代理 | 局部参数维度 | 说明（为何保留 / 合并） |
| :--- | :--- | :--- | :---: | :--- |
| **1. `Orbit`（平面环绕）** | 围绕**实体**定高圆弧/闭环 | 圆柱 / 椭圆柱白模 | 4 维 | 强约束高度恒定 $h_0$（如绕水果车、绕广场岛） |
| **2. `Spiral`（螺旋缠绕）** | 围绕**实体竖直轴**多圈爬升 | 细长竖直柱白模 | 6 维 | 强约束高度单调变化 $h_0 \to h_1$（如绕路灯/铁塔螺旋上升） |
| **3. `Follow`（沿边/沿路跟随）** | 贴合**实体 1D 边界/通道**滑行 | 贴地路面带 / 墙脚白模 | 4 维 | 吸收原 `Path Follow` 与平行墙面 `Truck`（沿墙脚线保持安全偏距） |
| **4. `Weave`（穿行/穿梭）** | 穿越**负空间**门洞或柱间缝隙 | 左右双立柱 + 横梁门框白模 | 6 维 | **唯一不可替代的负空间交互**（3 点二次 Bézier，支持斜穿/弧形穿双树或拱门，同时过门点严格居中净空） |
| **+ `Transition`（自由过渡段）** | 自由空间连接任意两段 | 无强绑定（仅受所有白模避障） | 3–6 维 | 带 1–2 个中间自由控制点的三次 B-Spline，保 $G^2$ 几何连续且具备避障自由度，并自然吸收纯直线 `Dolly / Pedestal` 过渡 |

> **核心逻辑**：前 3 种（`Orbit / Spiral / Follow`）覆盖全部**实体（Positive Space）**交互，第 4 种（`Weave`）补齐唯一的**负空间（Negative Space）**穿行交互，`Transition` 吸收所有自由空间直线移动与段间衔接——既大幅压缩了优化器分支，又在拓扑上 100% 完备无死角。

---

## 二、总体闭环：消费 `Surveyor` 3D Proxy 舞台 $\to$ `Navigator` 联合优化与 2D 遮挡重投影

```text
[Phase 1 · Surveyor Agent (Sketch-Agnostic，每张场景图仅运行 1 次)]
  Clean Scene I_scene → VLM (5 类 Proxy + 4 类拓扑边 E) → Prompted SAM + 2D 手柄
                      → 单目先验 (K, D, g) 抬升全场景 5 类 3D 参数化 Proxy 舞台 G = (P, E)
        │
        ▼  [Phase 2 · Navigator Agent] 接收 G = (P, E) + 用户 2D 粗略红线 S_raw
        │
        ▼  Step 1 · 交互 Proxy 绑定、Affordance 槽位派生与交互切段（VLM + 几何规则）
           从 G 中锁定与笔触绑定的交互 Proxy 子集 P_active，派生合法 4+1 槽位，
           将连续笔触切分为有序交互段 M_seg = [S_1, J_{1,2}, S_2, ..., S_K]（归入 4+1 类型）
        │
        ▼  Step 2 · 低维参数化 Θ_k + 全局联合能量优化 E(Θ)
           直接在 Surveyor 建好的 3D Proxy 局部坐标系中用 15–25 个实数变量优化整条 3D 轨迹 C*(u; Θ*)，
           用全场景 3D Proxy 解析 SDF 保证 0 穿模、用 Occlusion 边保证前后深度正确、用 Transition 保证 G² 平滑
        │
        ▼  Step 3 · 3D→2D 遮挡感知重投影（闭环反馈）
           将 C*(u; Θ*) 投影回 2D 原图：B̂(u) = π_K(C*(u; Θ*))
           • 位于 3D Proxy 前方的轨迹段 → 实线绘制；绕到 3D Proxy 背面的轨迹段 → 自动画成虚线！
           • 用户局部修改笔触时，加入保真能量 E_preserve，仅重优化受影响段，其余段零漂移！
```

---

## 三、第 6 节落地：类型化 3D Proxy 舞台与局部坐标系（由 `Surveyor` Step 3 一次性建模，供 `Navigator` 消费）

### 3.1 轻量单目先验与反投影（`Surveyor` Step 3，不进入 VLM 提示词）
在 `Surveyor` 的确定性 3D 抬升阶段（**不进入 VLM 提示词**，每张场景图仅算一次），借助现成单目基础模型获取相机内参 $K$、单目深度图 $D(u,v)$ 与全局竖直向上方向 $\mathbf{u} = -\mathbf{g}$。任意像素 $(u,v)$ 反投影为 3D 点：
$$\mathbf{X}(u, v) = D(u, v) \cdot K^{-1}\begin{bmatrix} u \\ v \\ 1 \end{bmatrix} \in \mathbb{R}^3$$
全场景所有 3D Proxy 均从同一张 $D(u,v)$ 与同一个 $K$ 反投影生成，因此**天然共享同一个以初始观察相机为原点的 3D 坐标系与统一相对尺度**，既为交互对象提供局部参数化标架，也为所有非交互障碍物提供全局解析 SDF 避障。

### 3.2 五类统一 Proxy $\longrightarrow$ 极简 3D 参数化 Proxy 与解析 SDF

| 统一 Proxy 类型（5 类） | 3D 局部坐标系 $\mathcal{P}_k$ | 3D 参数化 Proxy 形态 | 碰撞与遮挡计算优势 |
| :--- | :--- | :--- | :--- |
| **`Isolated Volume`**<br>*(水果车、广场岛、露营车)* | $\{O,\, \mathbf{u},\, r_{\min},\, H\}$ | **3D `Cylinder`**（底心 $O$，半径 $r_{\min}$，高 $H$） | 点到圆柱解析 SDF，毫秒级算 $E_{\text{clearance}}$ |
| **`Landmark`**<br>*(路灯、埃菲尔铁塔、树干)* | $\{O,\, \mathbf{a},\, r_{\min},\, H\}$ | **3D `Pillar`**（细长竖直圆柱 / 圆锥柱） | 绕柱螺旋时精确判别前后遮挡，自动切虚实线 |
| **`Guide Path`**<br>*(街道 `corridor` / 路缘 `curb`)* | $\{\Gamma(s),\, \mathbf{t}(s),\, \mathbf{n}(s),\, \mathbf{u}\}$ | **3D `Ribbon`**（沿引导曲线 $\Gamma(s)$ 扫掠） | 沿线横向偏移 $d$ 与离地高度 $h$ 直观约束 |
| **`Aperture / Gap`**<br>*(双树间隙、铁塔拱门)* | $\{O_p,\, \mathbf{n}_{\text{pass}},\, \mathbf{b}_{\text{span}},\, w_p,\, H_p\}$ | **3D `Portal`**（左右双立柱 + 顶部横梁门框） | 穿行居中与门宽净空 $w_p$ 直接解析校验 |
| **`Solid Boundary`**<br>*(左右建筑立面、实墙)* | $\{\Gamma_{\text{base}}(s),\, \mathbf{n}_{\text{safe}},\, \mathbf{u},\, H\}$ | **3D `Slab`**（竖直墙板） | 半空间硬约束，轨迹永远留在 $\mathbf{n}_{\text{safe}}$ 安全侧 |

![类型化 3D 白模代理与局部坐标系全景图解](./figures/diagram_14a_whitebox_local_frames.svg)

### 3.3 第 3 节全部数学符号与参数逐项说明（一看就懂）

| 符号 | 含义（通俗解释） | 物理/几何角色与直观例子 |
| :--- | :--- | :--- |
| $(u, v)$ | 2D 图像上的像素坐标 | $u$ 是水平像素位置（从左到右），$v$ 是竖直像素位置（从上到下） |
| $D(u, v)$ | 单目深度图在像素 $(u, v)$ 处的深度值 | 该像素对应的物体离初始相机有多远（单位为统一相对米数） |
| $K,\; K^{-1}$ | 相机内参矩阵及其逆矩阵 | 描述焦距与画面中心；$K^{-1}[u, v, 1]^\top$ 把 2D 像素变成从相机出发的 3D 射线方向 |
| $\mathbf{X}(u, v) \in \mathbb{R}^3$ | 反投影得到的 3D 空间点 | 射线乘以深度 $D(u, v)$，把 2D 图像上的点「推」到 3D 空间里的真实位置 |
| $\mathbf{g},\; \mathbf{u} = -\mathbf{g}$ | 重力方向与全局竖直向上单位向量 | $\mathbf{g}$ 指向地心，$\mathbf{u}$ 垂直地面指天；让所有白模都「正着立在地上」 |
| $\mathcal{P}_k$ | 第 $k$ 个交互对象对应的 3D 局部坐标系与白模代理 | 把该白模的位置、朝向、尺寸打包成的结构化定义 |
| $O$ | 圆柱 / 细柱白模的**底面中心点**（3D 坐标） | 例如路灯底座中心、水果车着地中心，作为 `Orbit`/`Spiral` 的旋转原点 |
| $\mathbf{a}$ | `Landmark` 细长地标的**自身主轴单位向量** | 大多数情况近似等于 $\mathbf{u}$（竖直向上），若铁塔或歪树略有倾斜，则沿物体真实中轴 |
| $r_{\min}$ | 实体白模的**最小包络半径** | 圆柱/细柱的物理半径，相机轨迹半径必须严格大于 $r_{\min}$ 才不会穿模 |
| $H$ | 白模的**实体高度** | 圆柱、细柱或墙板从地面到顶部的高度（用来算顶部是否越过、遮挡范围） |
| $\Gamma(s),\; s$ | 3D 引导曲线与**弧长参数** $s$ | 如广场边缘、乡村小路反投影到 3D 后的中心线；$s$ 表示沿这条线走了多远 |
| $\mathbf{t}(s),\; \mathbf{n}(s)$ | 引导曲线在 $s$ 处的**切向量**与**横向法向量** | $\mathbf{t}(s)$ 指向「顺着路往前」，$\mathbf{n}(s)$ 指向「垂直于路的左/右偏移方向」，与 $\mathbf{u}$ 构成随路径滑动的局部标架 |
| $O_p$ | `Aperture / Gap` 门洞/缝隙的**中心点**（3D 坐标） | 例如两棵树中间、或埃菲尔铁塔底部拱门的正中心 |
| $\mathbf{n}_{\text{pass}}$ | 门洞的**穿行法向量**（单位向量） | 垂直于门框平面，指向「从门前穿到门后」的前进方向 |
| $\mathbf{b}_{\text{span}}$ | 门洞的**跨度方向向量**（单位向量） | 沿门框左右方向，连接左立柱与右立柱（满足 $\mathbf{b}_{\text{span}} \perp \mathbf{n}_{\text{pass}}$ 且 $\perp \mathbf{u}$） |
| $w_p,\; H_p$ | 门洞的**净宽**与**净高** | 左右立柱之间的可通行宽度 $w_p$，以及门洞顶部横梁的离地高度 $H_p$ |
| $\Gamma_{\text{base}}(s)$ | 建筑立面/墙板的**3D 墙脚线** | 墙体与地面相交的底边折线/曲线 |
| $\mathbf{n}_{\text{safe}}$ | 墙板指向**可通行安全侧的法向量** | 例如街道左侧建筑的 $\mathbf{n}_{\text{safe}}$ 指向马路中央，强制相机永远留在墙外不穿墙 |

---

## 四、第 7 节（上）：4 + 1 原语的局部低维参数化方程 $C_k(\bar{u}_k; \Theta_k)$

将 300 帧 × 3 = 900 维的欠定自由坐标，压缩为每段仅 **3–6 个带明确物理语义的低维变量 $\Theta_k$**（归一化进度 $\bar{u}_k \in [0, 1]$）：

1. **`Orbit`（平面环绕，基于圆柱白模 $\{O, \mathbf{u}, r_{\min}\}$）**：
   $$C_{\text{orbit}}(\bar{u}_k) = O + r\cos\theta(\bar{u}_k)\,\mathbf{e}_1 + r\sin\theta(\bar{u}_k)\,\mathbf{e}_2 + h_0\,\mathbf{u}, \qquad \theta(\bar{u}_k) = \theta_0 + (\theta_1 - \theta_0)\bar{u}_k$$
   - 参数 $\Theta_k = \{r, \theta_0, \theta_1, h_0\}$（**4 维**；硬约束 $r \ge r_{\min}+\delta_{\text{safe}}$，高度恒定为 $h_0$）。
2. **`Spiral`（螺旋缠绕，基于细柱白模 $\{O, \mathbf{a}, r_{\min}, H\}$）**：
   $$C_{\text{spiral}}(\bar{u}_k) = O + r(\bar{u}_k)\cos\theta(\bar{u}_k)\,\mathbf{e}_1 + r(\bar{u}_k)\sin\theta(\bar{u}_k)\,\mathbf{e}_2 + \big(h_0 + (h_1 - h_0)\bar{u}_k\big)\,\mathbf{a}$$
   $$\text{其中 } r(\bar{u}_k) = r_0 + (r_1 - r_0)\bar{u}_k, \qquad \theta(\bar{u}_k) = \theta_0 + \Delta\theta\,\bar{u}_k$$
   - 参数 $\Theta_k = \{r_0, r_1, \theta_0, \Delta\theta, h_0, h_1\}$（**6 维**；$\Delta\theta = \sigma \cdot 2\pi N$ 为单一连续转角自由度，其离散旋转方向 $\sigma \in \{\pm 1\}$ 与圈数初值 $N$ 由外层候选枚举确定；硬约束 $r_0, r_1 \ge r_{\min}+\delta_{\text{safe}}$）。
3. **`Follow`（沿边/沿路跟随，基于路面带或墙脚标架 $\{\Gamma(s), \mathbf{t}, \mathbf{n}, \mathbf{u}\}$）**：
   $$C_{\text{follow}}(\bar{u}_k) = \Gamma\!\big(s(\bar{u}_k)\big) + d\,\mathbf{n}\!\big(s(\bar{u}_k)\big) + h\,\mathbf{u}, \qquad s(\bar{u}_k) = s_0 + (s_1 - s_0)\bar{u}_k$$
   - 参数 $\Theta_k = \{s_0, s_1, d, h\}$（**4 维**；定距 $d$、定高 $h$ 紧贴引导线滑行，贴墙横移时强制 $d \ge d_{\text{safe}}$ 留在安全侧）。
4. **`Weave`（穿孔/穿梭，基于门框白模 $\{O_p, \mathbf{n}_{\text{pass}}, \mathbf{b}_{\text{span}}, \mathbf{u}, w_p\}$）**：
   采用门框局部坐标系下的 **3 控制点二次 Bézier 曲线**（既支持斜切进门、弧形转弯出门，又确保过门瞬间严格居中净空）：
   $$C_{\text{weave}}(\bar{u}_k) = (1-\bar{u}_k)^2 P_{\text{in}} + 2(1-\bar{u}_k)\bar{u}_k P_{\text{mid}} + \bar{u}_k^2 P_{\text{out}}$$
   $$\text{其中 }\begin{cases} P_{\text{in}} = O_p - \ell_{\text{in}}\,\mathbf{n}_{\text{pass}} + \delta_{\text{in}}\,\mathbf{b}_{\text{span}} + h\,\mathbf{u} \\ P_{\text{mid}} = O_p + \delta_{\text{mid}}\,\mathbf{b}_{\text{span}} + h\,\mathbf{u} \\ P_{\text{out}} = O_p + \ell_{\text{out}}\,\mathbf{n}_{\text{pass}} + \delta_{\text{out}}\,\mathbf{b}_{\text{span}} + h\,\mathbf{u} \end{cases}$$
   - 参数 $\Theta_k = \{\ell_{\text{in}}, \ell_{\text{out}}, \delta_{\text{in}}, \delta_{\text{mid}}, \delta_{\text{out}}, h\}$（**6 维**；硬约束 $|\delta_{\text{mid}}| \le \frac{1}{2}w_p - \delta_{\text{safe}}$、$0 < h \le H_p - \delta_{\text{safe}}$，保证过门点 100% 处于门洞安全净空内）。
5. **`Transition`（显式过渡段 $J_{k, k+1}$）**：
   - 采用**带 1–2 个中间自由控制点 $Q_{\text{mid}}$ 的分段三次 B-Spline**（**3–6 维**自由度，避免 0 自由度五次 Hermite 无法绕障的问题）；
   - 首尾与相邻交互段 $S_k(1), S_{k+1}(0)$ 按**弧长归一化 $G^2$ 几何连续**（位置、单位切向量、几何曲率一致）衔接，杜绝长短段直接按 $\bar{u}_k$ 求导拼接导致的甩尾回环，并自然吸收自由空间里的直推/横移/升降。

![4+1 运镜原语局部低维参数化与显式 Transition 过渡段图解](./figures/diagram_14b_4plus1_parametric_motions.svg)

### 4.1 第 4 节全部数学符号与优化参数逐项说明

| 符号 | 所属原语 | 含义（通俗解释） | 在优化器里的作用（自由度 / 约束） |
| :--- | :---: | :--- | :--- |
| $\bar{u}_k \in [0, 1]$ | 全部原语 | 第 $k$ 段轨迹的**归一化进度参数** | $\bar{u}_k=0$ 是该段起点，$\bar{u}_k=1$ 是该段终点；每段独立参数化，互不干扰 |
| $C_k(\bar{u}_k; \Theta_k)$ | 全部原语 | 第 $k$ 段的 **3D 相机轨迹曲线** | 输入进度 $\bar{u}_k$ 与该段低维参数 $\Theta_k$，直接输出 3D 空间坐标 $(x, y, z)$ |
| $\Theta_k$ | 全部原语 | 第 $k$ 段待优化的**低维参数向量** | 仅 3–6 个实数，取代原本几百个散点坐标，从根源消灭轨迹抖动与欠定性 |
| $\mathbf{e}_1,\; \mathbf{e}_2$ | `Orbit` / `Spiral` | 垂直于中心轴 $\mathbf{u}$（或 $\mathbf{a}$）的一对**水平正交单位基向量** | 构成「极坐标水平面」，配合 $\cos\theta\,\mathbf{e}_1 + \sin\theta\,\mathbf{e}_2$ 画出标准圆弧或螺旋 |
| $r,\; r(\bar{u}_k),\; r_0, r_1$ | `Orbit` / `Spiral` | 相机到白模中心轴的**水平距离（环绕半径）** | `Orbit` 为常半径 $r$；`Spiral` 按 $r(\bar{u}_k)=r_0+(r_1-r_0)\bar{u}_k$ 线性变化（适配圆锥形铁塔） |
| $\delta_{\text{safe}}$ | 全部原语 | **最小安全净空（碰撞余量）** | 相机与任何白模表面的最小安全距离，如 $r \ge r_{\min} + \delta_{\text{safe}}$，防止贴脸穿模 |
| $\theta(\bar{u}_k),\; \theta_0, \theta_1, \Delta\theta$ | `Orbit` / `Spiral` | 环绕**方位角**、起始角、终止角与总转角 | `Orbit` 用 $\theta_0 + (\theta_1-\theta_0)\bar{u}_k$；`Spiral` 用 $\theta_0 + \Delta\theta\,\bar{u}_k$（$\Delta\theta = \sigma\cdot 2\pi N$ 为单一转角自由度） |
| $N,\; \sigma \in \{\pm 1\}$ | `Spiral` | 外层候选搜索的**圈数初值**与**旋转方向** | $\sigma=+1$ 为逆时针、$\sigma=-1$ 为顺时针，用于初始化 $\Delta\theta$（不额外增加连续维度） |
| $h_0, h_1, h$ | 全部原语 | 相机相对底面/地面的**高度**（及起止高度） | `Orbit` 恒定为 $h_0$；`Spiral` 从 $h_0$ 线性变化到 $h_1$；`Follow`/`Weave` 恒定为 $h$ |
| $s(\bar{u}_k),\; s_0, s_1$ | `Follow` | 沿引导曲线 $\Gamma(s)$ 的**起止弧长位置** | 按 $s_0 + (s_1-s_0)\bar{u}_k$ 线性推进，决定相机从路的哪一段开始跟拍到哪一段结束 |
| $d,\; d_{\text{safe}}$ | `Follow` | 相对引导线 $\Gamma(s)$ 的**恒定横向偏距**与安全偏距 | $d=0$ 表示走在路正中；沿墙横移时强制 $d \ge d_{\text{safe}}$，确保相机稳稳留在安全侧 |
| $P_{\text{in}}, P_{\text{mid}}, P_{\text{out}}$ | `Weave` | 3 点二次 Bézier 的**入口、过门中点、出口控制点** | 由门框局部标架坐标解析生成，天然支持斜穿进门与弧形转弯出门 |
| $\ell_{\text{in}},\; \ell_{\text{out}}$ | `Weave` | 穿门前的**进门引道深度**与穿门后的**出门引道深度** | 沿 $\mathbf{n}_{\text{pass}}$ 方向，控制穿行段在门前/门后的纵向跨度 |
| $\delta_{\text{in}}, \delta_{\text{mid}}, \delta_{\text{out}}$ | `Weave` | 入口、过门、出口三处的**左右横向偏移量**（沿 $\mathbf{b}_{\text{span}}$） | $\delta_{\text{in}}, \delta_{\text{out}}$ 控制斜穿角度；过门中点强制 $|\delta_{\text{mid}}| \le \frac{1}{2}w_p - \delta_{\text{safe}}$，保证 0 撞门柱 |
| $J_{k, k+1},\; Q_{\text{mid}}$ | `Transition` | 连接相邻段的**三次 B-Spline 过渡段**与中间自由控制点 | 1–2 个中间控制点 $Q_{\text{mid}}$ 提供 3–6 维自由度，保证既能绕开途中白模障碍，又能贴合用户过渡弧线 |
| $G^2$ 几何连续 | `Transition` | **位置、单位切向量、几何曲率**全部连续 | 按段弧长归一化对齐方向与弯曲度，彻底避免长短段按 $\bar{u}_k$ 直接对齐导数模长造成的「甩尾回环」 |

---

## 五、第 7 节（下）：全局联合能量优化 $E(\Theta)$ 与本项目定制

### 5.1 2D 重投影与单调弧长/DTW 对应（关键防坑）
手绘红线 $S$ 的采样速度不均，**绝不能按采样点下标 $i$ 一一对应**。正确做法：在每段内将用户红线与重投影曲线 $\hat{B}_k(u) = \pi_K(C_k(u; \Theta))$ 均按 **2D 弧长归一化重采样**（或外循环用 DTW 更新单调对应 $\phi(i)$），并套用 **Huber / Soft-L1 鲁棒损失 $\rho(\cdot)$** 抵抗手抖噪点。

### 5.2 联合能量函数 $E(\Theta)$：四大类核心目标（统领 7 项能量）

与 *True2Form*（靠多轮能量软约束把自由曲线慢慢拉直）不同，本项目已将「交互绑定与几何规整性」前置硬编码进了 **3D 白模局部坐标系 + 4+1 低维参数化空间 $\Theta_k$**；因此全局联合能量 $E(\Theta)$ 极其纯粹地聚焦于 **4 大类** 真正需要数值权衡的核心目标：

$$E(\Theta) = \underbrace{\lambda_{\text{sk}} E_{\text{sketch}}^{(t)}}_{\text{① 意图保真}} \;+\; \underbrace{\lambda_{\text{clr}} E_{\text{clearance}} + \lambda_{\text{occ}} E_{\text{occlusion}}}_{\text{② 场景物理与前后拓扑}} \;+\; \underbrace{\lambda_{\text{cont}} E_{\text{continuity}} + \lambda_{\text{geo}} E_{\text{geom}} + \lambda_{\text{pre}} E_{\text{preserve}}^{(t)}}_{\text{③ 几何流畅与多轮编辑稳定}} \;+\; \underbrace{\lambda_{\text{pri}} E_{\text{prior}}}_{\text{④ 单目防歧义弱先验}} \; (+\, \lambda_{\text{vis}} E_{\text{visual}})$$

| 所属大类 | 能量项 | 精确数学形式 | 核心职责与工程落地 |
| :--- | :--- | :--- | :--- |
| **① 意图保真** | **$E_{\text{sketch}}^{(t)}$** | $\sum_i \rho\!\big(\|\pi_K(C(u_i;\Theta)) - S^{(t)}(\phi(i))\|_2^2\big)$ | 让 3D 轨迹透视重投影忠实贴合第 $t$ 轮最新手绘/编辑意图 $S^{(t)}$（Huber 核抗手抖） |
| **② 场景物理与拓扑** | **$E_{\text{clearance}}$** | $\sum_i \sum_m \max\!\big(0,\; \delta_{\text{safe}} - \text{SDF}_{\text{whitebox}}(C(u_i), \mathcal{P}_m)\big)^2$ | **解析白模 0 穿模**：直接算点到圆柱/细柱/门框/墙板的解析 SDF，强二次惩罚阻挡穿模 |
| **② 场景物理与拓扑** | **$E_{\text{occlusion}}$** | $\sum_{(u_i, O_m) \in \mathcal{O}} \max\!\big(0,\; \sigma_{i,m}(z(C(u_i)) - z(O_m)) + \epsilon_z\big)^2$ | **3D 前后线形消歧**：由 `Surveyor` `Occlusion` 边与绕前/绕后标签 $\sigma_{i,m} \in \{\pm 1\}$ 驱动，防止绕后翻成绕前或过渡段穿错前后侧 |
| **③ 流畅与编辑稳定** | **$E_{\text{continuity}}$** | $\sum_{k} \big(\|C_k(1)-C_{k+1}(0)\|^2 + w_1\|\mathbf{T}_k(1)-\mathbf{T}_{k+1}(0)\|^2 + w_2\|\boldsymbol{\kappa}_k(1)-\boldsymbol{\kappa}_{k+1}(0)\|^2\big)$ | **段间 $G^2$ 几何连续**：按弧长归一化对齐位置、单位切向量 $\mathbf{T}_k$ 与曲率向量 $\boldsymbol{\kappa}_k$，杜绝长短段拼接甩尾 |
| **③ 流畅与编辑稳定** | **$E_{\text{geom}}$** | $\int \|C''(u)\|^2\,\mathrm{d}u + \beta \int \|C'''(u)\|^2\,\mathrm{d}u$ | **纯几何路径光滑**（变速与节奏完整留给 `Director Agent`，守住 1+3 场解耦） |
| **③ 流畅与编辑稳定** | **$E_{\text{preserve}}^{(t)}$** | $\sum_{k \notin \mathcal{E}_{\text{edit}}} \|\Theta_k - \Theta_k^{(t-1)}\|^2$ | **多轮局部编辑零漂移**：$t=1$ 关闭；$t \ge 2$ 时数学锁死用户未修改段参数 |
| **④ 单目防歧义弱先验** | **$E_{\text{prior}}$** | $\sum_k \big(w_r \|r_k - r_k^{\text{prior}}\|^2 + w_d \|d_k - d_k^{\text{prior}}\|^2 + w_\delta \|\delta_{\text{mid}, k}\|^2\big)$ | **仅作极弱防飘正则**：当单目 2D 线索存在深度–半径歧义时，轻轻拉向合理环绕半径、沿路安全偏距与穿门居中（不参与硬绑定） |
| *(可选消融)* | **$E_{\text{visual}}$** | $\sum_i q_i\,\rho\!\big(\|\pi_K(C(u_i;\Theta)) - B(s_i)\|_2^2\big)$ | 若启用生成式银蓝实体曲线作为消融对比项时开启（默认 $\lambda_{\text{vis}}=0$） |

![全局联合能量优化、虚实遮挡重投影与局部编辑保真机制图解](./figures/diagram_14c_joint_optimization_energy.svg)

### 5.3 多轮交互编辑下的目标更新规则（$t = 1$ 首轮绘制 vs $t \ge 2$ 局部微调）

为避免「先在 2D 凭空猜一根规整线 $\to$ 再拿 3D 去拟合可能违背透视的假目标」导致的误差累积，同时完整支持用户在规整重绘线上反复微调，本系统将 $E_{\text{sketch}}$ 与 $E_{\text{preserve}}$ 统一为**第 $t$ 轮迭代更新闭环**：

1. **第 1 轮（首次手绘，$t = 1$）**：
   - **$E_{\text{sketch}}^{(1)}$ 的对齐目标**：用户的原始手绘红线（仅做轻度 2D 去手抖平滑与弧长重采样，记作 $S^{(1)} = \tilde{S}_{\text{raw}}$），确保 100% 忠于用户真实构图意图；
   - **$E_{\text{preserve}}^{(1)}$ 关闭**（$\lambda_{\text{pre}} = 0$，尚无上一轮收敛解）；
   - **规整重绘线的产生**：并非提前在 2D 猜画，而是求解 $E(\Theta)$ 得到第 1 版最优 3D 轨迹 $C^{(1)}(u; \Theta^{(1)})$ 后，经严格透视重投影得到的 $\hat{B}^{(1)}(u) = \pi_K(C^{(1)})$（天然符合透视且自带白模前实后虚遮挡）。

2. **第 $t$ 轮（用户在 $\hat{B}^{(t-1)}$ 上局部拖拽或重画，$t \ge 2$）**：
   - 一旦用户在第 $t-1$ 轮的规整重绘线 $\hat{B}^{(t-1)}$ 上修改了某些段（记作编辑集合 $\mathcal{E}_{\text{edit}}$），第 0 轮的旧手绘即作废；当前 2D 目标曲线切换为**包含用户最新意图的编辑曲线 $S^{(t)}$**（被改段替换为用户刚拖/重画出的新曲线，未改段保持 $\hat{B}^{(t-1)}$）；
   - **$E_{\text{sketch}}^{(t)}$ 仅驱动被修改段对齐最新意图 $S^{(t)}$**：
     $$E_{\text{sketch}}^{(t)}(\Theta) = \sum_{k \in \mathcal{E}_{\text{edit}}} \sum_{i} \rho\!\big(\|\pi_K(C_k(u_i; \Theta_k)) - S_k^{(t)}(\phi(i))\|_2^2\big)$$
   - **$E_{\text{preserve}}^{(t)}$ 正式开启（$\lambda_{\text{pre}} > 0$），数学锁死未修改段**：
     $$E_{\text{preserve}}^{(t)}(\Theta) = \sum_{k \notin \mathcal{E}_{\text{edit}}} \|\Theta_k - \Theta_k^{(t-1)}\|^2$$
   - **闭环效果**：被修改段在贴合用户新拖法的同时，仍受 $E_{\text{clearance}}$（白模防穿模）、$E_{\text{occlusion}}$（前后遮挡）与 $E_{\text{continuity}}$（段间 $C^2$ 光滑）实时保护；未修改段零漂移；优化完毕后再次重投影更新为最新规整线 $\hat{B}^{(t)} = \pi_K(C^{(t)})$。

3. **参数/手柄直接编辑的兼容规则**：
   - 若用户在前端直接拖动 3D 语义滑块或手柄（例如显式调大某段的环绕半径 $r$ 或离地高度 $h$），则将该段的 $E_{\text{sketch}}$ 权重临时置为 $0$（防止旧 2D 曲线往回拖拽），直接以用户新设定的参数值作为硬约束或强先验重求 $E(\Theta)$，并同步重投影更新 $\hat{B}^{(t)}$。

### 5.4 第 5 节全部能量项与优化符号逐项说明

| 符号 | 所在项 | 含义（通俗解释） | 工程调参 / 物理直觉 |
| :--- | :---: | :--- | :--- |
| $\Theta = \{\Theta_1, \dots, \Theta_K\}$ | 总能量 $E(\Theta)$ | 整条轨迹**所有段的低维参数合集** | 典型 3–4 段运镜合计只有 15–25 个标量，数值求解器几十毫秒即可收敛 |
| $\lambda_{\text{sk}}, \lambda_{\text{clr}}, \lambda_{\text{occ}}, \lambda_{\text{cont}}, \dots, \lambda_{\text{pri}}$ | 总能量 $E(\Theta)$ | 四大类下各能量项的**权重超参数** | 优先级：②场景物理与①意图保真权重最高，③流畅/保真居中，④单目防歧义先验 $\lambda_{\text{pri}}$ 最弱 |
| $\pi_K(\cdot)$ | $E_{\text{sketch}}$ | **3D $\to$ 2D 透视投影函数** | 用内参 $K$ 把 3D 轨迹点 $(X, Y, Z)$ 投影回 2D 图像像素 $\big(f_x X/Z + c_x,\; f_y Y/Z + c_y\big)$ |
| $\hat{B}^{(t)}(u) = \pi_K(C^{(t)})$ | 闭环重投影 | 第 $t$ 轮优化后 3D 轨迹在 2D 上的**规整重绘线** | 就是前端画回给用户看的「干净重绘红线」（绕到白模背面时自动切换虚线） |
| $S^{(t)}(\phi(i)),\; \phi(i)$ | $E_{\text{sketch}}^{(t)}$ | 第 $t$ 轮的 **2D 目标意图曲线**及 **DTW 单调对齐映射** | $t=1$ 时为轻度去噪原始手绘 $\tilde{S}_{\text{raw}}$，$t \ge 2$ 时为用户在 $\hat{B}^{(t-1)}$ 上修改后的最新曲线；$\phi(i)$ 解决手绘快慢不均 |
| $\rho(\cdot)$ | $E_{\text{sketch}}, E_{\text{visual}}$ | **鲁棒核函数**（Huber / Soft-L1） | 小误差按平方精确拉齐，大误差（手抖画歪的个别毛刺）按线性降低惩罚，防止把整条 3D 轨道带偏 |
| $r_k^{\text{prior}},\; d_k^{\text{prior}}$ | $E_{\text{prior}}$ | `Surveyor` 给出的**先验合理半径 / 横向偏距** | 例如基于物体尺寸推算的默认环绕半径 $r_k^{\text{prior}} = 1.8\,r_{\min}$，仅在单目深度–半径歧义时兜底防飘 |
| $w_r,\; w_d,\; w_\delta$ | $E_{\text{prior}}$ | 单目防歧义弱先验的内部权重 | 分别控制「环绕半径偏离先验」「沿路偏距偏离先验」「穿门中点偏离门心 $\delta_{\text{mid}}$」的极弱偏好 |
| $\mathcal{O},\; O_m$ | $E_{\text{occlusion}}$ | 遮挡约束集合与第 $m$ 个白模对象 | 由 `Surveyor` 的 `Occlusion` 拓扑边与手绘穿插关系确定：哪些轨迹点 $u_i$ 必须在哪个白模 $O_m$ 的前方或后方 |
| $\sigma_{i,m} \in \{\pm 1\}$ | $E_{\text{occlusion}}$ | **绕前 / 绕后深度符号标签** | $\sigma_{i,m}=+1$ 要求轨迹在白模**前方**（$z(C) < z(O_m) - \epsilon_z$）；$\sigma_{i,m}=-1$ 要求轨迹绕到白模**后方**（$z(C) > z(O_m) + \epsilon_z$） |
| $z(C(u_i)),\; z(O_m),\; \epsilon_z$ | $E_{\text{occlusion}}$ | 轨迹点深度、白模深度与**最小深度间隔** | 用 $\max(0, \dots)^2$ 构成单边铰链惩罚：只要满足前后深度差超过 $\epsilon_z$，该项损失为 0；否则强力把轨迹推到正确一侧 |
| $\text{SDF}_{\text{whitebox}}(C(u_i), \mathcal{P}_m)$ | $E_{\text{clearance}}$ | 相机点到第 $m$ 个**白模表面的解析有符号距离** | 外部为正、表面为 0、内部为负；一旦距离小于安全余量 $\delta_{\text{safe}}$ 即触发平方惩罚，把相机推离白模 |
| $C'(u),\; C''(u),\; C'''(u)$ | $E_{\text{continuity}}, E_{\text{geom}}$ | 3D 轨迹关于弧长参数 $u$ 的一阶/二阶/三阶导数 | 分别对应**切线方向**、**弯曲程度（曲率）**与**曲率变化率**；惩罚 $C''$ 与 $C'''$ 保证纯几何路径丝滑无抖动 |
| $w_1,\; w_2,\; \beta$ | $E_{\text{continuity}}, E_{\text{geom}}$ | 高阶导数平滑权重 | $w_1, w_2$ 权衡段间切线与曲率连续；$\beta$ 控制三阶导光滑（类似最小急动度）的占比 |
| $\mathcal{E}_{\text{edit}},\; \Theta_k^{(t-1)}$ | $E_{\text{preserve}}^{(t)}$ | **当前被编辑段集合**与**上一轮已收敛参数**（即 $\Theta_k^{\text{old}}$） | $t=1$ 时关闭；$t \ge 2$ 时对未编辑段（$k \notin \mathcal{E}_{\text{edit}}$）施加 $\|\Theta_k - \Theta_k^{(t-1)}\|^2$ 锚定，实现「改一段、其余段纹丝不动」 |
| $q_i,\; B(s_i)$ | $E_{\text{visual}}$ *(可选)* | 生成式银蓝曲线像素点 $B(s_i)$ 及其置信度权重 $q_i$ | 仅做消融实验时启用（对比纯白模重投影 vs 生成式视觉辅助），默认 $\lambda_{\text{vis}} = 0$ 关闭 |

---

## 六、离散-连续混合求解与三步验证计划

1. **求解方法（几十毫秒级实时响应）**：
   - **外层离散枚举（1–4 个候选）**：交互类型歧义（如埃菲尔铁塔的 `Orbit` vs `Weave`）、环绕顺/逆时针 $\sigma$、圈数 $N$、绕前/绕后遮挡符号；
   - **内层连续优化**：将上述能量写成残差向量，直接调 `scipy.optimize.least_squares(..., method='trf', loss='soft_l1', bounds=(lb, ub))`（总变量仅 **15–25 维**，单次 `< 50 ms`），取总能量 $E^*$ 最低的解作为最优 3D 轨迹 $C^*(u; \Theta^*)$。
2. **分阶段落地验证**：
   - **Phase A（白模求解器内核）**：在 *Les Lanternes*（`1.png`）上立起水果车圆柱、广场弧形路缘、中心路灯细柱、双树门框 4 个白模，跑通 `least_squares` 联合优化，同步出图验证「3D 白模轨迹图」+「2D 遮挡虚实重投影线」；
   - **Phase B（接入 `Surveyor` 自动立白模）**：由 `g_scene.json` + 单目深度自动生成任意单图的 3D 白模舞台，在 `1.png`–`4.png` 全量跑通；
   - **Phase C（接入前端实时编辑）**：前端支持轻量 Three.js 白模预览 + $E_{\text{preserve}}$ 局部拖拽重绘（响应 `< 0.3s`），最终输出 3D 路径 $C^*(u; \Theta^*)$ 无缝移交 `Director Agent` 编译速度、视线与光学三场。

---

## 七、相关论文方法（分阶段交互编辑与约束轨迹优化）

第 5.3 节提出的「**3D 联合优化 $\to$ 2D 透视重投影展示 $\to$ 用户在规整线上多轮局部编辑 $\to$ 切换目标 $E_{\text{sketch}}^{(t)}$ + 开启未编辑段保真 $E_{\text{preserve}}^{(t)}$**」并非凭空设计，而是直接承袭自 **ACM SIGGRAPH / UIST** 交互式 3D 草图建模与计算摄影学领域的三大经典学术脉络：

| 论文与发表会议 | 所属脉络 | 核心优化与编辑机制 | 与本文 `Navigator Agent` 的直接映射 |
| :--- | :--- | :--- | :--- |
| **True2Form** *(Xu et al., SIGGRAPH 2014)*<br>& **ILoveSketch** *(Bae et al., UIST 2008)* | 2D 草图抬升与多轮覆盖编辑 | 2D 草图保真项 + 渐进式选择性几何正则（平面/正交/对称/平行）；支持在规整 3D 投影线上局部覆盖重绘（Oversketching） | 对应本文 $E_{\text{sketch}}$（贴合用户笔触）+ 低维白模原语强正则 + 规整重投影线 $\hat{B}^{(t)}$ 上的多轮局部微调 |
| **Horus** *(Joubert et al., SIGGRAPH Asia 2015)* | 交互式相机轨迹设计工具 | 3D 场景与 2D 地图联动编辑关键帧，实时预览镜头并反馈物理可行性违规，支持用户迭代微调 | 对应本文前端「2D 原图重投影虚实线 + 轻量 3D 白模联动预览」与碰撞违规即时反馈 |
| **Feasible Quadrotor Trajectories** *(Roberts & Hanrahan, SIGGRAPH 2016)* | 约束轨迹再优化与空间保真 | 接收用户可能不可行的输入轨迹，在**严格保留用户空间构图**的前提下，最小扰动重优化为物理可行轨迹 | 对应本文「用户手绘/拖拽意图优先、白模 SDF 与遮挡仅做最小可行纠偏」的设计原则 |
| **Aesthetic Quadrotor Motion** *(Gebhardt et al., SIGGRAPH 2018)* | 软约束联合轨迹优化 | 将用户关键帧位置与时间作为**软约束**（而非死板硬插值），与全局光滑目标联合求解，实现交互级响应 | 对应本文 $E_{\text{sketch}} + E_{\text{geom}} + E_{\text{continuity}}$ 软约束联合能量框架（抵抗手抖毛刺、兼顾全局丝滑） |
| **Sketch3DVE** *(Liu et al., arXiv 2025)*<br>& **iWIRES** *(Gal et al., SIGGRAPH 2009)* | 3D 感知草图局部编辑与未编辑区保真 | 显式建立 3D 几何代理（点云/深度/特征线），仅对用户选定的编辑区域施加新意图约束，同时显式锁住未编辑区域保持不变 | 对应本文「3D 白模代理抬升 + 第 $t$ 轮仅对 $k \in \mathcal{E}_{\text{edit}}$ 施压、对 $k \notin \mathcal{E}_{\text{edit}}$ 施加 $E_{\text{preserve}}^{(t)}$ 零漂移锁死」 |

---

### 7.1 2D 草图抬升 3D 与渐进式正则化：*True2Form*（SIGGRAPH 2014）与 *ILoveSketch*（UIST 2008）

- **原文链接**：
  - *True2Form*（Xu et al., SIGGRAPH 2014）：[本地 PDF](./papers/02_sketch_and_interactive_navigation/Xu_Sheffer_Singh_2014_True2Form_SIGGRAPH.pdf) ｜ [HAL 开放获取原文](https://hal.science/hal-01060850v1/document) ｜ [DOI: 10.1145/2601097.2601128](https://doi.org/10.1145/2601097.2601128)
  - *ILoveSketch*（Bae et al., UIST 2008）：[ACM DL 原文](https://doi.org/10.1145/1449715.1449740)

![True2Form (SIGGRAPH 2014) 2D 草图到 3D 曲线网络的选择性正则化流程](./figures/true2form2014_fig1_selective_reg.png)

![True2Form (SIGGRAPH 2014) Fig. 8：三次 Bézier 分段与 2D/3D 控制点一一对应示意图](./figures/true2form2014_fig8_bezier_control.png)

- **数学建模与优化算法（*True2Form* Sec. 4–5）**：
  - **曲线与变量表示**：如上图 Fig. 8 所示，把每条手绘线切成若干段三次 Bézier 曲线 $\mathcal{B}^i$，每段只需 4 个控制点（3D 坐标 $B_{0..3}^i$ 与 2D 原始坐标 $\bar{B}_{0..3}^i$ 一一对应），并在两段交界点强行让切线共线（$G^1$ 光滑）。
  - **三项联合保真能量**（Eq. 1–7）：
    $$E_{\text{fidelity}} = w_a E_{\text{accuracy}} + w_v E_{\text{variation}} + w_f E_{\text{foreshortening}}$$
    - $E_{\text{accuracy}} = \sum_{i,k}\|B_k^i.(x,y) - \bar{B}_k^i\|^2 + \sum_{i,k}\omega_d(d)\|(B_{k+1}^i.(x,y)-B_k^i.(x,y)) - (\bar{B}_{k+1}^i-\bar{B}_k^i)\|^2$
    - $E_{\text{variation}} = \sum_Q \omega_d(d)\|q_0 Q_0 + q_1 Q_1 + q_2 Q_2 - Q_3\|^2$
    - $E_{\text{foreshortening}} = \sum_{i,k}\omega_d(d)(B_{k+1}^i.z - B_k^i.z)^2$
  - **公式白话解读（一看就懂）**：
    - **$E_{\text{accuracy}}$（像不像原草图）**：第一项要求 3D 控制点投回 2D 的 $(x,y)$ 贴近手绘点 $\bar{B}_k^i$；第二项要求相邻控制点连线的**朝向/斜率**也别歪，$\omega_d(d)$ 是距离权重（点离得越远允许偏得稍微多一点）。
    - **$E_{\text{variation}}$（别在深度方向乱弯）**：如果 2D 上 4 个控制点满足线性关系 $Q_3 = q_0 Q_0 + q_1 Q_1 + q_2 Q_2$，那就希望它们在 3D 深度 $z$ 方向也尽量保持同一个关系——直白说就是「2D 看起来平滑的一段，抬到 3D 别突然在深度上拐出一个诡异的弯」。
    - **$E_{\text{foreshortening}}$（深度别乱飘）**：给相邻控制点的深度差 $(B_{k+1}^i.z - B_k^i.z)^2$ 加一个极小权重 $w_f = 0.001$，防止解沿着视线方向无限拉伸。
  - **多轮迭代「选择性正则化」与再编辑（*ILoveSketch* + *True2Form*）**：给每个候选几何规律（平行、正交、对称、共面）打一个 $[0,1]$ 的概率分，按概率加权进优化器迭代重求——越像真的规律权重越接近 1（最终硬化为硬约束），不像的剔除。用户直接在 2D 规整投影线上覆盖重画（**Oversketching**）时，局部替换对应段的 $\bar{B}_{0..3}^i$ 后重跑一次最小二乘即可。
- **对本文的启发**：不靠 VLM 在 2D 凭空猜规整线，而是把「规整化」交给 **3D 白模局部坐标系与 4+1 参数化方程**，再用 3D 投影 $\hat{B}^{(t)}$ 回馈前端，天然继承多轮覆盖编辑体验。

---

### 7.2 交互式相机轨迹设计与可行性再优化：*Joubert et al.*（SIGGRAPH Asia 2015）与 *Roberts & Hanrahan*（SIGGRAPH 2016）

- **原文链接**：
  - *Horus*（Joubert et al., SIGGRAPH Asia 2015）：[本地 PDF](./papers/02_sketch_and_interactive_navigation/Joubert_2015_Interactive_Quadrotor_Camera_Shots_SIGGRAPH_Asia.pdf) ｜ [DOI: 10.1145/2816795.2818106](https://doi.org/10.1145/2816795.2818106)
  - *Feasible Quadrotor Trajectories*（Roberts & Hanrahan, SIGGRAPH 2016）：[本地 PDF](./papers/03_kinematics_and_trajectory_optimization/Roberts_Hanrahan_2016_Feasible_Quadrotor_Trajectories_SIGGRAPH.pdf) ｜ [DOI: 10.1145/2897824.2925980](https://doi.org/10.1145/2897824.2925980)

![Joubert et al. (SIGGRAPH Asia 2015) Horus 交互式无人机镜头设计与实时可行性反馈界面](./figures/joubert2015_fig1_interactive_quadrotor.png)

- **Horus 的数学建模（Joubert et al., *SIGGRAPH Asia 2015*, Sec. 6–7）**：
  - **Minimum-Snap 带约束二次规划（QP）**（Eq. 2）：
    $$c^*, d^* = \arg\min_{c, d} \sum_{i=0}^{k-1} \int_0^1 \left\|\frac{\mathrm{d}^4}{\mathrm{d}\bar{u}_i^4} p_i(\bar{u}_i)\right\|^2 \mathrm{d}\bar{u}_i \quad \text{s.t.}\quad \begin{cases} p_i(0)=v_i,\;\; p_i(1)=v_{i+1} \\ p_i^{(j)}(0)=w_i^j d_{i,j},\;\; p_i^{(j)}(1)=w_i^j d_{i+1,j}\;\;(j=1..4) \end{cases}$$
  - **公式白话解读**：
    - 相机空间路径（位置/朝向）和时间进度曲线都用 7 次分段多项式 $p_i(\bar{u}_i)$ 表示；
    - **目标函数** $\int \|p_i^{(4)}\|^2$ 叫 **Minimum Snap（最小加加速度变化率）**：4 阶导越小，无人机推力变化越平缓、画面越不抖；
    - **约束条件** 要求曲线必须死死穿过用户放的每个关键帧 $v_i$，且段与段之间 1–4 阶导数 $d_{i,j}$ 完全相等（$C^4$ 连续）。用户拖一下关键帧，系统毫秒级重解这个凸 QP，再算一遍推力看超没超限（界面上飘红提示用户继续挪点）。

![Roberts & Hanrahan (SIGGRAPH 2016) 不可行输入轨迹到最小扰动可行轨迹的自动再优化](./figures/roberts2016_fig1_feasible_trajectories.png)

![Roberts & Hanrahan (SIGGRAPH 2016) Fig. 3：传统时空约束（左）vs 固定路径时间重参数化（右）优化空间对比](./figures/roberts2016_fig3_optimization_space.png)

- **Feasible Quadrotor Trajectories 的数学建模（Roberts & Hanrahan, *SIGGRAPH 2016*, Sec. 5–6）**：
  - **最小扰动重定时目标函数**（Sec. 6）：
    $$S^*, V^* = \arg\min_{S, V} \sum_i \big(\dot{s}_i - \dot{s}_i^{\text{ref}}\big)^2 \quad \text{s.t.}\quad \begin{cases} \mathbf{s}_{i+1} = \mathbf{s}_i + (M\mathbf{s}_i + N v_i)\,\dfrac{\mathrm{d}s_i}{\dot{s}_i},\;\; \dot{s}_i > 0 \\ u_{\min} \le U(\mathbf{s}_i) \le u_{\max},\;\; \dot{q}_{\min} \le \dot{Q}(\mathbf{s}_i) \le \dot{q}_{\max} \end{cases}$$
  - **公式白话解读（配合上图 Fig. 3）**：
    - **只改快慢、不改路线**：把用户画好的 3D 路线 $c(s)$ 彻底锁死不动，只优化「沿这条路走得有多快」的速度曲线 $\dot{s}_i$；
    - **目标函数** $\sum (\dot{s}_i - \dot{s}_i^{\text{ref}})^2$：尽量贴近用户原本想要的速度 $\dot{s}_i^{\text{ref}}$（**最小改动原则**）；
    - **为什么能比传统方法快几十倍（见 Fig. 3）**：传统方法（左图）要沿着一条极度扭曲的非线性动力学黑线一小步一小步挪；而他们把动力学解析代入后（右图），整个灰色可行域都是开放空间，求解器可以从红点（不可行初值）直接大步跨到蓝点（最优可行解），2 秒内完成纠偏！
  - **对本文的启发**：本文 `Navigator Agent` 的 $E_{\text{sketch}} + E_{\text{clearance}} + E_{\text{occlusion}}$ 正是这种「最小可行纠偏」在单图 3D 白模空间的延伸——用户手滑拖进路灯时，自动以最小偏离弹回安全外侧。

---

### 7.3 软约束联合平滑优化：*Gebhardt et al.*（SIGGRAPH 2018）

- **原文链接**：
  - *Aesthetic Quadrotor Motion*（Gebhardt et al., SIGGRAPH 2018）：[本地 PDF](./papers/03_kinematics_and_trajectory_optimization/Gebhardt_Stevsic_Hilliges_2018_Aesthetic_Quadrotor_Motion_SIGGRAPH.pdf) ｜ [arXiv:1906.11686](https://arxiv.org/abs/1906.11686) ｜ [DOI: 10.1145/3197517.3201390](https://doi.org/10.1145/3197517.3201390)

![Gebhardt et al. (SIGGRAPH 2018) 软约束联合优化实现全局平滑且保留用户意图控制](./figures/gebhardt2018_fig1_aesthetic_motion.png)

![Gebhardt et al. (SIGGRAPH 2018) Fig. 2：MPCC 切向滞后误差（Lag Error）与法向轮廓误差（Contour Error）正交分解示意图](./figures/gebhardt2018_fig2_lag_contour_error.png)

- **数学建模与优化算法（*Gebhardt et al.*, Sec. 3.1–3.5）**：
  - **MPCC 切向滞后误差与法向轮廓误差解耦**（Eq. 3–5，见上图 Fig. 2 放大框）：
    $$\hat{\epsilon}_l(\theta, r_i) = e^\top \mathbf{n}, \qquad \hat{\epsilon}_c(\theta, r_i) = \|e - \hat{\epsilon}_l(\theta, r_i)\mathbf{n}\|, \qquad c_p(\theta, r_i) = \begin{bmatrix}\hat{\epsilon}_l \\ \hat{\epsilon}_c\end{bmatrix}^\top Q \begin{bmatrix}\hat{\epsilon}_l \\ \hat{\epsilon}_c\end{bmatrix}$$
  - **软约束联合优化目标**（Eq. 11–12）：
    $$\min_{x, u, \Theta, v} \sum_{i=0}^{N} \Big(\underbrace{w_p c_p(\theta_i, r_i) + w_\psi c_\psi + w_\phi c_\phi}_{\text{软约束贴合用户路径与朝向}} + \underbrace{w_j \|\mathbf{j}_i\|^2}_{\text{全局位置与角急动度光滑}} + w_{\text{end}} T + w_{\text{len}}\|t_{\text{len}}-T\|^2 + w_v\|v_i\|^2\Big)$$
  - **公式白话解读（配合上图 Fig. 2）**：
    - 看 Fig. 2 右侧放大框：红箭头 $e = r_d(\theta_i) - r_i$ 是「参考目标点（蓝点）到无人机当前位置（绿点）」的总误差向量，虚线 $\mathbf{n}$ 是参考线的切线方向；
    - 把总误差 $e$ 拆成两条互相垂直的绿箭头：**$\hat{\epsilon}_l$（滞后误差）**代表「无人机跟丢了多远（快了还是慢了）」，**$\hat{\epsilon}_c$（轮廓误差）**代表「无人机偏离路线左右有多远」；
    - 给 $\hat{\epsilon}_l$ 设大权重（绝不掉队）、给 $\hat{\epsilon}_c$ 设适中权重（转弯时允许稍微抄一点近道以换取丝滑），再配合最小化急动度 $\|\mathbf{j}_i\|^2$（加速度的变化率），就解决了「死磕关键帧导致镜头忽快忽慢」的顽疾！
- **对本文的启发**：本文第 5.2 节同样拒绝把粗糙的 2D 手绘点当成硬插值点，而是采用 **DTW 单调对齐 + Huber/Soft-L1 软约束重投影项 $E_{\text{sketch}}$** 与全局 $C^2$ 光滑项 $E_{\text{continuity}} + E_{\text{geom}}$ 联合求解，在「忠实响应用户修改」和「镜头丝滑不抖」之间自动取得最优折中。

---

### 7.4 3D 感知局部草图编辑与未编辑区域保真：*Sketch3DVE*（2025）与 *iWIRES*（SIGGRAPH 2009）

- **原文链接**：
  - *Sketch3DVE*（Liu et al., arXiv 2025）：[本地 PDF](./papers/02_sketch_and_interactive_navigation/Sketch3DVE_2025_Sketch_Based_3D_Aware_Video_Editing.pdf) ｜ [arXiv:2508.13797](https://arxiv.org/abs/2508.13797)
  - *iWIRES*（Gal et al., SIGGRAPH 2009）：[ETH IGL 项目主页](https://igl.ethz.ch/projects/iWIRES/) ｜ [DOI: 10.1145/1576246.1531339](https://doi.org/10.1145/1576246.1531339)

![Sketch3DVE (arXiv 2025) 基于 3D 几何代理的草图局部编辑与未编辑区域严格保真](./figures/sketch3dve2025_fig1_3d_aware_edit.png)

![Sketch3DVE (arXiv 2025) Fig. 2：深度对齐、3D 掩码构建与未编辑区域硬保真全链路架构图](./figures/sketch3dve2025_fig2_pipeline_align.png)

- **数学建模与优化算法**：
  - **Sketch3DVE 的显式「未编辑区对齐 + 3D 掩码隔离」建模（Sec. 3.2–3.4，见上图 Fig. 2）**：
    1. **未编辑区最小二乘深度对齐**（Eq. 1）：
       $$E(s, t) = \sum_{i \in M} \big((s\hat{d}_i + t) - d_i\big)^2$$
    2. **掩码硬融合与 3D 点云反投影**（Eq. 2–3）：
       $$D_{\text{edit}} = D_{\text{ori}} \odot M + (\hat{D}_{\text{edit}}\cdot s + t) \odot \bar{M}, \qquad P_{\text{edit}} = o_1 + r_1 \cdot D_{\text{edit}}$$
    3. **跨视角保真注入**（Eq. 4）：
       $$c_{\text{edit}} = \big\{\text{concat}(p_i,\, I_i \odot m_i,\, I_{\text{edit}})\big\}_{i=1}^N$$
  - **公式白话解读（配合上图 Fig. 2）**：
    - **为什么需要 Eq. 1**：用户只改了画面局部（比如中间的花坛），新生成的深度图 $\hat{D}_{\text{edit}}$ 和原图深度图 $D_{\text{ori}}$ 尺度对不上；于是拿**没被修改的背景像素 $M$** 当「标尺」，解一个最简单的二元线性回归 $(s, t)$（缩放 $s$ + 平移 $t$），把新深度严丝合缝地对齐到原场景 3D 尺度上；
    - **Eq. 2–3（切拼 3D 代理）**：符号 $\odot$ 是逐像素相乘——**未编辑区 $M$ 直接沿用原深度 $D_{\text{ori}}$（100% 不动）**，只有**编辑区 $\bar{M}$** 填进对齐后的新深度，再反投影回 3D 点云 $P_{\text{edit}}$；
    - **Eq. 4（跨视角锁死背景）**：把 3D 掩码投到每一帧得到 $\{m_i\}$，把「3D 点云渲染 $p_i$」和「原视频未编辑区域 $I_i \odot m_i$」直接拼进扩散模型，彻底保证镜头转动时未编辑部分纹丝不动。
  - **iWIRES 的 Analyze-and-Edit 约束编辑建模（Gal et al., *SIGGRAPH 2009*）**：先从 3D 形状中提取稀疏的 1D 特征曲线集合（Wires）及其平行/正交/对称关系；用户拖拽局部特征线时，优化器以「满足局部编辑位移 + 保持所有未破坏的结构约束 + 最小化未编辑特征线偏离」求解，避免局部编辑牵扯破坏整体结构。
- **对本文的启发**：本文的三 Agent 架构与 `iWIRES` 的 *Analyze-and-Edit* 及 `Sketch3DVE` 的「3D 代理 + 区域隔离保真」一脉相承——`Surveyor Agent` 负责 **Analyze**（提取场景图与 3D 白模代理），`Navigator Agent` 负责 **Edit**（第 $t$ 轮中用 $\mathcal{E}_{\text{edit}}$ 精准隔离编辑段与未编辑段，以 $E_{\text{sketch}}^{(t)}$ 驱动新意图、以 $E_{\text{preserve}}^{(t)} = \sum_{k \notin \mathcal{E}_{\text{edit}}}\|\Theta_k - \Theta_k^{(t-1)}\|^2$ 锁死未编辑段），在 SIGGRAPH 审稿视角下形成完整严密的数学闭环。
