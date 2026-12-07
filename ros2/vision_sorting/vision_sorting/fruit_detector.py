"""Détection des fruits avec YOLO.

detect(frame) renvoie une liste :
    [{"fruit": "apple", "conf": 0.87, "u": 312.0, "v": 240.5, "box": (x1, y1, x2, y2)}, ...]
(u, v) = centre de la boîte en pixels.
"""
from ultralytics import YOLO

   
class FruitDetector:
    def __init__(self, model_path, fruits, conf, imgsz):
        self.model = YOLO(model_path)
        # ids of the wanted classes (e.g. apple = 47, orange = 49 in COCO)
        self.class_ids = [i for i, n in self.model.names.items() if n in fruits]
        self.conf = conf
        self.imgsz = imgsz

    def detect(self, frame):
        result = self.model(frame, classes=self.class_ids, conf=self.conf,
                            imgsz=self.imgsz, verbose=False)[0]
        detections = []
        for box in result.boxes:
            x1, y1, x2, y2 = (float(v) for v in box.xyxy[0])
            detections.append({
                "fruit": self.model.names[int(box.cls)],
                "conf": float(box.conf),
                "u": (x1 + x2) / 2,
                "v": (y1 + y2) / 2,
                "box": (x1, y1, x2, y2),
            })
        return detections
