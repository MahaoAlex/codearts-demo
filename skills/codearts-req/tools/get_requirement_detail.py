"""Tool: get_requirement_detail - Fetch full requirement description."""

import json
import sys

from auth import load_credentials, AuthError, resolve_project_id, _api_request, _get_projectman_endpoint


def _log(msg: str) -> None:
    """Print log message to stderr for debugging."""
    print(f"[GET_REQ] {msg}", file=sys.stderr, flush=True)


def get_requirement_detail(project_name: str, issue_id: str, region: str = "cn-north-4") -> dict:
    """Get detailed information for a specific requirement.

    Args:
        project_name: CodeArts project name.
        issue_id: Requirement work item ID.
        region: Huawei Cloud region.

    Returns:
        dict with requirement details or error info.
    """
    _log(f"Starting get_requirement_detail: project_name={project_name}, issue_id={issue_id}, region={region}")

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
    url = f"{endpoint}/v4/projects/{project_id}/issues/{issue_id}"
    headers = {"Content-Type": "application/json"}

    _log(f"Fetching issue detail from: {url}")
    try:
        issue = _api_request(url, headers, method="GET", creds=creds)
    except AuthError as e:
        _log(f"API request error: {e}")
        return {
            "error": {
                "code": "API_ERROR",
                "message": str(e),
                "retryable": True,
            }
        }

    _log(f"Issue detail fetched successfully: id={issue.get('id')}, subject={issue.get('subject', '')}")
    return {
        "requirement": {
            "id": str(issue.get("id", "")),
            "title": issue.get("subject", ""),
            "description": issue.get("description", ""),
            "acceptance_criteria": "",
            "priority": issue.get("priority", {}).get("name", ""),
            "status": issue.get("status", {}).get("name", ""),
            "created_by": issue.get("creator", {}).get("name", ""),
            "created_at": issue.get("created_time", ""),
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Get CodeArts requirement detail")
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--issue-id", required=True)
    parser.add_argument("--region", default="cn-north-4")
    args = parser.parse_args()

    _log(f"CLI invoked with: project_name={args.project_name}, issue_id={args.issue_id}, region={args.region}")
    result = get_requirement_detail(args.project_name, args.issue_id, args.region)
    _log("Outputting result as JSON")
    print(json.dumps(result, ensure_ascii=False, indent=2))
