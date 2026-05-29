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
            "title": "实现用户登录功能",
            "description": "作为用户，我希望能够通过用户名和密码登录系统，以便访问个人中心。",
            "acceptance_criteria": (
                "1. 支持用户名/密码登录\n"
                "2. 登录失败3次锁定账户15分钟\n"
                "3. 支持记住我功能"
            ),
            "priority": "高",
            "status": "进行中",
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
