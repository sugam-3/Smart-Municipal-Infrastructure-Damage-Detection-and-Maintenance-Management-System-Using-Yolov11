"""Checking and cleaning uploaded photos; placeholder pictures for sample data."""
import os
import struct
import zlib

# Must be set before OpenCV loads. A small file can claim an enormous picture
# that would use up all the memory when decoded.
os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS", str(60_000_000))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from app.utils.errors import ApiError  # noqa: E402

SIGNATURES = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")  # JPEG, PNG
MIN_SIDE = 200
MAX_SIDE = 2048


def _refuse(status, code, message):
    return ApiError(status, code, message, {"photo": [message]})


def clean_photo(data, max_bytes):
    """Check an upload and return (jpeg_bytes, width, height).

    The picture is decoded and saved again, so only pixels are kept: camera
    details, hidden GPS tags and anything appended to the file are dropped.
    """
    if not data:
        raise _refuse(422, "empty_photo", "The photo file is empty.")
    if len(data) > max_bytes:
        limit = max_bytes // (1024 * 1024)
        raise _refuse(413, "photo_too_large", f"The photo must be {limit} MB or smaller.")
    # Judge by the content; the file name and declared type can say anything.
    if not data.startswith(SIGNATURES):
        raise _refuse(415, "unsupported_type", "Use a JPEG or PNG photo.")
    try:
        # IMREAD_COLOR also turns the picture upright using the camera's tag.
        picture = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error:
        picture = None
    if picture is None:
        raise _refuse(422, "invalid_photo", "The photo is damaged or far too large.")

    height, width = picture.shape[:2]
    if min(width, height) < MIN_SIDE:
        raise _refuse(422, "photo_too_small",
                      f"The photo must be at least {MIN_SIDE} pixels on each side.")
    if max(width, height) > MAX_SIDE:
        scale = MAX_SIDE / max(width, height)
        width, height = round(width * scale), round(height * scale)
        picture = cv2.resize(picture, (width, height), interpolation=cv2.INTER_AREA)

    ok, encoded = cv2.imencode(".jpg", picture, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if not ok:
        raise _refuse(422, "invalid_photo", "The photo could not be processed.")
    return encoded.tobytes(), width, height


def placeholder_png(width, height, box):
    """A grey PNG with one darker rectangle at box = (x1, y1, x2, y2)."""
    x1, y1, x2, y2 = box
    plain = b"\x00" + bytes([190]) * width  # 0 = no PNG row filter
    marked = b"\x00" + bytes([190]) * x1 + bytes([90]) * (x2 - x1)
    marked += bytes([190]) * (width - x2)
    rows = b"".join(marked if y1 <= y < y2 else plain for y in range(height))

    def chunk(kind, data):
        checksum = zlib.crc32(kind + data)
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", checksum)

    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)  # 8-bit grey
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )
