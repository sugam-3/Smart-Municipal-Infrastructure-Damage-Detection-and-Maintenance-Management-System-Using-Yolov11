"""Damage detection. The rest of the app only uses get_provider() and the types in base."""
from flask import current_app

from app.detection.base import DetectionError, DetectionProvider, DetectionResult, RawDetection
from app.detection.mock import MockDetectionProvider

PROVIDERS = ("mock", "yolo")


def get_provider():
    name = current_app.config["DETECTION_PROVIDER"]
    if name == "mock":
        return MockDetectionProvider(current_app.config["MOCK_DETECTION_MODE"])
    if name == "yolo":
        from app.detection.yolo import YoloDetectionProvider  # imported only when used

        return YoloDetectionProvider(
            current_app.config["YOLO_MODEL_PATH"], current_app.config["YOLO_CONFIDENCE"])
    raise RuntimeError(f"Unknown DETECTION_PROVIDER: {name}")


__all__ = [
    "DetectionError", "DetectionProvider", "DetectionResult",
    "MockDetectionProvider", "PROVIDERS", "RawDetection", "get_provider",
]
