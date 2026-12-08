"""Validates fruits before sending them to the robot (Rim, integration branch),
settings passed as arguments.

A fruit is VALID if:
  1. it is inside the pick zone (rectangle formed by the ArUco markers, with a margin),
  2. it is still: during the last config.STABLE_TIME_S seconds, in at least 80 % of
     the frames, there was a fruit of the same class within config.STABLE_TOL_M of
     its current position,
  3. no other fruit is closer than config.MIN_SEPARATION_M (safe grasp).

A fruit that meets 1 and 2 but not 3 is "BLOCKED" (too close to another one).
"""
import math
import time



def zone_from_markers(points, margin):
    """Rectangle (xmin, xmax, ymin, ymax) of the ArUco markers, shrunk by a margin."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return (min(xs) + margin, max(xs) - margin,
            min(ys) + margin, max(ys) - margin)

class StabilityChecker:
    def __init__(self, zone, stable_time, tolerance, min_separation, min_ratio, min_frames):
        self.min_ratio = min_ratio
        self.min_frames = min_frames
        
        self.history = []   # [(time, [{"fruit", "x", "y", "conf"}, ...]), ...]
        self.zone = zone
        self.stable_time = stable_time
        self.tolerance = tolerance
        self.min_separation = min_separation

    def in_zone(self, d):
        xmin, xmax, ymin, ymax = self.zone
        return xmin <= d["x"] <= xmax and ymin <= d["y"] <= ymax

    def add(self, detections_m, now=None):
        """Add the detections (in meters) of the current frame."""
        now = time.time() if now is None else now
        self.history.append((now, detections_m))
        while self.history and now - self.history[0][0] > self.stable_time:
            self.history.pop(0)

    def _is_still(self, d):
        hits = sum(
            any(o["fruit"] == d["fruit"] and
                math.hypot(o["x"] - d["x"], o["y"] - d["y"]) < self.tolerance
                for o in dets)
            for _, dets in self.history)
        return hits / len(self.history) >= self.min_ratio

    def evaluate(self):
        """Return (valid, blocked).
        valid:   fruits ready to be picked.
        blocked: still fruits inside the zone, but too close to another one;
                 each also has "gap" = distance (m) to the nearest fruit."""
        if len(self.history) < self.min_frames:
            return [], []
        latest = self.history[-1][1]
        valid, blocked = [], []
        for d in latest:
            if not self.in_zone(d) or not self._is_still(d):
                continue
            gap = min((math.hypot(o["x"] - d["x"], o["y"] - d["y"])
                       for o in latest if o is not d), default=math.inf)
            if gap >= self.min_separation:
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
