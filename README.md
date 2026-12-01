# sorting_cv_robot

Tri autonome de pommes et d'oranges : ESP32-CAM + YOLO (PC) + Niryo Ned 1.

```
ESP32-CAM --Wi-Fi--> PC : vision (YOLO -> calibration -> validation) --> robot.sort_one(fruit, x, y) --> Ned 1
```

## Structure

| Dossier | Contenu |
|---|---|
| `main.py` | boucle complète : détecter -> valider -> trier |
| `vision/` | caméra, YOLO, calibration ArUco, validation des fruits (`config.py` = réglages) |
| `robot/robot.py` | contrôle du Ned 1 avec **PyNiryo** (testé : prise d'une pomme OK) |
| `ros2/vision_sorting/` | contrôle du Ned 1 via **ROS 2** (`ned_compat`, `pick_place`) — en cours |
| `data/marker.json` | positions des ArUco (m, repère robot) |
| `tests/` | scripts de test (caméra, YOLO, positions, prise) |
| `tools/` | `generate_aruco.py` |
| `CAD/` | support caméra (SolidWorks + STL) |
| `documentation/` | `interface.md` (vision -> robot), images |
| `old/` | sauvegarde : premiers tests PyNiryo (`sorter/`, `settings.py`, `tests/`) |

## Installation (PC)
```
pip install -r requirements.txt
```
Copier les poids YOLO (`yolo11s.pt`) dans `models/`.

## Utilisation
1. Calibration (à chaque fois que la caméra ou le robot bouge) :
   `python -m vision.calibration --cam http://IP_CAMERA:81/stream` -> `c`
2. Test vision seule : `python -m tests.test_detect_xy`
3. Test prise d'un fruit : `python -m tests.test_pick_one`
4. Tri automatique : `python main.py --robot`

## ROS 2 (optionnel)
Voir `ros2/` : `ned_compat` relaie les commandes vers le robot (rosbridge, port 9090),
`pick_place` pilote la pince et le bras. Paramètres : `ros2/vision_sorting/params/`.
