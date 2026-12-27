"""JWT Authentication and Authorization Service."""

import logging
from typing import Any, Dict, List, Optional

import bcrypt
import jwt
from flask import has_app_context

from api.repository.space_repository import (
    SpaceMembershipRepository,
    SpaceRepository,
)
from api.repository.user_repository import UserRepository
from middleware.jwt_manager import JWTManager

logger = logging.getLogger(__name__)


class AuthException(Exception):
    """Custom exception for authentication and authorization errors."""

    def __init__(self, message: str, status_code: int = 401):
        super().__init__(message)
        self.status_code = status_code


class AuthService:
    """Service for local JWT authentication, password verification, and RBAC."""

    def __init__(self) -> None:
        self.jwt_manager = (
            JWTManager.get_current_instance() if has_app_context() else JWTManager()
        )

    def __enter__(self) -> "AuthService":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        pass

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a plaintext password using bcrypt."""
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def verify_password(password: str, password_hash: Optional[str]) -> bool:
        """Verify a plaintext password against a stored bcrypt hash."""
        if not password_hash:
            return False
        try:
            return bcrypt.checkpw(
                password.encode("utf-8"), password_hash.encode("utf-8")
            )
        except Exception:
            return False

    @staticmethod
    def _normalize_authorities(user: Dict[str, Any]) -> List[str]:
        authorities = list(user.get("authorities") or [])
        role = user.get("role")
        if role and role not in authorities:
            authorities.append(role)
        return authorities

    def build_token_response(self, user: Dict[str, Any]) -> Dict[str, Any]:
        """Build standard token response dictionary using JWTManager."""
        sanitized_user = dict(user)
        sanitized_user.pop("password_hash", None)
        authorities = self._normalize_authorities(sanitized_user)
        sanitized_user["authorities"] = authorities

        profile = {
            "id": sanitized_user["id"],
            "username": sanitized_user.get("username"),
            "email": sanitized_user.get("email"),
            "first_name": sanitized_user.get("first_name"),
            "last_name": sanitized_user.get("last_name"),
            "role": sanitized_user.get("role", "admin"),
        }
        extra_claims = {
            "username": sanitized_user.get("username"),
            "email": sanitized_user.get("email"),
            "given_name": sanitized_user.get("first_name"),
            "family_name": sanitized_user.get("last_name"),
            "role": sanitized_user.get("role", "admin"),
        }
        access_token = self.jwt_manager.create_access_token(
            sub=sanitized_user["id"],
            profile=profile,
            authorities=authorities,
            extra_claims=extra_claims,
        )
        refresh_token = self.jwt_manager.create_refresh_token(sub=sanitized_user["id"])

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
            "expires_in": self.jwt_manager.expire_seconds,
            "user": sanitized_user,
        }

    def get_access_token_from_request(self) -> Optional[str]:
        """Extract Bearer access token from the Authorization header via JWTManager."""
        try:
            return self.jwt_manager.get_token_from_request()
        except Exception as err:
            raise AuthException(str(err), status_code=401) from err

    def get_payload(self, token: str) -> Dict[str, Any]:
        """Verify and decode a JWT token via JWTManager."""
        try:
            clean_token = self.jwt_manager.normalize_token(token)
            return self.jwt_manager.decode(clean_token)
        except jwt.ExpiredSignatureError as err:
            raise AuthException("Token expired", status_code=401) from err
        except jwt.InvalidTokenError as err:
            raise AuthException("Invalid token", status_code=401) from err
        except Exception as err:
            raise AuthException(str(err), status_code=401) from err

    def register(self, dto: Dict[str, Any]) -> Dict[str, Any]:
        """Register a new user, provision a default space, and return JWT tokens."""
        username = dto["username"].strip()
        email = dto["email"].strip().lower()
        password = dto["password"]

        with UserRepository(auto_commit=False) as user_repo:
            if user_repo.get_by_username(username):
                raise AuthException("Username already exists", status_code=409)
            if user_repo.get_by_email(email):
                raise AuthException("Email already exists", status_code=409)

            is_first_user = user_repo.count_all() == 0
            role = "superuser" if is_first_user else "admin"
            authorities = (
                ["superuser", "admin", "viewer"]
                if is_first_user
                else ["admin", "viewer"]
            )

            user_id = user_repo.persist(
                {
                    "username": username,
                    "email": email,
                    "password_hash": self.hash_password(password),
                    "first_name": dto.get("first_name"),
                    "last_name": dto.get("last_name"),
                    "role": role,
                    "authorities": authorities,
                    "is_active": True,
                }
            )
            created_user = user_repo.get_by_id(user_id)

            if is_first_user:
                with SpaceRepository(
                    auto_commit=False, conn=user_repo.conn
                ) as space_repo:
                    spk = space_repo.persist(
                        {
                            "name": f"@{username}'s space",
                            "description": "Default space",
                            "owner_id": created_user["id"],
                        }
                    )
                    with SpaceMembershipRepository(
                        auto_commit=False, conn=user_repo.conn
                    ) as spm_repo:
                        spm_repo.persist(
                            {
                                "space": {"id": spk},
                                "user": {"id": created_user["id"]},
                                "role": "owner",
                            }
                        )

            user_repo.conn.commit()

        return self.build_token_response(created_user)

    def login(self, identifier: str, password: str) -> Dict[str, Any]:
        """Authenticate a user by username or email and return JWT tokens."""
        with UserRepository() as user_repo:
            user = user_repo.get_by_identifier(identifier.strip())

        if not user or not self.verify_password(password, user.get("password_hash")):
            raise AuthException("Invalid credentials", status_code=401)

        if user.get("is_active") is False:
            raise AuthException("User account is inactive", status_code=403)

        return self.build_token_response(user)

    def refresh(self, refresh_token: str) -> Dict[str, Any]:
        """Validate a refresh token and issue a fresh token pair."""
        payload = self.get_payload(refresh_token)
        user_id = payload.get("sub")
        if not user_id:
            raise AuthException("Invalid refresh token", status_code=401)

        with UserRepository() as user_repo:
            user = user_repo.get_by_id(user_id)

        if not user:
            raise AuthException("User not found", status_code=401)
        if user.get("is_active") is False:
            raise AuthException("User account is inactive", status_code=403)

        return self.build_token_response(user)

    def get_current_user(self, user_id: str) -> Dict[str, Any]:
        """Fetch current authenticated user profile."""
        with UserRepository() as user_repo:
            user = user_repo.get_by_id(user_id)
        if not user:
            raise AuthException("User not found", status_code=404)
        user.pop("password_hash", None)
        user["authorities"] = self._normalize_authorities(user)
        return user
