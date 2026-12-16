from marshmallow import Schema, fields

from app.schemas.inspection import InspectionSchema
from app.schemas.maintenance import TaskSchema
from app.schemas.user import AuditSchema


class EngineerDashboard(Schema):
    stats = fields.Dict(keys=fields.String(), values=fields.Integer())
    review_queue = fields.List(fields.Nested(InspectionSchema))
    recent = fields.List(fields.Nested(InspectionSchema))


class MaintenanceDashboard(Schema):
    stats = fields.Dict(keys=fields.String(), values=fields.Integer())
    next_up = fields.List(fields.Nested(TaskSchema))
    recently_completed = fields.List(fields.Nested(TaskSchema))


class WardStat(Schema):
    ward_no = fields.Integer()
    inspections = fields.Integer()
    serious = fields.Integer()  # High or Critical


class MonthStat(Schema):
    month = fields.String()
    inspections = fields.Integer()
    tasks_completed = fields.Integer()


class AdminDashboard(Schema):
    users = fields.Dict()
    inspections = fields.Dict()
    wards = fields.List(fields.Nested(WardStat))
    tasks = fields.Dict()
    reports = fields.Dict()
    trend = fields.List(fields.Nested(MonthStat))
    recent_activity = fields.List(fields.Nested(AuditSchema))
    system = fields.Dict()


class EngineerResponse(Schema):
    data = fields.Nested(EngineerDashboard)


class MaintenanceResponse(Schema):
    data = fields.Nested(MaintenanceDashboard)


class AdminResponse(Schema):
    data = fields.Nested(AdminDashboard)
