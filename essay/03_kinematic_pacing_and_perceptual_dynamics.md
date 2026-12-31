# 支柱三：运动学节奏、感知动力学与电影运镜质感（Kinematic Pacing, Perceptual Dynamics & Expressive Motion）

在 Blender 中，若将 3D 空间路径 $P(s)$ 以匀速线性播放，即使空间轨迹完全正确，渲染结果仍会显得**机械、生硬、眩晕、毫无电影感**。本章系统整合**生物运动控制、电影摄影感知、动画动力学与晕动症心理学**八大理论，完整定义如何把空间路径 $P(s)$ 转化为具备专业节奏感的时间参数化轨迹 $p(t) = P(s(t))$。

---

## 1. 生物运动幂律：从 2D 三分之二律到 3D 六分之一律

![3 秒看懂 2D 三分之二幂律与 3D 六分之一幂律的空间直觉](./figures/diagram_03b_power_law_intuition.svg)

> **先看上面这张直觉图，3 秒就能明白这两个定律到底在说什么**：
> - 图中轨道上的每一个彩色圆点，代表**每隔相同时间（比如每 0.1 秒）相机所在的位置**。点越疏 = 走得越快；点越密 = 走得越慢。
> - **2D 三分之二幂律（左图）**：就像人开车过弯或者拿笔画一个椭圆——在**平缓直道**（曲率 $\kappa$ 小、转弯半径 $R$ 大）上自然会加快速度（绿点稀疏）；一到**急弯或小半径环绕**（曲率 $\kappa$ 大、半径 $R$ 小）时，身体会自动踩刹车降速（红点密集）。
> - **3D 六分之一幂律（右图）**：进入三维空间后，路径不仅会在平面内“拐弯”（**曲率 $\kappa$**），还会离开平面往上“拧麻花”（**挠率 $\tau$**，比如绕着雕像**边转圈边往上升的 3D 螺旋**）。就像人走旋转楼梯比平地转圈更得放慢脚步一样，3D 螺旋运镜因为**水平+垂直两个方向同时剧烈变化**，所以必须比纯平面环绕**更慢一档**，观众才不会头晕！

### 1.1 2D 三分之二幂律（Two-Thirds Power Law）
- **来源**：Francesco Lacquaniti, Carlo Terzuolo & Paolo Viviani (1983), *Acta Psychologica*（运动控制领域最经典的实验定律之一）。
- **核心公式**：人类自然运动（手绘、行走、摄影师操机）的瞬时角速度 $\omega(t)$ 与路径局部曲率 $\kappa(t)$ 满足 $\omega(t) = K \cdot \kappa(t)^{2/3}$（“三分之二”的名字就是从这个指数来的）。换算成大家更熟悉的**线速度 $v(t)$** 和 **转弯半径 $R(t)=1/\kappa(t)$**，写法非常简洁：
  $$v(t) = K \cdot R(t)^{1/3} = K \cdot \kappa(t)^{-1/3}$$
- **举个具体数字秒懂**：如果相机环绕一个小雕像的半径 $R$ 是大广场转弯半径的 $\frac{1}{8}$，按 $R^{1/3}$ 计算，相机的自然速度就应该自动降为原来的 $\frac{1}{2}$！
- **运镜含义**：不需要人工手调每一帧的速度，只要按路径曲率自动套用这个公式，**开阔直道就会自然提速、急弯与紧环绕就会自然慢下来给观众细看主体**。

### 1.2 3D 扩展：六分之一幂律（One-Sixth Power Law）
- **来源**：Frank E. Pollick, Uri Maoz, Tamar Flash et al. (2009), *"The relation between velocity and curvature in 3D movements"*。
- **核心公式**：把 2D 定律推广到真 3D 空间曲线时，科学家发现自然速度同时受**曲率 $\kappa(t)$**（拐弯有多急）和**挠率 $\tau(t)$**（曲线离开当前平面扭转/爬升有多厉害）控制：
  $$v(t) = \alpha \cdot \kappa(t)^{-1/3} \cdot |\tau(t)|^{-1/6}$$
  其中“六分之一”指的就是挠率项的指数 $-\frac{1}{6}$。
- **运镜含义**：
  - 当相机做**水平平面环绕**（$\tau = 0$）时，只需按曲率降速（速度档位 `Slow`, $K \approx 0.55\text{–}0.70$）；
  - 当相机做**3D 螺旋上升环绕（Helical Orbit）**或边拐弯边俯冲穿行（同时存在显著 $\kappa$ 和 $\tau$）时，再乘上 $|\tau|^{-1/6}$ 的衰减，速度自动进一步放慢（$K \approx 0.45\text{–}0.60$），保证观众在复杂三维运动中依然舒适不晕。

---

### 1.3 数学曲线与复合长镜头速度对比

![生物运动幂律与复合长镜头速度重映射对比曲线](./figures/diagram_03_kinematic_pacing_curves.svg)

> **图解**：
> - **左图（函数衰减曲线）**：横轴是曲率 $\kappa$ 从小到大，纵轴是自然速度 $v(t)$。蓝线是 2D 平面（$\tau=0$），橙色虚线是 3D 螺旋（$\tau>0$，整条曲线被压得更低）。
> - **右图（复合镜头实战对比）**：以你工作流图中的 `Seg 1 纪念碑环绕 → Seg 2 广场跟随 → Seg 3 穿拱门` 为例——灰色虚线是机械匀速直译，青绿色实线是我们的时间重映射速度曲线：清晰呈现 **起幅 Ease-Out → 环绕降速驻留 → 广场提速对比 → 过拱门光流凹陷减速 → 落幅 Settle** 的电影级呼吸节奏。

---

## 2. 视觉辨识、频闪抑制与晕动症生理阈值

### 2.1 ASC 7-Second Rule、Judder 与视觉驻留时间（Visual Dwell Time）
- **ASC 7 秒法则**：在 24 fps / 180° 快门角标准下，镜头水平扫过一个完整画面宽度的时间应 $\ge 7$ 秒（等效角速度约 $6^\circ\text{–}10^\circ/\text{s}$）。
- **频闪/拖影（Judder）**：旋转或环绕角速度过高时，高对比度建筑边缘在相邻帧间的像素位移过大，超出人眼平滑追随眼动（Smooth Pursuit）极限，画面出现刺眼抖动。
- **环绕降速原理（Why Orbit Must Slow Down）**：
  - 在 `Orbit + Aim`（Wrapping）中，前景主体虽相对画面静止，但**背景以高角速度反向扫过**；同时人脑需要足够的**视觉驻留时间（Visual Dwell Time）**融合多视角信息来理解主体的三维细节。
  - 因此，`Orbit` 的相对速度增益 $K_{\text{rel}}$ 必须明显低于直线巡航段。

### 2.2 光流稳定性与穿孔减速（Optical Flow & Aperture Modulation）
- 视网膜光流大小满足 $\|\mathbf{u}_{\text{flow}}\| \propto v / Z$（速度除以景深）。
- 当相机执行 `Weave / Piercing` 穿过拱门或柱间缝隙时，两侧结构景深 $Z$ 骤降，边缘周边光流瞬间放大。因此默认采用 **`Dip-at-Aperture`（近口缓减速 → 稳态居中穿过 → 出孔后平滑加速舒展）** 策略，既防眩晕，又制造出经典的“收—放”空间揭示（Reveal）。

### 2.3 晕动症理论与安全角速度红线（Cybersickness & Sensory Conflict）
- **感官冲突理论（Sensory Conflict Theory, Reason & Brand 1975）** 与 **静止参考系假说（Rest Frame Hypothesis, Prothero et al. 1999）**：
  - 视觉感知到剧烈旋转加速度（尤其是 **Roll 横滚** 或频繁正反向俯仰晃动），而前庭系统静止时，极易引发眩晕。
- **硬性动力学红线**：
  - **Roll 角速度 = 0**（严格地平线锁定）；
  - **Yaw（水平转向）舒适上限**：展示型运镜 $\le 15^\circ\text{–}25^\circ/\text{s}$，平滑环绕推荐 $8^\circ\text{–}18^\circ/\text{s}$；
  - **Pitch（俯仰变化）舒适上限**：$\le 10^\circ\text{–}15^\circ/\text{s}$，避免剧烈上下点头。

---

## 3. 高阶平滑、动画十二原则与物理器材阻尼

### 3.1 Minimum-Jerk 与 Minimum-Snap 轨迹平滑
- **Minimum-Jerk（Flash & Hogan, 1985）**：最小化加加速度 $\int \|\dddot{p}(t)\|^2 dt$，是人类自然运动的经典最优控制模型。
- **Minimum-Snap（Mellinger & Kumar 2011; Joubert & Roberts SIGGRAPH 2015/2016; Galvane et al. SIGGRAPH 2018）**：最小化四阶导数 $\int \|p^{(4)}(t)\|^2 dt$，保证加速度与角加速度完全平滑，杜绝无人机/虚拟相机的镜头抖动。

![Roberts & Hanrahan (SIGGRAPH 2016) — 空间路线不变，通过时间重映射（Progress Curve）将生硬轨迹优化为平滑可行运镜](./figures/roberts2016_fig1_feasible_spline.png)

### 3.2 Disney 动画 12 原则在运镜中的映射（Thomas & Johnston, 1981）
专业影视镜头与经典动画原则高度同构：
1. **Slow In & Slow Out（缓入缓出）**：任何镜头的起步与刹停禁止瞬间匀速跳变，必须使用 S 型缓动曲线。
2. **Arcs（弧线运动）**：自然界与摄影摇臂/轨道的转向都是光滑弧线，两段直线路径交界处必须用平滑圆角/样条过渡，杜绝生硬折角。
3. **Anticipation（预备/蓄力）**：在大幅推近（`Dolly-In`）或钻入拱门（`Piercing`）前，极轻微的降速或短暂停顿能显著增强下一段运动的视觉张力。
4. **Follow-Through & Damping（跟随与阻尼）**：真实云台（Gimbal / Steadicam）与摄影师操控存在物理惯性——当机身停止位移或完成转向时，朝向旋转（`Aim` / `Damped Track`）带有轻微的**临界阻尼（Critically Damped Spring）**收尾感，而非像刚体一样瞬间锁死。
5. **Hold / Settle（起幅与落幅定格）**：专业运镜讲究“起幅稳、落幅定”——在轨迹最开始与最末尾保留约 `0.3s–0.8s` 的极慢速滑行/定格呼吸感，让观众建立并消化画面构图。

---

## 4. 电影宏观节奏与表达质感（Macro-Rhythm & Laban Effort）

### 4.1 好莱坞电影节奏的 $1/f$ 粉红噪声律
- **来源**：James E. Cutting, Jordan E. DeLong & Christine E. Nothelfer (2010), *"Attention and the Evolution of Hollywood Film"*, Psychological Science.
- **核心发现**：人类注意力偏好呈现 **$1/f$（粉红噪声）频谱特征**的节奏起伏——既有长周期的张弛对比，又没有随机白噪声式的杂乱无章。
- **对复合长笔触的指导**：多段组合运镜（如 `Orbit → Path Follow → Weave`）必须具备**快慢对比（Pacing Contrast）**：
  - 重点主体展示段（`Orbit`）慢下来“精读”；
  - 过渡连接段（`Path Follow` / `Truck`）流畅提速“略读”；
  - 空间转场段（`Weave`）先抑后扬制造戏剧高潮。

### 4.2 拉班动作分析（Laban Effort Theory）——赋予运镜情感质感
在 SIGGRAPH / CHI 表达性运动与机器人/无人机摄影研究中，常借用 **Rudolf Laban** 的四维 Effort 空间来调制运镜的“情绪风格”：
- **Time（时间：Sustained 舒缓 vs. Sudden 骤然）**：建筑/文物展示用 Sustained（大惯性、长缓动）；动作追逐用 Sudden（快起快停）。
- **Weight（重量感：Heavy 沉稳 vs. Light 轻盈）**：模拟电影重型轨道车/摇臂（Heavy，低频大阻尼） vs. 轻型穿越机（Light，灵动响应）。
- **Space（空间：Direct 直达 vs. Indirect 迂回）**：直线推进（Direct） vs. 探索式绕行穿插（Indirect）。
- **Flow（流畅度：Bound 受控 vs. Free 奔放）**：精准建筑摄影偏向 Bound（严格锁地平线与速度上限）；自由漫游偏向 Free。

---

## 5. 六类运镜 × 专业运动学节奏总对照表

| 运镜（Position） | 推荐速度档位 | 相对速度增益 $K_{\text{rel}}$ | 速度曲线模式（Curve Profile） | 典型器材隐喻 | 核心理论依据 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Orbit`（Wrapping）** | **Slow** | `0.55 – 0.70`（3D 螺旋降至 `0.45 – 0.60`） | `EaseInOut_CurvatureSlowdown` | 重型圆轨 / 摇臂 | 2/3 & 1/6 幂律 + ASC 7s 法则 + 视觉驻留时间 |
| **`Weave`（Piercing）** | **Slow-to-Medium** | `0.60 – 0.80` | `DipAtAperture_EaseOut` | 斯坦尼康 / 电影机无人机 | 光流 $v/Z$ 稳定性 + Warren 孔洞尺度 + 空间揭示 |
| **`Dolly`（推拉）** | **Slow-to-Medium** | `0.65 – 0.85` | 推进末端 `Ease-In` 渐停；拉远初段 `Ease-Out` | 直线轨道 Dolly | 透视变化舒适度 + Disney Anticipation/Settle |
| **`Pedestal`（升降）** | **Slow-to-Medium** | `0.65 – 0.80` | `Ease-In-Out`（底稳起、顶渐停） | 液压升降塔 / Crane | 垂直视差舒适度 + Pitch 角速度红线 |
| **`Truck`（横移）** | **Medium** | `0.80 – 0.95` | `Smooth-Cruise`（两端缓动，中段平稳） | 平行滑轨 Slider | 7-Second Rule + 层状运动视差最大化 |
| **`Path Follow`（Follow）** | **Medium-to-Fast** | `0.90 – 1.15` | `CurvatureAdaptive_Cruise` | 斯坦尼康 / 车载巡航 | 2/3 幂律 + Gibson FOE + $1/f$ 快慢节奏对比 |

---

## 6. Blender 端的完整数学公式：$p(t)$ 时间重映射

对 Blender 中的 3D 弧长参数化样条 $P(s), s \in [0, L]$，逐点计算目标速度场 $v(s)$：

$$v(s) = \text{clip}\Big(K_{\text{seg}}(s) \cdot \big(\kappa(s) + \varepsilon_\kappa\big)^{-1/3} \cdot \big(|\tau(s)| + \varepsilon_\tau\big)^{-1/6} \cdot w_{\text{aperture}}(s) \cdot w_{\text{ease}}(s),\; v_{\min},\; v_{\max}\Big)$$

- $K_{\text{seg}}(s)$：VLM 输出的段级速度增益，在段边界通过平滑核（如余弦窗）融合以保证 $C^2$ 连续；
- $(\kappa + \varepsilon_\kappa)^{-1/3}(|\tau| + \varepsilon_\tau)^{-1/6}$：3D 六分之一幂律（平面段 $\tau=0$ 时退化为经典三分之二幂律）；
- $w_{\text{aperture}}(s)$：孔洞窄口减速权重；
- $w_{\text{ease}}(s)$：起幅/落幅的 Slow-In / Slow-Out 窗口函数（含起落幅 Settle）。

再通过弧长积分求时间映射并反解 $s(t)$ 写入 Blender `eval_time` F-Curve：
$$t(s) = \int_0^s \frac{1}{v(\xi)}\,d\xi, \quad \tilde{t}(s) = T_{\text{total}} \cdot \frac{t(s)}{t(L)}$$
同时，朝向四元数 $q(t)$ 在段切换过渡区采用 **临界阻尼 SLERP（Critically Damped Tracking）**，保证视觉上既有专业摄影机的跟焦惯性，又绝不突兀甩头。
