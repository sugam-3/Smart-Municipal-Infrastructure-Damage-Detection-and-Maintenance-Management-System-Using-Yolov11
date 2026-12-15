"""A stand-in detector. Its output is invented, never a real analysis of the photo."""
import hashlib
import random

import cv2

from app.detection.base import DetectionError, DetectionProvider, DetectionResult, RawDetection

CLASSES = {
    "road": ("Pothole", "Road Crack"),
    "building": ("Building Crack",),
    "bridge": ("Bridge Crack",),
}
MODES = ("normal", "no_damage", "failed")


class MockDetectionProvider(DetectionProvider):
    name = "mock"
    model_name = "mock"
    model_version = "1.0"
    is_simulated = True

    def __init__(self, mode="normal"):
        self.mode = mode

    def detect(self, image_path, category):
        if self.mode == "failed":
            raise DetectionError("Simulated failure (test setting).")
        picture = cv2.imread(image_path)
        if picture is None:
            raise DetectionError("The photo could not be read.")
        height, width = picture.shape[:2]
        if self.mode == "no_damage":
            return DetectionResult()

        # Seeded from the photo itself: the same photo always gives the same result.
        with open(image_path, "rb") as file:
            digest = hashlib.sha256(file.read()).digest()
        rng = random.Random(int.from_bytes(digest[:8], "big"))
        if rng.random() < 0.1:
            return DetectionResult()

        found = [self._box(rng, category, width, height)
                 for _ in range(2 if rng.random() < 0.3 else 1)]
        return DetectionResult(found)

    @staticmethod
    def _box(rng, category, width, height):
        class_name = rng.choice(CLASSES[category])
        if class_name == "Pothole":
            box_w = width * rng.uniform(0.08, 0.45)
            box_h = min(box_w * rng.uniform(0.6, 1.0), height * 0.9)
        elif rng.random() < 0.5:  # a crack running across the photo
            box_w = width * rng.uniform(0.15, 0.7)
            box_h = height * rng.uniform(0.03, 0.10)
        else:  # a crack running up the photo
            box_w = width * rng.uniform(0.03, 0.10)
            box_h = height * rng.uniform(0.15, 0.7)
        x1 = rng.uniform(0, width - box_w)
        y1 = rng.uniform(0, height - box_h)
        x2, y2 = round(x1 + box_w), round(y1 + box_h)
        x1, y1 = round(x1), round(y1)
        return RawDetection(class_name, round(rng.uniform(0.55, 0.97), 4),
                            x1, y1, max(x2, x1 + 1), max(y2, y1 + 1))
