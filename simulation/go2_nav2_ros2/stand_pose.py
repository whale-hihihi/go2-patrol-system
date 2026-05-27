#!/usr/bin/env python3
"""Publish nominal standing body pose at 10Hz for CHAMP quadruped controller."""
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Pose


def main():
    rclpy.init()
    node = Node('body_pose_publisher')
    pub = node.create_publisher(Pose, '/body_pose', 10)
    msg = Pose()
    msg.position.x = 0.0
    msg.position.y = 0.0
    msg.position.z = 0.15
    msg.orientation.w = 1.0

    def timer_cb():
        pub.publish(msg)

    node.create_timer(0.1, timer_cb)
    node.get_logger().info('Publishing body_pose: z=0.15 (nominal stand height)')
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
