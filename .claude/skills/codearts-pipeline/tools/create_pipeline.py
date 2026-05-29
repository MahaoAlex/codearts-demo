"""Tool: create_pipeline - Create a CodeArts Pipeline."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.auth import load_credentials, AuthError


def create_pipeline(
    repo_url: str,
    project_name: str,
    branch: str = "main",
    region: str = "cn-north-4",
    cce_cluster: str = "",
    cce_namespace: str = "default",
    cci_namespace: str = "",
    trigger_mode: str = "manual",
) -> dict:
    """Create a CodeArts Pipeline with build, quality, containerize, deploy stages.

    Args:
        repo_url: CodeArts Repo URL.
        project_name: CodeArts project name.
        branch: Default branch.
        region: Huawei Cloud region.
        cce_cluster: CCE cluster name/ID.
        cce_namespace: CCE namespace.
        cci_namespace: CCI namespace.
        trigger_mode: manual | webhook | tag | scheduled.

    Returns:
        dict with pipeline info or error.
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
    # Endpoint: POST /v1/{project_id}/pipelines
    pipeline_id = "pipeline-demo-001"
    return {
        "pipeline": {
            "id": pipeline_id,
            "name": f"deploy-{project_name}",
            "repo_url": repo_url,
            "branch": branch,
            "trigger_mode": trigger_mode,
            "stages": [
                {"name": "build", "status": "configured"},
                {"name": "quality_gate", "status": "configured"},
                {"name": "containerize", "status": "configured"},
                {"name": "deploy_cce", "status": "configured"},
                {"name": "deploy_cci", "status": "configured"},
            ],
            "region": region,
            "cce_cluster": cce_cluster,
            "cce_namespace": cce_namespace,
            "cci_namespace": cci_namespace,
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Create CodeArts Pipeline")
    parser.add_argument("--repo-url", required=True)
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--branch", default="main")
    parser.add_argument("--region", default="cn-north-4")
    parser.add_argument("--cce-cluster", required=True)
    parser.add_argument("--cce-namespace", default="default")
    parser.add_argument("--cci-namespace", required=True)
    parser.add_argument("--trigger-mode", default="manual",
                        choices=["manual", "webhook", "tag", "scheduled"])
    args = parser.parse_args()

    result = create_pipeline(
        repo_url=args.repo_url,
        project_name=args.project_name,
        branch=args.branch,
        region=args.region,
        cce_cluster=args.cce_cluster,
        cce_namespace=args.cce_namespace,
        cci_namespace=args.cci_namespace,
        trigger_mode=args.trigger_mode,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
