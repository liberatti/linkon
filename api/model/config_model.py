"""Marshmallow schema for Linkon WireGuard server & client global configuration."""

from marshmallow import EXCLUDE, Schema, fields, validate


class ConfigSchema(Schema):
    """Schema for Linkon global WireGuard configuration stored in DuckDB."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    endpoint = fields.String(required=True, validate=validate.Length(min=1, max=255))
    public_port = fields.Integer(
        load_default=51820,
        dump_default=51820,
        validate=validate.Range(min=1, max=65535),
    )
    listen_port = fields.Integer(
        load_default=51820,
        dump_default=51820,
        validate=validate.Range(min=1, max=65535),
    )
    server_address = fields.String(
        load_default="10.100.0.1/16", dump_default="10.100.0.1/16"
    )
    dns = fields.String(allow_none=True, load_default=None)
    persistent_keepalive = fields.Integer(
        load_default=25,
        dump_default=25,
        validate=validate.Range(min=0, max=65535),
    )
    mtu = fields.Integer(
        allow_none=True,
        load_default=1420,
        dump_default=1420,
        validate=validate.Range(min=576, max=9000),
    )
    wstunnel_enabled = fields.Boolean(load_default=False, dump_default=False)
    wstunnel_port = fields.Integer(
        load_default=8080,
        dump_default=8080,
        validate=validate.Range(min=1, max=65535),
    )
    wstunnel_url = fields.String(
        allow_none=True,
        load_default=None,
        validate=validate.Length(max=255),
    )
    wstunnel_path_prefix = fields.String(
        allow_none=True,
        load_default=None,
        validate=validate.Length(max=128),
    )
    updated_at = fields.String(dump_only=True)


class ChangeSchema(Schema):
    """Schema for pending configuration change markers awaiting apply."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    name = fields.String(required=True, validate=validate.Length(min=1, max=64))
    updated_at = fields.String(dump_only=True)
