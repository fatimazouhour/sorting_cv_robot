# Interfaces : ce que chaque étape reçoit et renvoie

Repère commun : **repère du robot**, en **mètres**. Origine = centre du socle,
x = devant, y = gauche. C'est le repère affiché par Niryo Studio, celui utilisé
pour mesurer les ArUco (`data/marker.json`).

| # | Fonction | Entrée | Sortie |
|---|---|---|---|
| 1 | `FrameReader.read()` (vision/camera.py) | — | `(frame, frame_id)` : image BGR 640×480 (ou `None`), compteur `int` |
| 2 | `FruitDetector.detect(frame)` (vision/detector.py) | image BGR | `list[dict]` : `{"fruit": str, "conf": float, "u": float, "v": float, "box": (x1, y1, x2, y2)}` — **pixels** |
| 3 | `pixel_to_robot(H, u, v)` (vision/calibration.py) | matrice `H` 3×3, pixel | `(x, y)` en **mètres** |
| 4 | `correct_height(x, y, cam_pos, h)` (optionnel) | `(x, y)` m | `(x, y)` m corrigés |
| 5 | `StabilityChecker.add(dets)` / `.stable_fruits()` (vision/stability.py) | `list[dict]` : `{"fruit", "x", "y", "conf"}` | `list[dict]` même format, **fruits validés** |
| 6 | `choose(fruits)` (main.py) | `list[dict]` | `dict` `{"fruit", "x", "y", "conf"}` ou `None` |
| 7 | `Robot.sort_one(fruit, x, y)` (robot/) | `str`, `float`, `float` (m) | `True` si trié, `False` en cas d'échec — **ne lève pas d'exception** |

## Le contrat vision -> robot (étape 7)

- `fruit` : exactement un nom de `vision/config.py: TARGET_FRUITS` (`"apple"`, `"orange"`).
  Le robot doit avoir une boîte pour chaque nom.
- `x`, `y` : mètres, repère robot. **Pas de z** : la hauteur de prise est le choix du robot.
- Orientation de la pince : vers le bas, `(roll, pitch, yaw) = (0, 1.57, 0)`.
- L'appel est **bloquant** : il rend la main quand le bras est revenu hors du champ de la caméra.

## Deux implémentations côté robot

- `robot/robot.py` (PyNiryo, port 40001) : testée, utilisée par `main.py --robot`.
- `ros2/vision_sorting/` (ROS 2) : doit fournir le même `sort_one(fruit, x, y)` pour être interchangeable.
