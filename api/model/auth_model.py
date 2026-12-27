"""Marshmallow schemas for JWT authentication and User profiles."""

from marshmallow import EXCLUDE, Schema, fields, validate


class UserSchema(Schema):
    """Schema for user profile stored in DuckDB."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    username = fields.String(required=True)
    email = fields.Email(required=True)
    first_name = fields.String(allow_none=True)
    last_name = fields.String(allow_none=True)
    role = fields.String(dump_default="admin")
    authorities = fields.List(fields.String(), dump_default=list)
    is_active = fields.Boolean(dump_default=True)
    created_at = fields.String(dump_only=True)


class UserCreateSchema(Schema):
    """Schema for admin creation of a local user."""

    class Meta:
        unknown = EXCLUDE

    username = fields.String(required=True, validate=validate.Length(min=3, max=64))
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=6, max=128))
    first_name = fields.String(allow_none=True, load_default=None)
    last_name = fields.String(allow_none=True, load_default=None)
    role = fields.String(load_default="admin", validate=validate.OneOf(["superuser", "admin", "viewer"]))
    is_active = fields.Boolean(load_default=True)


class UserUpdateSchema(Schema):
    """Schema for admin update of a local user."""

    class Meta:
        unknown = EXCLUDE

    email = fields.Email(required=False)
    password = fields.String(required=False, allow_none=True, validate=validate.Length(min=6, max=128))
    first_name = fields.String(allow_none=True)
    last_name = fields.String(allow_none=True)
    role = fields.String(validate=validate.OneOf(["superuser", "admin", "viewer"]))
    is_active = fields.Boolean()


class LoginSchema(Schema):
    """Schema for user login credentials."""

    class Meta:
        unknown = EXCLUDE

    username = fields.String(required=True, validate=validate.Length(min=1))
    password = fields.String(required=True, validate=validate.Length(min=1))


class RegisterSchema(Schema):
    """Schema for new user registration."""

    class Meta:
        unknown = EXCLUDE

    username = fields.String(required=True, validate=validate.Length(min=3, max=64))
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=6, max=128))
    first_name = fields.String(allow_none=True, load_default=None)
    last_name = fields.String(allow_none=True, load_default=None)


class RefreshTokenSchema(Schema):
    """Schema for JWT refresh token request."""

    class Meta:
        unknown = EXCLUDE

    refresh_token = fields.String(required=True)


class JWTTokenSchema(Schema):
    """Schema for JWT access/refresh token response."""

    class Meta:
        unknown = EXCLUDE

    access_token = fields.String(required=True)
    refresh_token = fields.String(required=False, allow_none=True)
    token_type = fields.String(load_default="Bearer", dump_default="Bearer")
    expires_in = fields.Integer(load_default=3600, dump_default=3600)
    user = fields.Nested(UserSchema, dump_only=True)
