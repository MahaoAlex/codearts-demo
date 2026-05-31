"""Tool: list_requirements - Fetch requirement list from CodeArts Req."""

import json
import sys
import urllib.parse

from auth import load_credentials, AuthError, resolve_project_id, _api_request, _get_projectman_endpoint


def _log(msg: str) -> None:
    """Print log message to stderr for debugging."""
    print(f"[LIST_REQ] {msg}", file=sys.stderr, flush=True)


def list_requirements(project_name: str, region: str = "cn-north-4", limit: int = 20) -> dict:
    """List requirements (stories) from a CodeArts project.

    Args:
        project_name: CodeArts project name.
        region: Huawei Cloud region.
        limit: Max number of requirements to return.

    Returns:
        dict with requirement list or error info.
    """
    _log(f"Starting list_requirements: project_name={project_name}, region={region}, limit={limit}")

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

    # Use region from credentials if not explicitly provided
    if region == "cn-north-4" and creds.region:
        region = creds.region
        _log(f"Using region from credentials: {region}")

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

    endpoint = _get_projectman_endpoint(region)
    # Build query parameters for GET request
    # Query string must be sorted alphabetically by key for signature
    query_params = [
        ("limit", str(limit)),
        ("offset", "0"),
        ("tracker_id", "7"),  # 7=Story (Scrum)
    ]
    query_string = urllib.parse.urlencode(query_params)
    url = f"{endpoint}/v4/projects/{project_id}/issues?{query_string}"
    headers = {"Content-Type": "application/json"}

    _log(f"Fetching issues from: {url}")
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

    issues = result.get("issues", [])
    _log(f"Received {len(issues)} issues from API (total={result.get('total', len(issues))})")

    requirements = []
    for issue in issues:
        requirements.append({
            "id": str(issue.get("id", "")),
            "title": issue.get("subject", ""),
            "priority": issue.get("priority", {}).get("name", ""),
            "status": issue.get("status", {}).get("name", ""),
            "created_at": issue.get("created_time", ""),
        })

    _log(f"Returning {len(requirements)} requirements")
    return {
        "requirements": requirements,
        "total": result.get("total", len(requirements)),
        "project": project_name,
        "region": region,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="List CodeArts requirements")
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--region", default="cn-north-4")
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()

    _log(f"CLI invoked with: project_name={args.project_name}, region={args.region}, limit={args.limit}")
    result = list_requirements(args.project_name, args.region, args.limit)
    _log("Outputting result as JSON")
    print(json.dumps(result, ensure_ascii=False, indent=2))
