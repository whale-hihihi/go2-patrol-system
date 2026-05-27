# GO2 无人狗自主巡逻系统

国防科技大学软件工程课程项目。基于 Unitree GO2 EDU 四足机器人，实现自主航点巡逻、实时态势监控、YOLOv8 目标检测告警的 C4ISR Web 控制面板。

## 系统架构

```
┌─────────────┐  HTTP/WS   ┌──────────┐    WS     ┌─────────────┐   WS/DDS   ┌─────────────┐
│  浏览器       │ ←────────→ │  Nginx   │ ←──────→ │ comm_server │ ←────────→ │ GO2 机器狗    │
│  Vue 3 前端  │            │  反向代理  │          │  WS Hub     │            │ DDS Bridge  │
└─────────────┘            └──────────┘          └──────┬──────┘            ├─────────────┤
                                  │                       │                  │ Jetson Orin  │
                                  ↓                       │                  │ YOLOv8 TRT   │
                            ┌──────────┐            ┌─────┴──────┐         │ ~30ms/帧     │
                            │app_server│            │ ai_server  │         └─────────────┘
                            │ FastAPI  │ ←─ gRPC ──→│ gRPC 规则引擎│
                            └──────────┘            └────────────┘
                                  │
                        ┌─────────┼─────────┐
                        ↓         ↓         ↓
                     MySQL 8   MongoDB 6   Redis 7
```

## 项目结构

```
go2-patrol-system/
├── frontend/                 # Vue 3 + Vite + TypeScript + Tailwind CSS v4
│   └── src/
│       ├── views/            # 9 个页面 (仪表盘/地图/巡逻/告警/视频/设置...)
│       ├── stores/           # Pinia (auth/dogs/websocket)
│       ├── composables/      # API 封装 (useApi + 自动 token 刷新)
│       └── components/video/ # LiDAR Canvas + DetectionOverlay 检测框
├── backend/
│   ├── app_server/           # FastAPI 应用服务器 (:8000)
│   │   └── src/
│   │       ├── api/v1/       # 5 个路由模块 (auth/dogs/patrols/threats/settings)
│   │       ├── models/       # 10 个 SQLAlchemy ORM 模型
│   │       ├── schemas/      # Pydantic 请求/响应模型
│   │       ├── core/         # 安全(JWT+Refresh)/数据库/Redis/MongoDB
│   │       └── tests/        # 18 项 pytest 集成测试
│   ├── comm_server/          # WebSocket 通信枢纽 (:8001)
│   │   └── src/
│   │       ├── main.py       # 消息路由 + gRPC 威胁分类 + Redis + MongoDB
│   │       └── grpc_stubs/   # AI server gRPC proto 存根
│   └── ai_server/            # gRPC AI 推理服务 (:50051)
│       └── src/
│           ├── main.py       # 规则引擎 (DB 动态加载 + 60s 刷新)
│           └── protos/       # Protobuf 定义 (3 个 RPC)
├── jetson/                   # Jetson 端推理服务
│   ├── yolo_detector.py      # TensorRT FP16 推理 + WebSocket 发送
│   ├── export_engine.py      # ONNX → TensorRT 引擎导出
│   └── start_detector.sh     # 启动脚本
├── dogside/                  # 狗端软件
│   ├── dds_web_bridge.py     # ROS2 DDS ↔ WebSocket 桥接
│   ├── patrol_executor.py    # 巡逻状态机 (IDLE→EXECUTING→COMPLETED)
│   ├── camera_streamer.py    # GStreamer H.264 → MJPEG HTTP (:8080)
│   ├── mock_detector.py      # 模拟检测器 (无需 Jetson 测试检测流程)
│   ├── nav_ws/               # 导航工作空间
│   └── ros2_ws/              # 步态控制器
├── docker/                   # Docker Compose 部署
│   ├── docker-compose.yml    # MySQL + MongoDB + Redis + 3 后端服务 + Nginx
│   ├── mysql/init.sql        # 11 张表 DDL
│   └── nginx/nginx.conf      # 反向代理 + WebSocket 升级
├── simulation/               # Gazebo 仿真环境
│   ├── cyclonedds_ws/        # CycloneDDS 0.10.x 编译
│   └── go2_nav2_ros2/        # CHAMP + Nav2 仿真
├── docs/
│   ├── GO2_DDS通信调试笔记.md  # DDS 通信调试指南
│   └── GO2_EDU_硬件环境信息.md  # 机器狗硬件规格
├── start_all.sh              # 一键启动脚本 (含健康检查)
└── .env.example              # 环境变量模板
```

## 环境要求

### VM 开发机 (控制端)

| 组件 | 版本 | 安装方式 |
|------|------|----------|
| Ubuntu | 22.04 LTS | VMware 虚拟机，桥接网络 |
| Docker + Compose | 24+ / v2 | `sudo apt install docker.io docker-compose-v2` |
| Python | 3.10+ | 系统自带 |
| Node.js | 20+ | `curl -fsSL https://deb.nodesource.com/setup_20.x \| sudo -E bash - && sudo apt install nodejs` |

**Python 依赖 (后端 3 服务)**:
```bash
pip3 install fastapi uvicorn[standard] sqlalchemy asyncmy pymysql \
  motor redis python-jose[cryptography] passlib[bcrypt] pydantic-settings \
  websockets grpcio grpcio-tools
```

**前端依赖**:
```bash
cd frontend && npm install
```

### Jetson 端 (机器狗内部)

| 组件 | 版本 | 说明 |
|------|------|------|
| Jetson AGX Orin | JetPack 5.0.2 | L4T R35.3.1, Ubuntu 20.04 |
| CUDA | 11.4 | JetPack 自带 |
| TensorRT | 8.5.2.2 | JetPack 自带 |
| Python | 3.8.10 | 系统自带 (注意版本较旧) |
| OpenCV | 4.2.0 | 系统自带 (GStreamer 支持) |

**Jetson Python 依赖 (离线安装)**:
```bash
# Jetson 无外网，需要从有网络的机器下载后 scp 传输
pip3 install --user --no-build-isolation --no-deps pycuda  # 需要 pytools 先装好
pip3 install --user websockets
# pytools 需要 2022.1.14 (兼容 Python 3.8)
```

> **注意**: Jetson 系统时钟可能回退到 1970 年，导致 pip wheel 构建失败。需要 `sudo date -s "YYYY-MM-DD HH:MM:SS"` 修正时间。

### 网络配置

| 设备 | IP 地址 | 说明 |
|------|---------|------|
| VM (控制端) | 192.168.123.200 | 静态 IP，桥接网卡 ens33 |
| Go2 机器狗 | 192.168.123.161 | 主控 MCU |
| Jetson (狗内) | 192.168.123.18 | 可通过 SSH 访问 |

## 快速部署（30 分钟从零到跑）

### Step 1: 克隆项目

```bash
git clone https://gitee.com/jiaxiangcui/go2_sofeware.git
cd go2_sofeware
```

### Step 2: 启动数据库

```bash
cd docker/
cp ../.env.example .env
docker compose up -d mysql mongodb redis
# 等待约 30 秒，MySQL 健康检查通过后自动执行 init.sql 建表
docker compose ps   # 确认 3 个服务 healthy
```

### Step 3: 启动后端

```bash
# 安装 Python 依赖 (见上方"环境要求")
pip3 install fastapi uvicorn[standard] sqlalchemy asyncmy pymysql \
  motor redis python-jose[cryptography] passlib[bcrypt] pydantic-settings \
  websockets grpcio grpcio-tools

# 终端 1: 通信服务器
cd backend/comm_server/
python3 src/main.py
# → Comm server starting on ws://0.0.0.0:8001

# 终端 2: 应用服务器
cd backend/app_server/
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
# → API 文档: http://localhost:8000/docs

# 终端 3: AI 服务器
cd backend/ai_server/
pip3 install pymysql  # 规则引擎需要
python3 src/main.py
# → AI server started on port 50051
```

### Step 4: 启动前端

```bash
cd frontend/
npm install
npm run dev
# → 访问 http://localhost:5173
```

首次登录：输入任意用户名密码注册即可。

### Step 5: 连接真机 + 启动检测 (可选)

**5a. 编译 CycloneDDS（首次）**:
```bash
cd simulation/cyclonedds_ws/
sudo apt install cmake gcc g++ libssl-dev
colcon build --symlink-install
```

**5b. 启动狗端服务**:
```bash
# DDS Bridge + 摄像头
source simulation/cyclonedds_ws/setup_go2.sh
python3 dogside/dds_web_bridge.py --comm-url ws://127.0.0.1:8001 --dog-id go2-001 &
python3 dogside/camera_streamer.py &
```

**5c. 启动 Jetson 检测器**:
```bash
# 在 Jetson 上 (ssh unitree@192.168.123.18, 密码: 123)
# 首次需修正系统时间
sudo date -s "2026-04-25 15:30:00"

# 启动 TensorRT FP16 检测 (~30ms/帧)
cd /tmp/go2_detector
PYTHONUNBUFFERED=1 python3 yolo_detector.py \
  --engine yolov8n.engine \
  --comm-url ws://192.168.123.200:8001 \
  --dog-id go2-001 --fps 5
```

**5d. 测试检测流程 (无 Jetson)**:
```bash
# 模拟检测器，发送随机检测数据到 comm_server
python3 dogside/mock_detector.py --comm-url ws://127.0.0.1:8001 --dog-id go2-001
```

### 一键启动

```bash
./start_all.sh              # 只启动 Web 服务
./start_all.sh --with-dog   # 连接真机 (含 Bridge + 摄像头)
./start_all.sh --with-docker  # 先启动 Docker 数据库
```

---

## 已实现功能

### 后端 API（26+ 端点）

| 模块 | 接口 | 说明 |
|------|------|------|
| 认证 | `POST /auth/login, /register` | JWT + 角色鉴权 (ADMIN/OPERATOR/VIEWER) |
| 认证 | `POST /auth/refresh` | Refresh Token 自动续签 (7天有效期) |
| 认证 | `GET /auth/me, POST /change-password` | 用户信息 + 改密 |
| 设备 | `CRUD /dogs` | 机器狗注册/删除/状态管理 |
| 巡逻 | `CRUD /patrols` | 任务创建/编辑/删除 |
| 巡逻 | `POST /patrols/{id}/deploy, /cancel` | 任务部署到狗端 |
| 告警 | `GET /threats/alerts, /stats` | 告警列表 + 统计 |
| 告警 | `POST /threats/alerts, /{id}/action` | 创建告警 + 确认/消除 |
| 档案 | `GET /threats/archive` | 历史威胁查询 |
| 标记 | `CRUD /threats/marks` | 地图标记 (KEEP_OUT/CAUTION/POI/INCIDENT) |
| 规则 | `CRUD /threats/rules` | 威胁规则引擎配置 |
| 设置 | `GET/PUT /settings/params, /users` | 系统参数 + 用户管理 |

### 实时通信

- **WebSocket Hub**: 狗端遥测 → 浏览器实时推送 (1Hz)
- **消息类型**: telemetry / detection / alert / task_progress / lidar_scan
- **Redis pub/sub**: app_server → comm_server 命令/告警分发
- **MongoDB**: 遥测/检测/任务日志自动持久化

### YOLOv8 目标检测 (Jetson TensorRT)

- **推理引擎**: TensorRT FP16, ~30ms/帧 (约 30 FPS)
- **目标类别**: person(0), car(2), motorcycle(3), bus(5), truck(7), bicycle(1)
- **检测流程**: Jetson 抓帧 → TensorRT 推理 → NMS → WebSocket → comm_server → gRPC 分类 → 浏览器检测框叠加
- **坐标格式**: 归一化 [0,1]，浏览器端自适应视频尺寸
- **告警联动**: CRITICAL/HIGH 检测自动生成告警推送

### AI 服务

- **ClassifyThreat**: 检测标签 → 威胁类型 (INTRUSION/FIRE/OBSTACLE/WILDLIFE)
- **AssessThreatLevel**: 置信度 × 风险系数 → CRITICAL/HIGH/MEDIUM/LOW
- **DetectAnomaly**: 徘徊/异常速度/高速运动检测
- 规则从 MySQL `threat_rules` 表动态加载，60 秒自动刷新
- **gRPC 集成**: comm_server 通过 gRPC 调用 ai_server，不可用时自动回退内联分类

### 前端页面（9 个）

| 页面 | 功能 |
|------|------|
| 登录 | JWT 认证 + Refresh Token 自动续签 |
| 仪表盘 | 六角统计、狗状态卡片、实时告警、任务进度 |
| 地图监控 | MapLibre 实时狗位置 + 巡逻路线 + 威胁标记 + 区域半径 |
| 巡逻管理 | 任务 CRUD + 地图点击添加航点 (左键添加/右键删除) |
| 威胁告警 | 实时告警流 + 威胁档案表格/详情 + 规则管理 |
| 狗控制 | 运动指令(站/停/走) + 步态切换 + 健康面板 + 遥测图 |
| 视频监控 | MJPEG 摄像头流 + YOLOv8 检测框叠加 + LiDAR 点云鸟瞰 |
| 狗列表 | 设备注册/删除 |
| 系统设置 | 参数编辑 + 用户管理 + 网络状态 |

### 狗端软件

- DDS-WebSocket Bridge: 订阅 Go2 话题，双向桥接
- 巡逻执行器: 状态机 + 逐航点导航 + 进度回传
- 摄像头: GStreamer H.264 解码 → MJPEG HTTP
- LiDAR: PointCloud2 降采样 (20:1) → WebSocket
- YOLOv8: TensorRT FP16 推理 → 检测结果 WebSocket 发送
- 模拟检测器: 无 Jetson 时测试完整检测流程

---

## 当前进度

### Phase 0: 环境搭建 ✅ 已完成
- VMware + ROS2 Humble + CycloneDDS 编译
- Go2 连接验证 (DDS/SportClient/摄像头/LiDAR/IMU 全通)
- Gazebo 仿真环境 (CHAMP + Nav2 5 航点巡逻)
- Docker 数据库 + 后端框架 + 前端框架

### Phase 1: 核心导航 + 仪表盘 ✅ 已完成
- 狗端: 步态控制器 + DDS Bridge + 巡逻执行器 + 摄像头流
- 后端: 全部 REST API + WebSocket Hub + Redis + MongoDB
- 前端: 全部 9 个页面 + 实时数据对接
- 测试: 18 项 pytest 集成测试通过

### Phase 2: 视频 + 检测 + AI ✅ 已完成 (实机验证通过)
- ✅ 摄像头 MJPEG 流 + LiDAR 可视化
- ✅ YOLOv8 TensorRT FP16 目标检测 (Jetson Orin, ~30ms/帧)
- ✅ 检测框叠加显示 (DetectionOverlay, 威胁等级颜色编码)
- ✅ AI 规则引擎 (gRPC + DB 动态规则 + 60s 刷新)
- ✅ 告警系统 (创建/确认/消除/推送/存档)
- ✅ 威胁档案前端 (表格/详情/筛选)
- ✅ comm_server → ai_server gRPC 集成 (回退容错)
- ✅ JWT Refresh Token 自动续签
- ✅ 模拟检测器 (无硬件测试)

### Phase 3: 高级功能 🔧 部分完成
- ✅ 配置热更新 (threat_rules DB 变更 60s 自动生效)
- ❌ 分层响应决策
- ❌ 异常支援协调 (多狗)
- ❌ 巡逻日志回放 + 统计报表
- ❌ 威胁趋势图表

---

## 待完成任务

### 优先级 1: 完整巡逻流程验证 (需要连狗)
1. 前端创建 3-4 航点巡逻任务
2. 部署到 go2-001，确认 PatrolExecutor 收到并执行
3. 观察仪表盘实时遥测 + 地图位置更新
4. 验证有人经过时告警生成

### 优先级 2: Phase 3 功能开发
1. 巡逻统计报表 (次数/时长/里程)
2. 威胁趋势图表
3. 日志回放功能
4. Alembic 数据库迁移

### 优先级 3: 工程完善
1. 测试数据库隔离 (当前测试直连生产 DB)
2. MongoDB 遥测数据自动清理策略
3. 密码强度验证

---

## 技术栈

| 层 | 技术 |
|----|------|
| 机器人 | Unitree GO2 EDU + CycloneDDS + ROS 2 Humble |
| 推理 | YOLOv8n + TensorRT 8.5 FP16 (Jetson AGX Orin) |
| 仿真 | Gazebo 11 + CHAMP + Nav2 |
| 后端 | FastAPI + SQLAlchemy 2.0 + asyncmy + Motor |
| 通信 | WebSocket + Redis pub/sub + gRPC |
| AI | gRPC 规则引擎 + YOLOv8 TensorRT 实时检测 |
| 数据库 | MySQL 8 + MongoDB 6 + Redis 7 |
| 前端 | Vue 3 + Vite + TypeScript + Tailwind CSS v4 + MapLibre GL |
| 部署 | Docker Compose + Nginx |

## 故障排查

| 问题 | 解决 |
|------|------|
| `ros2 topic list` 看不到 Go2 | `source simulation/cyclonedds_ws/setup_go2.sh`，检查桥接网卡 |
| Nav2 goal rejected | 仿真确保加 `sim:=true`，所有节点 `use_sim_time=True` |
| 前端无法连接 WebSocket | 检查 comm_server 是否启动，Nginx `/ws` 配置 |
| MySQL 连接拒绝 | `docker compose up -d mysql`，等待 healthy |
| 前端 404 | 在 `frontend/` 目录下执行 `npm run dev` |
| AI server DB 连接失败 | 检查 MySQL 容器是否启动，默认使用 patrol_admin 用户 |
| Jetson pip 构建失败 | 检查系统时间 (`date`)，可能需要 `sudo date -s` 修正 |
| pycuda 安装失败 | 先装 pytools 2022.1.14 (`--no-deps`)，再装 pycuda (`--no-deps`) |
| 检测器无输出 | 使用 `PYTHONUNBUFFERED=1` 启动，或 `tail -f /tmp/detector.log` |
| 摄像头画面无检测框 | 确认 yolo_detector 已启动并连接 comm_server (`go2-001-detector`) |
| 登录后 2 小时掉线 | 已实现 Refresh Token 自动续签，检查 `/auth/refresh` 端点 |
| comm_server gRPC 连接失败 | 确认 ai_server 已启动 (:50051)，不可用时自动回退内联分类 |

## 许可

课程项目，仅供学习交流。
