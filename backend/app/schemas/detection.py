from marshmallow import Schema, fields


class BoxSchema(Schema):
    x1 = fields.Integer()
    y1 = fields.Integer()
    x2 = fields.Integer()
    y2 = fields.Integer()


class DetectionSchema(Schema):
    id = fields.Integer()
    class_name = fields.String()
    confidence = fields.Float()
    bbox = fields.Nested(BoxSchema)
    severity = fields.String()
    severity_source = fields.String()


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
