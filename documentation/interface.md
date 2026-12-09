# Interfaces: what each step receives and returns

Common frame: the **robot frame** (`base_link`), in **metres**. Origin = centre of the robot base,
x = forward, y = left. The ArUco marker positions (`ros2/vision_sorting/calibration/marker.json`)
are taught in this frame with the `teach` node.

## Between the nodes (ROS 2 topics and actions)

| Topic / action | Type | From -> to | Content |
|---|---|---|---|
| `/image_raw` | `sensor_msgs/Image` | `image_publisher` -> `detector` | BGR image 640×480 from the ESP32-CAM, 10 Hz |
| `/detections` | `vision_msgs/Detection2DArray` | `detector` -> `object_locator` | one `Detection2D` per fruit: box centre and size in **pixels**, `class_id` (`apple`, `orange`) and score |
| `/objects` | `vision_msgs/Detection3DArray` | `object_locator` -> `pick_place` | fruits **ready to pick** (still, inside the zone, isolated): `bbox.center.position.x/y` in **metres**, `class_id`, score; `frame_id = base_link` |
| `/niryo_robot_arm_commander/robot_action` | `niryo_ned_ros2_interfaces/action/RobotMove` | `pick_place` -> `ned_compat` -> robot (rosbridge) | arm moves (pose / linear pose) |
| `/niryo_robot_tools_commander/action_server` | `niryo_ned_ros2_interfaces/action/Tool` | `pick_place` -> Niryo driver -> robot | open / close the gripper |

## Inside the nodes (Python functions)

| Function | File | Input | Output |
|---|---|---|---|
| `FruitDetector.detect(frame)` | `fruit_detector.py` | BGR image | `list[dict]`: `{"fruit", "conf", "u", "v", "box": (x1, y1, x2, y2)}`, **pixels** |
| `pixel_to_robot(H, u, v)` | `table_calibration.py` | 3×3 homography `H`, pixel | `(x, y)` in **metres** |
| `correct_height(x, y, cam_pos, h)` | `table_calibration.py` | `(x, y)` m | corrected `(x, y)` m (not used yet) |
| `StabilityChecker.add(dets)` / `.evaluate()` | `stability.py` | `list[dict]`: `{"fruit", "x", "y", "conf"}` | `(valid, blocked)`: fruits ready to pick / still fruits too close to another one |
| `PickPlace.next_fruit()` | `pick_place.py` | latest `/objects` | `(fruit, x, y)` of the fruit nearest to the robot base |
| `PickPlace.pick_and_place(target, drop)` | `pick_place.py` | `[x, y, z]`, `[x, y, z]` (m) | `True` if every step succeeded, `False` otherwise |

## When is a fruit "ready to pick"? (object_locator)

1. It is inside the rectangle of the markers, shrunk by `zone_margin` (2 cm).
2. It has been still for `stable_time` (1.5 s): in at least `min_ratio` (80 %) of the frames, a
   fruit of the same class was within `tolerance` (1.5 cm) of its position, over at least
   `min_frames` (5) frames.
3. No other fruit is closer than `min_separation` (6 cm), so the gripper has room.

## The sorting cycle (pick_place)

- At start, the arm moves to `park`.
- Then, repeatedly: wait `settle_time` (2 s), take the fruit in `/objects` nearest to the robot base,
  open the gripper, move `approach` (8 cm) above the fruit, go down in a straight line to the grasp
  height (z of the taught `target`), close, lift, move to `drop_<fruit>`, open, go back to `park`.
- The gripper points down: `gripper_rpy = (0, 1.57, 0)`.
- `settle_time` must stay larger than `stable_time`, otherwise the robot can go back to a fruit it
  has already picked.
- `fruit`: one of the names in the `fruits` parameter (`apple`, `orange`); each needs a taught
  `drop_<fruit>` position.