import struct
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.extensions import db
from app.models import Image, Inspection, MaintenanceTask
from test_inspections import ROAD, create, person, photo_bytes, send


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def engineer(client):
    return person(client, "engineer")


def stored_files(app):
    return [p for p in Path(app.config["UPLOAD_FOLDER"]).rglob("*") if p.is_file()]


def with_camera_tag(jpeg, orientation):
    """Add the EXIF tag a phone writes when it is held sideways."""
    tiff = b"MM\x00*\x00\x00\x00\x08\x00\x01"
    tiff += struct.pack(">HHIHH", 0x0112, 3, 1, orientation, 0) + b"\x00\x00\x00\x00"
    body = b"Exif\x00\x00" + tiff
    return jpeg[:2] + b"\xff\xe1" + struct.pack(">H", len(body) + 2) + body + jpeg[2:]


def test_photo_is_saved_and_served(app, client, engineer):
    data = create(client, engineer[1])
    image = data["images"][0]
    assert (image["width"], image["height"], image["kind"]) == (640, 480, "inspection")
    assert len(stored_files(app)) == 1

    response = client.get(image["url"], headers=engineer[1])
    assert response.status_code == 200 and response.mimetype == "image/jpeg"
    assert "private" in response.headers["Cache-Control"]
    assert response.data.startswith(b"\xff\xd8\xff")
    assert client.get(image["url"]).status_code == 401


def test_png_becomes_jpeg_and_large_photos_shrink(client, engineer):
    response = send(client, engineer[1], ROAD, photo_bytes(4000, 3000, ".png"), "a.png")
    image = response.get_json()["data"]["images"][0]
    assert (image["width"], image["height"]) == (2048, 1536)


def test_sideways_photo_is_turned_and_camera_data_removed(client, engineer):
    sideways = with_camera_tag(photo_bytes(640, 480), 6)
    image = send(client, engineer[1], ROAD, sideways).get_json()["data"]["images"][0]
    assert (image["width"], image["height"]) == (480, 640)
    saved = client.get(image["url"], headers=engineer[1]).data
    assert b"Exif" not in saved
    assert cv2.imdecode(np.frombuffer(saved, np.uint8), 1).shape[:2] == (640, 480)


@pytest.mark.parametrize(
    "content, status",
    [
        (b"", 422),
        (b"GIF89a-not-allowed", 415),
        (b"<script>alert(1)</script>", 415),
        (b"\xff\xd8\xff-broken", 422),
        (photo_bytes(100, 100), 422),
        (b"\xff\xd8\xff" + b"0" * (10 * 1024 * 1024), 413),
        (b"\xff\xd8\xff" + b"0" * (12 * 1024 * 1024), 413),
    ],
    ids=["empty", "gif", "script", "broken", "tiny", "over-limit", "huge-request"],
)
def test_bad_files_leave_nothing_behind(app, client, engineer, content, status):
    response = send(client, engineer[1], ROAD, content)
    assert response.status_code == status, response.get_json()
    assert response.get_json()["error"]["code"]
    assert Inspection.query.count() == 0 and Image.query.count() == 0
    assert stored_files(app) == []


def test_photo_is_required(client, engineer):
    fields = {k: str(v) for k, v in ROAD.items()}
    response = client.post("/api/inspections", data=fields, headers=engineer[1],
                           content_type="multipart/form-data")
    assert response.status_code == 422
    assert "photo" in response.get_json()["error"]["fields"]


def test_blank_boxes_are_ignored(client, engineer):
    data = create(client, engineer[1], ward_no="", address="", gps_accuracy_m="")
    assert data["ward_no"] is None and data["address"] is None


def test_retry_keeps_one_photo(app, client, engineer):
    body = {**ROAD, "client_request_id": "6f1c2a9e-0000-4000-8000-000000000002"}
    send(client, engineer[1], body)
    send(client, engineer[1], body)
    assert len(stored_files(app)) == 1


def test_officer_sees_photos_only_for_own_task(client, engineer):
    item = create(client, engineer[1])
    officer, headers = person(client, "officer")
    url = item["images"][0]["url"]
    assert client.get(url, headers=headers).status_code == 403
    db.session.add(MaintenanceTask(
        reference_code="MT-T-1", inspection_id=item["id"], created_by=engineer[0].id,
        assigned_to=officer.id, status="assigned",
    ))
    db.session.commit()
    assert client.get(url, headers=headers).status_code == 200


def test_deleted_inspection_hides_its_photo(client, engineer):
    item = create(client, engineer[1])
    client.delete(f"/api/inspections/{item['id']}", headers=engineer[1])
    assert client.get(item["images"][0]["url"], headers=engineer[1]).status_code == 404
    assert client.get("/api/images/999", headers=engineer[1]).status_code == 404
