from marshmallow import EXCLUDE, Schema, fields


class UserSchema(Schema):
    """Schema for project profile stored locally in PostgreSQL and synchronized with Keycloak OIDC."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    email = fields.String(required=True)
    email_verified = fields.Boolean(required=True)
    family_name = fields.String(required=True)
    given_name = fields.String(required=True)
    name = fields.String(required=True)
    preferred_username = fields.String(required=True)
