"""The one contract every detector follows. A future YOLO class implements the same."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


class DetectionError(Exception):
    """The detector could not process the photo."""


@dataclass
class RawDetection:
    class_name: str
    confidence: float  # 0 to 1
    # Pixels of the stored photo, origin at the top left.
    x1: int
    y1: int
    x2: int
    y2: int
    # Outline of the damage as [[x, y], ...] in the same pixels (a segmentation model gives it).
    polygon: list | None = None


@dataclass
class DetectionResult:
    detections: list = field(default_factory=list)  # classes, confidences, boxes, optional outlines


class DetectionProvider(ABC):
    name: str
    model_name: str
    model_version: str
    is_simulated: bool

    @abstractmethod
    def detect(self, image_path: str, category: str) -> DetectionResult:
        """Find damage in one photo. Raise DetectionError if it cannot be processed."""
