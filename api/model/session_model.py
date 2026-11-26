"""Marshmallow schemas for VPN session management."""

from marshmallow import EXCLUDE, Schema, fields


class SessionSchema(Schema):
    """Schema for VPN session stored in DuckDB."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    user_id = fields.String(required=True)
    peer_id = fields.String(allow_none=True)
    remote_port = fields.Integer(allow_none=True)
    remote_ip = fields.String(allow_none=True)
    local_ip = fields.String(allow_none=True)
    state = fields.String(allow_none=True)
    created_at = fields.String(dump_only=True)
    bytes_received = fields.Integer(load_default=0, dump_default=0)
    bytes_sent = fields.Integer(load_default=0, dump_default=0)
