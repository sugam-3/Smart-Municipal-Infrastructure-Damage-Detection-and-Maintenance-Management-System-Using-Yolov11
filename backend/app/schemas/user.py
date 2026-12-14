"""Requests and replies for user management (administrator)."""
from marshmallow import Schema, ValidationError, fields, validate, validates_schema

from app import constants as c
from app.schemas.auth import (
    CleanInput,
    RegisterSchema,
    UserSchema,
    name_rule,
    password_rule,
    phone_rule,
)
from app.schemas.common import PageMeta, PageQuery, UtcDateTime

role_rule = validate.OneOf(c.ROLES)


class UserQuery(PageQuery):
    role = fields.String(validate=role_rule)
    account_status = fields.String(validate=validate.OneOf(c.ACCOUNT_STATUSES))
    q = fields.String(validate=validate.Length(max=100))


class UserCreateSchema(RegisterSchema):
    """An administrator creates an account that is active at once."""

    role = fields.String(required=True, validate=role_rule)


class UserUpdateSchema(CleanInput):
    """Send only what should change. Approving means role + "active"."""

    full_name = fields.String(validate=name_rule)
    email = fields.Email(validate=validate.Length(max=255))
    phone = fields.String(allow_none=True, validate=phone_rule)
    role = fields.String(validate=role_rule)
    account_status = fields.String(validate=validate.OneOf(("active", "disabled")))
    password = fields.String(load_only=True, validate=password_rule)

    @validates_schema
    def not_empty(self, data, **kwargs):
        if not data:
            raise ValidationError("Send at least one field to change.", "body")


class UserListResponse(Schema):
    data = fields.List(fields.Nested(UserSchema))
    meta = fields.Nested(PageMeta)


class OfficerSchema(Schema):
    id = fields.Integer()
    full_name = fields.String()
    phone = fields.String(allow_none=True)
    open_tasks = fields.Integer()


class OfficerListResponse(Schema):
    data = fields.List(fields.Nested(OfficerSchema))


class ActorSchema(Schema):
    id = fields.Integer()
    full_name = fields.String()


class AuditSchema(Schema):
    id = fields.Integer()
    actor = fields.Nested(ActorSchema, allow_none=True)
    action = fields.String()
    entity_type = fields.String()
    entity_id = fields.Integer(allow_none=True)
    details = fields.Dict(allow_none=True)
    created_at = UtcDateTime()


class AuditListResponse(Schema):
    data = fields.List(fields.Nested(AuditSchema))
    meta = fields.Nested(PageMeta)
