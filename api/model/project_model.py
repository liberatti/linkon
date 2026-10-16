from marshmallow import EXCLUDE, Schema, fields
from api.model.oauth_model import UserSchema


class ProjectSchema(Schema):
    """Schema for project profile stored locally in PostgreSQL and synchronized with Keycloak OIDC."""

    class Meta:
        unknown = EXCLUDE

    id = fields.Integer(dump_only=True)
    name = fields.String(required=True)
    description = fields.String(allow_none=True)
    created_at = fields.String(dump_only=True)
    updated_at = fields.String(dump_only=True)


class ProjectMembershipSchema(Schema):
    """Schema for project membership stored locally in PostgreSQL and synchronized with Keycloak OIDC."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    project = fields.Nested(ProjectSchema, required=True)
    user = fields.Nested(UserSchema, required=True)
    role = fields.String(allow_none=True)
