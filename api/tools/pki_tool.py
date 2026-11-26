"""Public Key Infrastructure (Easy-RSA) and WireGuard keypair utilities for Linkon."""

import base64
import os
import shutil
import subprocess
from typing import Dict

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import x25519

import config
from middleware.logging_manager import logger


class PKITool:
    """Utility class for Easy-RSA PKI and WireGuard keypair management."""

    pki_bin = os.environ.get("EASYRSA_BIN", os.path.join(config.BASE_PATH, "easy-rsa"))
    pki_dir = os.path.join(config.DB_PATH, "pki")
    re_pem = r"(-+BEGIN (?:.+)-+[\r\n]+(?:[A-Za-z0-9+/=]{1,64}[\r\n]+)+-+END (?:.+)-+[\r\n]+)"

    @classmethod
    def _easyrsa_exe(cls) -> str:
        """Resolve the easyrsa executable path."""
        candidate = os.path.join(cls.pki_bin, "easyrsa")
        if os.path.isfile(candidate):
            return candidate
        fallback = "/opt/easy-rsa/easyrsa"
        if os.path.isfile(fallback):
            return fallback
        return shutil.which("easyrsa") or candidate

    @classmethod
    def _run_easyrsa(cls, args: list[str]) -> subprocess.CompletedProcess | None:
        """Run an Easy-RSA command safely without shell=True."""
        exe = cls._easyrsa_exe()
        if not os.path.isfile(exe):
            logger.warning(f"Easy-RSA binary not found at {exe}; skipping PKI command")
            return None
        cmd = [exe, "--batch", f"--pki-dir={cls.pki_dir}", *args]
        return subprocess.run(cmd, capture_output=True, text=True, check=False)

    @classmethod
    def create_pki(cls, server_name: str = "linkon-server") -> None:
        """Initialize PKI directory structure, CA, server certificate, and CRL."""
        logger.info(f"Initializing PKI in {cls.pki_dir}")
        os.makedirs(cls.pki_dir, exist_ok=True)
        for args in (
            ["init-pki"],
            ["build-ca", "nopass"],
            ["--days=3650", "build-server-full", server_name, "nopass"],
            ["--days=3650", "gen-crl"],
        ):
            cls._run_easyrsa(args)

    @classmethod
    def ensure_pki(cls, server_name: str = "linkon-server") -> None:
        """Initialize PKI only if the CA certificate does not already exist."""
        ca_crt = os.path.join(cls.pki_dir, "ca.crt")
        if not os.path.isfile(ca_crt):
            cls.create_pki(server_name=server_name)

    @staticmethod
    def _read_pem(path: str) -> str | None:
        """Read a PEM file if it exists, returning its text content or None."""
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        return None

    @classmethod
    def create_client(cls, user_id: str) -> Dict[str, str | None]:
        """Generate client certificate and private key without password and return paths + PEMs."""
        cls.ensure_pki()
        cls._run_easyrsa(["--days=3650", "build-client-full", str(user_id), "nopass"])
        crt_path = os.path.join(cls.pki_dir, "issued", f"{user_id}.crt")
        key_path = os.path.join(cls.pki_dir, "private", f"{user_id}.key")
        ca_path = os.path.join(cls.pki_dir, "ca.crt")
        return {
            "crt": crt_path,
            "key": key_path,
            "ca": ca_path,
            "crt_pem": cls._read_pem(crt_path),
            "key_pem": cls._read_pem(key_path),
            "ca_pem": cls._read_pem(ca_path),
        }

    @classmethod
    def remove_client(cls, user_id: str) -> None:
        """Revoke client certificate for a user ID and regenerate CRL."""
        cls._run_easyrsa(["revoke", str(user_id)])
        cls.gen_crl()

    @classmethod
    def gen_crl(cls) -> None:
        """Generate Certificate Revocation List (CRL)."""
        cls._run_easyrsa(["--days=3650", "gen-crl"])

    @classmethod
    def update_server_pki(cls, server_name: str = "linkon-server") -> None:
        """Regenerate server certificate."""
        cls._run_easyrsa(["--days=3650", "build-server-full", server_name, "nopass"])

    @staticmethod
    def generate_wireguard_keypair() -> Dict[str, str]:
        """Generate a WireGuard Curve25519 private/public keypair (base64)."""
        wg_bin = shutil.which("wg")
        if wg_bin:
            priv_res = subprocess.run(
                [wg_bin, "genkey"], capture_output=True, text=True, check=True
            )
            private_key = priv_res.stdout.strip()
            pub_res = subprocess.run(
                [wg_bin, "pubkey"],
                input=f"{private_key}\n",
                capture_output=True,
                text=True,
                check=True,
            )
            public_key = pub_res.stdout.strip()
            return {"private_key": private_key, "public_key": public_key}

        priv_obj = x25519.X25519PrivateKey.generate()
        priv_bytes = priv_obj.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption(),
        )
        pub_bytes = priv_obj.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        return {
            "private_key": base64.b64encode(priv_bytes).decode("ascii"),
            "public_key": base64.b64encode(pub_bytes).decode("ascii"),
        }

    @classmethod
    def ensure_server_wireguard_keypair(cls) -> Dict[str, str]:
        """Ensure the server WireGuard keypair exists on disk and return it."""
        os.makedirs(cls.pki_dir, exist_ok=True)
        priv_path = os.path.join(cls.pki_dir, "wg_server.key")
        pub_path = os.path.join(cls.pki_dir, "wg_server.pub")

        if os.path.isfile(priv_path) and os.path.isfile(pub_path):
            with open(priv_path, "r", encoding="utf-8") as f:
                priv = f.read().strip()
            with open(pub_path, "r", encoding="utf-8") as f:
                pub = f.read().strip()
            return {"private_key": priv, "public_key": pub}

        keypair = cls.generate_wireguard_keypair()
        return cls.set_server_wireguard_keypair(
            keypair["private_key"], keypair["public_key"]
        )

    @classmethod
    def set_server_wireguard_keypair(
        cls, private_key: str, public_key: str
    ) -> Dict[str, str]:
        """Persist the server WireGuard keypair to disk and return it."""
        os.makedirs(cls.pki_dir, exist_ok=True)
        priv_path = os.path.join(cls.pki_dir, "wg_server.key")
        pub_path = os.path.join(cls.pki_dir, "wg_server.pub")
        priv = private_key.strip()
        pub = public_key.strip()
        with open(priv_path, "w", encoding="utf-8") as f:
            f.write(priv + "\n")
        os.chmod(priv_path, 0o600)
        with open(pub_path, "w", encoding="utf-8") as f:
            f.write(pub + "\n")
        os.chmod(pub_path, 0o644)
        return {"private_key": priv, "public_key": pub}
