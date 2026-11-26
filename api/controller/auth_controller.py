"""Controller for JWT authentication and user profile endpoints."""

from flask import Blueprint, g, request
from marshmallow import ValidationError

from api.model.auth_model import (
    JWTTokenSchema,
    LoginSchema,
    RefreshTokenSchema,
    RegisterSchema,
    UserSchema,
)
from api.services.auth_service import AuthException, AuthService
from middleware.base_controller import (
    has_any_authority,
    response_data,
    response_error,
    response_error_parse,
    response_ok,
)

routes = Blueprint("auth", __name__)


@routes.route("/login", methods=["POST"])
def login():
    """Authenticate with username/email and password to obtain JWT tokens."""
    try:
        dto = LoginSchema().load(request.json or {})
        with AuthService() as auth_service:
            token_response = auth_service.login(
                identifier=dto["username"],
                password=dto["password"],
            )
        return response_data(token_response, schema=JWTTokenSchema())
    except ValidationError as err:
        return response_error_parse(err)
    except AuthException as err:
        return response_error(msg=str(err), code=err.status_code)


@routes.route("/register", methods=["POST"])
def register():
    """Register a new user account and return JWT tokens."""
    try:
        dto = RegisterSchema().load(request.json or {})
        with AuthService() as auth_service:
            token_response = auth_service.register(dto)
        return response_data(token_response, schema=JWTTokenSchema(), status_code=201)
    except ValidationError as err:
        return response_error_parse(err)
    except AuthException as err:
        return response_error(msg=str(err), code=err.status_code)


@routes.route("/refresh", methods=["POST"])
def refresh():
    """Exchange a valid refresh token for new JWT access and refresh tokens."""
    try:
        dto = RefreshTokenSchema().load(request.json or {})
        with AuthService() as auth_service:
            token_response = auth_service.refresh(dto["refresh_token"])
        return response_data(token_response, schema=JWTTokenSchema())
    except ValidationError as err:
        return response_error_parse(err)
    except AuthException as err:
        return response_error(msg=str(err), code=err.status_code)


@routes.route("/me", methods=["GET"])
@has_any_authority()
def me():
    """Return the authenticated user's profile."""
    try:
        user_id = getattr(g, "upk", None)
        with AuthService() as auth_service:
            user = auth_service.get_current_user(user_id)
        return response_data(user, schema=UserSchema())
    except AuthException as err:
        return response_error(msg=str(err), code=err.status_code)


@routes.route("/logout", methods=["POST"])
@has_any_authority()
def logout():
    """Acknowledge client logout (stateless JWT)."""
    return response_ok("Logged out")
