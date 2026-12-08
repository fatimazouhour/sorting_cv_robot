import os

import numpy as np
import rclpy
from ament_index_python.packages import get_package_share_directory
from rclpy.node import Node
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2D, Detection2DArray, ObjectHypothesisWithPose

from vision_sorting.fruit_detector import FruitDetector


class Detector(Node):

    def __init__(self):
        super().__init__('detector')
        self.declare_parameter('model', 'yolo11s.pt')
        self.declare_parameter('fruits', ['apple', 'orange'])
        self.declare_parameter('confidence', 0.3)
        self.declare_parameter('image_size', 640)
        model = os.path.join(get_package_share_directory('vision_sorting'), 'models',
                             self.get_parameter('model').value)
        self.fruit_detector = FruitDetector(model,
                                            self.get_parameter('fruits').value,
                                            self.get_parameter('confidence').value,
                                            self.get_parameter('image_size').value)
        self.publisher = self.create_publisher(Detection2DArray, '/detections', 10)
        self.create_subscription(Image, '/image_raw', self.image_callback, 1)
        self.get_logger().info(f'Detecting {self.get_parameter("fruits").value} with {model}')

    def image_callback(self, msg):
        frame = np.frombuffer(msg.data, np.uint8).reshape(msg.height, msg.width, 3)
        detections = Detection2DArray(header=msg.header)
        for d in self.fruit_detector.detect(frame):
            x1, y1, x2, y2 = d['box']
            detection = Detection2D(header=msg.header)
            detection.bbox.center.position.x = d['u']
            detection.bbox.center.position.y = d['v']
            detection.bbox.size_x = x2 - x1
            detection.bbox.size_y = y2 - y1
            hypothesis = ObjectHypothesisWithPose()
            hypothesis.hypothesis.class_id = d['fruit']
            hypothesis.hypothesis.score = d['conf']
            detection.results.append(hypothesis)
            detections.detections.append(detection)
        self.publisher.publish(detections)


def main(args=None):
    rclpy.init(args=args)
    node = Detector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()