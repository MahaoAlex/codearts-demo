"""Tool: get_pipeline_status - Query pipeline execution status."""

import json
import sys

from auth import load_credentials, AuthError, resolve_project_id, _api_request, _get_pipeline_endpoint


def _log(msg: str) -> None:
    """Print log message to stderr for debugging."""
    print(f"[GET_PIPELINE_STATUS] {msg}", file=sys.stderr, flush=True)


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
    _log(f"Starting get_pipeline_status: project_name={project_name}, pipeline_id={pipeline_id}, run_id={run_id}, region={region}")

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
    url = f"{endpoint}/v5/{project_id}/api/pipelines/{pipeline_id}/pipeline-runs/list"
    headers = {"Content-Type": "application/json"}

    body = {
        "offset": 0,
        "limit": 10,
        "status": ["COMPLETED", "RUNNING", "FAILED", "CANCELED", "PAUSED", "SUSPEND"],
    }
    data = json.dumps(body).encode("utf-8")

    _log(f"Fetching pipeline runs from: {url}")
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

    pipeline_runs = result.get("pipeline_runs", [])
    _log(f"Found {len(pipeline_runs)} pipeline runs")

    # Find the specific run
    target_run = None
    for run in pipeline_runs:
        if run.get("pipeline_run_id") == run_id:
            target_run = run
            break

    if not target_run:
        _log(f"Run {run_id} not found in recent runs")
        return {
            "error": {
                "code": "RUN_NOT_FOUND",
                "message": f"Run {run_id} not found",
                "retryable": False,
            }
        }

    status = target_run.get("status", "UNKNOWN")
    stages = []
    for stage in target_run.get("stage_status_list", []):
        stages.append({
            "name": stage.get("name", ""),
            "status": stage.get("status", ""),
            "duration": "",
        })

    _log(f"Run status: {status}, stages: {len(stages)}")
    return {
        "pipeline": {
            "id": pipeline_id,
            "run_id": run_id,
            "status": status,
            "stages": stages,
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

    _log(f"CLI invoked with: project_name={args.project_name}, pipeline_id={args.pipeline_id}, run_id={args.run_id}, region={args.region}")
    result = get_pipeline_status(
        project_name=args.project_name,
        pipeline_id=args.pipeline_id,
        run_id=args.run_id,
        region=args.region,
    )
    _log("Outputting result as JSON")
    print(json.dumps(result, ensure_ascii=False, indent=2))
