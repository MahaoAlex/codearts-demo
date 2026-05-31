"""Tool: get_repo_clone_url - Get repository clone URL by project name and repository name."""

import json
import sys
import urllib.parse

from auth import load_credentials, AuthError, _api_request, _get_repo_endpoint, resolve_project_id


def _log(msg: str) -> None:
    """Print log message to stderr for debugging."""
    print(f"[GET_REPO_CLONE_URL] {msg}", file=sys.stderr, flush=True)


def get_repo_clone_url(
    project_name: str,
    repository_name: str,
    region: str = "cn-north-4",
) -> dict:
    """Get repository clone URL by project name and repository name.

    Args:
        project_name: CodeArts project name (auto-resolved to project_id).
        repository_name: Repository name.
        region: Huawei Cloud region.

    Returns:
        dict with clone URLs or error.
    """
    _log(
        f"Starting get_repo_clone_url: project_name={project_name}, "
        f"repository_name={repository_name}, region={region}"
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

    _log(f"Resolved project_id: {project_id}")

    endpoint = _get_repo_endpoint(region)
    query_params = [
        ("group_name", project_id),
        ("repository_name", repository_name),
    ]
    query_string = urllib.parse.urlencode(query_params)
    url = f"{endpoint}/v1/repositories/repoid?{query_string}"
    headers = {"Content-Type": "application/json"}

    _log(f"Fetching repo ID from: {url}")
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

    repo_id = str(result.get("result", ""))
    if not repo_id:
        _log("Repository ID not found in response")
        return {
            "error": {
                "code": "REPO_NOT_FOUND",
                "message": f"Repository '{repository_name}' not found in project '{project_name}'",
                "retryable": False,
            }
        }

    _log(f"Repository ID: {repo_id}")

    # Build clone URLs
    # Format: https://codehub.devcloud.{region}.huaweicloud.com/{project_id}/{repo_name}.git
    https_url = f"https://codehub.devcloud.{region}.huaweicloud.com/{project_id}/{repository_name}.git"
    ssh_url = f"git@codehub.devcloud.{region}.huaweicloud.com:{project_id}/{repository_name}.git"

    _log(f"Clone URLs: https={https_url}, ssh={ssh_url}")

    return {
        "repository": {
            "id": repo_id,
            "project_name": project_name,
            "project_id": project_id,
            "name": repository_name,
            "clone_url_https": https_url,
            "clone_url_ssh": ssh_url,
            "region": region,
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Get CodeArts Repository Clone URL")
    parser.add_argument("--project-name", required=True, help="CodeArts project name")
    parser.add_argument("--repository-name", required=True, help="Repository name")
    parser.add_argument("--region", default="cn-north-4")
    args = parser.parse_args()

    _log(
        f"CLI invoked with: project_name={args.project_name}, "
        f"repository_name={args.repository_name}, region={args.region}"
    )
    result = get_repo_clone_url(
        project_name=args.project_name,
        repository_name=args.repository_name,
        region=args.region,
    )
    _log("Outputting result as JSON")
    print(json.dumps(result, ensure_ascii=False, indent=2))
