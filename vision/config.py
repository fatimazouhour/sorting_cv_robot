"""Réglages de la partie vision (caméra + modèle + calibration)."""

# --- Caméra ---
CAMERA_URL = "http://192.168.137.196:81/stream"   # change si l IP de la caméra change

# --- Modèle ---
MODEL_PATH = "models/yolo11s.pt"   # les poids ne sont pas sur GitHub (.gitignore)
TARGET_FRUITS = ["apple", "orange"]
CONFIDENCE_THRESHOLD = 0.3
IMGSZ = 640

# --- Calibration ---
MARKER_FILE = "data/marker.json"   # positions mesurées des ArUco (m, repère robot)
CALIB_FILE = "data/calib.json"     # généré par vision/calibration.py

# --- Stabilité (fruit immobile ?) ---
STABLE_TIME_S = 1.5     # durée d'observation
STABLE_TOL_M = 0.015    # déplacement toléré (1,5 cm)
MIN_SEPARATION_M = 0.06 # ignorer un fruit trop proche d'un autre

# --- Correction caméra inclinée (hauteur du fruit) ---
# Position de l'OBJECTIF de la caméra dans le repère robot, en mètres :
# (x, y, hauteur au-dessus de la table). None = pas de correction.
CAMERA_POS_M = None            # ex : (0.25, -0.45, 0.45)
FRUIT_CENTER_HEIGHT_M = 0.035  # hauteur du centre d'un fruit (~ son rayon)
