"""Marshmallow schemas for Keycloak OpenID Connect (OIDC) authentication and User profiles."""

from marshmallow import EXCLUDE, Schema, fields


class UserSchema(Schema):
    """Schema for user profile stored locally in PostgreSQL and synchronized with Keycloak OIDC."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    username = fields.String(allow_none=True)
    first_name = fields.String(allow_none=True)
    last_name = fields.String(allow_none=True)
    given_name = fields.String(allow_none=True)
    family_name = fields.String(allow_none=True)
    email = fields.String(allow_none=False)
    email_verified = fields.Boolean(allow_none=True)
    created_at = fields.String(dump_only=True)


class OIDCToken(Schema):
    """Schema for JWT / Access Token response after successful authentication."""

    class Meta:
        unknown = EXCLUDE

    access_token = fields.String(required=True)
    refresh_token = fields.String(required=False, allow_none=True)
    id_token = fields.String(required=False, allow_none=True)
    token_type = fields.String(load_default="Bearer", dump_default="Bearer")
    expires_in = fields.Integer(load_default=3600, dump_default=3600)
    user = fields.Nested(UserSchema, dump_only=True)


class KeycloakConfigSchema(Schema):
    """Schema for Keycloak OIDC public configuration metadata."""

    class Meta:
        unknown = EXCLUDE

    url = fields.String()
    realm = fields.String()
    client_id = fields.String()
    provider = fields.String(dump_default="keycloak")
    issuer = fields.String()
    auth_endpoint = fields.String()
    token_endpoint = fields.String()
    userinfo_endpoint = fields.String()
    end_session_endpoint = fields.String()
    admin_roles = fields.List(fields.String())
