"""Lecture du flux caméra (ESP32-CAM ou webcam) dans un thread.
Garde uniquement la DERNIÈRE image -> pas de retard qui s'accumule.
Code repris de fruit-sorting/yolo.py.

Usage :
    from vision.camera import FrameReader
    cam = FrameReader(config.CAMERA_URL).start()
    frame, frame_id = cam.read()
"""
import os
import threading
import time

os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "fflags;nobuffer|flags;low_delay")
import cv2  # noqa: E402


class FrameReader:
    """Continuously reads the camera in another thread and keeps only the latest frame."""

    def __init__(self, source):
        self.source = source
        self.cap = None
        self.frame = None
        self.frame_id = 0
        self.lock = threading.Lock()
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)

    def _open(self):
        cap = cv2.VideoCapture(self.source)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # not every backend honors this, but it helps
        return cap

    def _loop(self):
        self.cap = self._open()
        while self.running:
            if not self.cap.isOpened():
                time.sleep(1.0)
                self.cap = self._open()
                continue
            ok, frame = self.cap.read()
            if not ok:
                self.cap.release()
                time.sleep(0.5)
                self.cap = self._open()
                continue
            with self.lock:
                self.frame = frame
                self.frame_id += 1

    def start(self):
        self.thread.start()
        return self

    def read(self):
        with self.lock:
            if self.frame is None:
                return None, 0
            return self.frame.copy(), self.frame_id

    def stop(self):
        self.running = False
        self.thread.join(timeout=2.0)
        if self.cap is not None:
            self.cap.release()
