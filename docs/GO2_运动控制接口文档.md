# GO2 运动控制接口文档

> 基于 Unitree 官方 SDK2（`unitree_sdk2`）和 ROS2 封装（`unitree_ros2`）整理
> 官方仓库：https://github.com/unitreerobotics/unitree_sdk2
> 官方仓库：https://github.com/unitreerobotics/unitree_ros2

---

## 一、两种控制模式

GO2 支持两种完全不同的控制方式：

| | 高层控制（Sport Mode） | 低层控制（Low Level） |
|---|---|---|
| **用途** | 速度/步态/姿态指令 | 单个电机的力矩/位置/速度 |
| **通信** | Request/Response RPC over DDS | 持续 publish/subscribe |
| **DDS 话题** | `rt/api/sport/request` → `rt/api/sport/response` | `rt/lowcmd` → `rt/lowstate` |
| **ROS2 话题** | `/api/sport/request` → `/api/sport/response` | `/lowcmd` → `/lowstate` |
| **平衡** | 机器人固件自动处理 | 需要自己写平衡控制器 |
| **安全** | 内置自平衡、障碍避障 | 无安全保护，指令错误会摔倒 |
| **前提** | 默认模式 | **必须先调用 `ReleaseMode()`** |

**本项目使用的是高层控制（Sport Mode）**，通过 `/api/sport/request` 话题发送 `unitree_api/msg/Request` 消息。

---

## 二、Sport Mode API — 请求消息格式

### 2.1 Request 消息结构

```
unitree_api/msg/Request:
  header:
    identity:
      id:        int64   # 请求 ID（可随意递增）
      api_id:    int64   # ★ 命令类型，决定执行什么动作
    lease:                # 租约信息（通常不填）
    policy:               # 策略（通常不填）
  parameter:     string   # ★ JSON 格式参数（部分命令需要）
  binary:        uint8[]  # 二进制数据（通常不填）
```

### 2.2 api_id 就是命令选择器

`api_id` 决定了机器人执行什么动作。例如：
- `api_id = 1001` → 执行 Damp（阻尼模式，趴下）
- `api_id = 1008` → 执行 Move（速度控制，需要在 parameter 里传速度值）

### 2.3 parameter 是 JSON 字符串

部分命令需要在 `parameter` 字段传 JSON 参数：

```python
# Move 命令示例
req.header.identity.api_id = 1008
req.parameter = '{"x": 0.3, "y": 0.0, "z": 0.0}'
# x = 前进速度 (m/s)，正值前进
# y = 横移速度 (m/s)，正值左移
# z = 偏航角速度 (rad/s)，正值左转
```

---

## 三、完整 API ID 对照表

来源：`unitree_sdk2/include/unitree/robot/go2/sport/sport_api.hpp`

### 3.1 基础状态命令（无参数）

| api_id | 常量名 | 功能 | 说明 |
|--------|--------|------|------|
| **1001** | `DAMP` | 阻尼模式 | 关节放松，狗趴下。**安全状态** |
| **1002** | `BALANCESTAND` | 平衡站立 | 站立并主动平衡，可做姿态微调 |
| **1003** | `STOPMOVE` | 停止运动 | 立即停止当前运动 |
| **1004** | `STANDUP` | 站起 | 从趴下状态站起 |
| **1005** | `STANDDOWN` | 趴下 | 从站立状态趴下 |
| **1006** | `RECOVERYSTAND` | 恢复站立 | 从任意姿态恢复站立（摔倒后也能站起来） |
| **1009** | `SIT` | 坐下 | 坐姿 |
| **1010** | `RISESIT` | 从坐姿站起 | — |

### 3.2 带参数的运动命令

| api_id | 常量名 | 参数格式 | 说明 |
|--------|--------|----------|------|
| **1007** | `EULER` | `{"x": roll, "y": pitch, "z": yaw}` | 身体姿态角（弧度） |
| **1008** | `MOVE` | `{"x": vx, "y": vy, "z": vyaw}` | **速度控制**（核心命令） |
| **1015** | `SPEEDLEVEL` | `{"data": level}` | 速度等级 1-5 |

### 3.3 步态切换命令（无参数）

| api_id | 常量名 | 功能 |
|--------|--------|------|
| **1061** | `STATICWALK` | 静态行走（慢速，稳定） |
| **1062** | `TROTRUN` | 对角小跑（中速，常用） |
| **1063** | `ECONOMICGAIT` | 经济步态（省电） |

### 3.4 速度参数单位

```
vx   (x 轴)  → 前进/后退    单位: m/s    范围建议: -1.0 ~ 1.0
vy   (y 轴)  → 左移/右移    单位: m/s    范围建议: -0.5 ~ 0.5
vyaw (z 轴)  → 左转/右转    单位: rad/s  范围建议: -1.0 ~ 1.0
```

---

## 四、关键：Move 命令必须持续发送

这是最容易被忽视的要点。GO2 的 Move 命令**不是发一次就走**，而是要求在控制循环中持续发送。

### 4.1 官方 SDK2 示例

```cpp
// 来自 example/go2/go2_sport_client.cpp
float dt = 0.005;  // 5ms = 200Hz

// 在 200Hz 循环线程中持续调用
void RobotControl() {
    sport_client.Move(0.3, 0.0, 0.3);  // 每帧都发
}

// 创建循环线程
auto threadPtr = CreateRecurrentThread(dt * 1000000, 
    std::bind(&Custom::RobotControl, &custom));
```

### 4.2 为什么必须持续发送

GO2 固件内部有**命令超时看门狗**：
- 收到 Move 命令 → 开始执行运动
- 如果在 ~100ms 内没有收到新的 Move 命令 → 认为控制端断开 → **自动减速停止**
- 这是一种安全机制：如果控制程序崩溃，狗不会一直跑

### 4.3 正确做法

| 方式 | 频率 | 说明 |
|------|------|------|
| SDK2 循环线程 | 200Hz | 官方推荐 |
| ROS2 定时器 | 50-100Hz | 可接受 |
| 本项目方案 | 50Hz | 平衡性能和控制精度 |

---

## 五、DDS/ROS2 话题完整列表

### 5.1 状态输出（机器人 → PC）

| DDS 话题 | ROS2 话题 | 消息类型 | 频率 | 内容 |
|----------|-----------|----------|------|------|
| `rt/sportmodestate` | `/sportmodestate` | `SportModeState` | ~500Hz | 运动模式、步态、速度、位置、足力、IMU |
| `rt/lowstate` | `/lowstate` | `LowState` | ~500Hz | 电池、IMU、关节状态、电机状态 |
| `rt/utlidar/cloud` | `/utlidar/cloud` | `PointCloud2` | ~10Hz | LiDAR 点云 |
| `rt/wirelesscontroller` | `/wirelesscontroller` | `WirelessController` | — | 遥控器状态 |

### 5.2 控制输入（PC → 机器人）

| DDS 话题 | ROS2 话题 | 消息类型 | 用途 |
|----------|-----------|----------|------|
| `rt/api/sport/request` | `/api/sport/request` | `unitree_api/msg/Request` | **Sport Mode 指令** |
| `rt/api/sport/response` | `/api/sport/response` | `unitree_api/msg/Response` | 指令响应 |
| `rt/lowcmd` | `/lowcmd` | `LowCmd` | 低层电机控制（需先 ReleaseMode） |

### 5.3 SportModeState 消息关键字段

```
uint8 mode           # 0:idle, 1:balanceStand, 2:pose, 3:locomotion, 7:damping
uint8 gait_type      # 0:idle, 1:trot, 2:run, 3:climb stair, 9:adjust
float32[3] velocity  # [vx, vy, vz]
float32[3] position  # [x, y, z]（相对位置，非 GPS）
float32 yaw_speed
float32 body_height
float32[4] range_obstacle  # 四向障碍物距离
int16[4] foot_force        # 四足足底力传感器
IMUState imu_state         # RPY、温度
```

---

## 六、CycloneDDS 网络配置

GO2 使用 CycloneDDS 0.10.x 作为 DDS 中间件，必须正确配置才能通信。

### 6.1 环境变量

```bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export ROS_DOMAIN_ID=0
export CYCLONEDDS_URI='<CycloneDDS><Domain><General><Interfaces>
    <NetworkInterface name="ens33" priority="default" multicast="default" />
</Interfaces></General></Domain></CycloneDDS>'
```

- `name="ens33"` → 必须是连接 GO2 的网卡名（用 `ip addr` 查看）
- 如果网卡名不对：能收到状态（组播）但发不出指令（单播走错网卡）

### 6.2 网络拓扑

```
VM (192.168.123.200, ens33) ←──以太网──→ GO2 主控 (192.168.123.161)
                                              │
                                         内部连接
                                              │
                                         Jetson AGX Orin (192.168.123.18)
```

---

## 七、常见问题

### Q1: 为什么 Stand/Stop 有效但 Move 无效？

**A:** Move 命令（api_id=1008）必须在 ~50Hz 以上持续发送。发一次狗会短暂移动然后自动停止（固件看门狗）。Stand/Stop 是状态切换命令，发一次即可生效。

### Q2: 为什么所有命令都没反应？

**A:** 检查以下几点：
1. CycloneDDS 网卡名是否正确（`CYCLONEDDS_URI` 中的 `name`）
2. `RMW_IMPLEMENTATION` 是否设为 `rmw_cyclonedds_cpp`
3. 能否 ping 通 GO2：`ping 192.168.123.161`
4. 是否在运行 ROS2 节点前 source 了 CycloneDDS 环境

### Q3: 低层控制命令为什么不生效？

**A:** 低层控制需要先用 `MotionSwitcherClient::ReleaseMode()` 关闭 Sport Mode。否则 Sport Mode 服务会覆盖你的电机指令。同时 LowCmd 消息必须计算正确的 CRC32 校验和。

### Q4: 速度参数的安全范围？

**A:**
- 前进/后退：建议不超过 0.5 m/s（室内）
- 横移：建议不超过 0.3 m/s
- 旋转：建议不超过 0.5 rad/s
- 可以用 SPEEDLEVEL(1015) 命令限制最高速度等级

---

## 八、代码示例

### 8.1 ROS2 Python — 站起然后前进

```python
import rclpy
from rclpy.node import Node
from unitree_api.msg import Request
import json, threading

class Go2Controller(Node):
    def __init__(self):
        super().__init__('go2_controller')
        self.pub = self.create_publisher(Request, '/api/sport/request', 10)

    def send_sport(self, api_id, param=""):
        req = Request()
        req.header.identity.api_id = api_id
        if param:
            req.parameter = param
        self.pub.publish(req)

    def stand_up(self):
        self.send_sport(1006)  # RECOVERYSTAND

    def move(self, vx, vy, vyaw):
        self.send_sport(1008, json.dumps({"x": vx, "y": vy, "z": vyaw}))

    def stop(self):
        self.send_sport(1003)  # STOPMOVE

# 使用
rclpy.init()
node = Go2Controller()
node.stand_up()
import time; time.sleep(2)  # 等待站起

# 持续发送速度命令（50Hz）
def move_loop():
    while running:
        node.move(0.3, 0, 0)
        time.sleep(0.02)

t = threading.Thread(target=move_loop, daemon=True)
t.start()
# ... 需要停止时设 running=False
node.stop()
```

### 8.2 SDK2 C++ — 完整运动控制流程

```cpp
#include <unitree/robot/go2/sport/sport_client.hpp>

int main() {
    // 1. 初始化通信
    unitree::robot::ChannelFactory::Instance()->Init(0, "eth0");

    // 2. 创建 SportClient
    unitree::robot::go2::SportClient sport_client;
    sport_client.SetTimeout(10.0f);
    sport_client.Init();

    // 3. 站起（一次性命令）
    sport_client.RecoveryStand();
    sleep(2);

    // 4. 持续运动（200Hz 循环）
    float dt = 0.005;  // 5ms
    auto threadPtr = unitree::common::CreateRecurrentThread(
        dt * 1000000, [&sport_client]() {
            sport_client.Move(0.3f, 0.0f, 0.3f);  // 前进 + 左转
        });

    sleep(5);  // 运动 5 秒

    // 5. 停止
    sport_client.StopMove();
    return 0;
}
```

---

## 九、参考文件

| 文件 | 仓库 | 内容 |
|------|------|------|
| `include/unitree/robot/go2/sport/sport_api.hpp` | unitree_sdk2 | 所有 API ID 常量定义 |
| `include/unitree/robot/go2/sport/sport_client.hpp` | unitree_sdk2 | SportClient 类声明 |
| `example/go2/go2_sport_client.cpp` | unitree_sdk2 | 完整运动控制示例 |
| `example/go2/go2_stand_example.cpp` | unitree_sdk2 | 低层控制示例（含 ReleaseMode） |
| `example/src/include/common/ros2_sport_client.h` | unitree_ros2 | ROS2 封装的 SportClient |
| `example/src/src/common/ros2_sport_client.cpp` | unitree_ros2 | ROS2 封装实现 |
| `include/unitree/idl/go2/SportModeState_.hpp` | unitree_sdk2 | 状态消息 IDL |
| `include/unitree/idl/go2/LowCmd_.hpp` | unitree_sdk2 | 低层命令 IDL |
