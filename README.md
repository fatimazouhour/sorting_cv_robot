# Vision-based object sorting with a Niryo Ned

A Niryo Ned robot arm system for sorting objects by type (fruits in our demo): a fixed camera above the table detects
the objects and computes their position on the table, and the robot is meant to pick each one and
drop it in the bin of its class.

Student project, ENSEA FISE.

**Team:** Ana Carolina Kinoshita Uehara, Fatima Zouhour, Rim El Ibrahimi.
**Supervisor:** Ayoub Jebri.

[Camera stand and robot](report/figures/camera_mount.jpeg)

## How it works

1. An **ESP32-CAM** on a 3D-printed stand streams images of the table over Wi-Fi.
2. **YOLO11s** finds the apples and oranges in each image.
3. Four **ArUco markers** on the table give the link between the image and the robot, so each
   fruit's pixel position becomes an (x, y) position in the robot frame.
4. A fruit is sent to the robot only once it is still, inside the marked zone, and not too close
   to another fruit.
5. The **robot** picks the fruit nearest to it, drops it in its bin and goes back to its park pose.

Everything runs in **ROS 2 Jazzy** on Ubuntu 24.04 (WSL), connected to the robot's Wi-Fi hotspot:

```
ESP32-CAM -> image_publisher -> detector -> object_locator -> pick_place -> Niryo Ned
              /image_raw         /detections   /objects
```

[ROS 2 node graph (rqt_graph)](documentation/images/rosgraph.png)

The full description (design, hardware, vision, control, tests, project management) is in the
report: `report/main.pdf`.

## Repository structure

```
sorting_cv_robot/
├── ros2/
│   ├── vision_sorting/          ROS 2 package
│   │   ├── vision_sorting/      nodes: detector, object_locator, pick_place, ned_compat,
│   │   │                        teach, table_calibration (+ fruit_detector, stability)
│   │   ├── launch/              sorting.launch.py (starts everything)
│   │   ├── params/              params.yaml (settings), taught.yaml (taught poses),
│   │   │                        robot.yaml + whitelist.yaml (Niryo driver)
│   │   ├── calibration/         marker.json (marker positions), calib.json (homography)
│   │   └── models/              yolo11s.pt
│   └── dependencies.repos       Niryo's ROS 2 driver
├── esp32/CameraWebServer/       camera firmware (Arduino)
├── CAD/                         camera stand: SolidWorks files, STL, cad_design.md
├── tools/generate_aruco.py      prints the ArUco markers
├── documentation/               interface.md (topics and data formats), images
├── report/                      report
├── legacy/pyniryo/              old version without ROS (archive, not maintained)
└── requirements.txt             Python libraries
```

## NOTE : 

- **Working:** camera stream, fruit detection, ArUco calibration, teaching of positions, and pick-and-place at taught positions through ROS 2.
- There was no time for a full experimental evaluation (accuracy, success rate), so the settings are not tuned.

## Quick start

Requirements: Ubuntu 24.04 (WSL), ROS 2 Jazzy, Niryo's `ned-ros2-driver` built in
`~/ros2_drivers_ws`, and this repo in `~/ros2_ws/src/`.

```
pip install -r requirements.txt
cd ~/ros2_ws && colcon build --packages-select vision_sorting && source install/setup.bash
ros2 launch vision_sorting sorting.launch.py taught:=<path to params/taught.yaml>
```

Positions are taught by moving the arm by hand (learning mode) and saving them, e.g.
`ros2 run vision_sorting teach drop_apple --ros-args -p file:=~/ros2_ws/src/sorting_cv_robot/ros2/vision_sorting/params/taught.yaml`
(also `drop_orange`, `park`, `target`). The table is calibrated with
`ros2 run vision_sorting table_calibration`. See the report for the full procedure.

## Team contributions

To be filled in.

| Member | Contributions |
|---|---|
| Ana Carolina Kinoshita Uehara | |
| Fatima Zouhour | |
| Rim El Ibrahimi | |