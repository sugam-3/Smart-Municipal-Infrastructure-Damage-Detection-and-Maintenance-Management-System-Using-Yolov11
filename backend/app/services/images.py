"""Where photos are kept on disk and who may open them."""
import hashlib
from pathlib import Path
from uuid import uuid4

from flask import current_app

from app.extensions import db
from app.models import Image
from app.utils.errors import ApiError
from app.utils.images import clean_photo
from app.utils.time import utcnow


def prepare(upload):
    """Read and check an uploaded file before anything is written."""
    limit = current_app.config["MAX_PHOTO_BYTES"]
    # One byte over the limit is enough to know the file is too big.
    return clean_photo(upload.stream.read(limit + 1), limit)


def file_on_disk(image):
    return Path(current_app.config["UPLOAD_FOLDER"]) / image.file_path


def store(photo, uploader, kind="inspection", **owner):
    """Write the file and return its database row. The caller commits."""
    content, width, height = photo
    now = utcnow()
    # A random name: the user's file name is never used to build a path.
    image = Image(
        file_path=f"{kind}/{now:%Y/%m}/{uuid4().hex}.jpg",
        mime_type="image/jpeg",
        size_bytes=len(content),
        width=width,
        height=height,
        sha256=hashlib.sha256(content).hexdigest(),
        uploaded_by=uploader.id,
        kind=kind,
        **owner,
    )
    path = file_on_disk(image)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    db.session.add(image)
    return image


def remove_file(image):
    """Used when saving the record failed, so no stray file is left behind."""
    file_on_disk(image).unlink(missing_ok=True)


def get_image(user, image_id):
    """A photo is visible to whoever may see its inspection."""
    image = db.session.get(Image, image_id)
    inspection = None
    if image is not None:
        inspection = image.inspection or image.task.inspection
    if inspection is None or inspection.deleted_at is not None:
        raise ApiError(404, "image_not_found", "That photo does not exist.")
    if user.role == "officer" and not any(
        t.assigned_to == user.id for t in inspection.tasks
    ):
        raise ApiError(403, "forbidden", "You can only open photos for your own tasks.")
    if not file_on_disk(image).is_file():
        raise ApiError(404, "file_missing", "The photo file is missing on the server.")
    return image
