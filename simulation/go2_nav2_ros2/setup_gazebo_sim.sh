#!/bin/bash
# Go2 Gazebo + Nav2 仿真环境一键安装脚本
# ROS2 Humble (Ubuntu 22.04)

set -e

echo "=========================================="
echo "  Go2 Gazebo + Nav2 仿真环境安装"
echo "=========================================="

# 1. 安装依赖
echo ""
echo "[1/3] 安装 ROS2 Humble 依赖包..."
sudo apt update
sudo apt install -y \
  ros-humble-gazebo-ros-pkgs \
  ros-humble-ros2-control \
  ros-humble-ros2-controllers \
  ros-humble-gazebo-ros2-control \
  ros-humble-robot-localization \
  ros-humble-xacro \
  ros-humble-joint-state-publisher \
  ros-humble-controller-manager \
  ros-humble-effort-controllers \
  ros-humble-position-controllers \
  ros-humble-joint-trajectory-controller \
  ros-humble-imu-tools \
  ros-humble-rosidl-default-generators

# 2. 安装 Python 依赖
pip3 install transforms3d pyyaml

# 3. 编译
echo ""
echo "[2/3] 编译 go2_nav2_ros2 工作空间..."
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
cd "$SCRIPT_DIR"

source /opt/ros/humble/setup.bash
colcon build --symlink-install --cmake-args -DCMAKE_BUILD_TYPE=Release 2>&1 | tail -30

echo ""
echo "[3/3] 编译完成！"
echo ""
echo "使用方法:"
echo "  source $SCRIPT_DIR/install/setup.bash"
echo "  ros2 launch champ_config gazebo.launch.py    # 启动 Gazebo 仿真"
echo "  ros2 launch champ_config navigate.launch.py  # 启动 Nav2 导航"
echo ""
echo "=========================================="
