from marshmallow import Schema, fields

from app.schemas.common import PageMeta, PageQuery, UtcDateTime
from app.schemas.inspection import PersonSchema


class ReportQuery(PageQuery):
    inspection_id = fields.Integer()


class ReportSummarySchema(Schema):
    id = fields.Integer()
    reference_code = fields.String()
    inspection_id = fields.Integer()
    version = fields.Integer()
    created_at = UtcDateTime()
    generated_by = fields.Nested(PersonSchema, attribute="generator")
    inspection_code = fields.Method("get_inspection_code")
    category = fields.Method("get_category")
    overall_severity = fields.Method("get_severity")
    is_simulated = fields.Method("get_simulated")

    def get_inspection_code(self, report):
        return report.snapshot["inspection_code"]

    def get_category(self, report):
        return report.snapshot["category"]

    def get_severity(self, report):
        return report.snapshot["overall_severity"]

    def get_simulated(self, report):
        detection = report.snapshot["detection"]
        return bool(detection and detection["is_simulated"])


class ReportDetailSchema(ReportSummarySchema):
    snapshot = fields.Dict()


class ReportListResponse(Schema):
    data = fields.List(fields.Nested(ReportSummarySchema))
    meta = fields.Nested(PageMeta)


class ReportResponse(Schema):
    data = fields.Nested(ReportDetailSchema)
