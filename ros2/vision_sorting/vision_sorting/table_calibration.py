"""Calibration caméra -> table (repère du robot) avec 4 marqueurs ArUco.

Lancer depuis la racine du repo :
    python -m sorter.calibration --cam http://192.168.137.181:81/stream
    python -m sorter.calibration --cam 0          # webcam du PC pour tester

Avant : remplir data/marker.json avec la position mesurée (en mètres) du CENTRE
de chaque marqueur, dans le repère du robot (origine = centre du socle,
x = devant, y = gauche).

Touches :
    c : calculer et enregistrer la calibration (les 4 marqueurs doivent être vus)
    clic gauche : afficher la position réelle (x, y) du point cliqué
    q : quitter
"""
import argparse
import json
import os

import cv2
import numpy as np

ARUCO_DICT = cv2.aruco.DICT_4X4_50


# ---------- Utilisable par le reste du projet ----------

def load_homography(path):
    with open(path) as f:
        return np.array(json.load(f)["H"])


def pixel_to_robot(H, u, v):
    """Pixel (u, v) -> (x, y) en mètres dans le repère du robot."""
    p = cv2.perspectiveTransform(np.array([[[u, v]]], dtype=np.float32), H)
    return float(p[0, 0, 0]), float(p[0, 0, 1])


# ---------- Détection ArUco ----------

_detector = cv2.aruco.ArucoDetector(
    cv2.aruco.getPredefinedDictionary(ARUCO_DICT),
    cv2.aruco.DetectorParameters(),
)


def detect_markers(frame):
    """Retourne {id: (u, v)} = centre de chaque marqueur vu, en pixels."""
    corners, ids, _ = _detector.detectMarkers(frame)
    found = {}
    if ids is not None:
        for c, i in zip(corners, ids.flatten()):
            u, v = c[0].mean(axis=0)
            found[int(i)] = (float(u), float(v))
    return found


def compute_homography(found, marker_pos):
    ids = [i for i in marker_pos if i in found]
    if len(ids) < 4:
        return None, ids
    pix = np.float32([found[i] for i in ids])
    rob = np.float32([marker_pos[i] for i in ids])
    H, _ = cv2.findHomography(pix, rob)
    return H, ids


# ---------- Programme de calibration ----------

def open_camera(src):
    cap = cv2.VideoCapture(int(src) if str(src).isdigit() else src)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    if not cap.isOpened():
        raise SystemExit(f"Impossible d'ouvrir la caméra : {src}")
    return cap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cam", required=True, help="URL du flux ESP32 ou index webcam")
    ap.add_argument("--markers", required=True, help="marker.json")
    ap.add_argument("--out", required=True, help="calib.json written here")
    ap.add_argument("--auto", action="store_true", help="save as soon as all markers are seen")
    args = ap.parse_args()

    with open(args.markers) as f:
        marker_pos = {int(k): v for k, v in json.load(f).items()}

    H = load_homography(args.out) if os.path.exists(args.out) else None
    clicked = []
    cv2.namedWindow("calibration")
    cv2.setMouseCallback(
        "calibration",
        lambda e, x, y, *_: clicked.append((x, y)) if e == cv2.EVENT_LBUTTONDOWN else None,
    )

    cap = open_camera(args.cam)
    print("c = calibrer | clic = position réelle | q = quitter")
    saved = False
    while True:
        ok, frame = cap.read()
        if not ok:
            continue
        found = detect_markers(frame)
        for i, (u, v) in found.items():
            cv2.circle(frame, (int(u), int(v)), 6, (0, 255, 0), -1)
            cv2.putText(frame, f"ID {i}", (int(u) + 8, int(v) - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        status = f"Marqueurs vus : {sorted(found)}  |  calib : {'OK' if H is not None else 'non'}"
        cv2.putText(frame, status, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        if clicked:
            u, v = clicked[-1]
            cv2.drawMarker(frame, (u, v), (0, 0, 255), cv2.MARKER_CROSS, 20, 2)
            if H is not None:
                x, y = pixel_to_robot(H, u, v)
                cv2.putText(frame, f"x={x:.3f} y={y:.3f} m", (u + 10, v + 25),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        cv2.imshow("calibration", frame)
        k = cv2.waitKey(1) & 0xFF
        if k == ord("q"):
            break
        if k == ord("c") or (args.auto and not saved and len(found) >= len(marker_pos)):
            newH, ids = compute_homography(found, marker_pos)
            if newH is None:
                print(f"Il faut voir les 4 marqueurs. Vus : {ids}")
                continue
            H = newH
            with open(args.out, "w") as f:
                json.dump({"H": H.tolist(), "markers_px": {str(i): found[i] for i in ids}}, f, indent=2)
                saved = True
            print(f"Calibration saved in {args.out}. Click to check.")

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()


def correct_height(x, y, cam_pos, h):
    """Corrige (x, y) pour un point situé à la hauteur h au-dessus de la table.
    cam_pos = (xc, yc, H) : position de l'objectif de la caméra (H = hauteur)."""
    if cam_pos is None:
        return x, y
    xc, yc, H = cam_pos
    k = (H - h) / H
    return xc + (x - xc) * k, yc + (y - yc) * k
