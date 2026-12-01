"""Validates fruits before sending them to the robot.

A fruit is VALID if:
  1. it is inside the pick zone (rectangle formed by the ArUco markers, with a margin),
  2. it is still: during the last config.STABLE_TIME_S seconds, in at least 80 % of
     the frames, there was a fruit of the same class within config.STABLE_TOL_M of
     its current position,
  3. no other fruit is closer than config.MIN_SEPARATION_M (safe grasp).

A fruit that meets 1 and 2 but not 3 is "BLOCKED" (too close to another one).
"""
import json
import math
import time

from vision import config

MIN_RATIO = 0.8
MIN_FRAMES = 5
ZONE_MARGIN_M = 0.02


def load_zone(marker_file=config.MARKER_FILE):
    """Rectangle (xmin, xmax, ymin, ymax) of the ArUco markers, shrunk by a margin."""
    with open(marker_file) as f:
        pts = list(json.load(f).values())
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs) + ZONE_MARGIN_M, max(xs) - ZONE_MARGIN_M,
            min(ys) + ZONE_MARGIN_M, max(ys) - ZONE_MARGIN_M)


class StabilityChecker:
    def __init__(self, zone=None):
        self.history = []   # [(time, [{"fruit", "x", "y", "conf"}, ...]), ...]
        self.zone = zone or load_zone()

    def in_zone(self, d):
        xmin, xmax, ymin, ymax = self.zone
        return xmin <= d["x"] <= xmax and ymin <= d["y"] <= ymax

    def add(self, detections_m, now=None):
        """Add the detections (in meters) of the current frame."""
        now = time.time() if now is None else now
        self.history.append((now, detections_m))
        while self.history and now - self.history[0][0] > config.STABLE_TIME_S:
            self.history.pop(0)

    def _is_still(self, d):
        hits = sum(
            any(o["fruit"] == d["fruit"] and
                math.hypot(o["x"] - d["x"], o["y"] - d["y"]) < config.STABLE_TOL_M
                for o in dets)
            for _, dets in self.history)
        return hits / len(self.history) >= MIN_RATIO

    def evaluate(self):
        """Return (valid, blocked).
        valid:   fruits ready to be picked.
        blocked: still fruits inside the zone, but too close to another one;
                 each also has "gap" = distance (m) to the nearest fruit."""
        if len(self.history) < MIN_FRAMES:
            return [], []
        latest = self.history[-1][1]
        valid, blocked = [], []
        for d in latest:
            if not self.in_zone(d) or not self._is_still(d):
                continue
            gap = min((math.hypot(o["x"] - d["x"], o["y"] - d["y"])
                       for o in latest if o is not d), default=math.inf)
            if gap >= config.MIN_SEPARATION_M:
                valid.append(d)
            else:
                blocked.append({**d, "gap": gap})
        return valid, blocked

    def stable_fruits(self):
        """Valid fruits: [{"fruit", "x", "y", "conf"}, ...]."""
        return self.evaluate()[0]

    def reset(self):
        """Call after each robot pick."""
        self.history.clear()
