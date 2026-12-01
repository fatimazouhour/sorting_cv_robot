"""Test vision complet SANS robot : YOLO -> position réelle (x, y) de chaque fruit.

Depuis la racine du projet :
    python -m tests.test_detect_xy
q = quitter
"""
import cv2

from vision import config
from vision.calibration import correct_height, load_homography, pixel_to_robot
from vision.camera import FrameReader
from vision.detector import FruitDetector


def main():
    H = load_homography(config.CALIB_FILE)
    detector = FruitDetector()
    cam = FrameReader(config.CAMERA_URL).start()
    print("q = quitter")
    last_id = 0

    while True:
        frame, frame_id = cam.read()
        if frame is None or frame_id == last_id:   # pas de nouvelle image -> on n'appelle pas YOLO
            if cv2.waitKey(5) & 0xFF == ord("q"):
                break
            continue
        last_id = frame_id

        for d in detector.detect(frame):
            x, y = pixel_to_robot(H, d["u"], d["v"])
            x, y = correct_height(x, y, config.CAMERA_POS_M, config.FRUIT_CENTER_HEIGHT_M)
            x1, y1, x2, y2 = map(int, d["box"])
            color = (0, 0, 255) if d["fruit"] == "apple" else (0, 165, 255)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.circle(frame, (int(d["u"]), int(d["v"])), 4, color, -1)
            cv2.putText(frame, f"{d['fruit']} {d['conf']:.2f}", (x1, y1 - 22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            cv2.putText(frame, f"x={x:.3f} y={y:.3f}", (x1, y1 - 6),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        cv2.imshow("Fruits -> position robot", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cam.stop()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
