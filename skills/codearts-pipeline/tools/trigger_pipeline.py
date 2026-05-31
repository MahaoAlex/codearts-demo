"""Tool: trigger_pipeline - Trigger a pipeline run."""

import json
import sys

from auth import load_credentials, AuthError, resolve_project_id, _api_request, _get_pipeline_endpoint


def _log(msg: str) -> None:
    """Print log message to stderr for debugging."""
    print(f"[TRIGGER_PIPELINE] {msg}", file=sys.stderr, flush=True)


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
    _log(f"Starting trigger_pipeline: project_name={project_name}, pipeline_id={pipeline_id}, branch={branch}, region={region}")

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

    endpoint = _get_pipeline_endpoint(region)
    url = f"{endpoint}/v5/{project_id}/api/pipelines/{pipeline_id}/run"
    headers = {"Content-Type": "application/json"}

    body = {
        "sources": [{
            "type": "code",
            "params": {
                "git_type": "codehub",
                "build_params": {
                    "build_type": "branch",
                    "event_type": "Manual",
                    "target_branch": branch,
                }
            }
        }],
        "description": f"Triggered by skill for branch {branch}",
    }
    data = json.dumps(body).encode("utf-8")

    _log(f"Triggering pipeline at: {url}")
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

    run_id = result.get("pipeline_run_id", "")
    _log(f"Pipeline triggered: run_id={run_id}")

    return {
        "run": {
            "pipeline_id": pipeline_id,
            "run_id": run_id,
            "status": "running",
            "branch": branch,
            "started_at": "",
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

    _log(f"CLI invoked with: project_name={args.project_name}, pipeline_id={args.pipeline_id}, branch={args.branch}, region={args.region}")
    result = trigger_pipeline(
        project_name=args.project_name,
        pipeline_id=args.pipeline_id,
        branch=args.branch,
        region=args.region,
    )
    _log("Outputting result as JSON")
    print(json.dumps(result, ensure_ascii=False, indent=2))
