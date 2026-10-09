"""Controller for Keycloak OpenID Connect (OIDC) authentication and user management."""

from flask import Blueprint, jsonify, request
from marshmallow import ValidationError

import config
from api.model.oauth_model import (
    KeycloakConfigSchema,
    OIDCToken,
    UserSchema,
)
from api.services.oauth_service import KeycloakAdminService, KeycloakAuthService

routes = Blueprint("oauth", __name__)


@routes.route("/config", methods=["GET", "OPTIONS"])
def get_auth_config():
    """Returns public configuration and endpoints for Keycloak OIDC."""
    if request.method == "OPTIONS":
        return "", 204

    with KeycloakAuthService() as auth_service:
        data = auth_service.get_public_config()
    return jsonify({"data": KeycloakConfigSchema().dump(data)}), 200


@routes.route("/callback", methods=["GET", "OPTIONS"])
def oauth_callback():
    """Authorization Code flow callback endpoint."""
    if request.method == "OPTIONS":
        return "", 204

    code = request.args.get("code")
    redirect_uri = request.args.get("redirect_uri") or request.base_url

    if not code:
        return jsonify({"error": "Parâmetro 'code' ausente na requisição"}), 400

    with KeycloakAuthService() as auth_service:
        token_response, error_msg = auth_service.exchange_code(
            code=code, redirect_uri=redirect_uri
        )
    if not token_response:
        return (
            jsonify(
                {
                    "error": "Falha na troca de código Keycloak",
                    "message": error_msg or "Código de autorização inválido",
                }
            ),
            401,
        )

    return jsonify(OIDCToken().dump(token_response)), 200


@routes.route("/token", methods=["POST", "OPTIONS"])
def refresh_token():
    """Endpoint to refresh access token using Keycloak refresh_token (offline_access)."""
    if request.method == "OPTIONS":
        return "", 204

    # Extrai refresh_token do corpo da requisição (JSON ou form-urlencoded) com fallback para headers
    token = None
    if request.is_json:
        payload = request.get_json(silent=True) or {}
        token = payload.get("refresh_token") or payload.get("refreshToken")

    if not token and request.form:
        token = request.form.get("refresh_token") or request.form.get("refreshToken")

    if not token:
        token = request.headers.get("Refresh-Token") or request.headers.get(
            "X-Refresh-Token"
        )

    if not token:
        return (
            jsonify(
                {
                    "error": "Parâmetro 'refresh_token' ausente no corpo da requisição",
                    "code": 400,
                }
            ),
            400,
        )

    with KeycloakAuthService() as auth_service:
        success, user, token_response, error_msg = auth_service.refresh_access_token(
            token
        )
    if not success or not token_response:
        return (
            jsonify(
                {
                    "error": "Falha na renovação do token",
                    "message": error_msg or "Refresh token inválido ou expirado",
                    "code": 401,
                }
            ),
            401,
        )

    return jsonify(OIDCToken().dump(token_response)), 200


@routes.route("/me", methods=["GET", "OPTIONS"])
def me():
    """Endpoint to retrieve the JWT payload for the authenticated user."""
    if request.method == "OPTIONS":
        return "", 204

    with KeycloakAuthService() as auth_service:
        token = auth_service.get_access_token_from_request()
        user_info = auth_service.get_user_info(token)
        if not user_info:
            return (
                jsonify(
                    {
                        "error": "Falha ao buscar usuário",
                        "code": 401,
                    }
                ),
                401,
            )

        return jsonify(user_info), 200


@routes.route("/signup", methods=["POST", "OPTIONS"])
def signup():
    """Endpoint to sign up a new user."""
    if request.method == "OPTIONS":
        return "", 204

    try:
        with KeycloakAdminService() as auth_service:
            user = auth_service.signup(request.json or {})
            if user:
                with UserModel() as project_service:
                    
            return jsonify(user), 201
    except ValidationError as err:
        return jsonify({"error": str(err)}), 400
    except Exception as err:
        return jsonify({"error": str(err)}), 500
