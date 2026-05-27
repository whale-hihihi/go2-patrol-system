#!/usr/bin/env python3
"""
Go2 航点巡逻节点 — 循环导航到预设航点列表
用法:
  仿真模式: export ROS_DOMAIN_ID=10
  实机模式: source cyclonedds_ws/setup_go2.sh
  python3 waypoint_patrol.py
"""
import math
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose, FollowWaypoints
from geometry_msgs.msg import PoseStamped


# 巡逻航点列表 (x, y, yaw_degrees)
# 仿真用 AWS 仓库地图坐标，实机用实际巡逻路线坐标
PATROL_WAYPOINTS_SIM = [
    (2.0, 1.0, 0),
    (4.0, -1.0, -90),
    (2.0, -3.0, 180),
    (-1.0, -1.0, 90),
    (0.0, 0.0, 0),
]

# 实机巡逻航点（根据实际场地修改）
PATROL_WAYPOINTS_REAL = [
    (1.0, 0.0, 0),
    (3.0, 2.0, 45),
    (5.0, 0.0, 0),
    (3.0, -2.0, -45),
    (1.0, 0.0, 0),
]


class WaypointPatrol(Node):
    def __init__(self, waypoints, loop=True):
        super().__init__('waypoint_patrol')
        self.waypoints = waypoints
        self.loop = loop
        self.current_idx = 0

        self.nav_client = ActionClient(self, NavigateToPose, 'navigate_to_pose')
        self.wp_client = ActionClient(self, FollowWaypoints, 'follow_waypoints')

        self.get_logger().info(
            f'WaypointPatrol ready with {len(waypoints)} waypoints, loop={loop}')

    def make_pose(self, x, y, yaw_deg):
        pose = PoseStamped()
        pose.header.frame_id = 'map'
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.pose.position.x = float(x)
        pose.pose.position.y = float(y)
        pose.pose.position.z = 0.0
        yaw = math.radians(yaw_deg)
        pose.pose.orientation.z = math.sin(yaw / 2)
        pose.pose.orientation.w = math.cos(yaw / 2)
        return pose

    def send_next_goal(self):
        if self.current_idx >= len(self.waypoints):
            if self.loop:
                self.current_idx = 0
                self.get_logger().info('=== Patrol loop completed, restarting ===')
            else:
                self.get_logger().info('All waypoints visited!')
                return

        wx, wy, wyaw = self.waypoints[self.current_idx]
        pose = self.make_pose(wx, wy, wyaw)

        goal = NavigateToPose.Goal()
        goal.pose = pose

        self.get_logger().info(
            f'Navigating to waypoint {self.current_idx + 1}/{len(self.waypoints)}: '
            f'({wx}, {wy}, {wyaw}°)')

        self.nav_client.wait_for_server(timeout_sec=5.0)
        future = self.nav_client.send_goal_async(
            goal, feedback_callback=self.feedback_cb)
        future.add_done_callback(self.goal_response_cb)

    def goal_response_cb(self, future):
        handle = future.result()
        if not handle.accepted:
            self.get_logger().warn(f'Waypoint {self.current_idx + 1} rejected!')
            self.current_idx += 1
            self.send_next_goal()
            return
        self.get_logger().info(f'Waypoint {self.current_idx + 1} accepted')
        result_future = handle.get_result_async()
        result_future.add_done_callback(self.result_cb)

    def result_cb(self, future):
        result = future.result()
        status = result.status
        if status == 4:  # SUCCEEDED
            self.get_logger().info(
                f'Waypoint {self.current_idx + 1} reached!')
        else:
            self.get_logger().warn(
                f'Waypoint {self.current_idx + 1} failed with status {status}')

        self.current_idx += 1
        self.send_next_goal()

    def feedback_cb(self, feedback_msg):
        dist = feedback_msg.feedback.distance_remaining
        if dist > 0:
            self.get_logger().info(
                f'  -> Waypoint {self.current_idx + 1}: {dist:.1f}m remaining',
                throttle_duration_sec=2.0)

    def start(self):
        self.get_logger().info('Starting waypoint patrol...')
        self.send_next_goal()


def main(args=None):
    import sys
    rclpy.init(args=args)
    node = WaypointPatrol(PATROL_WAYPOINTS_SIM, loop=True)
    node.start()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
