"""Valide les fruits avant de les envoyer au robot.

Un fruit est VALIDÉ si :
  1. il est dans la zone de prise (rectangle formé par les ArUco, avec une marge),
  2. il est immobile : pendant les config.STABLE_TIME_S dernières secondes, dans au
     moins 80 % des images, il y avait un fruit de la même classe à moins de
     config.STABLE_TOL_M de sa position actuelle,
  3. aucun autre fruit n'est à moins de config.MIN_SEPARATION_M (prise sûre).
"""
import json
import math
import time

from vision import config

MIN_RATIO = 0.8
MIN_FRAMES = 5
ZONE_MARGIN_M = 0.02


def load_zone(marker_file=config.MARKER_FILE):
    """Rectangle (xmin, xmax, ymin, ymax) des ArUco, réduit d'une marge."""
    with open(marker_file) as f:
        pts = list(json.load(f).values())
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs) + ZONE_MARGIN_M, max(xs) - ZONE_MARGIN_M,
            min(ys) + ZONE_MARGIN_M, max(ys) - ZONE_MARGIN_M)


class StabilityChecker:
    def __init__(self, zone=None):
        self.history = []   # [(temps, [{"fruit", "x", "y", "conf"}, ...]), ...]
        self.zone = zone or load_zone()

    def in_zone(self, d):
        xmin, xmax, ymin, ymax = self.zone
        return xmin <= d["x"] <= xmax and ymin <= d["y"] <= ymax

    def add(self, detections_m, now=None):
        """Ajoute les détections (en mètres) de l'image actuelle."""
        now = time.time() if now is None else now
        self.history.append((now, detections_m))
        while self.history and now - self.history[0][0] > config.STABLE_TIME_S:
            self.history.pop(0)

    def stable_fruits(self):
        """Fruits validés : [{"fruit", "x", "y", "conf"}, ...]."""
        if len(self.history) < MIN_FRAMES:
            return []
        latest = self.history[-1][1]
        valid = []
        for d in latest:
            if not self.in_zone(d):
                continue
            too_close = any(o is not d and math.hypot(o["x"] - d["x"], o["y"] - d["y"])
                            < config.MIN_SEPARATION_M for o in latest)
            if too_close:
                continue
            hits = sum(
                any(o["fruit"] == d["fruit"] and
                    math.hypot(o["x"] - d["x"], o["y"] - d["y"]) < config.STABLE_TOL_M
                    for o in dets)
                for _, dets in self.history)
            if hits / len(self.history) >= MIN_RATIO:
                valid.append(d)
        return valid

    def reset(self):
        """À appeler après chaque prise du robot."""
        self.history.clear()
