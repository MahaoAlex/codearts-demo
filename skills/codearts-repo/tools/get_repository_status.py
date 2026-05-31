"""Tool: get_repository_status - Check CodeArts Repo creation status."""

import json
import sys

from auth import load_credentials, AuthError, _api_request, _get_repo_endpoint


def _log(msg: str) -> None:
    """Print log message to stderr for debugging."""
    print(f"[GET_REPO_STATUS] {msg}", file=sys.stderr, flush=True)


def get_repository_status(
    repository_uuid: str,
    region: str = "cn-north-4",
) -> dict:
    """Get the creation status of a CodeArts repository.

    Args:
        repository_uuid: Repository UUID (32-char alphanumeric).
        region: Huawei Cloud region.

    Returns:
        dict with status info or error.
    """
    _log(f"Starting get_repository_status: repository_uuid={repository_uuid}, region={region}")

    try:
        creds = load_credentials()
    except AuthError as e:
        _log(f"Auth error: {e}")
        return {
            "error": {
                "code": "AUTH_ERROR",
                "message": str(e),
                "retryable": False,
            }
        }

    endpoint = _get_repo_endpoint(region)
    url = f"{endpoint}/v1/repositories/{repository_uuid}/status"
    headers = {"Content-Type": "application/json"}

    _log(f"Fetching repository status from: {url}")
    try:
        result = _api_request(url, headers, method="GET", creds=creds)
    except AuthError as e:
        _log(f"API request error: {e}")
        return {
            "error": {
                "code": "API_ERROR",
                "message": str(e),
                "retryable": True,
            }
        }

    _log(f"API response: {json.dumps(result, ensure_ascii=False)}")

    if result.get("status") != "success":
        error_info = result.get("error", {})
        error_code = error_info.get("code", "UNKNOWN")
        error_msg = error_info.get("message", "Unknown error")
        _log(f"API returned error: {error_code} - {error_msg}")
        return {
            "error": {
                "code": error_code,
                "message": error_msg,
                "retryable": False,
            }
        }

    status_code = result.get("result", 0)
    status_map = {
        0: "creating",
        1: "success",
        2: "failed",
    }
    status = status_map.get(status_code, f"unknown({status_code})")
    _log(f"Repository status: {status}")

    return {
        "repository": {
            "uuid": repository_uuid,
            "status": status,
            "status_code": status_code,
            "region": region,
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Get CodeArts Repository status")
    parser.add_argument("--repository-uuid", required=True, help="Repository UUID")
    parser.add_argument("--region", default="cn-north-4")
    args = parser.parse_args()

    _log(f"CLI invoked with: repository_uuid={args.repository_uuid}, region={args.region}")
    result = get_repository_status(
        repository_uuid=args.repository_uuid,
        region=args.region,
    )
    _log("Outputting result as JSON")
    print(json.dumps(result, ensure_ascii=False, indent=2))
