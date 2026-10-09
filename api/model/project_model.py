from marshmallow import EXCLUDE, Schema, fields


class ProjectSchema(Schema):
    """Schema for project profile stored locally in PostgreSQL and synchronized with Keycloak OIDC."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    owner_id = fields.String(required=True)
    name = fields.String(required=True)
    description = fields.String(allow_none=True)
    created_at = fields.String(dump_only=True)
    updated_at = fields.String(dump_only=True)
