"""The YOLO provider, tested with a stand-in model (no PyTorch, no weights needed), plus
polygon storage and the guards that keep the provider off until a model exists."""
import numpy as np
import pytest

from app import create_app
from app.detection import DetectionError
from app.detection.base import DetectionResult, RawDetection
from app.detection.yolo import YoloDetectionProvider, check_class_names
from app.extensions import db
from app.models import Detection
from app.services import detection as detection_service
from app.services.measurement import polygon_area_mm2
from test_measurement import mark
from test_reports import client, engineer  # noqa: F401
from test_severity_override import first_detection

NAMES = {0: "Pothole", 1: "Road Crack", 2: "Building Crack", 3: "Bridge Crack"}


class Box:
    def __init__(self, rows):
        self.cls = np.array([r[0] for r in rows])
        self.conf = np.array([r[1] for r in rows])
        self.xyxy = np.array([r[2] for r in rows], dtype=float)

    def __len__(self):
        return len(self.cls)


class Masks:
    def __init__(self, xy):
        self.xy = xy


class Result:
    def __init__(self, rows, outlines=None, names=NAMES):
        self.names = names
        self.boxes = Box(rows) if rows else None
        self.masks = Masks(outlines) if outlines is not None else None


class FakeModel:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def predict(self, path, **kwargs):
        self.calls.append(kwargs)
        return [self.result]


@pytest.fixture
def photo(tmp_path):
    import cv2
    path = tmp_path / "p.jpg"
    cv2.imwrite(str(path), np.full((480, 640, 3), 120, dtype=np.uint8))
    return str(path)


def provider(result, tmp_path, confidence=0.3):
    weights = tmp_path / "best.pt"
    weights.write_bytes(b"fake weights")
    return YoloDetectionProvider(weights, confidence, model=FakeModel(result))


def test_identity_and_version_follow_the_weights(tmp_path):
    p = provider(Result([]), tmp_path)
    assert (p.name, p.is_simulated, p.model_name) == ("yolo", False, "best")
    first = p.model_version
    (tmp_path / "best.pt").write_bytes(b"other weights")
    assert YoloDetectionProvider(tmp_path / "best.pt").model_version != first


def test_boxes_polygons_and_category_filter(tmp_path, photo):
    outline = np.array([[10, 10], [110, 12], [100, 90], [12, 80]], dtype=float)
    rows = [(0, 0.91, [10, 10, 110, 90]), (3, 0.99, [200, 200, 300, 260]), (1, 0.6, [0, 0, 700, 20])]
    p = provider(Result(rows, [outline, outline, outline]), tmp_path)
    found = p.detect(photo, "road").detections
    assert [d.class_name for d in found] == ["Pothole", "Road Crack"]  # bridge crack dropped, best first
    pothole = found[0]
    assert (pothole.x1, pothole.y1, pothole.x2, pothole.y2) == (10, 10, 110, 90)
    assert pothole.confidence == 0.91 and len(pothole.polygon) == 4
    wide = found[1]
    assert wide.x2 == 640  # clamped to the photo
    assert p.detect(photo, "bridge").detections[0].class_name == "Bridge Crack"
    assert p._model.calls[0]["conf"] == 0.3


def test_no_masks_means_no_polygon_and_no_boxes_means_none(tmp_path, photo):
    p = provider(Result([(0, 0.8, [5, 5, 50, 50])]), tmp_path)
    assert p.detect(photo, "road").detections[0].polygon is None
    assert provider(Result([]), tmp_path).detect(photo, "road").detections == []


def test_unknown_classes_and_bad_photo_are_errors(tmp_path, photo):
    with pytest.raises(DetectionError):
        check_class_names(["Pothole", "Dog"])
    bad = provider(Result([(0, 0.9, [1, 1, 9, 9])], names={0: "Dog"}), tmp_path)
    with pytest.raises(DetectionError):
        bad.detect(photo, "road")
    with pytest.raises(DetectionError):
        provider(Result([]), tmp_path).detect(str(tmp_path / "missing.jpg"), "road")


def test_large_outlines_are_thinned(tmp_path, photo):
    angles = np.linspace(0, 2 * np.pi, 1000)
    outline = np.stack([320 + 100 * np.cos(angles), 240 + 100 * np.sin(angles)], axis=1)
    p = provider(Result([(0, 0.9, [220, 140, 420, 340])], [outline]), tmp_path)
    assert len(p.detect(photo, "road").detections[0].polygon) == 200


def test_polygon_area_arithmetic():
    square = [[0, 0], [100, 0], [100, 100], [0, 100]]
    assert polygon_area_mm2(None, square) is None
    assert polygon_area_mm2(2.0, None) is None
    assert polygon_area_mm2(2.0, square) == 40000  # 100 x 100 px at 2 mm per px


class WithOutline:
    name, model_name, model_version, is_simulated = "yolo", "best", "abc", False

    def detect(self, path, category):
        square = [[100, 100], [300, 100], [300, 300], [100, 300]]
        return DetectionResult([RawDetection("Pothole", 0.9, 100, 100, 300, 300, square)])


def test_polygon_is_stored_returned_and_measured(client, engineer, monkeypatch):
    monkeypatch.setattr(detection_service, "get_provider", lambda: WithOutline())
    _, headers = engineer
    from test_inspections import ROAD, photo_bytes, send
    item = send(client, headers, ROAD, photo_bytes(800, 600)).get_json()["data"]
    body = client.get(f"/api/inspections/{item['id']}/detections", headers=headers).get_json()["data"]
    assert body["is_simulated"] is False and body["provider"] == "yolo"
    d = body["detections"][0]
    assert d["polygon"] == [[100, 100], [300, 100], [300, 300], [100, 300]] and d["area_mm2"] is None
    assert mark(client, headers, item, x1=100, y1=100, x2=300, y2=100, length_mm=400).status_code == 200
    d = client.get(f"/api/inspections/{item['id']}/detections", headers=headers).get_json()["data"]["detections"][0]
    assert d["area_mm2"] == 160000  # 200 px square at 2 mm per px = 400 x 400 mm


def test_mock_detections_have_no_polygon(client, engineer):
    _, headers = engineer
    item, found = first_detection(client, headers)
    d = client.get(f"/api/inspections/{item['id']}/detections", headers=headers).get_json()["data"]["detections"][0]
    assert d["polygon"] is None and d["area_mm2"] is None


def test_config_refuses_yolo_without_a_model_file(monkeypatch, tmp_path):
    monkeypatch.setenv("DETECTION_PROVIDER", "yolo")
    monkeypatch.setenv("YOLO_MODEL_PATH", str(tmp_path / "missing.pt"))
    with pytest.raises(RuntimeError, match="YOLO_MODEL_PATH"):
        create_app({"TESTING": True})
    monkeypatch.setenv("DETECTION_PROVIDER", "other")
    with pytest.raises(RuntimeError, match="mock or yolo"):
        create_app({"TESTING": True})
