# Interfaces: what each step receives and returns

Common frame: the **robot frame**, in **meters**. Origin = center of the robot base,
x = forward, y = left. This is the frame shown by Niryo Studio, the one used to
measure the ArUco markers (`data/marker.json`).

| # | Function | Input | Output |
|---|---|---|---|
| 1 | `FrameReader.read()` (vision/camera.py) | — | `(frame, frame_id)`: BGR image 640×480 (or `None`), `int` counter |
| 2 | `FruitDetector.detect(frame)` (vision/detector.py) | BGR image | `list[dict]`: `{"fruit": str, "conf": float, "u": float, "v": float, "box": (x1, y1, x2, y2)}` — **pixels** |
| 3 | `pixel_to_robot(H, u, v)` (vision/calibration.py) | 3×3 matrix `H`, pixel | `(x, y)` in **meters** |
| 4 | `correct_height(x, y, cam_pos, h)` (optional) | `(x, y)` m | corrected `(x, y)` m |
| 5 | `StabilityChecker.add(dets)` / `.evaluate()` (vision/stability.py) | `list[dict]`: `{"fruit", "x", "y", "conf"}` | `(valid, blocked)`: same format, **valid fruits** / fruits too close to another one |
| 6 | `choose(fruits)` (main.py) | `list[dict]` | `dict` `{"fruit", "x", "y", "conf"}` or `None` |
| 7 | `Robot.sort_one(fruit, x, y)` (robot/) | `str`, `float`, `float` (m) | `True` if sorted, `False` on failure — **never raises** |

## The vision -> robot contract (step 7)

- `fruit`: exactly one name from `vision/config.py: TARGET_FRUITS` (`"apple"`, `"orange"`).
  The robot must have a box for each name.
- `x`, `y`: meters, robot frame. **No z**: the grasp height is the robot's choice.
- Gripper orientation: pointing down, `(roll, pitch, yaw) = (0, 1.57, 0)`.
- The call is **blocking**: it returns once the arm is back out of the camera's view.

## Two robot-side implementations

- `robot/robot.py` (PyNiryo, port 40001): tested, used by `main.py --robot`.
- `ros2/vision_sorting/` (ROS 2): must provide the same `sort_one(fruit, x, y)` to be interchangeable.