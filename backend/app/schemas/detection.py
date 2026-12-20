from marshmallow import Schema, fields, pre_load, validate

from app import constants as c
from app.schemas.common import UtcDateTime
from app.schemas.inspection import PersonSchema


class BoxSchema(Schema):
    x1 = fields.Integer()
    y1 = fields.Integer()
    x2 = fields.Integer()
    y2 = fields.Integer()


class SizeSchema(Schema):
    width_mm = fields.Integer()
    height_mm = fields.Integer()


class DetectionSchema(Schema):
    id = fields.Integer()
    class_name = fields.String()
    confidence = fields.Float()
    bbox = fields.Nested(BoxSchema)
    severity = fields.String()
    system_severity = fields.String()
    severity_source = fields.String()
    # Size of the box in millimetres; null until a scale is set on the photo.
    size_mm = fields.Nested(SizeSchema, allow_none=True)
    # Outline [[x, y], ...] from a segmentation model, and its area when a scale is set.
    polygon = fields.List(fields.List(fields.Integer()), allow_none=True)
    area_mm2 = fields.Integer(allow_none=True)


class ModelSchema(Schema):
    name = fields.String()
    version = fields.String()


class DetectionImageSchema(Schema):
    id = fields.Integer()
    width = fields.Integer()
    height = fields.Integer()


class DetectionDataSchema(Schema):
    status = fields.String()
    error = fields.String(allow_none=True)
    provider = fields.String()
    is_simulated = fields.Boolean()
    model = fields.Nested(ModelSchema)
    image = fields.Nested(DetectionImageSchema)
    detections = fields.List(fields.Nested(DetectionSchema))


class DetectionResponse(Schema):
    data = fields.Nested(DetectionDataSchema)


class SeverityChangeInput(Schema):
    severity = fields.String(required=True, validate=validate.OneOf(c.SEVERITIES))
    reason = fields.String(required=True, validate=validate.Length(min=3, max=500))

    @pre_load
    def tidy(self, data, **kwargs):
        data = dict(data)
        if isinstance(data.get("reason"), str):
            data["reason"] = data["reason"].strip()
        return data


class ChangeSchema(Schema):
    old_severity = fields.String()
    new_severity = fields.String()
    reason = fields.String()
    user = fields.Nested(PersonSchema)
    created_at = UtcDateTime()


class DetectionFullSchema(DetectionSchema):
    inspection_id = fields.Method("get_inspection_id")
    changes = fields.List(fields.Nested(ChangeSchema), attribute="severity_changes")

    def get_inspection_id(self, detection):
        return detection.run.inspection_id


class DetectionOneResponse(Schema):
    data = fields.Nested(DetectionFullSchema)
