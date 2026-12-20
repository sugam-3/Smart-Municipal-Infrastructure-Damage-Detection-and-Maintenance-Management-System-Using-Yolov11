"""Runs a trained YOLO segmentation model. Off until DETECTION_PROVIDER=yolo and a model file exist.

The model must use exactly these class names (the AI team's dataset guide says the same):
Pothole, Road Crack, Building Crack, Bridge Crack. A detection is kept only if its class
belongs to the inspection's category (road: Pothole and Road Crack; building: Building Crack;
bridge: Bridge Crack), so a photo of a bridge never reports a pothole.
"""
import hashlib
from pathlib import Path

import cv2

from app import constants as c
from app.detection.base import DetectionError, DetectionProvider, DetectionResult, RawDetection

CATEGORY_CLASSES = {
    "road": ("Pothole", "Road Crack"),
    "building": ("Building Crack",),
    "bridge": ("Bridge Crack",),
}
MAX_DETECTIONS = 20
MAX_POLYGON_POINTS = 200
_loaded = {}  # weights are loaded once per process


def _load(path):
    if path not in _loaded:
        try:
            from ultralytics import YOLO  # not installed in the normal setup
        except ImportError as error:
            raise DetectionError("The model library is not installed (pip install -r requirements-model.txt).") from error
        try:
            _loaded[path] = YOLO(path)
        except Exception as error:
            raise DetectionError("The model file could not be loaded.") from error
    return _loaded[path]


def check_class_names(names):
    """The model's class names must all be ones the system knows."""
    unknown = sorted(set(names) - set(c.DAMAGE_CLASSES))
    if unknown:
        raise DetectionError(f"The model has classes the system does not know: {', '.join(unknown)}.")


def _thin(points):
    """Keep an outline small: at most MAX_POLYGON_POINTS points."""
    if len(points) <= MAX_POLYGON_POINTS:
        return points
    step = len(points) / MAX_POLYGON_POINTS
    return [points[int(i * step)] for i in range(MAX_POLYGON_POINTS)]


class YoloDetectionProvider(DetectionProvider):
    name = "yolo"
    is_simulated = False

    def __init__(self, weights_path, confidence=0.25, model=None):
        self.weights_path = str(weights_path)
        self.confidence = confidence
        self._model = model  # tests hand in a stand-in model
        self.model_name = Path(self.weights_path).stem
        digest = hashlib.sha256()
        try:
            with open(self.weights_path, "rb") as file:
                for block in iter(lambda: file.read(1 << 20), b""):
                    digest.update(block)
            self.model_version = digest.hexdigest()[:10]  # changes whenever the weights change
        except OSError:
            self.model_version = "unknown"

    def detect(self, image_path, category):
        picture = cv2.imread(image_path)
        if picture is None:
            raise DetectionError("The photo could not be read.")
        height, width = picture.shape[:2]
        model = self._model or _load(self.weights_path)
        try:
            results = model.predict(image_path, conf=self.confidence, imgsz=640, verbose=False)
        except Exception as error:
            raise DetectionError("The model could not process the photo.") from error
        if not results:
            return DetectionResult()
        result = results[0]
        names = result.names
        check_class_names(names.values() if isinstance(names, dict) else names)

        allowed = CATEGORY_CLASSES[category]
        boxes = result.boxes
        count = 0 if boxes is None else len(boxes.cls)
        outlines = result.masks.xy if getattr(result, "masks", None) is not None else None
        found = []
        for i in range(count):
            class_name = names[int(boxes.cls[i])]
            if class_name not in allowed:
                continue
            x1, y1, x2, y2 = (float(v) for v in boxes.xyxy[i])
            x1, y1 = max(0, round(x1)), max(0, round(y1))
            x2, y2 = min(width, round(x2)), min(height, round(y2))
            if x2 <= x1 or y2 <= y1:
                continue
            polygon = None
            if outlines is not None and i < len(outlines) and len(outlines[i]) >= 3:
                polygon = _thin([[min(max(round(float(x)), 0), width), min(max(round(float(y)), 0), height)]
                                 for x, y in outlines[i]])
            found.append(RawDetection(class_name, round(float(boxes.conf[i]), 4), x1, y1, x2, y2, polygon))
        found.sort(key=lambda d: d.confidence, reverse=True)
        return DetectionResult(found[:MAX_DETECTIONS])
