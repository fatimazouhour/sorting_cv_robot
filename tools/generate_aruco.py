"""Génère les 4 marqueurs ArUco (ids 0 à 3, dictionnaire DICT_4X4_50) sur une page A4.
    python generate_aruco.py
-> crée aruco_A4.png : imprimer à 100 % (sans "ajuster à la page").
Chaque marqueur fait 6 cm de côté sur papier.
"""
import cv2
import numpy as np

DPI = 300
CM = DPI / 2.54
MARKER_CM = 6
IDS = [0, 1, 2, 3]

dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
side = int(MARKER_CM * CM)
page = np.full((int(29.7 * CM), int(21.0 * CM)), 255, np.uint8)  # A4 portrait, blanc

positions = [(2, 2), (11, 2), (2, 14), (11, 14)]  # coins haut-gauche des marqueurs, en cm
for mid, (cx, cy) in zip(IDS, positions):
    m = cv2.aruco.generateImageMarker(dictionary, mid, side)
    x, y = int(cx * CM), int(cy * CM)
    page[y:y + side, x:x + side] = m
    cv2.putText(page, f"ID {mid}", (x, y + side + 80),
                cv2.FONT_HERSHEY_SIMPLEX, 2, 0, 4)

cv2.imwrite("aruco_A4.png", page)
print("aruco_A4.png créé : imprimer à 100 %, puis découper les 4 marqueurs.")
