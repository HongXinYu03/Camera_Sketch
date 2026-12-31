# `backend/` — Content-Aware Sketch 统一后端服务

将 **Surveyor / Navigator / Director** 所有后端服务与算法统一收口在同一个文件夹下管理，按子模块隔离，方便阅读和持续扩展。

## 目录结构

```text
backend/
├── app.py                  # 统一入口服务 (127.0.0.1:8105)，路由分发至各模块
├── run.sh                  # 一键启动脚本 (./backend/run.sh)
├── surveyor/               # Phase 1 · Surveyor 模块
│   ├── stage_loader.py     # 读取 output-antigravity/{1..5}/g_scene.json 2D+3D Proxy 舞台
│   └── router.py           # GET /surveyor/scenes, GET /surveyor/scene/{id}
├── navigator/              # Phase 2 · Navigator 模块
│   ├── camera.py           # Three.js 原生 Y-up 针孔相机 & 三档深度先验
│   ├── vlm_depth.py        # VLM 对象级深度/尺度先验推理与缓存
│   ├── scene_builder.py    # 5 类解析 3D Proxy (Cylinder/Pillar/Ribbon/Slab/Portal)
│   ├── primitives.py       # 4+1 运镜原语 (Orbit/Spiral/Follow/Weave + Transition)
│   ├── optimizer.py        # 四大类 · 7 项联合能量 TRF 求解器 (含 E_preserve)
│   ├── reproject_viz.py    # 3D→2D 前实后虚遮挡重投影与离线可视化
│   ├── router.py           # POST /navigator/optimize, POST /navigator/vlm_depth
│   ├── run_demo.py         # 离线端到端实验脚本
│   └── test_whitebox.py    # 单元测试
├── director/               # Phase 3 · Director 模块（预留扩展位）
│   └── router.py           # GET /director/status
└── data/
    ├── sketches/           # 前端手绘红线 S_raw 自动存档
    └── outputs/            # 离线实验出图与报告
```

## 快速命令

```bash
# 一键启动统一后端 (默认端口 8105)
./backend/run.sh

# 运行 Navigator 单元测试
experiments/surveyor_eval/.venv/bin/python -m unittest backend.navigator.test_whitebox -v
```
