"""Marshmallow schemas for WireGuard peer management."""

from marshmallow import EXCLUDE, Schema, fields, validate


class PeerSchema(Schema):
    """Schema for WireGuard peer owned by a user and assigned to a Space in DuckDB."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    user_id = fields.String(required=False, allow_none=True)
    space_id = fields.Integer(allow_none=True)
    name = fields.String(required=True)
    local_ip = fields.String(required=True)
    public_key = fields.String(required=True)
    private_key = fields.String(load_only=True, allow_none=True)
    preshared_key = fields.String(allow_none=True)
    transport_mode = fields.String(
        load_default="direct",
        dump_default="direct",
        validate=validate.OneOf(["direct", "wstunnel"]),
    )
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

    space_id = fields.Integer(required=True)
    name = fields.String(required=True)
    local_ip = fields.String(required=False, allow_none=True)
    public_key = fields.String(required=False, allow_none=True)
    transport_mode = fields.String(
        load_default="direct",
        validate=validate.OneOf(["direct", "wstunnel"]),
    )
    is_active = fields.Boolean(load_default=True)


class PeerUpdateSchema(Schema):
    """Schema for updating a WireGuard peer."""

    class Meta:
        unknown = EXCLUDE

    name = fields.String(required=False)
    local_ip = fields.String(required=False)
    transport_mode = fields.String(
        required=False,
        validate=validate.OneOf(["direct", "wstunnel"]),
    )
    is_active = fields.Boolean(required=False)
