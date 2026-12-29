"""Marshmallow schemas for Space-scoped WireGuard access rules."""

from marshmallow import EXCLUDE, Schema, fields, validate


class RuleSchema(Schema):
    """Schema for a Space-scoped intra-Space port access rule in DuckDB."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    space_id = fields.Integer(required=True)
    rule_type = fields.String(
        load_default="routing",
        dump_default="routing",
        validate=validate.OneOf(["routing", "service", "host"]),
    )
    src_peer_id = fields.String(required=False, allow_none=True)
    dst_peer_id = fields.String(required=False, allow_none=True)
    target_host = fields.String(
        required=False,
        allow_none=True,
        validate=validate.Length(min=1, max=255),
    )
    proto = fields.String(
        load_default="tcp",
        dump_default="tcp",
        validate=validate.OneOf(["tcp", "udp"]),
    )
    listen_port = fields.Integer(
        required=False,
        allow_none=True,
        validate=validate.Range(min=1, max=65535),
    )
    port = fields.Integer(required=True, validate=validate.Range(min=1, max=65535))
    is_active = fields.Boolean(load_default=True, dump_default=True)
    created_by = fields.String(dump_only=True)
    created_at = fields.String(dump_only=True)
