"""Tool: create_repository - Create a CodeArts Repo repository."""

import json
import sys

from auth import load_credentials, AuthError, _api_request, _get_repo_endpoint


def _log(msg: str) -> None:
    """Print log message to stderr for debugging."""
    print(f"[CREATE_REPO] {msg}", file=sys.stderr, flush=True)


def create_repository(
    project_name: str,
    repo_name: str,
    description: str = "",
    visibility: str = "private",
    region: str = "cn-north-4",
    import_members: bool = False,
    enable_readme: bool = True,
) -> dict:
    """Create a new CodeArts Repo repository.

    Args:
        project_name: CodeArts project name (used to resolve project_id).
        repo_name: Repository name (1-256 chars, cannot end with .git, .atom, or .).
        description: Repository description (optional).
        visibility: "private" or "public" (default: private).
        region: Huawei Cloud region.
        import_members: Whether to import project members (default: False).
        enable_readme: Whether to initialize with README (default: True).

    Returns:
        dict with repository info or error.
    """
    _log(
        f"Starting create_repository: project_name={project_name}, repo_name={repo_name}, "
        f"description={description}, visibility={visibility}, region={region}"
    )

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

    # Resolve project_id from project_name
    # We need to use ProjectMan API to get project_id
    from auth import resolve_project_id
    try:
        project_id = resolve_project_id(project_name, creds)
    except AuthError as e:
        _log(f"Project resolution error: {e}")
        return {
            "error": {
                "code": "PROJECT_NOT_FOUND",
                "message": str(e),
                "retryable": False,
            }
        }

    endpoint = _get_repo_endpoint(region)
    url = f"{endpoint}/v1/repositories"
    headers = {"Content-Type": "application/json"}

    visibility_level = 0 if visibility == "private" else 20

    body = {
        "project_uuid": project_id,
        "name": repo_name,
        "description": description,
        "visibility_level": visibility_level,
        "import_members": 1 if import_members else 0,
        "enable_readme": 1 if enable_readme else 0,
    }

    data = json.dumps(body).encode("utf-8")

    _log(f"Creating repository at: {url}")
    _log(f"Request body: {json.dumps(body, ensure_ascii=False)}")
    try:
        result = _api_request(url, headers, method="POST", data=data, creds=creds)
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

    repo_uuid = result.get("result", {}).get("repository_uuid", "")
    _log(f"Repository created: uuid={repo_uuid}")

    return {
        "repository": {
            "uuid": repo_uuid,
            "name": repo_name,
            "project_name": project_name,
            "project_id": project_id,
            "description": description,
            "visibility": visibility,
            "region": region,
            "status": "creating",
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Create CodeArts Repository")
    parser.add_argument("--project-name", required=True, help="CodeArts project name")
    parser.add_argument("--repo-name", required=True, help="Repository name")
    parser.add_argument("--description", default="", help="Repository description")
    parser.add_argument("--visibility", default="private", choices=["private", "public"])
    parser.add_argument("--region", default="cn-north-4")
    parser.add_argument("--import-members", action="store_true", help="Import project members")
    parser.add_argument("--enable-readme", action="store_true", default=True, help="Initialize with README")
    args = parser.parse_args()

    _log(
        f"CLI invoked with: project_name={args.project_name}, repo_name={args.repo_name}, "
        f"region={args.region}"
    )
    result = create_repository(
        project_name=args.project_name,
        repo_name=args.repo_name,
        description=args.description,
        visibility=args.visibility,
        region=args.region,
        import_members=args.import_members,
        enable_readme=args.enable_readme,
    )
    _log("Outputting result as JSON")
    print(json.dumps(result, ensure_ascii=False, indent=2))
