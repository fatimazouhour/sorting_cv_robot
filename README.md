# sorting_cv_robot

Autonomous sorting of apples and oranges: ESP32-CAM + YOLO (PC) + Niryo Ned 1.

```
ESP32-CAM --Wi-Fi--> PC: vision (YOLO -> calibration -> validation) --> robot.sort_one(fruit, x, y) --> Ned 1
```

## Structure

| Folder | Content |
|---|---|
| `main.py` | full loop: detect -> validate -> sort |
| `vision/` | camera, YOLO, ArUco calibration, fruit validation (`config.py` = settings) |
| `robot/robot.py` | Ned 1 control with **PyNiryo** (tested: picking an apple works) |
| `ros2/vision_sorting/` | Ned 1 control through **ROS 2** (`ned_compat`, `pick_place`), in progress |
| `data/marker.json` | ArUco positions (m, robot frame) |
| `tests/` | test scripts (camera, YOLO, positions, picking) |
| `tools/` | `generate_aruco.py` |
| `CAD/` | camera stand (SolidWorks + STL) |
| `documentation/` | `interface.md` (vision -> robot), images |
| `old/` | backup: first PyNiryo tests (`sorter/`, `settings.py`, `tests/`) |

## Setup (PC)
```
pip install -r requirements.txt
```
Copy the YOLO weights (`yolo11s.pt`) into `models/`.

## Usage
1. Calibration (every time the camera or the robot moves):
   `python -m vision.calibration --cam http://CAMERA_IP:81/stream` -> press `c`
2. Vision-only test: `python -m tests.test_detect_xy`
3. Single pick test: `python -m tests.test_pick_one`
4. Automatic sorting: `python main.py --robot`

## ROS 2 (optional)
See `ros2/`: `ned_compat` forwards commands to the robot (rosbridge, port 9090),
`pick_place` drives the gripper and the arm. Parameters: `ros2/vision_sorting/params/`.