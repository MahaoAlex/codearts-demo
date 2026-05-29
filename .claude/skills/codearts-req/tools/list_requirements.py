"""Tool: list_requirements - Fetch requirement list from CodeArts Req."""

import json
import sys
from pathlib import Path

# Add parent to path for common module
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.auth import load_credentials, AuthError


def list_requirements(project_name: str, region: str = "cn-north-4", limit: int = 20) -> dict:
    """List requirements (stories) from a CodeArts project.

    Args:
        project_name: CodeArts project name.
        region: Huawei Cloud region.
        limit: Max number of requirements to return.

    Returns:
        dict with requirement list or error info.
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
    # Endpoint: GET /v1/{project_id}/issues
    # For now, return a structured placeholder that matches the spec output format
    return {
        "requirements": [
            {
                "id": "12345",
                "title": "Implement user login feature",
                "priority": "High",
                "status": "In Progress",
                "created_at": "2026-05-20T10:00:00Z",
            },
            {
                "id": "12346",
                "title": "Implement product list display",
                "priority": "Medium",
                "status": "Pending",
                "created_at": "2026-05-21T09:30:00Z",
            },
        ],
        "total": 2,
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

    result = list_requirements(args.project_name, args.region, args.limit)
    print(json.dumps(result, ensure_ascii=False, indent=2))
