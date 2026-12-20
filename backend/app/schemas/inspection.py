"""Requests and replies for inspections."""
from datetime import timedelta, timezone

from flask_smorest.fields import Upload
from marshmallow import (
    Schema,
    ValidationError,
    fields,
    pre_load,
    validate,
    validates,
    validates_schema,
)

from app import constants as c
from app.schemas.common import PageMeta, PageQuery, UtcDateTime
from app.utils.time import utcnow

category_rule = validate.OneOf(c.CATEGORIES)
source_rule = validate.OneOf(c.LOCATION_SOURCES)
latitude_rule = validate.Range(min=-90, max=90)
longitude_rule = validate.Range(min=-180, max=180)
accuracy_rule = validate.Range(min=0, max=100000)
ward_rule = validate.Range(min=1, max=99)
description_rule = validate.Length(max=2000)
address_rule = validate.Length(max=255)


class TextInput(Schema):
    @pre_load
    def tidy(self, data, **kwargs):
        """Trim spaces; treat an empty box as "nothing entered"."""
        data = dict(data)
        for key in ("description", "address", "remarks", "instructions"):
            if isinstance(data.get(key), str):
                data[key] = data[key].strip() or None
        return data


class InspectionCreateSchema(TextInput):
    """Sent as form fields next to the photo, so every value arrives as text."""

    @pre_load
    def skip_blank(self, data, **kwargs):
        return {key: value for key, value in dict(data).items() if value != ""}

    category = fields.String(required=True, validate=category_rule)
    latitude = fields.Float(required=True, validate=latitude_rule)
    longitude = fields.Float(required=True, validate=longitude_rule)
    location_source = fields.String(required=True, validate=source_rule)
    gps_accuracy_m = fields.Float(load_default=None, allow_none=True, validate=accuracy_rule)
    ward_no = fields.Integer(load_default=None, allow_none=True, validate=ward_rule)
    address = fields.String(load_default=None, allow_none=True, validate=address_rule)
    description = fields.String(load_default=None, allow_none=True, validate=description_rule)
    captured_at = fields.NaiveDateTime(timezone=timezone.utc)
    client_request_id = fields.UUID(load_default=None, allow_none=True)

    @validates("captured_at")
    def not_in_the_future(self, value, **kwargs):
        # A few minutes of slack for phones whose clocks run fast.
        if value > utcnow() + timedelta(minutes=5):
            raise ValidationError("This time is in the future.")


class PhotoSchema(Schema):
    photo = Upload(required=True)


class InspectionUpdateSchema(TextInput):
    """Send only what should change. A new location needs all three of its fields."""

    category = fields.String(validate=category_rule)
    latitude = fields.Float(validate=latitude_rule)
    longitude = fields.Float(validate=longitude_rule)
    location_source = fields.String(validate=source_rule)
    gps_accuracy_m = fields.Float(allow_none=True, validate=accuracy_rule)
    ward_no = fields.Integer(allow_none=True, validate=ward_rule)
    address = fields.String(allow_none=True, validate=address_rule)
    description = fields.String(allow_none=True, validate=description_rule)

    @validates_schema
    def check(self, data, **kwargs):
        if not data:
            raise ValidationError("Send at least one field to change.", "body")
        place = [k for k in ("latitude", "longitude", "location_source") if k in data]
        if place and len(place) < 3:
            raise ValidationError(
                "Send latitude, longitude and location_source together.", "latitude"
            )


class ReviewSchema(TextInput):
    outcome = fields.String(required=True, validate=validate.OneOf(c.REVIEW_OUTCOMES))
    remarks = fields.String(load_default=None, allow_none=True, validate=description_rule)

    @validates_schema
    def closing_needs_a_reason(self, data, **kwargs):
        if data.get("outcome") == "no_action" and not data.get("remarks"):
            raise ValidationError("Say why no action is needed.", "remarks")


class InspectionQuery(PageQuery):
    status = fields.String(validate=validate.OneOf(c.INSPECTION_STATUSES))
    category = fields.String(validate=category_rule)
    severity = fields.String(validate=validate.OneOf(c.SEVERITIES))
    ward_no = fields.Integer(validate=ward_rule)
    mine = fields.Boolean(load_default=False)
    q = fields.String(validate=validate.Length(max=100))


class NearbyQuery(Schema):
    latitude = fields.Float(required=True, validate=latitude_rule)
    longitude = fields.Float(required=True, validate=longitude_rule)
    category = fields.String(validate=category_rule)
    exclude_id = fields.Integer()


class NearbySchema(Schema):
    id = fields.Integer()
    reference_code = fields.String()
    category = fields.String()
    status = fields.String()
    overall_severity = fields.String(allow_none=True)
    address = fields.String(allow_none=True)
    created_at = UtcDateTime()
    distance_m = fields.Float()


class NearbyResponse(Schema):
    data = fields.List(fields.Nested(NearbySchema))


class PersonSchema(Schema):
    id = fields.Integer()
    full_name = fields.String()


class TaskSummarySchema(Schema):
    id = fields.Integer()
    reference_code = fields.String()
    status = fields.String()
    priority = fields.String()


class InspectionSchema(Schema):
    """One row in a list."""

    id = fields.Integer()
    reference_code = fields.String()
    category = fields.String()
    status = fields.String()
    detection_status = fields.String()
    overall_severity = fields.String(allow_none=True)
    latitude = fields.Float()
    longitude = fields.Float()
    ward_no = fields.Integer(allow_none=True)
    address = fields.String(allow_none=True)
    engineer = fields.Nested(PersonSchema)
    captured_at = UtcDateTime()
    created_at = UtcDateTime()


class CalibrationSchema(Schema):
    """The scale marked on the photo."""

    x1 = fields.Integer()
    y1 = fields.Integer()
    x2 = fields.Integer()
    y2 = fields.Integer()
    length_mm = fields.Float()
    length_px = fields.Float()
    mm_per_px = fields.Float()
    set_by = fields.Nested(PersonSchema, allow_none=True)
    set_at = UtcDateTime()


class PriorityFactorSchema(Schema):
    name = fields.String()
    points = fields.Integer()
    note = fields.String()


class PrioritySchema(Schema):
    """Priority score from the rules engine, with the points behind it."""

    score = fields.Integer()
    level = fields.String()
    basis = fields.String()
    bands_status = fields.String()
    has_context = fields.Boolean()
    factors = fields.List(fields.Nested(PriorityFactorSchema))


class ContextPlaceSchema(Schema):
    kind = fields.String()
    name = fields.String(allow_none=True)
    distance_m = fields.Integer()


class ContextRoadSchema(Schema):
    # "class" is a Python keyword, so the stored key is read through a method.
    name = fields.String(allow_none=True)
    road_class = fields.Method("get_class", data_key="class")

    def get_class(self, obj):
        return obj["class"]


class ContextSchema(Schema):
    """Roads and places near the damage, from OpenStreetMap."""

    source = fields.String()
    road_radius_m = fields.Integer()
    place_radius_m = fields.Integer()
    road = fields.Nested(ContextRoadSchema, allow_none=True)
    places = fields.List(fields.Nested(ContextPlaceSchema))
    fetched_at = UtcDateTime()


class SummarySchema(Schema):
    """The engineer's saved summary."""

    text = fields.String()
    ai_assisted = fields.Boolean()
    by = fields.Nested(PersonSchema, allow_none=True)
    at = UtcDateTime()


class SummaryInput(Schema):
    text = fields.String(required=True)
    source = fields.String(required=True, validate=validate.OneOf(("template", "gemini", "written")))


class SummaryDraftSchema(Schema):
    text = fields.String()
    source = fields.String()
    note = fields.String(allow_none=True)


class SummaryDraftResponse(Schema):
    data = fields.Nested(SummaryDraftSchema)


class CalibrationInput(Schema):
    x1 = fields.Integer(required=True, validate=validate.Range(min=0, max=100000))
    y1 = fields.Integer(required=True, validate=validate.Range(min=0, max=100000))
    x2 = fields.Integer(required=True, validate=validate.Range(min=0, max=100000))
    y2 = fields.Integer(required=True, validate=validate.Range(min=0, max=100000))
    length_mm = fields.Float(required=True)


class ImageSchema(Schema):
    id = fields.Integer()
    kind = fields.String()
    width = fields.Integer()
    height = fields.Integer()
    # Needs the same login token as every other request.
    url = fields.Method("get_url")

    def get_url(self, image):
        return f"/api/images/{image.id}"


class InspectionDetailSchema(InspectionSchema):
    description = fields.String(allow_none=True)
    location_source = fields.String()
    gps_accuracy_m = fields.Float(allow_none=True)
    review_outcome = fields.String(allow_none=True)
    review_remarks = fields.String(allow_none=True)
    reviewer = fields.Nested(PersonSchema, allow_none=True)
    reviewed_at = UtcDateTime(allow_none=True)
    updated_at = UtcDateTime()
    images = fields.List(fields.Nested(ImageSchema))
    calibration = fields.Nested(CalibrationSchema, allow_none=True)
    priority = fields.Nested(PrioritySchema, allow_none=True)
    context = fields.Nested(ContextSchema, allow_none=True)
    # False when the lookup is switched off in backend/.env, so the app hides its button.
    context_available = fields.Boolean()
    summary = fields.Nested(SummarySchema, allow_none=True)
    # False when Gemini is not configured: drafts still work, from a plain template.
    llm_available = fields.Boolean()
    tasks = fields.List(fields.Nested(TaskSummarySchema))
    # What the signed-in user may do, so the app can hide buttons.
    can_edit = fields.Boolean()
    can_review = fields.Boolean()


class InspectionListResponse(Schema):
    data = fields.List(fields.Nested(InspectionSchema))
    meta = fields.Nested(PageMeta)


class InspectionResponse(Schema):
    data = fields.Nested(InspectionDetailSchema)
