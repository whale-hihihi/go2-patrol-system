#!/bin/bash
# Go2 Gazebo + Nav2 一键启动脚本
# 用法: ./run_sim_nav.sh [nav|gazebo]
#   不带参数: 启动全部 (Gazebo + Nav2 + body_pose)
#   gazebo:  仅启动 Gazebo
#   nav:     仅启动 Nav2 (需先启动 Gazebo)

set -e
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
cd "$SCRIPT_DIR"

source /opt/ros/humble/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=10

# 确保旧进程已清理
killall -9 gzserver gzclient rviz2 component_container_isolated quadruped_controller_node state_estimation_node ekf_node contact_sensor 2>/dev/null || true
sleep 1

MODE=${1:-all}

if [ "$MODE" = "all" ] || [ "$MODE" = "gazebo" ]; then
    echo "[1/3] Launching Gazebo + Go2..."
    ros2 launch champ_config gazebo.launch.py &
    GAZEBO_PID=$!
    echo "  Gazebo PID: $GAZEBO_PID"

    echo "[2/3] Launching body_pose publisher..."
    python3 "$SCRIPT_DIR/stand_pose.py" &
    POSE_PID=$!
    echo "  Body pose PID: $POSE_PID"

    echo "Waiting for Gazebo to fully start (20s)..."
    sleep 20
fi

if [ "$MODE" = "all" ] || [ "$MODE" = "nav" ]; then
    echo "[3/3] Launching Nav2..."
    ros2 launch champ_config navigate.launch.py sim:=true rviz:=true &
    NAV_PID=$!
    echo "  Nav2 PID: $NAV_PID"

    echo "Waiting for Nav2 to activate (25s)..."
    sleep 25
fi

echo ""
echo "========================================="
echo "  Go2 Gazebo + Nav2 Ready!"
echo "========================================="
echo ""
echo "发送导航目标:"
echo "  export ROS_DOMAIN_ID=10"
echo "  source install/setup.bash"
echo "  ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \\"
echo "    '{pose: {header: {frame_id: \"map\"}, pose: {position: {x: 2.0, y: 1.0, z: 0.0}, orientation: {w: 1.0}}}}'"
echo ""
echo "或在 RViz 中点击 '2D Nav Goal' 设置目标"
echo ""
echo "按 Ctrl+C 停止所有进程"

# 等待任意子进程退出
wait
