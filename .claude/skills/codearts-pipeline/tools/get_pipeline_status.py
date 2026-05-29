"""Tool: get_pipeline_status - Query pipeline execution status."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.auth import load_credentials, AuthError


def get_pipeline_status(
    project_name: str,
    pipeline_id: str,
    run_id: str,
    region: str = "cn-north-4",
) -> dict:
    """Get the status of a pipeline run.

    Args:
        project_name: CodeArts project name.
        pipeline_id: Pipeline ID.
        run_id: Run record ID.
        region: Huawei Cloud region.

    Returns:
        dict with stage statuses or error.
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
    # Endpoint: GET /v1/{project_id}/pipelines/{pipeline_id}/runs/{run_id}
    return {
        "pipeline": {
            "id": pipeline_id,
            "run_id": run_id,
            "status": "success",
            "stages": [
                {"name": "build", "status": "success", "duration": "2m30s"},
                {"name": "quality_gate", "status": "success", "duration": "3m15s"},
                {"name": "containerize", "status": "success", "duration": "4m20s"},
                {"name": "deploy_cce", "status": "success", "duration": "2m10s"},
                {"name": "deploy_cci", "status": "success", "duration": "1m45s"},
            ],
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Get CodeArts Pipeline status")
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--pipeline-id", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--region", default="cn-north-4")
    args = parser.parse_args()

    result = get_pipeline_status(
        project_name=args.project_name,
        pipeline_id=args.pipeline_id,
        run_id=args.run_id,
        region=args.region,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
