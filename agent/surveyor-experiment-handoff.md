# Surveyor Agent 端到端实验交接文档（给后端服务器 Agent）

这份交接文档给**部署在容器环境（Mac 侧通过 SSH 端口 `50042` / Host `SSCI-server-cloud-hxy` 连接，已运行 Qwen-VL 8B）的后端服务器 Agent**。目标是在容器内独立搭建并跑通 **`Surveyor Agent`（单图空间拓扑 + 多重几何原型 + Prompted SAM 精准线型提取）** 的端到端实验链路，产出可复现脚本、结构化 $\mathcal{G}_{\text{scene}}$ JSON 以及可视化验收叠图。

> **硬性红线（不要破坏现有服务）**：
> 1. **严禁修改或破坏现有的 `GET /health` 与 `POST /v1/infer` 接口**（包括不改现有默认提示词、不换掉已加载的 Qwen-VL 模型）。
> 2. **不要改 Mac 上的前端页面**。
> 3. 所有新增实验代码、SAM 权重与输出文件放在容器内独立的实验目录（例如 `surveyor_exp/`）下；如需暴露 HTTP 接口供 Mac 联调，仅新增独立路径 `POST /v1/survey`，不影响原有接口。

---

## 零、网络与 SSH 端口转发说明（原公网端口已回收，统一改走 `50042` 隧道）

由于服务器统一管理，原先直接对外暴露的公网 HTTP 端口（`5503`）已被回收，当前仅分配了容器 SSH 端口 **`50042`**（对应 Mac 端 `~/.ssh/config` 中的 `Host SSCI-server-cloud-hxy`）。因此**不需要也不应该再申请公网 HTTP 端口**，改为**容器内本地监听 + Mac 侧 SSH 端口转发（Local Port Forwarding）**：

### 1. 容器内（服务器 Agent 侧）怎么做？
- 现有及新增的 HTTP 服务（含 `GET /health`、`POST /v1/infer`、`POST /v1/survey`）只需在**容器内部监听回环端口 `127.0.0.1:5503`**（如果已在其他容器本地端口运行，如 `8000` 或 `5002`，直接沿用即可，在汇报里注明实际容器内监听端口）。
- 启动后先在容器内自检：
  ```bash
  curl -s http://127.0.0.1:5503/health
  ```

### 2. Mac 本地（用户侧）怎么通过 `50042` 转发连接？
以下 3 种方式任选其一，打通后 Mac 端统一通过 **`http://127.0.0.1:5503`** 访问容器里的全部接口（全程走 SSH 加密隧道）：
- **方式 A · VS Code 内置转发（推荐，零命令）**：用 VS Code Remote-SSH 连接 `SSCI-server-cloud-hxy` 后，打开底部面板 **PORTS（端口）** → 点击 **Forward a Port** → 输入容器内服务端口（如 `5503`），VS Code 会自动将其转发到 Mac 的 `http://127.0.0.1:5503`。
- **方式 B · Mac 终端一条命令转发**：
  ```bash
  # 前台运行（Ctrl+C 断开）
  ssh -N -L 5503:127.0.0.1:5503 SSCI-server-cloud-hxy
  # 或后台静默挂载：
  ssh -fN -L 5503:127.0.0.1:5503 SSCI-server-cloud-hxy
  ```
- **方式 C · 写入 `~/.ssh/config` 自动转发**：在 `Host SSCI-server-cloud-hxy` 配置段下新增一行：
  ```sshconfig
  LocalForward 5503 127.0.0.1:5503
  ```
- **Mac 端验证隧道畅通**：
  ```bash
  curl -s http://127.0.0.1:5503/health
  ```

---

## 一、背景与要打通的完整链路

`Surveyor Agent` 是 **Sketch-Agnostic（与用户笔触无关、每张场景图只跑一次）** 的前置空间理解模块。输入**一张干净的 RGB 原图**，经两步输出完整的空间可供性场景图 $\mathcal{G}_{\text{scene}} = (\mathcal{V}, \mathcal{E})$：

```text
Clean Scene Image (RGB)
  │
  ▼  Step 1 · VLM 语义推理（复用现有 Qwen-VL 8B）→ 生成初始语义场景图 G_scene^sem
     输出：
       1. viewpoint_regime ∈ {eye_level, top_down, elevated_isometric, object_centric}
       2. 6–12 个可交互对象节点 O_i（含对象级归一化 bbox [x1,y1,x2,y2] + 1–2 个本体正点 pos_points）
       3. 节点一对多 geometry_prototypes（Gibson / Lynch 空间几何原型）
       4. 由原型派生的一对多 affordance_slots（对应 6 种运镜原语）+ forbidden_motions
       5. 4 类统一空间拓扑边 E（Connectivity / Containment / Separation / Occlusion）
  │
  ▼  Step 2 · 定向 Prompted SAM + 5 类确定性 2D 几何提取器 → 回填精准线型得完整 G_scene
     1. 用 Step 1 每个节点的 (bbox, pos_points) 调用 SAM / SAM 2 的 Prompt 模式（严禁使用 Everything 模式！）
        → 每个对象直接得到 1 个干净的对象级二值 Mask M_i（最大连通域 + 填平微小内洞）
     2. 按每个节点挂载的 geometry_prototypes 路由调用对应 OpenCV / Shapely 几何提取器，
        并利用拓扑边 E（Occlusion / Adjacency / Separation）消除遮挡、屋顶和树冠干扰
        → 提取精准对齐原图的 2D 几何手柄，回填进 affordance_slots[].geometry_handle
```

---

## 二、Step 1：Qwen-VL 语义推理提示词与输出约束

### 1. 合法词表（严格校验，不得输出词表外枚举值）
- **`viewpoint_regime`**：`eye_level` | `top_down` | `elevated_isometric` | `object_centric`
- **`geometry_prototypes`**（每个节点允许 **1–3 个**，即一对多）：
  - `Isolated Volume`（独立可绕体积，如水果车、中心广场岛）
  - `Landmark`（独立细长垂直地标，如路灯、雕塑）
  - `Perimeter Edge`（清晰可贴合的外圈/弧形边缘，如广场路缘、花坛边）
  - `Path / Corridor`（可沿中轴推进的通道，如纵深街道、林间小路、走廊）
  - `Open Surface`（开阔可通行地面/水面）
  - `Solid Boundary / Facade`（不可穿透实体墙面/建筑立面）
  - `Aperture / Gap`（自带孔洞如拱门/桥洞，或关系型双柱间隙）
- **`edges[].relation`**（统一 4 类视角不变拓扑）：
  - `Connectivity`（邻接与可达连通）
  - `Containment`（包围与内外关系，`source` 在 `target` 内部）
  - `Separation`（两实体间夹出可通行负空间间隙，如双树之间）
  - `Occlusion`（`source` 在视线方向上遮挡 `target`）
- **`affordance_slots[].motion`**（严格对应下游 `Navigator` 的 6 种位置原语）：
  - `Truck` | `Pedestal` | `Dolly` | `Orbit` | `Path Follow` | `Weave`
  - **注意**：`Orbit` 的合法朝向为 `["Aim", "Forward"]`（不要写死为仅 `Aim`）。

### 2. 给 Qwen-VL 的 System Prompt 骨架（可直接用于实验脚本）

```text
You are the Surveyor Agent for a sketch-based 3D camera cinematography system.
Given a single clean scene image (no user sketch), infer a structured semantic scene graph G_scene_sem in strict JSON.

Rules:
1. Identify `viewpoint_regime`: one of ["eye_level", "top_down", "elevated_isometric", "object_centric"].
2. Select ONLY 6 to 12 camera-interactable scene objects at OBJECT-LEVEL granularity (do NOT segment tiny decorative clutter such as individual windows, chimneys, snowflakes, or distant background dots).
3. For each object node O_i, output:
   - `id` ("O1", "O2", ...), `label` (snake_case),
   - `prompt_box`: normalized [x1, y1, x2, y2] in [0, 1] covering the WHOLE object,
   - `prompt_points`: 1 to 2 normalized [x, y] points strictly INSIDE the object body (helpful for thin objects like lamp posts or tree trunks),
   - `geometry_prototypes`: 1 to 3 prototypes from ["Isolated Volume", "Landmark", "Perimeter Edge", "Path / Corridor", "Open Surface", "Solid Boundary / Facade", "Aperture / Gap"] (one object MAY carry multiple prototypes, e.g., a central plaza can be both "Isolated Volume" and "Perimeter Edge"),
   - `affordance_slots`: derive legal camera motions from the prototypes, each with { "motion", "source_prototype", "legal_orientations" }, using ONLY ["Truck", "Pedestal", "Dolly", "Orbit", "Path Follow", "Weave"]. Note: "Orbit" allows ["Aim", "Forward"].
   - `forbidden_motions`: motions physically forbidden for this object (e.g., ["Orbit", "Weave"] for solid building facades).
4. Output `edges` describing universal spatial topology between nodes using ONLY ["Connectivity", "Containment", "Separation", "Occlusion"].
   - Use "Separation" whenever two vertical/solid objects form a traversable camera gap between them (e.g., two tree trunks).
   - Use "Occlusion" whenever source visually occludes target (crucial for recovering occluded edges later).
Return ONLY valid JSON without markdown fences or commentary.
```

> **坐标系注意**：Qwen2.5-VL / Qwen3-VL 原生输出 bbox 有时习惯 `[0, 1000]` 整数尺度，在后处理里请自动兼容检测：若最大值 `> 1.0`，自动除以 `1000.0`（或图像宽高）统一归一化到 `[0, 1]`，再乘以 `(W, H)` 喂给 SAM。

---

## 三、Step 2：Prompted SAM + 五大确定性 2D 线型提取器实现规范

### 1. SAM / SAM 2 定向分割（Prompt Mode）
- 推荐权重：`SAM 2 (sam2.1_hiera_small` 或 `sam2.1_hiera_base_plus)`，若服务器已有 `SAM ViT-H/B` 也可直接使用。
- **调用方式**：对每个节点 $O_i$，将 `box = [x1*W, y1*H, x2*W, y2*H]` + `point_coords = pos_points * [W, H]` (`point_labels = [1, ...]`) 传入 `predictor.predict(..., multimask_output=True)`，取 `scores` 最高的一张 Mask。
- **极简清洗**：只保留面积最大的连通域（对细长树干/路灯如被行人轻微截断，可保留面积占比 > 15% 的前两个连通域），并用 `morphologyEx(MORPH_CLOSE)` 填平微小像素噪洞。

### 2. 按 `geometry_prototype` 路由的 5 个确定性几何提取器（纯 OpenCV / SciPy / Shapely）

对每个节点 $O_i$ 的 Mask $M_i$，遍历它的 `geometry_prototypes` 列表，**逐原型路由提取并回填到对应的 `affordance_slots[].geometry_handle`**（所有输出坐标最后重新归一化到 `[0, 1]`）：

1. **`Isolated Volume` / `Landmark` → `base_pt` + `vertical_axis` + `bounding_ellipse`**
   - `base_pt`：取 $M_i$ 最底部 5% 行像素的水平中位数 `(median_x, y_max)`；
   - `vertical_axis`：对 $M_i$ 像素点做 PCA 取第一主方向，端点为 `base_pt` 与最高点 `top_pt`；
   - `bounding_ellipse`：对主轮廓调用 `cv2.fitEllipse(contour)`，输出 `{center, axes, angle_deg}`。
2. **`Perimeter Edge` → `curb_polyline`（抗前景遮挡！）**
   - **拓扑边辅助**：查找 `edges` 中所有 `relation == "Occlusion"` 且 `target == O_i` 的前景遮挡节点 $O_{\text{occ}}$；
   - 将 $M_i$ 与前景遮挡交界处的凹陷用**凸包（`cv2.convexHull`）或大核形态学闭运算（核大小约为 Mask 短边的 8%–12%）**补平，防止路缘线绕着前景行人/树干拐弯；
   - 提取外轮廓，剔除紧贴图像四边（距边界 `< 3px`）的假裁切点；
   - 用 `cv2.approxPolyDP` 简化 + `scipy.interpolate.splprep` B 样条均匀采样 20–40 个点输出 `curb_polyline`。
3. **`Path / Corridor` → `centerline_spline` + 局部宽度 `widths`**
   - 对 $M_i$ 计算欧氏距离变换 `dist = cv2.distanceTransform(M_i, cv2.DIST_L2, 5)`；
   - 用 `skimage.morphology.medial_axis(M_i)` 提取骨架，构造像素邻接图；
   - 在骨架图上找**「最大内切圆半径端（入口）到最远端点（纵深尽头）」**的加权最短/最长主干路径（Dijkstra，权重偏爱高 `dist` 像素），砍掉全部毛刺分支；
   - 沿主干拟合三次 B 样条并均匀采样 20–30 个点，同时记录每个点对应的归一化半径 `r(t) = dist / min(W, H)`。
4. **`Solid Boundary / Facade` → `baseline_segment` + `safe_normal`（绝不包含屋顶！）**
   - **拓扑边辅助**：查找 `edges` 中与 $O_i$ 存在 `Connectivity` 关系且带 `Open Surface` / `Path / Corridor` / `Perimeter Edge` 原型的地面节点 $M_{\text{ground}}$；
   - 计算接触带：`contact = dilate(M_i, k) & dilate(M_ground, k)`（`k ≈ 0.015 * min(W, H)`），即可直接拿到精准的**贴地墙脚像素点集**！（若无相邻地面节点，则退化为按列取 $M_i$ 每列最底端的下包络线）；
   - 对接触带点集做 RANSAC 直线或 2–3 段折线拟合得 `baseline_segment`，并取指向 $M_{\text{ground}}$ 质心一侧的单位法向量作为 `safe_normal`。
5. **`Aperture / Gap` → `span_segment` + `portal_center`**
   - **情况 A（物体间间隙，由 `edges` 中 `relation == "Separation"` 触发，生成到顶层 `relational_portals`）**：
     - 拿到左右两个实体 Mask $M_a, M_b$，计算它们共同的垂直重叠高度区间 $[y_{\text{top}}, y_{\text{bot}}]$；
     - **防树冠干扰关键规则**：只扫描该高度区间的 **下半段 15%–60% 区域**（避开顶部树枝交错）；
     - 逐行找左物体右边界 $x_L(y)$ 与右物体左边界 $x_R(y)$（满足 $x_R(y) > x_L(y)$），取净空宽度 $x_R(y) - x_L(y)$ 最稳定（中位数或最大净空平滑行）的扫描行 $y^*$，输出 `left_jamb = [x_L, y*]`, `right_jamb = [x_R, y*]`, `portal_center = [(x_L+x_R)/2, y*]`。
   - **情况 B（物体自带孔洞，如拱门/桥洞）**：
     - 先查 `cv2.findContours(..., RETR_CCOMP)` 是否有面积足够的闭合内洞；
     - 若底部开口（U 形拱门无闭合内洞），计算 `defect = convexHullMask(M_i) - M_i`，取最大连通凹槽区域，计算其质心与水平最大跨度作为 `portal_center` 与 `span_segment`。

---

## 四、可选 HTTP 调试接口（供 Mac 侧联调）

如果希望 Mac 端直接远程调用验收，在现有 FastAPI / HTTP 服务上**新增** `POST /v1/survey`（不要动 `/v1/infer`）：
- **请求**：`Content-Type: multipart/form-data`，字段 `image`（原图文件），可选字段 `return_debug_images=true|false`。
- **响应**：`200` + 上述完整 $\mathcal{G}_{\text{scene}}$ JSON（含耗时字段 `timing_ms: { vlm, sam, geom, total }`）。

---

## 五、实验验收要求与交付汇报

请在至少 **4 种不同视角的测试图**（优先包含本项目默认 Demo 图 *Les Lanternes* 街景平视图 + 1 张俯视图 + 1 张斜俯视/鸟瞰图 + 1 张带拱门/走廊的室内图）上跑通整条脚本，并为每张图保存以下产物：

1. `g_scene.json`：完整输出的结构化场景图 JSON；
2. 4 张可视化验收叠图（方便人眼核对对齐精度）：
   - `01_vlm_proposals.png`：VLM 粗框与正点；
   - `02_sam_masks.png`：Prompted SAM 对象级 Mask（附与 SAM Everything 碎片数的对比统计）；
   - `03_geometry_handles.png`：5 类几何提取器挖出的精准线型叠加原图（**绿=路缘/中轴线，黄=主轴/椭圆，青=穿行门框线段，红虚线=墙脚基线**）；
   - `04_topology_graph.png`：节点与 4 色拓扑边叠加原图。

**完成后请只汇报以下 4 项结果**：
1. 实验代码目录路径、运行命令，以及容器内 HTTP 服务的实际监听端口（确认是否已挂载 `POST /v1/survey` 且 `curl http://127.0.0.1:<端口>/health` 返回正常）；
2. 4 张测试图上各阶段的实测耗时（`t_vlm / t_sam / t_geom`）与 Mask 数量统计；
3. 重点失败案例或边界问题（例如 Qwen-VL 8B 的 bbox 偏移情况、某类遮挡下线型提取的失真点）；
4. 4 组可视化叠图的存放路径（或直接返回 `03_geometry_handles.png` 供审阅）。
