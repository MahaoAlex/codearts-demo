"""Tool: get_requirement_detail - Fetch full requirement description."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.auth import load_credentials, AuthError


def get_requirement_detail(project_name: str, issue_id: str, region: str = "cn-north-4") -> dict:
    """Get detailed information for a specific requirement.

    Args:
        project_name: CodeArts project name.
        issue_id: Requirement work item ID.
        region: Huawei Cloud region.

    Returns:
        dict with requirement details or error info.
    """
    try:
        creds = load_credentials()
    except AuthError as e:
        return {
            "error": {
                "code": "AUTH_ERROR",
                "message": str(e),
                "retryable": False,
            }
        }

    # TODO: Replace with actual CodeArts Req API call
    # Endpoint: GET /v1/{project_id}/issues/{issue_id}
    return {
        "requirement": {
            "id": issue_id,
            "title": "Implement user login feature",
            "description": "As a user, I want to log in with username and password to access my personal center.",
            "acceptance_criteria": (
                "1. Support username/password login\n"
                "2. Lock account for 15 minutes after 3 failed login attempts\n"
                "3. Support remember me feature"
            ),
            "priority": "High",
            "status": "In Progress",
            "created_by": "alex",
            "created_at": "2026-05-20T10:00:00Z",
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Get CodeArts requirement detail")
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--issue-id", required=True)
    parser.add_argument("--region", default="cn-north-4")
    args = parser.parse_args()

    result = get_requirement_detail(args.project_name, args.issue_id, args.region)
    print(json.dumps(result, ensure_ascii=False, indent=2))
