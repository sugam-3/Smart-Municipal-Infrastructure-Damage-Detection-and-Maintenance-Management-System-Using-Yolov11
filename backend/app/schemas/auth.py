"""What each authentication request must contain, and what comes back.

Unknown fields are rejected, so nobody can register with "role": "admin".
"""
from marshmallow import Schema, fields, pre_load, validate

from app.schemas.common import UtcDateTime

password_rule = validate.Length(min=8, max=128)
name_rule = validate.Length(min=2, max=120)
phone_rule = validate.Regexp(r"^\+?[0-9 -]{7,20}$", error="Enter a valid phone number.")


class CleanInput(Schema):
    @pre_load
    def tidy(self, data, **kwargs):
        """Trim spaces and lower-case the email. Passwords are left as typed."""
        data = dict(data)
        for key in ("full_name", "email", "phone"):
            if isinstance(data.get(key), str):
                data[key] = data[key].strip()
        if isinstance(data.get("email"), str):
            data["email"] = data["email"].lower()
        return data


class RegisterSchema(CleanInput):
    full_name = fields.String(required=True, validate=name_rule)
    email = fields.Email(required=True, validate=validate.Length(max=255))
    phone = fields.String(load_default=None, allow_none=True, validate=phone_rule)
    password = fields.String(required=True, load_only=True, validate=password_rule)


class LoginSchema(CleanInput):
    email = fields.Email(required=True)
    password = fields.String(required=True, load_only=True, validate=validate.Length(max=128))


class ProfileSchema(CleanInput):
    full_name = fields.String(required=True, validate=name_rule)
    phone = fields.String(load_default=None, allow_none=True, validate=phone_rule)


class PasswordChangeSchema(Schema):
    current_password = fields.String(required=True, load_only=True)
    new_password = fields.String(required=True, load_only=True, validate=password_rule)


class UserSchema(Schema):
    """Safe to send to the app: there is no password hash here."""

    id = fields.Integer()
    full_name = fields.String()
    email = fields.String()
    phone = fields.String(allow_none=True)
    role = fields.String(allow_none=True)
    account_status = fields.String()
    created_at = UtcDateTime()


class UserResponse(Schema):
    data = fields.Nested(UserSchema)


class TokenData(Schema):
    access_token = fields.String()
    token_type = fields.String()
    user = fields.Nested(UserSchema)


class TokenResponse(Schema):
    data = fields.Nested(TokenData)
