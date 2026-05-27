# GO2 EDU DDS 通信调试笔记

> 调试日期: 2026-04-23

## 1. Go2 EDU 双处理器架构

```
┌─────────────────────────────────────────────────┐
│  Go2 EDU 狗体内部                                │
│                                                  │
│  ┌──────────────┐    内部以太网    ┌───────────┐ │
│  │ 低层 MCU     │◄──────────────►│ Jetson    │ │
│  │ (主控板)     │   DDS/CycloneDDS │ AGX Xavier│ │
│  │ 192.168.123.161               │ .18       │ │
│  └──────┬───────┘                └─────┬─────┘ │
│         │                               │       │
└─────────┼───────────────────────────────┼───────┘
          │ Wi-Fi/Ethernet 桥接            │
          │                               │
    ┌─────┴─────┐                   ┌─────┴─────┐
    │ VM/外部PC  │                   │ VM/外部PC  │
    │ .200(ens33)│                   │ .200(ens33)│
    └───────────┘                   └───────────┘
```

- **低层 MCU**: 运行 RTOS，通过 DDS 直接发布传感器话题
- **Jetson AGX Xavier**: 运行 Ubuntu 20.04 + ROS Foxy，用户开发环境
- 两者通过内部以太网交换机连接，共享 192.168.123.0/24 子网

## 2. Jetson 上的 CycloneDDS 版本（关键发现）

Jetson 上有 **两个版本的 CycloneDDS**：

| 安装方式 | 版本 | 路径 |
|---------|------|------|
| apt (系统) | **0.7.0** | `/opt/ros/foxy/` (ros-foxy-cyclonedds) |
| 自编译 | **0.10.2** | `/home/unitree/cyclonedds_ws/` |

Go2 低层 MCU 使用的 CycloneDDS 版本可能是 **0.10.x**，因此 Jetson 和 VM 上也需要使用对应版本才能正确发现话题。

### CycloneDDS 配置文件
路径: `/home/unitree/cyclonedds_ws/cyclonedds.xml`
```xml
<?xml version="1.0" encoding="UTF-8" ?>
<CycloneDDS xmlns="https://cdds.io/config">
    <Domain Id="any">
        <General>
            <Interfaces>
                <NetworkInterface name="eth0" priority="default" multicast="default" />
            </Interfaces>
            <AllowMulticast>spdp</AllowMulticast>
        </General>
    </Domain>
</CycloneDDS>
```

### 在 Jetson 上正确列出话题的命令
```bash
source /opt/ros/foxy/setup.bash
source /home/unitree/cyclonedds_ws/install/setup.bash
export ROS_DOMAIN_ID=1
export CYCLONEDDS_URI=file:///home/unitree/cyclonedds_ws/cyclonedds.xml
ros2 topic list
```

## 3. Go2 官方 SDK 桥接节点

### 关键目录
- **Unitree SDK (C++)**: `/unitree/lib/unitree_go2_sdk/`
- **官方 ROS2 工作空间**: `/unitree/module/graph_pid_ws/`
- **CycloneDDS 工作空间**: `/home/unitree/cyclonedds_ws/`

### SDK 桥接二进制
路径: `/unitree/module/graph_pid_ws/install/go2_control_by_sdk/lib/go2_control_by_sdk/send_cmd`

**当前问题**: 运行时报错 `undefined symbol: free_iox_chunk`
- 原因: 缺少 iceoryx 共享库（Jetson 上只有头文件，无 .so 文件）
- `ldd` 显示所有库都能找到，但 `nm -D` 显示 `free_iox_chunk` 是未定义符号
- 该符号来自 iceoryx v2.0.2（IPC 库），需要安装对应的共享库

### 官方建图启动脚本
路径: `/unitree/module/graph_pid_ws/src/QT_Server/shell/mapping.sh`
```bash
#!/bin/bash
cd /unitree/module/graph_pid_ws
source install/setup.bash
{
  ros2 run send_cmd high_rate_state    # 发布里程计/IMU数据
}&
{
  ros2 run go2_control_by_sdk send_cmd # SDK桥接：连接MCU，发布DDS话题
}&
{
  ros2 launch task mapping_qt_test.launch.py  # 启动LIO-SAM建图
}&
```

### 官方导航启动脚本
路径: `/unitree/module/graph_pid_ws/src/QT_Server/shell/nav.sh`
```bash
#!/bin/bash
cd /unitree/module/graph_pid_ws
source install/setup.bash
{
  ros2 launch pid_tracing pid_tracing.launch.py   # PID路径跟踪
}&
{
  ros2 launch graph_process graph_star.launch.py   # 拓扑图导航
}&
```

### 官方 LiDAR 驱动脚本
- 禾赛 XT16: `/unitree/module/graph_pid_ws/src/QT_Server/shell/hesai16_lidar.sh`
- Livox MID360: `/unitree/module/graph_pid_ws/src/QT_Server/shell/mid360_lidar.sh`

## 4. 官方 ROS2 工作空间中的包

路径: `/unitree/module/graph_pid_ws/install/`

| 包名 | 说明 |
|------|------|
| `unitree_go` | 自定义消息类型 (msg) |
| `go2_control_by_sdk` | SDK桥接 (send_cmd) |
| `send_cmd` | 状态发布 (high_rate_state, low_rate_state, send_sport_cmd) |
| `dog_control` | 狗体控制 (dog_control_B1_one) |
| `QT_Server` | Unitree SLAM 导航服务 (UnitreeSlam) |
| `task` | 任务启动文件 (mapping/navigation launch) |
| `occ_grid_mapping` | 2D 栅格地图 |
| `lio_sam_ros2` | LIO-SAM 3D SLAM |
| `graph_process` | 拓扑图导航 |
| `pid_tracing` | PID 路径跟踪 |
| `hesai_lidar` | 禾赛 LiDAR 驱动 |
| `livox_ros_driver2` | Livox LiDAR 驱动 |
| `custom_interface` | 自定义 ROS2 消息接口 |
| `nav2_costmap` | Nav2 代价地图 |

## 5. 已完成的配置修改（VM 端）

### 已添加的静态 TF（修复 pointcloud_to_laserscan 消息丢失）
在 `mapping.launch.py` 和 `navigation.launch.py` 中添加了:
```python
Node(
    package='tf2_ros',
    executable='static_transform_publisher',
    name='lidar_to_base_link',
    arguments=['0.28', '0', '0.08', '0', '0', '0', 'base_link', 'utlidar_lidar'],
),
```

### VM 端启动命令参考
```bash
source /opt/ros/humble/setup.bash
export CYCLONEDDS_URI='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="ens33"/></Interfaces></General></Domain></CycloneDDS>'
export ROS_DOMAIN_ID=1
```

## 6. ✅ 已解决: VM 端 DDS 通信 (2026-04-23)

### 问题根因
CycloneDDS 版本不匹配: Go2 MCU 使用 0.10.x，VM 系统自带 0.7.x

### 解决方案
在 VM 上从源码编译 CycloneDDS 0.10.x + rmw_cyclonedds_cpp:

```bash
# 工作空间: /home/whale/sofeware/go2-patrol-system/simulation/cyclonedds_ws/
cd cyclonedds_ws/src
git clone https://github.com/eclipse-cyclonedds/cyclonedds -b releases/0.10.x
git clone https://github.com/ros2/rmw_cyclonedds -b humble
cd ..
# 第一步: 不 source ROS2，单独编译 cyclonedds
colcon build --packages-select cyclonedds
# 第二步: source ROS2 Humble，编译 rmw
source /opt/ros/humble/setup.bash
source install/setup.bash
colcon build --packages-select rmw_cyclonedds_cpp
# 第三步: 编译 unitree 消息包
colcon build --packages-select unitree_api unitree_go
```

### VM 端连接 Go2 的命令
```bash
# 一键设置脚本: cyclonedds_ws/setup_go2.sh
source /home/whale/sofeware/go2-patrol-system/simulation/cyclonedds_ws/setup_go2.sh
ros2 topic list
```

### 验证结果
- `/utlidar/cloud` (sensor_msgs/msg/PointCloud2) — **15 Hz** ✅
- `/sportmodestate` — **495 Hz** ✅
- `/utlidar/imu` — 数据流正常 ✅
- `/lowstate`, `/odom` — 正常 ✅
- `/api/sport/request`, `/api/sport/response` — 运动控制 API ✅
- `/audiohub/player/state` — 音频状态 ✅
- `/api/vui/request`, `/api/vui/response` — 语音接口 ✅

### 关键参数
- CycloneDDS 编译版本: **0.10.5** (releases/0.10.x 分支最新)
- 网络接口: **ens33** (192.168.123.200)
- ROS_DOMAIN_ID: **0** (Go2 默认域)

## 7. 仍存在的问题

### Jetson 上 SDK 桥接无法运行
- `send_cmd` 二进制报 `undefined symbol: free_iox_chunk`
- 解决方案: 使用 Python SDK (unitree_sdk2_python) 或编译 autonomy_stack_go2 替代

## 8. 推荐的下一步操作

1. **SLAM 建图**: 使用 VM 通过 DDS 直接接收 LiDAR/IMU 数据，运行 SLAM 建图
2. **编译 autonomy_stack_go2**: 在 VM 上编译 CMU 的自主导航栈，使用 Point-LIO SLAM
3. **Gazebo 仿真**: 克隆 go2_nav2_ros2 搭建仿真环境，测试 Nav2 配置
4. **运动控制测试**: 通过 `/api/sport/request` 发送 Move 命令验证控制
