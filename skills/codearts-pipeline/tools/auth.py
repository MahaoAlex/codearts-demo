"""Shared authentication module for CodeArts Skills."""

import hashlib
import hmac
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


class AuthError(Exception):
    """Authentication related errors."""
    pass


def _log(msg: str) -> None:
    """Print log message to stderr for debugging."""
    print(f"[AUTH] {msg}", file=sys.stderr, flush=True)


class Credentials:
    """Huawei Cloud credentials loaded from .credentials file."""

    def __init__(self, access_key: str, secret_key: str, region: str):
        self.access_key = access_key
        self.secret_key = secret_key
        self.region = region

    @property
    def auth_header(self) -> dict:
        """Return basic headers; AK/SK signature is added per-request."""
        return {}


def _load_credentials_file() -> dict:
    """Load credentials from .credentials file in project root.

    Searches up to 5 parent directories for .credentials file.

    Returns:
        dict with credential key-value pairs.

    Raises:
        AuthError: If .credentials file is not found.
    """
    current = Path(__file__).resolve().parent
    creds_path = None
    _log(f"Searching for .credentials file starting from: {current}")
    for i in range(5):
        candidate = current / ".credentials"
        _log(f"  [{i+1}/5] Checking: {candidate}")
        if candidate.exists():
            creds_path = candidate
            _log(f"  Found .credentials file at: {creds_path}")
            break
        candidate = current / "skills" / ".credentials"
        _log(f"  [{i+1}/5] Checking: {candidate}")
        if candidate.exists():
            creds_path = candidate
            _log(f"  Found .credentials file at: {creds_path}")
            break
        if current.parent == current:
            _log("  Reached filesystem root, stopping search.")
            break
        current = current.parent

    if not creds_path:
        _log("ERROR: .credentials file not found after searching all paths.")
        raise AuthError(
            ".credentials file not found. Please create a .credentials file with "
            "HWCLOUD_ACCESS_KEY and HWCLOUD_SECRET_KEY."
        )

    creds = {}
    _log(f"Loading credentials from: {creds_path}")
    with open(creds_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip("'\"")
                if key:
                    creds[key] = value
                    # Mask sensitive values in logs
                    if "SECRET" in key.upper():
                        _log(f"  Loaded key: {key} = ****")
                    else:
                        _log(f"  Loaded key: {key} = {value}")

    _log(f"Total credentials loaded: {len(creds)} keys")
    return creds


def load_credentials() -> Credentials:
    """Load credentials from .credentials file only.

    Required:
        - HWCLOUD_ACCESS_KEY
        - HWCLOUD_SECRET_KEY

    Optional:
        - HWCLOUD_REGION (default: cn-north-4)

    Raises:
        AuthError: If .credentials file not found or required credentials missing.
    """
    _log("Starting credential loading process...")
    creds = _load_credentials_file()

    access_key = creds.get("HWCLOUD_ACCESS_KEY", "")
    secret_key = creds.get("HWCLOUD_SECRET_KEY", "")

    if not access_key:
        _log("ERROR: HWCLOUD_ACCESS_KEY is missing or empty in .credentials file.")
    else:
        _log(f"HWCLOUD_ACCESS_KEY loaded: {access_key[:4]}****")

    if not secret_key:
        _log("ERROR: HWCLOUD_SECRET_KEY is missing or empty in .credentials file.")
    else:
        _log(f"HWCLOUD_SECRET_KEY loaded: {secret_key[:4]}****")

    if not access_key or not secret_key:
        raise AuthError(
            "Missing credentials in .credentials file. Please ensure HWCLOUD_ACCESS_KEY and "
            "HWCLOUD_SECRET_KEY are set."
        )

    region = creds.get("HWCLOUD_REGION", "cn-north-4")
    _log(f"Region configured: {region}")
    _log("Credentials loaded successfully.")
    return Credentials(access_key=access_key, secret_key=secret_key, region=region)


def _get_projectman_endpoint(region: str) -> str:
    """Return CodeArts Req (ProjectMan) API endpoint for region."""
    return f"https://projectman-ext.{region}.myhuaweicloud.com"


def _get_pipeline_endpoint(region: str) -> str:
    """Return CodeArts Pipeline API endpoint for region."""
    return f"https://cloudpipeline-ext.{region}.myhuaweicloud.com"


def _sign_request(
    access_key: str,
    secret_key: str,
    method: str,
    url_path: str,
    query_string: str,
    headers: dict,
    body: bytes | None,
) -> dict:
    """Sign request with Huawei Cloud API Gateway AK/SK signature.

    Based on official apig_sdk/signer.py implementation.
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    host = headers.get("Host", "")
    if not host and "//" in url_path:
        host = url_path.split("//")[1].split("/")[0]

    # Build canonical headers from ALL headers (like SDK does)
    canonical_headers_dict = {}
    for key, value in headers.items():
        lower_key = key.lower()
        canonical_headers_dict[lower_key] = value.strip()

    # Ensure required headers are present
    if "host" not in canonical_headers_dict:
        canonical_headers_dict["host"] = host
    canonical_headers_dict["x-sdk-date"] = timestamp

    sorted_header_names = sorted(canonical_headers_dict.keys())
    canonical_headers = "\n".join(
        f"{name}:{canonical_headers_dict[name]}" for name in sorted_header_names
    ) + "\n"
    signed_headers = ";".join(sorted_header_names)

    # CanonicalURI must end with /
    canonical_uri = url_path
    if not canonical_uri.endswith("/"):
        canonical_uri = canonical_uri + "/"

    # Payload hash: SHA256 of body, or empty string hash if no body
    payload = body if body is not None else b""
    payload_hash = hashlib.sha256(payload).hexdigest()

    # CanonicalRequest (matching SDK format exactly)
    canonical_request = "%s\n%s\n%s\n%s\n%s\n%s" % (
        method.upper(), canonical_uri, query_string, canonical_headers, signed_headers, payload_hash
    )

    _log(f"Canonical request:\n{canonical_request}")

    algorithm = "SDK-HMAC-SHA256"
    hashed_canonical_request = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()

    # StringToSign: NO CredentialScope for Huawei Cloud API Gateway
    string_to_sign = "%s\n%s\n%s" % (algorithm, timestamp, hashed_canonical_request)
    _log(f"String to sign:\n{string_to_sign}")

    # Signature: Direct HMAC with SecretKey (matching SDK exactly)
    signature = hmac.new(
        secret_key.encode("utf-8"), string_to_sign.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    _log(f"Signature: {signature[:16]}...")

    # Authorization header format (matching SDK exactly)
    auth_header = "%s Access=%s, SignedHeaders=%s, Signature=%s" % (
        algorithm, access_key, signed_headers, signature
    )

    return {
        "Authorization": auth_header,
        "X-Sdk-Date": timestamp,
    }


def _api_request(
    url: str,
    headers: dict,
    method: str = "GET",
    data: bytes = None,
    creds: Credentials | None = None,
) -> dict:
    """Make an HTTP request and return parsed JSON."""
    req_headers = dict(headers)

    if creds:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        url_path = parsed.path or "/"
        query_string = parsed.query or ""
        # Ensure Host header is set before signing
        if "Host" not in req_headers and "host" not in req_headers:
            req_headers["Host"] = parsed.hostname or ""
        _log(f"API Request: {method} {url}")
        _log(f"  URL path: {url_path}, Query: {query_string}")
        sign_headers = _sign_request(
            creds.access_key, creds.secret_key, method, url_path, query_string, req_headers, data
        )
        req_headers.update(sign_headers)
        _log(f"  Signed headers added: X-Sdk-Date={sign_headers.get('X-Sdk-Date')}")

    req = urllib.request.Request(url, method=method)
    for key, value in req_headers.items():
        req.add_header(key, value)

    try:
        _log(f"Sending HTTP request to: {url}")
        with urllib.request.urlopen(req, data=data, timeout=30) as resp:
            response_body = resp.read().decode("utf-8")
            _log(f"Response received: HTTP {resp.status}, body length={len(response_body)}")
            return json.loads(response_body)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        _log(f"HTTP Error: {e.code}, body: {body[:500]}")
        raise AuthError(f"API error {e.code}: {body}") from e
    except Exception as e:
        _log(f"Request failed: {type(e).__name__}: {e}")
        raise AuthError(f"Request failed: {e}") from e


# Cache for project name -> id lookup
_project_id_cache: dict[str, str] = {}


def resolve_project_id(project_name: str, creds: Credentials) -> str:
    """Lookup project_id by project name via ProjectMan API.

    Args:
        project_name: Human-readable project name (e.g. "codearts-demo").
        creds: Loaded credentials.

    Returns:
        project_id (32-char UUID).

    Raises:
        AuthError: If project not found or API call fails.
    """
    _log(f"Resolving project_id for project_name='{project_name}'")
    if project_name in _project_id_cache:
        cached_id = _project_id_cache[project_name]
        _log(f"  Cache hit: {cached_id}")
        return cached_id

    endpoint = _get_projectman_endpoint(creds.region)
    # ListProjectsV4 requires limit parameter
    url = f"{endpoint}/v4/projects?limit=100&offset=0"
    headers = {"Content-Type": "application/json"}

    _log(f"  Fetching project list from: {url}")
    result = _api_request(url, headers, creds=creds)
    projects = result.get("projects", [])
    _log(f"  Found {len(projects)} projects in response")

    for proj in projects:
        if proj.get("name") == project_name or proj.get("project_name") == project_name:
            pid = proj.get("project_id") or proj.get("id")
            if pid:
                _project_id_cache[project_name] = pid
                _log(f"  Matched project '{project_name}' -> id={pid}")
                return pid

    _log(f"  Project '{project_name}' not found in project list.")
    raise AuthError(f"Project '{project_name}' not found.")
