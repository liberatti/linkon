"""Marshmallow schemas for WireGuard peer management."""

from marshmallow import EXCLUDE, Schema, fields


class PeerSchema(Schema):
    """Schema for WireGuard peer owned by a user and assigned to a Space in DuckDB."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    user_id = fields.String(required=True)
    space_id = fields.Integer(allow_none=True)
    name = fields.String(required=True)
    local_ip = fields.String(required=True)
    public_key = fields.String(required=True)
    private_key = fields.String(load_only=True, allow_none=True)
    preshared_key = fields.String(load_only=True, allow_none=True)
    ssl_cert = fields.String(allow_none=True)
    ssl_key = fields.String(load_only=True, allow_none=True)
    ssl_ca = fields.String(allow_none=True)
    is_active = fields.Boolean(load_default=True, dump_default=True)
    connected = fields.Boolean(dump_only=True, dump_default=False)
    remote_ip = fields.String(dump_only=True, allow_none=True)
    remote_port = fields.Integer(dump_only=True, allow_none=True)
    last_connected_at = fields.String(dump_only=True, allow_none=True)
    created_at = fields.String(dump_only=True)
    updated_at = fields.String(dump_only=True)


class PeerCreateSchema(Schema):
    """Schema for creating a WireGuard peer."""

    class Meta:
        unknown = EXCLUDE

    user_id = fields.String(required=False, allow_none=True)
    space_id = fields.Integer(required=True)
    name = fields.String(required=True)
    local_ip = fields.String(required=False, allow_none=True)
    public_key = fields.String(required=False, allow_none=True)
    is_active = fields.Boolean(load_default=True)


class PeerUpdateSchema(Schema):
    """Schema for updating a WireGuard peer."""

    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False)
    local_ip = fields.String(required=False)
    is_active = fields.Boolean(required=False)
