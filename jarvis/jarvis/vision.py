"""Object recognition from the helmet camera (SEN-006 IMX219 USB).

Detection only names and locates things for the HUD and for "what am I looking at". It
never drives an actuator. On the Jetson, export YOLO to TensorRT once (S40):
    yolo export model=yolov8n.pt format=engine half=True
and point vision.model at the .engine file. yolov8n at 640 px is expected to run well above
15 FPS on Orin Nano (estimate; measure in S40).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Detection:
    label: str
    conf: float
    box: tuple[float, float, float, float]   # x0, y0, x1, y1 normalised 0..1

    @property
    def centre_x(self) -> float:
        return (self.box[0] + self.box[2]) / 2

    @property
    def area(self) -> float:
        return max(0.0, self.box[2] - self.box[0]) * max(0.0, self.box[3] - self.box[1])


def describe(dets: list[Detection], limit: int = 3) -> str:
    if not dets:
        return "I don't see anything I recognise."
    dets = sorted(dets, key=lambda d: (-d.area, -d.conf))[:limit]

    def where(d: Detection) -> str:
        return "to your left" if d.centre_x < 0.35 else "to your right" if d.centre_x > 0.65 else "ahead"
    parts = [f"a {d.label} {where(d)}" for d in dets]
    return "I see " + (", ".join(parts[:-1]) + " and " + parts[-1] if len(parts) > 1 else parts[0]) + "."


class SimDetector:
    def __init__(self, dets: list[Detection] | None = None):
        self.dets = dets if dets is not None else [Detection("person", 0.91, (0.40, 0.20, 0.60, 0.95)),
                                                   Detection("chair", 0.72, (0.05, 0.55, 0.25, 0.95))]

    def detect(self) -> list[Detection]:
        return list(self.dets)

    def close(self):
        pass


class YoloDetector:
    def __init__(self, cfg: dict, camera: int | str = 0):
        import cv2  # type: ignore
        from ultralytics import YOLO  # type: ignore
        v = cfg["vision"]
        self.model = YOLO(v["model"])
        self.min_conf = v["min_confidence"]
        self.keep = set(v.get("classes_of_interest") or [])
        self.cap = cv2.VideoCapture(camera)

    def detect(self) -> list[Detection]:
        ok, frame = self.cap.read()
        if not ok:
            return []
        h, w = frame.shape[:2]
        res = self.model(frame, verbose=False)[0]
        out = []
        for b in res.boxes:
            conf = float(b.conf[0])
            label = res.names[int(b.cls[0])]
            if conf < self.min_conf or (self.keep and label not in self.keep):
                continue
            x0, y0, x1, y1 = (float(v) for v in b.xyxy[0])
            out.append(Detection(label, conf, (x0 / w, y0 / h, x1 / w, y1 / h)))
        return out

    def close(self):
        self.cap.release()


def make_detector(cfg: dict, sim: bool):
    if sim:
        return SimDetector()
    try:
        return YoloDetector(cfg)
    except Exception:
        return SimDetector([])
