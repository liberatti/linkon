"""Keycloak OpenID Connect (OIDC) authentication service."""

import datetime
import json
import logging
from typing import Any, Dict, List, Optional, Tuple

import jwt
import requests

import config

logger = logging.getLogger(__name__)


class KeycloakException(Exception):
    """Custom exception for Keycloak operations."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


class KeycloakAuthService:
    """Service to authenticate users against Keycloak OpenID Connect (OIDC) and issue tokens."""

    def __init__(self):
        self.base_realm_url = f"{config.KC_PUBLIC_URL}/realms/{config.KC_REALM}"
        self.base_realm_api = f"{config.KC_URL}/realms/{config.KC_REALM}"

        self.client_id = config.KC_CLIENT_ID
        self.ssl_verify = config.KC_SSL_VERIFY

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass

    def get_public_config(self) -> Dict[str, Any]:
        """Returns public metadata and endpoints for Keycloak OIDC."""
        return {"url": self.base_realm_url, "client_id": self.client_id}

    def exchange_code(
        self,
        code: str,
        redirect_uri: str,
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        """Exchanges an authorization code for tokens (Authorization Code Flow)."""
        data = {
            "grant_type": "authorization_code",
            "client_id": self.client_id,
            "code": code,
            "redirect_uri": redirect_uri,
        }

        try:
            response = requests.post(
                f"{self.base_realm_api}/protocol/openid-connect/token",
                data=data,
                timeout=10,
                verify=self.ssl_verify,
            )
            if response.status_code == 200:
                return response.json(), None

            try:
                err_body = response.json()
                err_desc = (
                    err_body.get("error_description")
                    or err_body.get("error")
                    or f"HTTP {response.status_code}"
                )
            except Exception:
                err_desc = response.text or f"HTTP {response.status_code}"

            logger.warning(
                f"[Keycloak] Exchange code failed ({response.status_code}): {err_desc}"
            )
            return None, err_desc
        except Exception as e:
            logger.error(f"[Keycloak] Error during code exchange: {e}", exc_info=True)
            return None, str(e)

    @staticmethod
    def get_access_token_from_request() -> Optional[str]:
        """Extracts the Bearer access token from Flask request headers, body or query params."""
        from flask import request

        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header.split(" ", 1)[1].strip()

    def get_payload(self, token: str) -> Dict[str, Any]:
        """Decodes the JWT token and returns its claims payload."""
        token = str(token).strip().strip('"').strip("'")
        if token.startswith("Bearer "):
            token = token.split(" ", 1)[1].strip()
        payload = jwt.decode(
            token,
            options={
                "verify_signature": False,
                "verify_exp": True,
                "verify_aud": False,
            },
        )
        roles = set()
        if "resource_access" in payload:
            client_roles = payload.pop("resource_access", {}).get(self.client_id, {})
            client_roles = client_roles.get("roles", [])
            if isinstance(client_roles, list):
                roles.update(client_roles)
        if "groups" in payload:
            groups = payload.pop("groups", [])
            for group in groups:
                roles.add(f"group:{group}")
        if roles:
            payload["authorities"] = list(roles)
        return payload

    def get_user_info(self, token: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Retrieves user info from Keycloak userinfo endpoint or decodes token claims."""
        if not token:
            token = self.get_access_token_from_request()

        headers = {"Authorization": f"Bearer {token}"}
        try:
            response = requests.get(
                self.userinfo_endpoint,
                headers=headers,
                timeout=10,
                verify=self.ssl_verify,
            )
            if response.status_code == 200:
                user_info = response.json()
                return user_info
        except Exception as e:
            logger.warning(f"[Keycloak] Error calling userinfo endpoint: {e}")
