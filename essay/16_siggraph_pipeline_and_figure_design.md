# SIGGRAPH '27 端到端完整流程梳理与论文流程图构思（代码对齐定稿版）

> **本文档目的**：严格对齐仓库最新真实实现（[compile_antigravity.py](../experiments/surveyor_eval/output-antigravity/compile_antigravity.py)、[lift_3d_proxies.py](../experiments/surveyor_eval/output-antigravity/lift_3d_proxies.py)、[文档 14](./14_navigator_proxy_lifting_and_joint_optimization.md) 与 [backend/navigator/](../backend/navigator)），完整理清两条汇聚主线的因果流程——**不引入 SAM 碎片分割，而是采用「VLM 语义锚点 + 生成式线性高亮差分掩码 + 确定性 2D 矢量化 + 针孔一致 3D 白模抬升」**，衔接下游 **「VLM 笔触分段 + 4+1 低维联合优化 + 2D 交互手柄 ↔ 3D 轨迹同步微调闭环」**，供审阅定稿后再据此更新 SIGGRAPH 论文流程图。

---

## 一、全局端到端因果流程总览（严格对齐代码与实验产物）

系统由两个输入驱动：**单张静态场景原图 `I_scene`** 与 **用户 2D 手绘原始笔触 `S_raw`**，沿两条主线汇聚推进：

```text
═══════════════════════════════════════════════════════════════════════════════════════════════
  主线 A · 场景理解、生成式线性视觉代理与 3D 白模舞台构建（仅依赖 I_scene，每张图运行 1 次）
═══════════════════════════════════════════════════════════════════════════════════════════════
  [Clean Scene I_scene]
          │
          ▼  A1 · VLM 场景结构与几何锚点推断（g_scene_sem.json）
             VLM 直接观察 RGB 原图 I_scene，一次性推断：
             • 全局视角模式 viewpoint_regime + 相机/深度先验（depth_priors.json: fov_y, pitch, 对象深度）
             • 场景全部 5 类 Proxy 清单与 VLM 几何锚点（coarse_box、底座/主轴/墙脚/门框锚点）
             • 4 类空间拓扑关系 E（Occlusion / Separation / Connectivity / Containment）
          │
          ▼  A2 · 生成式线性视觉代理 + 差分微对齐与确定性 2D 矢量提取（compile_antigravity.py）
             1. 图像生成模型（Image Generation Model）在原图上生成语义色彩编码线性高亮图
                （01_gen_linear_highlight.jpg）：
                • 荧光绿（Neon Green）  = 可通行通道（Path / Corridor）
                • 荧光洋红（Neon Magenta）= 路缘边界（Perimeter Edge）
             2. ORB + RANSAC 背景微对齐（align_edited_to_original）：
                屏蔽霓虹区域，仅用背景特征点求单应性矩阵 H 对齐回原图（消除生成微漂移）
             3. 像素差分 + HSV 阈值去噪（extract_linear_neon_masks → 02_diff_masks.png）：
                对齐图与原图做差分，分离出极干净的 Green Path Mask 与 Magenta Edge Mask
             4. 确定性 2D 矢量曲线提取（extract_centerline_from_mask / extract_edge_polyline_from_mask）：
                结合各 Proxy 的 coarse_box，提取无毛刺 B 样条 centerline_spline 与 curb_polyline
                （闭合岛优先扣除，避免邻接路缘交叉），并与 A1 锚点合并 → 03_geometry_handles.png
          │
          ▼  A3 · 针孔一致的轻量 3D Proxy 参数化抬升（lift_3d_proxies.py → 05_3d_proxy_stage.png）
             读取 g_scene.json + depth_priors.json，在右手针孔相机坐标系（+X 右, +Y 上, -Z 前）下：
             • 用 enforce_occlusion_depths() 强保 Occlusion 前后深度序（z_front < z_back）
             • 将 5 类统一 Proxy 确定性反投影抬升为空白 3D 场景中的 5 类极简 3D 白模及解析 SDF：
               1. Isolated Volume → Cylinder {O, u, r_min, H}
               2. Landmark        → Pillar   {O, a, r_min, H}
               3. Guide Path      → Ribbon   {Γ(s), t(s), n(s), u}（统一涵盖 corridor & curb）
               4. Solid Boundary  → Slab     {Γ_base(s), n_safe, u, H}
               5. Aperture / Gap  → Portal   {O_p, n_pass, b_span, w_p, H_p}
             • 校验 2D↔3D 针孔重投影一致性（< 0.5 px） → 缓存完整 3D 白模舞台 G = (P_2D+3D, E)
          │
          └──────────────────────────────────────────────────┐
                                                             │  空白 3D 白模舞台 G = (P_2D+3D, E)
═════════════════════════════════════════════════════════════╪═════════════════════════════════
  主线 B · VLM 笔触分段、首轮 3D 联合优化与 2D 手柄同步闭环（文档 14 & backend/navigator/）
═════════════════════════════════════════════════════════════╪═════════════════════════════════
  [2D Freehand Sketch S_raw]                                 │
          │                                                  │
          ▼  B1 · VLM 笔触分段与交互 Proxy 绑定（vlm_segmenter.py）
             将 S_raw 连同场景 Proxy 标注输入 VLM：           │
             • 将连续笔触切分为有序交互段 M_seg = [S_1, J_{1,2}, ..., S_K]
             • 为每段绑定对应的交互 Proxy 子集 P_active 与「4 + 1 拓扑完备原语」：
               Orbit (4D) | Spiral (6D) | Follow (4D) | Weave (6D) + Transition (3–6D G² B-Spline)
          │                                                  │
          ▼  B2 · 首轮 3D 全局联合优化（t = 1，optimizer.py）◄┘
             在 3D 白模局部坐标系中，将 900-DoF 自由曲线压缩为 15–25 维低维参数 Θ 联合求解：
             • 外层离散枚举（1–4 候选）：顺/逆时针 σ ∈ {±1}、圈数 N、绕前/绕后遮挡符号 → arg min E*
             • 内层连续优化（scipy.optimize.least_squares, method='trf', loss='soft_l1', <50 ms）：
               min_Θ E(Θ) = [① 意图保真]   E_sketch^(1)（2D 弧长/DTW + Huber 贴合去噪 S_raw）
                          + [② 场景物理]   E_clearance（解析 3D 白模 SDF）+ E_occlusion（前后深度序）
                          + [③ 流畅稳定]   E_continuity（弧长归一化 G²）+ E_geom（首轮 E_preserve 关闭）
                          + [④ 单目弱先验] E_prior（弱半径/高度正则防歧义）
             → 得到首版 0 穿模 3D 轨迹 C^(1)(u; Θ^(1))
             → 严格针孔重投影回 2D 原图 B̂^(1)(u) = π_K(C^(1))（白模前实线、绕后自动虚线，reproject_viz.py），
                并在前端 2D 画布上生成可拖拽的【2D 交互手柄】（分段断点、曲线控制点、r/h 语义手柄）
          │
          ▼  B3 · 用户 2D 手柄调整 ↔ 3D 轨迹同步重优化闭环（t ≥ 2，文档 14 第 5.3 节）
             ┌─────────────────────────────────────────────────────────────────────────┐
             │ 1. 用户在前端通过 2D 手柄局部拖拽/覆盖重绘某段（或拖 3D 语义手柄 r / h）│
             │    → 形成最新 2D 目标曲线 S^(t) 与被编辑段集合 E_edit                   │
             │ 2. 触发同步局部重优化（<50 ms）：                                       │
             │    • 被调整段 (k ∈ E_edit)：启用 E_sketch^(t) + SDF 防穿模 + G² 衔接   │
             │      （若直接拖 r/h 语义手柄，则临时置该段 E_sketch 权重为 0，防拉回）  │
             │    • 未调整段 (k ∉ E_edit)：开启 E_preserve^(t) = ‖Θ_k − Θ_k^(t-1)‖²   │
             │      数学锁死参数，保证未编辑段零漂移                                   │
             │ 3. 3D 白模场景里的轨迹 C^(t)(u; Θ^(t)) 同步更新，并实时重投影刷新       │
             │    前端 2D 曲线 B̂^(t) 与 2D 手柄，循环迭代直至用户满意                  │
             └─────────────────────────────────────────────────────────────────────────┘
          │
          ▼  [Final Output]
             0 穿模、G² 光滑的最终 3D 相机轨迹 C*(u; Θ*)（及同步 2D 前实后虚重投影视图 B̂*）
```

---

## 二、主线 A 核心算法细节（`compile_antigravity.py` + `lift_3d_proxies.py`）

这部分是主线 A 区别于传统“跑 SAM Everything 拼碎片”的最大工程亮点，在论文 Method 与流程图中值得用真实中间图直观展示：

| 步骤 | 算法与核心实现 | 对应真实可视化产物（以 Scene 1 *Les Lanternes* 为例） |
| :--- | :--- | :--- |
| **A1 · VLM 语义锚点** | VLM 仅看原图输出 `viewpoint_regime`、5 类 Proxy 清单、`vlm_anchor`（`coarse_box`、实体底座/主轴/墙脚/门框锚点）与 4 类拓扑边 `E` | `g_scene_sem.json` + `depth_priors.json` |
| **A2.1 · 生成式线性高亮** | 图像生成模型在原图上以**荧光绿**标出可通行通道、以**荧光洋红**标出路缘边界，天然跨过前景行人与复杂画风纹理 | `01_gen_linear_highlight.jpg` |
| **A2.2 · ORB+RANSAC 差分掩码** | 屏蔽霓虹像素后用 3500 个 ORB 特征 + RANSAC 单应性将生成图对齐回原图（`BG Drift: 9.45, inliers=450`），做像素差分 + HSV 阈值与形态学去噪 | `02_diff_masks.png`（Green Path `14.67%` / Magenta Edge `2.08%`） |
| **A2.3 · 确定性 2D 矢量化** | `Path` 走宽路中点/骨架主干剪枝 B 样条；`Perimeter Edge` 按包围盒面积从小到大优先提取闭合岛并从剩余洋红掩码扣除（防邻接路缘串线）；与 A1 实体/门框/墙脚锚点合并 | `03_geometry_handles.png`（完整 2D 矢量句柄） |
| **A3 · 针孔一致 3D 白模抬升** | 右手针孔相机模型 + `enforce_occlusion_depths()` 强保前后序，将 5 类 Proxy 反投影为 `Cylinder / Pillar / Ribbon / Slab / Portal` 白模并验证重投影误差 `< 0.5 px` | `05_3d_proxy_stage.png`（3D 白模线框与俯瞰图） |

---

## 三、主线 B 核心建模与多轮同步编辑机制（对齐文档 14 第 4–5 节）

### 1. 4 + 1 拓扑完备原语与低维参数向量 $\Theta_k$
- **`Orbit`（4D）**：$\Theta_k = \{r, \theta_0, \theta_1, h_0\}$，硬约束 $r \ge r_{\min} + \delta_{\text{safe}}$，高度恒定；
- **`Spiral`（6D）**：$\Theta_k = \{r_0, r_1, \theta_0, \Delta\theta, h_0, h_1\}$，外层离散枚举旋转方向 $\sigma \in \{\pm 1\}$ 与圈数 $N$；
- **`Follow`（4D）**：$\Theta_k = \{s_0, s_1, d, h\}$，沿 `Guide Path` 3D `Ribbon` 定距定高跟随（贴 `Solid Boundary` 墙板时强制 $d \ge d_{\text{safe}}$）；
- **`Weave`（6D）**：$\Theta_k = \{\ell_{\text{in}}, \ell_{\text{out}}, \delta_{\text{in}}, \delta_{\text{mid}}, \delta_{\text{out}}, h\}$，门框标架下 3 点二次 Bézier，硬约束 $|\delta_{\text{mid}}| \le \frac{1}{2}w_p - \delta_{\text{safe}}$；
- **`+ Transition`（3–6D）**：带 1–2 个中间自由控制点 $Q_{\text{mid}}$ 的三次 B-Spline，按弧长归一化满足 $G^2$ 连续，兼顾绕障与自由空间过渡。

### 2. 首轮（$t=1$）与多轮手柄编辑（$t \ge 2$）的数学闭环
| 轮次 | 2D 目标曲线 $S^{(t)}$ | $E_{\text{sketch}}^{(t)}$ 作用范围 | $E_{\text{preserve}}^{(t)}$ 状态 | 同步结果 |
| :--- | :--- | :--- | :--- | :--- |
| **首轮 ($t = 1$)** | 轻度去抖原始手绘 $\tilde{S}_{\text{raw}}$ | 全部交互段 | 关闭（$\lambda_{\text{pre}} = 0$） | 生成首版 3D 轨迹 $C^{(1)}$ + 2D 重投影 $\hat{B}^{(1)}$ + **自动挂载 2D 交互手柄** |
| **多轮手柄调整 ($t \ge 2$)** | 用户在 2D 手柄上调整后的新曲线 $S^{(t)}$ | 仅被编辑段 $k \in \mathcal{E}_{\text{edit}}$（若直拖 $r/h$ 滑块则该段置 0） | 开启（$\lambda_{\text{pre}} > 0$，锁死未编辑段 $\Theta_k^{(t-1)}$） | `<50 ms` 同步更新 3D 轨迹 $C^{(t)}$ 与 2D 重投影 $\hat{B}^{(t)}$，未动段零漂移 |

---

## 四、后续绘制 SIGGRAPH 论文流程图的直接素材与构图备忘

1. **主线 A 的真实视觉演进素材（已全部存在于 `output-antigravity/1/`）**：
   - `images/1.png`（Clean Scene `I_scene`）
   - → `02_diff_masks.png`（**你刚发的这张绿色 Path + 洋红 Edge 差分掩码图**，直观展示生成式线性视觉代理 + ORB/RANSAC 差分提取！）
   - → `03_geometry_handles.png`（确定性 2D 矢量句柄）
   - → `05_3d_proxy_stage.png` / 亮白底 3D 白模舞台（空白 3D 白模场景）。
2. **主线 B 的视觉演进**：
   - `S_raw` → VLM 分段（`4+1` 彩色段）→ 3D 白模内首轮优化（Before Opt 粗糙/碰撞 → Joint Optimization `min_Θ E(Θ)` → After Opt 光滑 0 穿模 $C^{(1)}$）→ 2D 前实后虚重投影 $\hat{B}^{(1)}$ + **2D 交互手柄** → 粗箭头环形闭环展示「用户拖 2D 手柄 ↔ 3D 轨迹同步更新（零漂移）」。
3. **风格约束**：隐去 `Stage 1/2` 与 `Agent` 框式标签；所有 3D 视图均采用清亮白底风格。
