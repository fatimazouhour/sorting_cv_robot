import os
import sys

import rclpy
import yaml
from rclpy.node import Node
from rclpy.time import Time
from rclpy.utilities import remove_ros_args
from tf2_ros import Buffer, TransformListener


class Teach(Node):
    def __init__(self):
        super().__init__('teach')
        self.declare_parameter('file', '')
        self.declare_parameter('base_frame', 'base_link')
        self.declare_parameter('tool_frame', 'tool_link')
        self.file = self.get_parameter('file').value
        self.base_frame = self.get_parameter('base_frame').value
        self.tool_frame = self.get_parameter('tool_frame').value
        self.buffer = Buffer()
        self.listener = TransformListener(self.buffer, self)

    def position(self):
        while not self.buffer.can_transform(self.base_frame, self.tool_frame, Time()):
            rclpy.spin_once(self, timeout_sec=0.1)
        t = self.buffer.lookup_transform(self.base_frame, self.tool_frame, Time()).transform
        
        return [round(t.translation.x, 3), round(t.translation.y, 3), round(t.translation.z, 3)]

    def save(self, name, xyz):
        params = {'pick_place': {'ros__parameters': {}}}
        if os.path.exists(self.file):
            with open(self.file) as f:
                params = yaml.safe_load(f)
        params['pick_place']['ros__parameters'][name] = xyz
        with open(self.file, 'w') as f:
            yaml.safe_dump(params, f, default_flow_style=None, sort_keys=False)
        self.get_logger().info(f'{name} = {xyz} saved in {self.file}')


def main(args=None):
    rclpy.init(args=args)
    name = remove_ros_args(sys.argv)[1]
    node = Teach()
    node.save(name, node.position())
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()