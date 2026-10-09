"""Keycloak OpenID Connect (OIDC) authentication service."""

import datetime
import json
import logging
from typing import Any, Dict, List, Optional, Tuple

import jwt
import requests

import config

logger = logging.getLogger(__name__)


class KeycloakAdminService:
    """Service to administer users against Keycloak REST API."""

    def __init__(self):
        self.server_url = config.KC_URL
        self.realm = config.KC_REALM
        self.ssl_verify = config.KC_SSL_VERIFY
        self.users_endpoint = f"{self.server_url}/admin/realms/{self.realm}/users"

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass

    def get_admin_token(self) -> str:
        """Obtains an admin access token using admin-cli from master realm."""
        token_endpoint = (
            f"{self.server_url}/realms/master/protocol/openid-connect/token"
        )
        data = {
            "client_id": "admin-cli",
            "username": config.KC_ADMIN_USERNAME,
            "password": config.KC_ADMIN_PASSWORD,
            "grant_type": "password",
        }
        res = requests.post(
            token_endpoint, data=data, timeout=10, verify=self.ssl_verify
        )
        if res.status_code == 200:
            return res.json().get("access_token")
        raise Exception(
            f"Falha ao obter token de admin no Keycloak ({res.status_code}): {res.text}"
        )

    def get_user_by_email(
        self, email: str, token: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Retrieves a user by email from Keycloak."""
        token = token or self.get_admin_token()
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        }
        url = f"{self.users_endpoint}?email={email}&exact=true"
        res = requests.get(url, headers=headers, timeout=10, verify=self.ssl_verify)
        if res.status_code == 200:
            users = res.json()
            if users and isinstance(users, list):
                return users[0]
        return None

    def update_user_validated(self, user_id: str, token: Optional[str] = None) -> bool:
        """Sets emailVerified to True for a user in Keycloak."""
        token = token or self.get_admin_token()
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        }
        url = f"{self.users_endpoint}/{user_id}"
        payload = {"emailVerified": True}
        res = requests.put(
            url, headers=headers, json=payload, timeout=10, verify=self.ssl_verify
        )
        if res.status_code in (200, 204):
            return True
        logger.error(
            f"[KeycloakAdmin] Falha ao validar usuário {user_id} ({res.status_code}): {res.text}"
        )
        return False

    def user_validated(self, email: str) -> bool:
        """Validates a user in Keycloak (emailVerified=True) given their email address."""
        token = self.get_admin_token()
        user = self.get_user_by_email(email, token=token)
        if user and user.get("id"):
            return self.update_user_validated(user["id"], token=token)
        logger.warning(
            f"[KeycloakAdmin] Usuário com email '{email}' não encontrado para validação."
        )
        return False

    def assign_realm_role(self, user_id: str, role_name: str, token: str) -> None:
        """Assigns a realm-level role to a user in Keycloak."""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        }
        role_url = f"{self.server_url}/admin/realms/{self.realm}/roles/{role_name}"
        res = requests.get(
            role_url, headers=headers, timeout=10, verify=self.ssl_verify
        )
        if res.status_code != 200:
            logger.warning(
                f"[KeycloakAdmin] Falha ao buscar role '{role_name}' ({res.status_code}): {res.text}"
            )
            return

        role_data = res.json()
        mapping_url = f"{self.server_url}/admin/realms/{self.realm}/users/{user_id}/role-mappings/realm"
        map_res = requests.post(
            mapping_url,
            headers=headers,
            json=[role_data],
            timeout=10,
            verify=self.ssl_verify,
        )
        if map_res.status_code not in (200, 204):
            logger.warning(
                f"[KeycloakAdmin] Falha ao atribuir role '{role_name}' ao usuário {user_id} ({map_res.status_code}): {map_res.text}"
            )

    def signup(self, user: dict) -> Dict[str, Any]:
        """Creates a new user in Keycloak using the Admin REST API and assigns offline_access role."""
        token = self.get_admin_token()

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        }
        user_data = {
            "username": user.get("username"),
            "email": user.get("email"),
            "firstName": user.get("firstName"),
            "lastName": user.get("lastName"),
            "enabled": True,
            "emailVerified": False,
            "credentials": (
                [
                    {
                        "type": "password",
                        "value": user.get("password"),
                        "temporary": False,
                    }
                ]
                if user.get("password")
                else []
            ),
        }

        response = requests.post(
            self.users_endpoint,
            headers=headers,
            json=user_data,
            timeout=12,
            verify=self.ssl_verify,
        )

        if response.status_code == 201:
            user_id = None
            location = response.headers.get("Location")
            if location:
                user_id = location.rstrip("/").split("/")[-1]

            if not user_id and user_data.get("username"):
                get_user_res = requests.get(
                    f"{self.users_endpoint}?username={user_data['username']}&exact=true",
                    headers=headers,
                    timeout=10,
                    verify=self.ssl_verify,
                )
                if get_user_res.status_code == 200:
                    users_list = get_user_res.json()
                    if users_list and isinstance(users_list, list):
                        user_id = users_list[0].get("id")

            if user_id:
                self.assign_realm_role(
                    user_id=user_id, role_name="offline_access", token=token
                )

            return {
                "id": user_id,
                "username": user_data["username"],
                "email": user_data["email"],
                "firstName": user_data["firstName"],
                "lastName": user_data["lastName"],
                "enabled": True,
                "roles": ["offline_access"],
            }

        try:
            err_data = response.json()
            err_msg = (
                err_data.get("errorMessage") or err_data.get("error") or response.text
            )
        except Exception:
            err_msg = response.text or f"HTTP {response.status_code}"

        logger.error(
            f"[KeycloakAdmin] Falha ao criar usuário ({response.status_code}): {err_msg}"
        )
        raise Exception(
            f"Falha ao criar usuário no Keycloak ({response.status_code}): {err_msg}"
        )


class KeycloakAuthService:
    """Service to authenticate users against Keycloak OpenID Connect (OIDC) and issue tokens."""

    def __init__(self):
        self.server_url = config.KC_URL
        self.realm = config.KC_REALM
        self.client_id = config.KC_CLIENT_ID
        self.client_secret = config.KC_SECRET_KEY
        self.ssl_verify = config.KC_SSL_VERIFY

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass

    @property
    def base_realm_url(self) -> str:
        return f"{self.server_url}/realms/{self.realm}"

    @property
    def token_endpoint(self) -> str:
        return f"{self.base_realm_url}/protocol/openid-connect/token"

    @property
    def userinfo_endpoint(self) -> str:
        return f"{self.base_realm_url}/protocol/openid-connect/userinfo"

    @property
    def auth_endpoint(self) -> str:
        return f"{self.base_realm_url}/protocol/openid-connect/auth"

    @property
    def logout_endpoint(self) -> str:
        return f"{self.base_realm_url}/protocol/openid-connect/logout"

    @property
    def jwks_endpoint(self) -> str:
        return f"{self.base_realm_url}/protocol/openid-connect/certs"

    def get_public_config(self) -> Dict[str, Any]:
        """Returns public metadata and endpoints for Keycloak OIDC."""
        public_url = getattr(config, "KC_PUBLIC_URL", None) or self.server_url
        base_public_realm = f"{public_url}/realms/{self.realm}"
        return {
            "provider": "keycloak",
            "url": public_url,
            "realm": self.realm,
            "client_id": self.client_id,
            "issuer": base_public_realm,
            "auth_endpoint": f"{base_public_realm}/protocol/openid-connect/auth",
            "token_endpoint": f"{base_public_realm}/protocol/openid-connect/token",
            "userinfo_endpoint": f"{base_public_realm}/protocol/openid-connect/userinfo",
            "end_session_endpoint": f"{base_public_realm}/protocol/openid-connect/logout",
        }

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
        if self.client_secret:
            data["client_secret"] = self.client_secret

        try:
            response = requests.post(
                self.token_endpoint,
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

    def refresh_access_token(
        self,
        refresh_token: str,
    ) -> Tuple[bool, Optional[Dict[str, Any]], Optional[Dict[str, Any]], Optional[str]]:
        """
        Refreshes access token using Keycloak token endpoint with refresh_token (supporting offline_access).

        Returns:
            (success: bool, user: Optional[dict], token_response: Optional[dict], error_msg: Optional[str])
        """
        if not refresh_token:
            return False, None, None, "Refresh token ausente."

        data = {
            "grant_type": "refresh_token",
            "client_id": self.client_id,
            "refresh_token": refresh_token,
        }
        if self.client_secret:
            data["client_secret"] = self.client_secret

        logger.info(f"[Keycloak] Refreshing access token via '{self.token_endpoint}'")
        try:
            response = requests.post(
                self.token_endpoint,
                data=data,
                timeout=12,
                verify=self.ssl_verify,
            )

            if response.status_code == 200:
                kc_tokens = response.json()
                if "refresh_token" not in kc_tokens and refresh_token:
                    kc_tokens["refresh_token"] = refresh_token

                return True, None, kc_tokens, None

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
                f"[Keycloak] Refresh token failed ({response.status_code}): {err_desc}"
            )
            return False, None, None, err_desc
        except Exception as e:
            logger.error(f"[Keycloak] Error during token refresh: {e}", exc_info=True)
            return False, None, None, str(e)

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
        if not token:
            return None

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
                try:
                    payload = self.get_payload(token)
                    if "authorities" in payload:
                        user_info["authorities"] = payload["authorities"]
                except Exception:
                    pass
                return user_info
        except Exception as e:
            logger.warning(f"[Keycloak] Error calling userinfo endpoint: {e}")

        try:
            return self.get_payload(token)
        except Exception:
            return None
