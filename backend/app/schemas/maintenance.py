"""Requests and replies for maintenance tasks."""
from datetime import timedelta

from marshmallow import Schema, ValidationError, fields, pre_load, validate, validates, validates_schema

from app import constants as c
from app.schemas.common import PageMeta, PageQuery, UtcDateTime
from app.schemas.inspection import (
    ImageSchema,
    PersonSchema,
    TextInput,
    accuracy_rule,
    latitude_rule,
    longitude_rule,
)
from app.utils.time import utcnow

priority_rule = validate.OneOf(c.TASK_PRIORITIES)
text_rule = validate.Length(max=2000)


def _check_due(value):
    # A day of slack, because local dates can be ahead of UTC.
    if value < utcnow().date() - timedelta(days=1):
        raise ValidationError("The due date is in the past.")


class TaskCreateSchema(TextInput):
    inspection_id = fields.Integer(required=True)
    priority = fields.String(validate=priority_rule)
    instructions = fields.String(load_default=None, allow_none=True, validate=text_rule)
    due_date = fields.Date(load_default=None, allow_none=True)
    assigned_to = fields.Integer(load_default=None, allow_none=True)

    @validates("due_date")
    def due_not_past(self, value, **kwargs):
        if value:
            _check_due(value)


class TaskUpdateSchema(TextInput):
    """Send only what should change. Choosing an officer approves and assigns the task."""

    priority = fields.String(validate=priority_rule)
    instructions = fields.String(allow_none=True, validate=text_rule)
    due_date = fields.Date(allow_none=True)
    assigned_to = fields.Integer()

    @validates("due_date")
    def due_not_past(self, value, **kwargs):
        if value:
            _check_due(value)

    @validates_schema
    def not_empty(self, data, **kwargs):
        if not data:
            raise ValidationError("Send at least one field to change.", "body")


class StatusChangeSchema(TextInput):
    """TextInput trims "remarks" only, so note and repair_remarks are trimmed here."""

    status = fields.String(required=True, validate=validate.OneOf(("in_progress", "completed", "cancelled")))
    note = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=500))
    repair_remarks = fields.String(load_default=None, allow_none=True, validate=text_rule)

    @pre_load
    def tidy_notes(self, data, **kwargs):
        data = dict(data)
        for key in ("note", "repair_remarks"):
            if isinstance(data.get(key), str):
                data[key] = data[key].strip() or None
        return data


class TaskQuery(PageQuery):
    status = fields.String(validate=validate.OneOf(c.TASK_STATUSES))
    priority = fields.String(validate=priority_rule)
    assigned_to = fields.Integer()
    inspection_id = fields.Integer()
    q = fields.String(validate=validate.Length(max=100))


class TaskInspectionSchema(Schema):
    id = fields.Integer()
    reference_code = fields.String()
    category = fields.String()
    overall_severity = fields.String(allow_none=True)
    address = fields.String(allow_none=True)
    ward_no = fields.Integer(allow_none=True)
    latitude = fields.Float()
    longitude = fields.Float()


class HistorySchema(Schema):
    from_status = fields.String(allow_none=True)
    to_status = fields.String()
    note = fields.String(allow_none=True)
    user = fields.Nested(PersonSchema)
    created_at = UtcDateTime()


class RepairPhotoForm(Schema):
    """Where the phone was when the repair photo was added. Optional, but both or neither."""

    latitude = fields.Float(validate=latitude_rule)
    longitude = fields.Float(validate=longitude_rule)
    gps_accuracy_m = fields.Float(validate=accuracy_rule)

    @validates_schema
    def both_or_neither(self, data, **kwargs):
        if ("latitude" in data) != ("longitude" in data):
            raise ValidationError("Send latitude and longitude together.", "latitude")


class RepairCheckSchema(Schema):
    key = fields.String()
    label = fields.String()
    status = fields.String()
    detail = fields.String()


class VerificationSchema(Schema):
    outcome = fields.String()
    checks = fields.List(fields.Nested(RepairCheckSchema))
    verified_at = UtcDateTime()


class TaskSchema(Schema):
    """One row in a list."""

    id = fields.Integer()
    reference_code = fields.String()
    status = fields.String()
    priority = fields.String()
    due_date = fields.Date(allow_none=True)
    inspection = fields.Nested(TaskInspectionSchema)
    officer = fields.Nested(PersonSchema, allow_none=True)
    created_at = UtcDateTime()
    # verified, flagged or needs_review once completed; empty before.
    verification_outcome = fields.String(allow_none=True)


class TaskDetailSchema(TaskSchema):
    instructions = fields.String(allow_none=True)
    repair_remarks = fields.String(allow_none=True)
    completed_at = UtcDateTime(allow_none=True)
    approved_at = UtcDateTime(allow_none=True)
    creator = fields.Nested(PersonSchema)
    approver = fields.Nested(PersonSchema, allow_none=True)
    history = fields.List(fields.Nested(HistorySchema))
    images = fields.List(fields.Nested(ImageSchema))
    verification = fields.Nested(VerificationSchema, allow_none=True)
    # What the signed-in user can do next, so the app can show the right buttons.
    allowed_actions = fields.List(fields.String())


class TaskListResponse(Schema):
    data = fields.List(fields.Nested(TaskSchema))
    meta = fields.Nested(PageMeta)


class TaskResponse(Schema):
    data = fields.Nested(TaskDetailSchema)
