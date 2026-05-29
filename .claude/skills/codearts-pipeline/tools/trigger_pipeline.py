"""Tool: trigger_pipeline - Trigger a pipeline run."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.auth import load_credentials, AuthError


def trigger_pipeline(
    project_name: str,
    pipeline_id: str,
    branch: str = "main",
    region: str = "cn-north-4",
) -> dict:
    """Trigger a pipeline execution.

    Args:
        project_name: CodeArts project name.
        pipeline_id: Pipeline ID.
        branch: Branch to build.
        region: Huawei Cloud region.

    Returns:
        dict with run info or error.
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

    # TODO: Replace with actual CodeArts Pipeline API call
    # Endpoint: POST /v1/{project_id}/pipelines/{pipeline_id}/run
    run_id = "run-001"
    return {
        "run": {
            "pipeline_id": pipeline_id,
            "run_id": run_id,
            "status": "running",
            "branch": branch,
            "started_at": "2026-05-29T10:00:00Z",
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Trigger CodeArts Pipeline")
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--pipeline-id", required=True)
    parser.add_argument("--branch", default="main")
    parser.add_argument("--region", default="cn-north-4")
    args = parser.parse_args()

    result = trigger_pipeline(
        project_name=args.project_name,
        pipeline_id=args.pipeline_id,
        branch=args.branch,
        region=args.region,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
