from datetime import timezone

from marshmallow import Schema, fields


class UtcDateTime(fields.DateTime):
    """The database stores UTC without a zone; say so when sending it out."""

    def _serialize(self, value, attr, obj, **kwargs):
        if value is not None and value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return super()._serialize(value, attr, obj, **kwargs)


class MessageData(Schema):
    message = fields.String()


class MessageResponse(Schema):
    data = fields.Nested(MessageData)
