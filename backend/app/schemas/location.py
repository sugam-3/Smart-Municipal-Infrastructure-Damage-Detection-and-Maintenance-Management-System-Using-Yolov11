from marshmallow import Schema, ValidationError, fields, validate, validates_schema

from app import constants as c
from app.schemas.common import UtcDateTime
from app.schemas.inspection import latitude_rule, longitude_rule, ward_rule

BOX = ("min_lat", "min_lng", "max_lat", "max_lng")


class LocationQuery(Schema):
    # The visible part of the map. Send all four or none.
    min_lat = fields.Float(validate=latitude_rule)
    min_lng = fields.Float(validate=longitude_rule)
    max_lat = fields.Float(validate=latitude_rule)
    max_lng = fields.Float(validate=longitude_rule)
    severity = fields.String(validate=validate.OneOf(c.SEVERITIES))
    status = fields.String(validate=validate.OneOf(c.INSPECTION_STATUSES))
    category = fields.String(validate=validate.OneOf(c.CATEGORIES))
    task_status = fields.String(validate=validate.OneOf(c.TASK_STATUSES))
    ward_no = fields.Integer(validate=ward_rule)
    limit = fields.Integer(load_default=500, validate=validate.Range(min=1, max=1000))

    @validates_schema
    def check_box(self, data, **kwargs):
        given = [k for k in BOX if k in data]
        if given and len(given) < 4:
            raise ValidationError("Send min_lat, min_lng, max_lat and max_lng together.", given[0])
        if given and (data["min_lat"] > data["max_lat"] or data["min_lng"] > data["max_lng"]):
            raise ValidationError("The minimum must not be larger than the maximum.", "min_lat")


class MarkerTaskSchema(Schema):
    id = fields.Integer()
    reference_code = fields.String()
    status = fields.String()


class MarkerSchema(Schema):
    id = fields.Integer()
    reference_code = fields.String()
    latitude = fields.Float()
    longitude = fields.Float()
    category = fields.String()
    status = fields.String()
    overall_severity = fields.String(allow_none=True)
    ward_no = fields.Integer(allow_none=True)
    address = fields.String(allow_none=True)
    captured_at = UtcDateTime()
    task = fields.Nested(MarkerTaskSchema, allow_none=True)


class LocationMeta(Schema):
    returned = fields.Integer()
    total = fields.Integer()
    truncated = fields.Boolean()


class LocationResponse(Schema):
    data = fields.List(fields.Nested(MarkerSchema))
    meta = fields.Nested(LocationMeta)
