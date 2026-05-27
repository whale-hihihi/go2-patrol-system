# GO2 无人狗自主巡逻系统 — 项目状态报告

> 最后更新：2026-04-26
> 项目定位：国防科技大学软件工程课程项目

---

## 一、这个项目是做什么的？

简单来说，我们做了一套**网页控制面板**，用来远程操控 Unitree GO2 四足机器狗执行自主巡逻任务。

想象一下这个场景：你坐在电脑前，打开浏览器，就能看到狗的实时位置、摄像头画面、周围环境的激光雷达扫描结果。你在地图上点几个点规划好巡逻路线，点击"执行"，狗就会自己走过去巡逻。如果途中摄像头识别到人或障碍物，系统会自动弹窗告警。

整个系统由四部分组成：

```
┌─────────────┐     ┌──────────────────────┐     ┌─────────────┐
│   你的浏览器   │ ←→ │  服务器（运行在虚拟机上） │ ←→ │  GO2 机器狗   │
│  （前端网页）   │     │  （3 个后端服务 + 数据库） │     │ （+ Jetson） │
└─────────────┘     └──────────────────────┘     └─────────────┘
```

---

## 二、系统架构（通俗版）

系统分为 **前端**、**后端**、**狗端** 三个层面，加上 **数据库** 做数据持久化。

### 2.1 前端（浏览器里看到的界面）

用 Vue 3 + TypeScript 写的单页应用，一共 9 个页面：

| 页面 | 路径 | 功能 | 完成状态 |
|------|------|------|----------|
| 登录页 | `/login` | 用户名密码登录 | ✅ 完成 |
| 仪表盘 | `/` | 总览：狗状态卡片、告警摘要、任务进度 | ✅ 完成 |
| 三维地图 | `/map` | Three.js 3D 坐标系，点击添加巡逻航点，狗标记实时移动 | ✅ 完成 |
| 巡逻管理 | `/patrols` | 任务增删改查、部署、取消，含 3D 地图编辑器 | ✅ 完成 |
| 威胁告警 | `/threats` | 实时告警列表 + 历史威胁档案，支持确认/忽略操作 | ✅ 完成 |
| 狗列表 | `/dogs` | 所有狗的列表 | ✅ 完成 |
| 狗控制 | `/dogs/:id` | 单只狗详情：遥控指令、健康数据、遥测图表 | ✅ 完成 |
| 视频监控 | `/video` | MJPEG 摄像头流 + 检测框叠加 + LiDAR 点云鸟瞰图 | ✅ 完成 |
| 系统设置 | `/settings` | 系统参数、用户管理、网络状态 | ✅ 完成 |

**关键组件：**

- **GridScene3D.vue** — Three.js 三维坐标系地图（替代了传统地图 API），支持：
  - 2m 间距网格 + 红色 X 轴 / 绿色 Y 轴 + 刻度标注
  - 左键点击添加航点，右键删除
  - 狗标记（圆柱体 + 方向锥体 + 光晕环 + 名字标签）
  - 巡逻执行动画（60fps 流畅移动）
  - 鼠标旋转 / 缩放 / 平移（OrbitControls）

- **DetectionOverlay.vue** — 检测框叠加层：
  - 归一化坐标自适应视频尺寸
  - 按威胁等级颜色编码（红/橙/黄/蓝）
  - 显示目标类别 + 置信度

- **LiDARCanvas.vue** — LiDAR 点云鸟瞰图：
  - Canvas 2D 俯视渲染
  - 距离插值着色（近绿远红）
  - 同心距离圈 + 十字准星

### 2.2 后端（3 个独立服务）

后端拆成 3 个独立进程，各司其职：

#### app_server（FastAPI，端口 8000）

REST API 服务，提供 36 个接口，覆盖 5 大模块：

| 模块 | 接口数 | 功能 |
|------|--------|------|
| 认证 | 5 | 登录、注册、刷新 Token、获取当前用户、修改密码 |
| 设备管理 | 5 | 狗的增删改查 |
| 巡逻任务 | 7 | 任务增删改查 + 部署 + 取消 |
| 威胁告警 | 15 | 告警生命周期（创建→确认→解决）+ 威胁档案 + 地图标记 + 规则引擎 |
| 系统设置 | 4 | 参数配置 + 用户管理 |

**认证方案**：JWT 双 Token（Access 2 小时 + Refresh 7 天），前端 401 时自动刷新。

**数据库交互**：SQLAlchemy 2.0 异步 ORM，连接 MySQL 8。

#### comm_server（WebSocket 枢纽，端口 8001）

这是整个系统的**通信中枢**，纯 WebSocket 异步服务器。所有实时数据都经过它中转。

```
机器狗 ──WebSocket──→ comm_server ──WebSocket──→ 浏览器
                        ↓
                    ai_server (gRPC 威胁分类)
                        ↓
                    Redis / MongoDB / MySQL
```

**支持 7 种消息类型：**

| 消息类型 | 方向 | 用途 |
|----------|------|------|
| `telemetry` | 狗→浏览器 | 遥测数据（位置、速度、电池、姿态） |
| `detection` | 狗→浏览器 | 目标检测结果（检测框 + 类别 + 置信度） |
| `task_progress` | 狗→浏览器 | 任务执行进度 |
| `alert` | 服务器→浏览器 | 威胁告警通知 |
| `lidar_scan` | 狗→浏览器 | 激光雷达点云数据 |
| `task_deploy` | 浏览器→狗 | 下发巡逻任务 |
| `command` | 浏览器→狗 | 遥控指令（站立、停止、行走等） |

**智能处理：**
- 检测消息经过 AI 服务分类（INTRUSION/FIRE/OBSTACLE/WILDLIFE）
- CRITICAL/HIGH 等级的检测自动生成告警推送
- AI 服务不可用时自动降级为内联规则分类
- Redis 缓存遥测数据（60 秒 TTL），新浏览器连接时立即获取最新状态
- MongoDB 持久化遥测和检测记录

#### ai_server（gRPC 规则引擎，端口 50051）

AI 威胁评估服务，提供 3 个 RPC：

| RPC | 功能 | 说明 |
|-----|------|------|
| `ClassifyThreat` | 威胁分类 | 将检测到的目标分为入侵/火灾/障碍物/野生动物 |
| `AssessThreatLevel` | 威胁评级 | 根据置信度 × 风险系数评定 CRITICAL/HIGH/MEDIUM/LOW |
| `DetectAnomaly` | 异常检测 | 检测滞留、异常移动、持续高速（基于统计阈值） |

**注意**：这是规则引擎，不是深度学习模型。规则从 MySQL `threat_rules` 表加载，每 60 秒自动刷新（支持热更新）。

### 2.3 狗端（运行在机器狗 / 虚拟机上）

#### 已实现的脚本：

| 脚本 | 功能 | 完成状态 |
|------|------|----------|
| `camera_streamer.py` | 从 UDP 组播抓帧 → MJPEG HTTP 流（:8080） | ✅ 实机验证通过 |
| `dds_web_bridge.py` | ROS2 DDS → WebSocket 桥接（遥测/LiDAR） | ✅ 实机验证通过 |
| `mock_detector.py` | 模拟检测器（无 Jetson 时测试用） | ✅ 完成 |
| `patrol_executor.py` | 巡逻执行器（状态机 + 航点遍历） | ⚠️ 部分完成（见下文） |

#### ROS2 自定义消息包：

定义了 `go2_patrol_msgs` 包，包含 7 种消息/服务/动作类型（Detection2D、Waypoint、TelemetryReport 等），以及 `go2_locomotion` 步态控制包。

#### Jetson 推理（在狗载 Jetson AGX Orin 上运行）：

| 组件 | 说明 |
|------|------|
| `jetson/yolo_detector.py` | TensorRT FP16 推理，~30ms/帧，实际以 5 FPS 发送 |
| `jetson/export_engine.py` | ONNX → TensorRT 引擎导出脚本 |

**已实机验证**：Jetson 上推理 → WebSocket 发送检测结果 → comm_server 分类 → 浏览器实时显示检测框。

### 2.4 数据库

三个数据库各司其职：

| 数据库 | 用途 | 表/集合 |
|--------|------|---------|
| **MySQL 8** | 关系数据（用户、设备、任务、告警、规则） | 10 张表 |
| **MongoDB 6** | 时序数据（遥测记录、检测记录） | telemetry_records, detection_records 等 |
| **Redis 7** | 缓存 + 跨服务通信 | 遥测缓存（60s TTL）、告警列表、Pub/Sub |

### 2.5 部署

**Docker Compose** 一键部署 7 个容器：

| 服务 | 镜像 | 端口 |
|------|------|------|
| MySQL | `mysql:8.0` | 3306 |
| MongoDB | `mongo:6` | 27017 |
| Redis | `redis:7-alpine` | 6379 |
| app_server | 自定义 Python | 8000 |
| comm_server | 自定义 Python | 8001 |
| ai_server | 自定义 Python | 50051 |
| Nginx | `nginx:alpine` | 80 |

Nginx 做反向代理：`/` → 前端静态文件，`/api/` → app_server，`/ws` → comm_server。

**一键启动脚本** `start_all.sh` 支持三种模式：
- `./start_all.sh` — 启动 Web 服务（前端 + 3 个后端）
- `./start_all.sh --with-docker` — 先启动 Docker 数据库再启动服务
- `./start_all.sh --with-dog` — 额外启动摄像头流 + DDS 桥接（连接真机）

---

## 三、数据是怎么流动的？

### 3.1 遥测流（狗的位置、电池、速度 → 浏览器）

```
GO2 传感器 → ROS2 话题（/lowcmd, /odom 等）
           → CycloneDDS 传输
           → dds_web_bridge（1Hz 采样）
           → WebSocket 连接
           → comm_server
           → 浏览器 WebSocket 接收
           → Pinia Store 更新
           → Vue 响应式 UI 刷新（仪表盘、地图标记）
```

### 3.2 检测流（摄像头 → AI 检测 → 浏览器告警）

```
GO2 摄像头 → UDP 组播 H.264 流 (230.1.1.1:1720)
           → Jetson GStreamer 解码
           → TensorRT FP16 推理 (~30ms/帧)
           → WebSocket 发送检测结果
           → comm_server 收到后调用 ai_server gRPC 分类
           → 自动评定威胁类型和等级
           → CRITICAL/HIGH → 自动生成告警
           → 浏览器实时显示：
              - 检测框叠加（DetectionOverlay）
              - 告警通知（alert 消息）
              - 威胁列表更新（ThreatsView）
```

### 3.3 指令流（浏览器 → 狗）

```
浏览器点击"执行巡逻" → WebSocket task_deploy 消息
                    → comm_server 转发
                    → dds_web_bridge 收到
                    → ROS2 Publisher 发布运动指令
                    → GO2 执行运动
```

---

## 四、已完成功能清单

### 前端（100% 完成）

- [x] 9 个页面全部实现
- [x] JWT 认证 + 自动刷新（401 时无感续签）
- [x] WebSocket 实时通信（7 种消息类型）
- [x] Three.js 三维坐标系地图（旋转/缩放/点击交互）
- [x] 巡逻路线规划（点击添加航点、右键删除、执行动画）
- [x] MJPEG 摄像头流显示
- [x] 检测框叠加（颜色编码、自适应尺寸）
- [x] LiDAR 点云鸟瞰图（距离着色、同心圈）
- [x] 告警管理（实时告警 + 历史档案 + 确认/忽略操作）
- [x] 系统设置（参数配置 + 用户管理）
- [x] 深色 C4ISR 军事指挥风格 UI

### 后端（100% 完成）

- [x] 36 个 REST API 端点
- [x] WebSocket 通信枢纽（狗端 + 浏览器双连接池）
- [x] gRPC 威胁规则引擎（分类 + 评级 + 异常检测）
- [x] Redis 缓存 + Pub/Sub 跨服务通信
- [x] MySQL 关系数据持久化
- [x] MongoDB 时序数据持久化
- [x] JWT 双 Token 认证
- [x] RBAC 三角色权限（ADMIN/OPERATOR/VIEWER）

### 狗端（实机验证通过）

- [x] DDS-WebSocket 桥接（遥测/LiDAR）
- [x] 摄像头 MJPEG 流
- [x] Jetson TensorRT YOLOv8 推理（~30ms/帧）
- [x] 模拟检测器（无 Jetson 时测试）

### 基础设施

- [x] Docker Compose 一键部署（7 个服务）
- [x] Nginx 反向代理
- [x] MySQL 初始化脚本（10 张表）
- [x] MongoDB 初始化脚本（索引）
- [x] 一键启动脚本（3 种模式）
- [x] 环境变量模板（.env.example）

---

## 五、未完成 / 待改进项

### 5.1 功能性缺陷

| 项目 | 问题 | 优先级 | 说明 |
|------|------|--------|------|
| **真机巡逻导航** | `patrol_executor.py` 的直接导航模式是简化版：只发送 3 秒前进速度，没有位置反馈闭环 | 高 | 目前狗接到巡逻指令后会动，但不是精确导航到目标点。Nav2 模拟模式是完整的，但真机模式需要对接 GO2 的定位系统 |
| **AI 服务** | 规则引擎而非 ML 模型 | 低 | 当前规则引擎已能满足分类需求，DetectAnomaly 是基于统计阈值而非深度学习 |
| **遥测图表** | DogDetailView 的速度图表加了人工抖动 | 低 | 图表数据源是真实速度值 + 每秒随机抖动，不是真正的时间序列历史数据 |
| **网络状态** | SettingsView 的网络状态是静态展示 | 低 | MySQL/MongoDB/Redis 等状态是写死的 "在线"，没有实际探测 |

### 5.2 工程化改进

| 项目 | 问题 | 优先级 | 说明 |
|------|------|--------|------|
| **数据库迁移** | 没有 Alembic 迁移工具 | 中 | 表结构变更靠手动修改 init.sql，已有 alembic 目录但未配置 |
| **遥测数据清理** | MongoDB 遥测数据无限增长 | 中 | 1Hz/dog 采样，无 TTL 索引，长期运行会撑爆磁盘 |
| **测试隔离** | 集成测试直连生产数据库 | 低 | 应使用独立测试数据库，避免测试污染生产数据 |
| **配置外部化** | 部分 IP 地址硬编码在前端 | 低 | 如摄像头流地址、WebSocket 地址，应从环境变量注入 |

### 5.3 功能扩展方向

| 方向 | 说明 |
|------|------|
| 多狗协同巡逻 | 目前只测试过单狗，架构上已支持多狗（连接池是 Map<dog_id, ws>） |
| SLAM 建图 | `dogside/nav_ws/` 已有 Nav2 + SLAM Toolbox 配置，但未与 Web 系统集成 |
| MuJoCo 仿真 | `simulation/mujoco/` 目录存在但未开发 |
| Gazebo 仿真 | `simulation/gazebo/` 目录存在但未开发 |
| 真机巡逻完整验证 | Nav2 导航模式已在仿真中验证，真机直接导航需要闭环 |

---

## 六、项目规模

| 指标 | 数值 |
|------|------|
| 前端代码 | Vue 3 + TypeScript，9 个页面 + 3 个组件 + 3 个 Store |
| 后端代码 | 3 个 Python 服务，36 个 API + gRPC + WebSocket |
| 狗端代码 | 4 个 Python 脚本 + 2 个 ROS2 包 + Jetson 推理脚本 |
| 数据库 | MySQL 10 张表 + MongoDB 时序集合 + Redis 缓存 |
| Docker | 7 个容器服务 |
| 依赖中间件 | CycloneDDS 0.10.x + ROS 2 Humble + TensorRT 8.5 |

---

## 七、快速启动指南

### 纯 Web 模式（不需要机器狗）

```bash
# 1. 启动数据库
cd ~/sofeware/go2-patrol-system/docker
docker compose up -d

# 2. 等待 MySQL 就绪（约 30 秒）
docker compose ps  # 确认 3 个数据库服务 healthy

# 3. 启动后端（3 个终端，或用 start_all.sh）
cd ~/sofeware/go2-patrol-system
python3 backend/comm_server/src/main.py &
python3 -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --app-dir backend/app_server &
python3 backend/ai_server/src/main.py &

# 4. 启动前端
cd frontend && npm install && npm run dev

# 5. 访问 http://localhost:5173，用 admin/admin123 登录
```

### 连接真机模式

```bash
# 在虚拟机上
./start_all.sh --with-docker --with-dog

# 在 Jetson 上（SSH: unitree@192.168.123.18，密码 123）
sudo date -s "2026-04-26 12:00:00"  # 修正时钟
cd /tmp/go2_detector
python3 yolo_detector.py --engine yolov8n.engine \
  --comm-url ws://192.168.123.200:8001 --dog-id go2-001 --fps 5
```

---

## 八、关键文件索引

需要看某个功能的代码，直接去这些文件：

| 想看什么 | 文件路径 |
|----------|----------|
| 前端路由 | `frontend/src/router/index.ts` |
| 前端认证逻辑 | `frontend/src/stores/auth.ts` |
| 前端 WebSocket | `frontend/src/stores/websocket.ts` |
| 三维地图 | `frontend/src/components/map/GridScene3D.vue` |
| 地图巡逻页面 | `frontend/src/views/MapView.vue` |
| 视频监控 | `frontend/src/views/VideoView.vue` |
| 检测框叠加 | `frontend/src/components/video/DetectionOverlay.vue` |
| LiDAR 点云 | `frontend/src/components/video/LiDARCanvas.vue` |
| 后端 API 路由 | `backend/app_server/src/api/v1/` |
| 后端认证 | `backend/app_server/src/core/security.py` |
| WebSocket 枢纽 | `backend/comm_server/src/main.py` |
| AI 规则引擎 | `backend/ai_server/src/main.py` |
| DDS 桥接 | `dogside/dds_web_bridge.py` |
| 摄像头流 | `dogside/camera_streamer.py` |
| 巡逻执行器 | `dogside/patrol_executor.py` |
| Jetson 推理 | `jetson/yolo_detector.py` |
| 数据库建表 | `docker/mysql/init.sql` |
| Docker 编排 | `docker/docker-compose.yml` |
| Nginx 配置 | `docker/nginx/nginx.conf` |
| 一键启动 | `start_all.sh` |
