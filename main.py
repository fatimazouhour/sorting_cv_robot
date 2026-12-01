"""Programme principal : détecter -> valider -> choisir -> envoyer au robot -> recommencer.

    python main.py              # sans robot : affiche seulement la cible validée
    python main.py --robot      # avec robot (quand robot/robot.py fournit sort_one)

Interface avec le robot : docs/interface.md
"""
import argparse
import time

import cv2

from vision import config
from vision.calibration import correct_height, load_homography, pixel_to_robot
from vision.camera import FrameReader
from vision.detector import FruitDetector
from vision.stability import StabilityChecker


def choose(fruits):
    """Le fruit le plus proche du robot."""
    return min(fruits, key=lambda f: f["x"] ** 2 + f["y"] ** 2) if fruits else None


def draw(frame, dets_px, dets_m, valid, target):
    for p, m in zip(dets_px, dets_m):
        x1, y1, x2, y2 = map(int, p["box"])
        ok = m in valid
        color = (0, 255, 0) if ok else (0, 200, 255)
        if m is target:
            color = (255, 0, 255)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        label = f"{m['fruit']} x={m['x']:.3f} y={m['y']:.3f}" + (" OK" if ok else "")
        cv2.putText(frame, label, (x1, y1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--robot", action="store_true", help="envoyer les cibles au robot")
    args = ap.parse_args()

    cam = FrameReader(config.CAMERA_URL).start()
    detector = FruitDetector()
    H = load_homography(config.CALIB_FILE)
    stability = StabilityChecker()

    robot = None
    if args.robot:
        from robot.robot import Robot   # TODO partie robot : classe avec sort_one(fruit, x, y)
        robot = Robot()

    last_print = 0
    last_id = 0
    print("q = quitter")
    while True:
        frame, frame_id = cam.read()
        if frame is None or frame_id == last_id:   # pas de nouvelle image -> on n'appelle pas YOLO
            if cv2.waitKey(5) & 0xFF == ord("q"):
                break
            continue
        last_id = frame_id

        # 1. Détection (pixels) -> 2. position réelle (mètres)
        dets_px = detector.detect(frame)
        dets_m = []
        for d in dets_px:
            x, y = pixel_to_robot(H, d["u"], d["v"])
            x, y = correct_height(x, y, config.CAMERA_POS_M, config.FRUIT_CENTER_HEIGHT_M)
            dets_m.append({"fruit": d["fruit"], "x": x, "y": y, "conf": d["conf"]})

        # 3. Validation (zone + immobile + isolé) -> 4. choix
        stability.add(dets_m)
        valid = stability.stable_fruits()
        target = choose(valid)

        draw(frame, dets_px, dets_m, valid, target)
        cv2.imshow("main", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

        if target is None:
            continue

        # 5. Cible validée -> robot
        if robot is None:
            if time.time() - last_print > 1.0:
                print(f"[CIBLE] {target['fruit']} x={target['x']:.3f} y={target['y']:.3f}")
                last_print = time.time()
            continue

        print(f"[PICK] {target['fruit']} x={target['x']:.3f} y={target['y']:.3f}")
        ok = robot.sort_one(target["fruit"], target["x"], target["y"])   # bloquant
        if not ok:
            print("[ERREUR robot] tri échoué -> arrêt")
            break
        stability.reset()

    cam.stop()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
