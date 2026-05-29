"""Shared authentication module for CodeArts Skills."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path


class AuthError(Exception):
    """Authentication related errors."""
    pass


class Credentials:
    """Huawei Cloud credentials loaded from hcloud CLI cache."""

    def __init__(self, token: str, token_type: str, region: str, project_id: str):
        self.token = token
        self.token_type = token_type
        self.region = region
        self.project_id = project_id

    @property
    def auth_header(self) -> dict:
        return {"Authorization": f"{self.token_type} {self.token}"}


def _get_credentials_path() -> Path:
    """Return the path to the credentials file."""
    return Path.home() / ".huawei" / "codearts-skills" / "credentials.json"


def load_credentials() -> Credentials:
    """Load credentials from hcloud CLI cache file.

    Raises:
        AuthError: If file not found, permission error, or token expired.
    """
    creds_path = _get_credentials_path()

    if not creds_path.exists():
        raise AuthError(
            "Credentials file not found. "
            "Please run 'hcloud auth login' first."
        )

    # Check file permissions (should be 600)
    mode = os.stat(creds_path).st_mode
    if mode & 0o077:
        raise AuthError(
            f"Permission denied: {creds_path} permissions should be 600."
        )

    with open(creds_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    creds = data.get("credentials", {})
    token = creds.get("token", "")
    token_type = creds.get("token_type", "Bearer")
    region = creds.get("region", "cn-north-4")
    project_id = creds.get("project_id", "")

    if not token:
        raise AuthError("Token not found in credentials file.")

    # Check expiration
    expires_at_str = creds.get("expires_at", "")
    if expires_at_str:
        expires_at = datetime.fromisoformat(expires_at_str.replace("Z", "+00:00"))
        if datetime.now(timezone.utc) > expires_at:
            raise AuthError(
                "Token expired. Please run 'hcloud auth login' to refresh."
            )

    return Credentials(
        token=token,
        token_type=token_type,
        region=region,
        project_id=project_id,
    )
