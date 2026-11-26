"""Marshmallow schemas for Space-scoped WireGuard access rules."""

from marshmallow import EXCLUDE, Schema, fields, validate


class RuleSchema(Schema):
    """Schema for a Space-scoped intra-Space port access rule in DuckDB."""

    class Meta:
        unknown = EXCLUDE

    id = fields.String(dump_only=True)
    space_id = fields.Integer(required=True)
    src_peer_id = fields.String(required=True)
    dst_peer_id = fields.String(required=True)
    proto = fields.String(
        load_default="tcp",
        dump_default="tcp",
        validate=validate.OneOf(["tcp", "udp"]),
    )
    port = fields.Integer(required=True, validate=validate.Range(min=1, max=65535))
    created_by = fields.String(dump_only=True)
    created_at = fields.String(dump_only=True)
