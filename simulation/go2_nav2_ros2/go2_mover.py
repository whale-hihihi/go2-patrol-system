#!/usr/bin/env python3
"""
Go2 运动控制测试 — 通过 DDS /api/sport/request 发送 Move 命令
"""
import json
import time
import rclpy
from rclpy.node import Node
from unitree_api.msg import Request


class Go2Mover(Node):
    def __init__(self):
        super().__init__('go2_mover')
        self.pub = self.create_publisher(Request, '/api/sport/request', 10)
        self.sub = self.create_subscription(
            Request, '/api/sport/response', self.response_cb, 10)
        self.response = None
        self.get_logger().info('Go2 Mover ready')

    def response_cb(self, msg):
        self.response = msg
        self.get_logger().info(f'Response: api_id={msg.header.identity.api_id}')

    def send_stand_up(self):
        """Stand up the robot"""
        req = Request()
        req.header.identity.api_id = 1008  # RECOVERYSTAND
        self.pub.publish(req)
        self.get_logger().info('Sent: RecoveryStand')

    def send_damp(self):
        """Damp mode (relax joints)"""
        req = Request()
        req.header.identity.api_id = 1001  # DAMP
        self.pub.publish(req)
        self.get_logger().info('Sent: Damp')

    def send_move(self, vx=0.0, vy=0.0, vyaw=0.0):
        """Send velocity command"""
        req = Request()
        req.header.identity.api_id = 1009  # MOVE
        req.parameter = json.dumps({'x': vx, 'y': vy, 'z': vyaw})
        self.pub.publish(req)
        self.get_logger().info(f'Sent: Move vx={vx} vy={vy} vyaw={vyaw}')

    def send_stop(self):
        """Stop moving"""
        req = Request()
        req.header.identity.api_id = 1007  # STOPMOVE
        self.pub.publish(req)
        self.get_logger().info('Sent: StopMove')

    def send_balance_stand(self):
        """Balance stand mode"""
        req = Request()
        req.header.identity.api_id = 1002  # BALANCESTAND
        self.pub.publish(req)
        self.get_logger().info('Sent: BalanceStand')


def main():
    rclpy.init()
    node = Go2Mover()

    print('''
Go2 运动控制测试
================
命令:
  1 - RecoveryStand (站起)
  2 - BalanceStand (平衡站立)
  3 - Move forward (0.2 m/s)
  4 - Move left (0.2 m/s)
  5 - Rotate left (0.3 rad/s)
  6 - Stop
  0 - Damp (放松关节)
  q - Quit
''')

    import threading
    spin_thread = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
    spin_thread.start()

    try:
        while True:
            cmd = input('> ').strip()
            if cmd == '1':
                node.send_stand_up()
            elif cmd == '2':
                node.send_balance_stand()
            elif cmd == '3':
                node.send_move(vx=0.2)
            elif cmd == '4':
                node.send_move(vy=0.2)
            elif cmd == '5':
                node.send_move(vyaw=0.3)
            elif cmd == '6':
                node.send_stop()
            elif cmd == '0':
                node.send_damp()
            elif cmd == 'q':
                break
            else:
                print('Unknown command')
            time.sleep(0.1)
    except (KeyboardInterrupt, EOFError):
        pass

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
