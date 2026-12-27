from marshmallow import EXCLUDE, Schema, fields
from api.model.auth_model import UserSchema


class SpaceSchema(Schema):
    """Schema for space profile stored in DuckDB."""

    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    name = fields.String(required=True)
    description = fields.String(allow_none=True)
    subnet = fields.String(allow_none=True)
    owner_id = fields.String(allow_none=True)
    created_at = fields.String(dump_only=True)
    updated_at = fields.String(dump_only=True)


class SpaceMembershipSchema(Schema):
    """Schema for space membership stored in DuckDB."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    space = fields.Nested(SpaceSchema, required=True)
    user = fields.Nested(UserSchema, required=True)
    role = fields.String(allow_none=True)


class SpaceInviteSchema(Schema):
    """Schema for space invite stored locally in DuckDB."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    space = fields.Nested(SpaceSchema, required=True)
    email = fields.String(required=True)
    inviter = fields.Nested(UserSchema, required=True)
