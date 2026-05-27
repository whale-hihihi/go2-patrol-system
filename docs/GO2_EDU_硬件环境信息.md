# GO2 EDU 旗舰版 — 硬件环境信息

> 记录日期：2026-04-22
> 记录方式：SSH 直连狗内 Jetson 模块

---

## 1. 狗本体

| 项目 | 值 |
|------|-----|
| 型号 | Unitree GO2 EDU 旗舰版 |
| 序列号 | GO2-EDU-001（待确认） |
| 狗本体 IP | 192.168.123.161 |
| 内置 Jetson IP | 192.168.123.18 |
| SSH 用户名 | unitree |
| SSH 密码 | （已验证可登录） |

---

## 2. 内置 Jetson 计算模块

| 项目 | 值 |
|------|-----|
| SoC | Jetson AGX Xavier (t186ref) |
| 架构 | aarch64 (ARM64) |
| CPU | 8 核 ARM Carmel（4 活跃 + 4 省电） |
| CPU 主频 | 729MHz（省电）~ 1651MHz（最大） |
| GPU | 512 核 Volta, 32 TOPS (FP16) |
| RAM | 16GB 统一内存（可用 ~14GB） |
| Swap | 7.5GB |

### L4T / JetPack

| 项目 | 值 |
|------|-----|
| L4T 版本 | R35.3.1 (JetPack 5.0.2) |
| 构建日期 | 2023-03-19 |
| OS | Ubuntu 20.04.5 LTS |
| 内核 | 5.10.104-tegra |

---

## 3. AI 推理栈

| 组件 | 版本 |
|------|------|
| CUDA | 11.4.19 |
| TensorRT | 8.5.2.2 |
| cuDNN | 8.6.0.166 |
| Python3 TensorRT 绑定 | 8.5.2 (已安装) |
| ONNX GraphSurgeon | 8.5.2 (已安装) |
| GraphSurgeon TF | 8.5.2 (已安装) |
| UFF Converter | 8.5.2 (已安装) |

### CUDA 完整组件

已安装的 CUDA 11.4 组件：nvcc, cudart, cupti, nvrtc, nvtx, gdb, sanitizer, profiler 等（完整 toolkit）。

---

## 4. ROS 环境

| 项目 | 值 |
|------|-----|
| ROS 版本 | ROS 2 Foxy Fitzroy |
| 备选 | ROS 1 Noetic（可选） |
| 登录时选择 | 输入 1 选 Foxy，输入 2 选 Noetic |

---

## 5. 网络拓扑

```
电脑 (VMware Ubuntu 22.04)
  IP: 192.168.123.200 (ens33, 桥接模式)
  │
  │  网线直连（Realtek PCIe GbE）
  │
GO2 狗本体
  IP: 192.168.123.161
  │
  └── 内置 Jetson AGX Xavier
      IP: 192.168.123.18
      SSH: ssh unitree@192.168.123.18
```

---

## 6. YOLOv8n TensorRT FP16 基准测试结果（2026-04-23）

测试命令：`trtexec --onnx=yolov8n.onnx --fp16 --workspace=2048`

| 指标 | 结果 | 设计文档目标 | 结论 |
|------|------|------------|------|
| 吞吐量 | **104.1 FPS** | ≥ 25 FPS | **达标（4倍余量）** |
| GPU 推理延迟 | **9.57 ms** | ≤ 40 ms | **达标** |
| 端到端延迟 (Host) | **10.2 ms** | ≤ 80 ms | **达标** |
| P99 延迟 | 10.24 ms | — | 稳定 |
| Enqueue 时间 | 1.46 ms | — | — |

**结论：性能完全满足需求，无需 INT8 量化。**

## 7. 网络配置备忘

狗内 Jetson 通过 VM 转发上网：

```
Jetson (192.168.123.18) → VM ens33 (192.168.123.200) → VM ens34 (192.168.186.131) → Internet
```

Jetson 默认网关：`192.168.123.200`，DNS：`8.8.8.8`

VM iptables 转发规则：
```bash
sudo iptables -t nat -A POSTROUTING -o ens34 -j MASQUERADE
sudo iptables -A FORWARD -i ens33 -o ens34 -j ACCEPT
sudo iptables -A FORWARD -i ens34 -o ens33 -m state --state RELATED,ESTABLISHED -j ACCEPT
```

## 8. 待确认项

- [x] ~~YOLOv8n TensorRT FP16 基准测试~~ → **104 FPS，远超目标**
- [ ] 狗内 ROS 2 话题列表（需执行 `ros2 topic list`）
- [ ] 狗内磁盘空间（`df -h`）
- [ ] 狗内 Python 版本（`python3 --version`）
- [x] ~~狗内是否可联网~~ → **已通过 VM NAT 转发联网**

---

## 7. 与设计文档的差异

设计文档中标注的狗端计算平台为 **NVIDIA Jetson Orin NX（8 核 ARM Cortex-A78AE, 100 TOPS AI）**。

**实际硬件为 Jetson AGX Xavier（8 核 ARM Carmel, 32 TOPS FP16）**，差异：

| 对比项 | 设计文档 (Orin NX) | 实际 (AGX Xavier) |
|--------|-------------------|-------------------|
| CPU 架构 | Cortex-A78AE | Carmel |
| AI 算力 | 100 TOPS | 32 TOPS |
| GPU 架构 | Ampere | Volta |
| CUDA 版本 | 11.8+ | 11.4 |
| OS | Ubuntu 22.04 | Ubuntu 20.04 |
| ROS 版本 | Humble | Foxy |

**影响评估：**
- ~~YOLOv8n FP16 推理应仍可达 25+ FPS（待基准测试确认）~~ → **实测 104 FPS，远超目标**
- CUDA 11.4 兼容性足够（TensorRT 8.5 支持）
- ROS 版本为 Foxy 非 Humble，狗端包需要用 Foxy 编译
- 架构设计无需调整
