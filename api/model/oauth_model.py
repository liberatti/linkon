"""Marshmallow schemas for Keycloak OpenID Connect (OIDC) authentication and User profiles."""

from marshmallow import EXCLUDE, Schema, fields


class UserSchema(Schema):
    """Schema for user profile stored locally in PostgreSQL and synchronized with Keycloak OIDC."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    username = fields.String(required=True)
    name = fields.String(allow_none=True)
    email = fields.String(allow_none=True)
    role = fields.String(load_default="viewer", dump_default="viewer")
    domain = fields.String(allow_none=True)
    distinguished_name = fields.String(dump_only=True, allow_none=True)
    groups = fields.List(fields.String(), dump_only=True, load_default=[])
    provider = fields.String(dump_default="Keycloak")
    is_active = fields.Boolean(dump_default=True)
    created_at = fields.String(dump_only=True)
    last_login = fields.String(dump_only=True, allow_none=True)


class OIDCToken(Schema):
    """Schema for JWT / Access Token response after successful authentication."""

    class Meta:
        unknown = EXCLUDE

    access_token = fields.String(required=True)
    refresh_token = fields.String(required=False, allow_none=True)
    id_token = fields.String(required=False, allow_none=True)
    token_type = fields.String(load_default="Bearer", dump_default="Bearer")
    expires_in = fields.Integer(load_default=3600, dump_default=3600)
    provider = fields.String(load_default="Keycloak", dump_default="Keycloak")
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
