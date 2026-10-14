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
from api.repository.project_repository import (
    ProjectRepository,
    ProjectMembershipRepository,
)
from api.repository.user_repository import UserRepository
from api.services.oauth_service import KeycloakAdminService, KeycloakAuthService
from middleware.base_controller import (
    response_data,
    response_error,
    response_error_401,
    response_error_403,
)
from middleware.logging_manager import logger

routes = Blueprint("oauth", __name__)


@routes.route("/config", methods=["GET"])
def get_auth_config():
    """Returns public configuration and endpoints for Keycloak OIDC."""
    with KeycloakAuthService() as auth_service:
        data = auth_service.get_public_config()
    return jsonify({"data": KeycloakConfigSchema().dump(data)}), 200


@routes.route("/callback", methods=["GET"])
def oauth_callback():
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


@routes.route("/token", methods=["POST"])
def refresh_token():
    """Endpoint to refresh access token using Keycloak refresh_token (offline_access)."""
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
        return response_error(
            "Missing 'refresh_token' parameter in request body", code=400
        )

    with KeycloakAuthService() as auth_service:
        success, user, token_response, error_msg = auth_service.refresh_access_token(
            token
        )
    if not success or not token_response:
        return response_error_401("Failed to refresh token", str(error_msg))

    return response_data(token_response, schema=OIDCToken())


@routes.route("/me", methods=["GET"])
def me():
    """Endpoint to retrieve the JWT payload for the authenticated user."""
    with KeycloakAuthService() as auth_service:
        token = auth_service.get_access_token_from_request()
        user_info = auth_service.get_user_info(token)
        if not user_info:
            return response_error_401("Failed to retrieve user information")
        return response_data(
            {
                "id": user_info.get("sub"),
                "email": user_info.get("email"),
                "emailVerified": user_info.get("email_verified"),
                "name": user_info.get("name"),
                "authorities": user_info.get("authorities"),
            },
            schema=UserSchema(),
        )


@routes.route("/signup", methods=["POST"])
def signup():
    """Endpoint to sign up a new user."""
    if not config.SIGNUP_ENABLED:
        return response_error_403("Signup is not enabled")
    try:
        with KeycloakAdminService() as auth_service:
            user = auth_service.signup(request.json or {})
            if user:
                with UserRepository() as user_repo:
                    upk = user_repo.persist(
                        {
                            "id": user.get("id"),
                            "username": user.get("username"),
                            "email": user.get("email"),
                            "first_name": user.get("firstName"),
                            "last_name": user.get("lastName"),
                            "created_at": datetime.now(timezone.utc).isoformat(),
                        }
                    )
                with ProjectRepository() as project_repo:
                    project_data = {
                        "name": f"@{user.get('email')}'s space",
                        "description": "Default project for new user",
                    }
                    pjk = project_repo.persist(project_data)
                    with ProjectMembershipRepository() as pjm_dao:
                        pjm_dao.persist(
                            {
                                "project": {"id": pjk},
                                "user": {"id": upk},
                                "role": "owner",
                            }
                        )

            return response_data(user, schema=UserSchema(), status_code=201)
    except ValidationError as err:
        return response_error(str(err), code=400)
    except Exception as err:
        return response_error(str(err), code=500)


@routes.route("/signup/validate", methods=["PUT"])
def signup_validate():
    """Endpoint to validate a user in Keycloak."""
    try:
        user_data = request.json or {}
        with KeycloakAdminService() as auth_service:
            is_valid = auth_service.update_user_validated(user_data["email"])
            return response_data({"is_valid": is_valid}, status_code=201)
    except ValidationError as err:
        return response_error(str(err), code=400)
    except Exception as err:
        return response_error(str(err), code=500)
