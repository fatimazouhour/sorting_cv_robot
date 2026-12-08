import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.duration import Duration

from niryo_ned_ros2_interfaces.action import RobotMove, Tool
from niryo_ned_ros2_interfaces.msg import  ArmMoveCommand, CommandStatus , ToolCommand
from vision_msgs.msg import Detection3DArray

class PickPlace(Node):
    def __init__(self):
        super().__init__('pick_place')
        self.declare_parameter('gripper_id',13)
        self.declare_parameter('gripper_speed',500)
        self.gripper_id = self.get_parameter('gripper_id').value
        self.gripper_speed= self.get_parameter('gripper_speed').value
        self.tool= ActionClient(self,Tool,'/niryo_robot_tools_commander/action_server')
        self.declare_parameter('park', [0.20, 0.0, 0.20])
        self.declare_parameter('gripper_rpy', [0.0, 1.57, 0.0])
        self.park = self.get_parameter('park').value
        self.gripper_rpy = self.get_parameter('gripper_rpy').value
        self.arm = ActionClient(self, RobotMove, '/niryo_robot_arm_commander/robot_action')       
        self.declare_parameter('target', Parameter.Type.DOUBLE_ARRAY)
        self.declare_parameter('approach', 0.08)
        self.target = self.get_parameter('target').value
        self.approach = self.get_parameter('approach').value


        self.declare_parameter('fruits', ['apple', 'orange'])
        self.declare_parameter('settle_time', 2.0)
        self.fruits = self.get_parameter('fruits').value
        for fruit in self.fruits:
            self.declare_parameter(f'drop_{fruit}', Parameter.Type.DOUBLE_ARRAY)
        self.drops = {fruit: self.get_parameter(f'drop_{fruit}').value for fruit in self.fruits}
        self.grasp_z = self.target[2]
        self.settle_time = self.get_parameter('settle_time').value
        self.objects = None
        self.create_subscription(Detection3DArray, '/objects', self.objects_callback, 10)

    def gripper(self, cmd_type):
        goal = Tool.Goal()
        goal.cmd.cmd_type = cmd_type
        goal.cmd.tool_id = self.gripper_id
        goal.cmd.speed = self.gripper_speed
        return self.send(self.tool, goal)

    def move(self, xyz, linear = False): 
        goal = RobotMove.Goal()
        goal.cmd.cmd_type = ArmMoveCommand.LINEAR_POSE if linear else ArmMoveCommand.POSE
        goal.cmd.position.x, goal.cmd.position.y, goal.cmd.position.z = xyz
        goal.cmd.rpy.roll, goal.cmd.rpy.pitch, goal.cmd.rpy.yaw = self.gripper_rpy
        return self.send(self.arm, goal)

    def above(self, xyz):
        x, y, z = xyz
        return [x, y, z + self.approach]

    def pick_and_place(self, target, drop):
        return (self.gripper(ToolCommand.OPEN_GRIPPER)
                and self.move(self.above(target))
                and self.move(target, linear=True)
                and self.gripper(ToolCommand.CLOSE_GRIPPER)
                and self.move(self.above(target), linear=True)
                and self.move(drop)
                and self.gripper(ToolCommand.OPEN_GRIPPER)
                and self.move(self.park))

    def objects_callback(self, msg):
        self.objects = msg

    def next_fruit(self):
        end = self.get_clock().now() + Duration(seconds=self.settle_time)
        while rclpy.ok() and self.get_clock().now() < end:
            rclpy.spin_once(self, timeout_sec=0.1)
        self.objects = None
        while rclpy.ok():
            rclpy.spin_once(self, timeout_sec=0.1)
            if self.objects is not None and self.objects.detections:
                nearest = min(self.objects.detections,
                              key=lambda d: d.bbox.center.position.x ** 2
                              + d.bbox.center.position.y ** 2)
                position = nearest.bbox.center.position
                return nearest.results[0].hypothesis.class_id, position.x, position.y
        return None

    
    def send(self, client, goal):
        if not client.wait_for_server(timeout_sec=5.0):
            self.get_logger().error('Robot not ready (is the driver running?)')
            return False
        goal_handle = self.wait(client.send_goal_async(goal))
        result = self.wait(goal_handle.get_result_async()).result
        self.get_logger().info(result.message)
        return result.status == CommandStatus.SUCCESS

    def wait(self, future):
        rclpy.spin_until_future_complete(self, future)
        return future.result()



def main(args=None):
    rclpy.init(args=args)
    node = PickPlace()
    try:
        ok = node.move(node.park)
        while ok:
            fruit = node.next_fruit()
            if fruit is None:
                break
            name, x, y = fruit
            if name not in node.drops:
                continue
            node.get_logger().info(f'Picking {name} at x={x:.3f} y={y:.3f}')
            ok = node.pick_and_place([x, y, node.grasp_z], node.drops[name])
        node.get_logger().info('Stopped')
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()