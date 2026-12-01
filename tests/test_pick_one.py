"""Test : la caméra trouve UNE pomme validée, le robot la prend, étape par étape.

Depuis la racine du projet :
    python -m tests.test_pick_one
"""
import time

import cv2

from robot.robot import Robot
from vision import config
from vision.calibration import correct_height, load_homography, pixel_to_robot
from vision.camera import FrameReader
from vision.detector import FruitDetector
from vision.stability import StabilityChecker


def find_target(cam, detector, H, stability, timeout=30):
    """Observe jusqu'à trouver un fruit validé. Renvoie {"fruit", "x", "y"} ou None."""
    stability.reset()
    last_id, t0 = 0, time.time()
    while time.time() - t0 < timeout:
        frame, frame_id = cam.read()
        if frame is None or frame_id == last_id:
            cv2.waitKey(5)
            continue
        last_id = frame_id
        dets = []
        for d in detector.detect(frame):
            x, y = pixel_to_robot(H, d["u"], d["v"])
            x, y = correct_height(x, y, config.CAMERA_POS_M, config.FRUIT_CENTER_HEIGHT_M)
            dets.append({"fruit": d["fruit"], "x": x, "y": y, "conf": d["conf"]})
            x1, y1, x2, y2 = map(int, d["box"])
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 200, 255), 2)
        stability.add(dets)
        cv2.imshow("test pick", frame)
        cv2.waitKey(1)
        valid = stability.stable_fruits()
        if valid:
            return min(valid, key=lambda f: f["x"] ** 2 + f["y"] ** 2)
    return None


def main():
    H = load_homography(config.CALIB_FILE)
    detector = FruitDetector()
    stability = StabilityChecker()
    cam = FrameReader(config.CAMERA_URL).start()
    robot = Robot()

    try:
        robot.go_home()
        print("Pose une pomme dans la zone, immobile...")
        t = find_target(cam, detector, H, stability)
        if t is None:
            print("Aucun fruit validé en 30 s.")
            return
        print(f"\nCible : {t['fruit']}  x={t['x']:.3f}  y={t['y']:.3f}")

        if input("1/3 Survoler la cible ? [o/N] ").lower() != "o":
            return
        robot.hover(t["x"], t["y"])
        print("   -> La pince est-elle bien AU-DESSUS du fruit ?")

        if input("2/3 Descendre et prendre ? [o/N] ").lower() != "o":
            robot.go_home()
            return
        robot.pick(t["x"], t["y"])

        if input("3/3 Déposer dans la boîte ? [o/N] ").lower() != "o":
            robot.go_home()
            return
        robot.place(t["fruit"])
        robot.go_home()
        print("Terminé.")
    except Exception as e:
        print("ERREUR :", e)
    finally:
        robot.close()
        cam.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
