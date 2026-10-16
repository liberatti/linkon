"""Controller for Keycloak OpenID Connect (OIDC) authentication and user management."""

from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from marshmallow import ValidationError

import config
from api.model.oauth_model import (
    KeycloakConfigSchema,
    OIDCToken,
    UserSchema,
)

from api.services.oauth_service import (
    KeycloakAuthService,
    KeycloakException,
)
from middleware.base_controller import (
    response_data,
    response_error,
)

routes = Blueprint("oauth", __name__)


@routes.route("/config", methods=["GET"])
def config():
    """Returns public configuration and endpoints for Keycloak OIDC."""
    with KeycloakAuthService() as auth_service:
        data = auth_service.get_public_config()
    return jsonify({"data": KeycloakConfigSchema().dump(data)}), 200


@routes.route("/callback", methods=["GET"])
def callback():
    """Authorization Code flow callback endpoint."""
    code = request.args.get("code")
    redirect_uri = request.args.get("redirect_uri") or request.base_url

    if not code:
        return response_error("Missing 'code' parameter in request", code=400)

    with KeycloakAuthService() as auth_service:
        token_response, error_msg = auth_service.exchange_code(
            code=code, redirect_uri=redirect_uri
        )
    if not token_response:
        return response_error(
            "Failed to exchange Keycloak authorization code", str(error_msg)
        )

    return response_data(token_response, schema=OIDCToken())
