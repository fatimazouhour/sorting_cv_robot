import numpy as np
import rclpy
import json
import os

from rclpy.node import Node
from rclpy.parameter import Parameter
from vision_msgs.msg import (Detection2DArray, Detection3D, Detection3DArray,
                             ObjectHypothesisWithPose)

from vision_sorting.stability import StabilityChecker, zone_from_markers
from vision_sorting.table_calibration import pixel_to_robot


class ObjectLocator(Node):

    def __init__(self):
        super().__init__('object_locator')
        self.declare_parameter('calib_file', Parameter.Type.STRING)
        self.declare_parameter('marker_file', Parameter.Type.STRING)
        self.declare_parameter('min_ratio', 0.8)
        self.declare_parameter('min_frames', 5)
        with open(os.path.expanduser(self.get_parameter('calib_file').value)) as f:
            self.homography = np.array(json.load(f)['H'])
        with open(os.path.expanduser(self.get_parameter('marker_file').value)) as f:
            markers = list(json.load(f).values())
        self.declare_parameter('zone_margin', 0.02)
        self.declare_parameter('stable_time', 1.5)
        self.declare_parameter('tolerance', 0.015)
        self.declare_parameter('min_separation', 0.06)
        self.declare_parameter('frame_id', 'base_link')
        zone = zone_from_markers(markers, self.get_parameter('zone_margin').value)
        
        self.stability = StabilityChecker(zone,
                                        self.get_parameter('stable_time').value,
                                        self.get_parameter('tolerance').value,
                                        self.get_parameter('min_separation').value,
                                        self.get_parameter('min_ratio').value,
                                        self.get_parameter('min_frames').value)
        self.frame_id = self.get_parameter('frame_id').value
        self.publisher = self.create_publisher(Detection3DArray, '/objects', 10)
        self.create_subscription(Detection2DArray, '/detections', self.detections_callback, 10)

    def detections_callback(self, msg):
        fruits = []
        for d in msg.detections:
            x, y = pixel_to_robot(self.homography,
                                  d.bbox.center.position.x, d.bbox.center.position.y)
            hypothesis = d.results[0].hypothesis
            fruits.append({'fruit': hypothesis.class_id, 'x': x, 'y': y,
                           'conf': hypothesis.score})
        self.stability.add(fruits)

        objects = Detection3DArray()
        objects.header.stamp = msg.header.stamp
        objects.header.frame_id = self.frame_id
        for f in self.stability.stable_fruits():
            obj = Detection3D(header=objects.header)
            obj.bbox.center.position.x = f['x']
            obj.bbox.center.position.y = f['y']
            hypothesis = ObjectHypothesisWithPose()
            hypothesis.hypothesis.class_id = f['fruit']
            hypothesis.hypothesis.score = f['conf']
            obj.results.append(hypothesis)
            objects.detections.append(obj)
        self.publisher.publish(objects)


def main(args=None):
    rclpy.init(args=args)
    node = ObjectLocator()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()