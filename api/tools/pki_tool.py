"""WireGuard Curve25519 keypair utilities for Linkon."""

import base64
import os
import shutil
import subprocess
from typing import Dict

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import x25519

import config


class PKITool:
    """Utility class for WireGuard keypair management."""

    pki_dir = os.path.join(config.DB_PATH, "pki")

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

    @staticmethod
    def generate_preshared_key() -> str:
        """Generate a WireGuard 256-bit PresharedKey (base64)."""
        wg_bin = shutil.which("wg")
        if wg_bin:
            res = subprocess.run(
                [wg_bin, "genpsk"], capture_output=True, text=True, check=True
            )
            return res.stdout.strip()
        return base64.b64encode(os.urandom(32)).decode("ascii")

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
