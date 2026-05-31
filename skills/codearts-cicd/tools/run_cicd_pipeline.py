"""Tool: run_cicd_pipeline - Run complete CI/CD pipeline for Python project.

This tool orchestrates codearts-repo, codearts-pipeline skills to:
1. Get repository clone URL
2. Create pipeline from template
3. Trigger pipeline execution
4. Wait and get pipeline status
"""

import json
import subprocess
import sys
import time
from pathlib import Path


def _log(msg: str) -> None:
    """Print log message to stderr for debugging."""
    print(f"[CICD] {msg}", file=sys.stderr, flush=True)


def _run_tool(tool_path: str, args: list[str]) -> dict:
    """Run a skill tool and return parsed JSON result."""
    cmd = [sys.executable, tool_path] + args
    _log(f"Running: {' '.join(cmd)}")
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            _log(f"Tool stderr: {result.stderr}")
            return {"error": {"code": "TOOL_ERROR", "message": result.stderr}}
        return json.loads(result.stdout)
    except json.JSONDecodeError as e:
        _log(f"JSON parse error: {e}")
        return {"error": {"code": "JSON_ERROR", "message": str(e)}}
    except Exception as e:
        _log(f"Tool execution error: {e}")
        return {"error": {"code": "EXEC_ERROR", "message": str(e)}}


def run_cicd_pipeline(
    project_name: str,
    repository_name: str,
    branch: str = "main",
    region: str = "cn-north-4",
    pipeline_name: str = "",
    template_id: str = "",
    cce_cluster: str = "",
    cce_namespace: str = "default",
    wait_for_completion: bool = True,
    timeout_minutes: int = 30,
) -> dict:
    """Run complete CI/CD pipeline for a Python project.

    Steps:
        1. Get repository clone URL from codearts-repo
        2. Get repository ID from codearts-repo
        3. Create pipeline from template using codearts-pipeline
        4. Trigger pipeline execution
        5. Optionally wait for completion and get status

    Args:
        project_name: CodeArts project name.
        repository_name: Repository name.
        branch: Branch to build (default: main).
        region: Huawei Cloud region (default: cn-north-4).
        pipeline_name: Pipeline name (default: {repository_name}-pipeline).
        template_id: Pipeline template ID (default: Python build container image).
        cce_cluster: CCE cluster name/ID for deployment.
        cce_namespace: CCE namespace for deployment (default: default).
        wait_for_completion: Whether to wait for pipeline completion (default: True).
        timeout_minutes: Maximum wait time in minutes (default: 30).

    Returns:
        dict with pipeline execution info or error.
    """
    _log(
        f"Starting CI/CD pipeline: project={project_name}, repo={repository_name}, "
        f"branch={branch}, region={region}, cce_cluster={cce_cluster}, "
        f"cce_namespace={cce_namespace}"
    )

    # Determine tool paths (relative to this script)
    tools_dir = Path(__file__).resolve().parent
    repo_tool = tools_dir.parent.parent / "codearts-repo" / "tools"
    pipeline_tool = tools_dir.parent.parent / "codearts-pipeline" / "tools"

    # Step 1: Get repository clone URL
    _log("Step 1: Getting repository clone URL...")
    clone_result = _run_tool(
        str(repo_tool / "get_repo_clone_url.py"),
        ["--project-name", project_name, "--repository-name", repository_name, "--region", region],
    )
    if "error" in clone_result:
        _log(f"Failed to get clone URL: {clone_result['error']}")
        return {"error": {"code": "REPO_URL_ERROR", "message": clone_result["error"]["message"]}}

    repo_url = clone_result.get("repository", {}).get("clone_url_https", "")
    codehub_id = str(clone_result.get("repository", {}).get("id", ""))
    _log(f"Repository URL: {repo_url}, CodeHub ID: {codehub_id}")

    # Step 2: Create pipeline
    _log("Step 2: Creating pipeline...")
    if not pipeline_name:
        pipeline_name = f"{repository_name}-pipeline"

    create_result = _run_tool(
        str(pipeline_tool / "create_pipeline.py"),
        [
            "--repo-url", repo_url,
            "--project-name", project_name,
            "--branch", branch,
            "--region", region,
            "--pipeline-name", pipeline_name,
            "--repo-name", repository_name,
            "--codehub-id", codehub_id,
        ] + (["--template-id", template_id] if template_id else []),
    )
    if "error" in create_result:
        _log(f"Failed to create pipeline: {create_result['error']}")
        return {"error": {"code": "CREATE_ERROR", "message": create_result["error"]["message"]}}

    pipeline_id = create_result.get("pipeline", {}).get("id", "")
    if not pipeline_id:
        _log("Pipeline ID not found in response")
        return {"error": {"code": "NO_PIPELINE_ID", "message": "Pipeline created but ID not returned"}}
    _log(f"Pipeline created: id={pipeline_id}")

    # Step 3: Trigger pipeline
    _log("Step 3: Triggering pipeline...")
    trigger_result = _run_tool(
        str(pipeline_tool / "trigger_pipeline.py"),
        [
            "--project-name", project_name,
            "--pipeline-id", pipeline_id,
            "--branch", branch,
            "--region", region,
        ],
    )
    if "error" in trigger_result:
        _log(f"Failed to trigger pipeline: {trigger_result['error']}")
        return {"error": {"code": "TRIGGER_ERROR", "message": trigger_result["error"]["message"]}}

    run_id = trigger_result.get("run", {}).get("run_id", "")
    _log(f"Pipeline triggered: run_id={run_id}")

    # Step 4: Wait for completion (optional)
    if wait_for_completion and run_id:
        _log(f"Step 4: Waiting for pipeline completion (timeout: {timeout_minutes} min)...")
        start_time = time.time()
        timeout_seconds = timeout_minutes * 60

        while time.time() - start_time < timeout_seconds:
            status_result = _run_tool(
                str(pipeline_tool / "get_pipeline_status.py"),
                [
                    "--project-name", project_name,
                    "--pipeline-id", pipeline_id,
                    "--run-id", run_id,
                    "--region", region,
                ],
            )
            if "error" not in status_result:
                status = status_result.get("pipeline", {}).get("status", "UNKNOWN")
                _log(f"Pipeline status: {status}")
                if status in ["COMPLETED", "FAILED", "CANCELED"]:
                    return {
                        "cicd": {
                            "project_name": project_name,
                            "repository_name": repository_name,
                            "pipeline_id": pipeline_id,
                            "pipeline_name": pipeline_name,
                            "run_id": run_id,
                            "status": status,
                            "repo_url": repo_url,
                            "branch": branch,
                            "region": region,
                            "stages": status_result.get("pipeline", {}).get("stages", []),
                        }
                    }
            time.sleep(30)

        _log("Pipeline wait timeout")
        return {
            "cicd": {
                "project_name": project_name,
                "repository_name": repository_name,
                "pipeline_id": pipeline_id,
                "pipeline_name": pipeline_name,
                "run_id": run_id,
                "status": "TIMEOUT",
                "repo_url": repo_url,
                "branch": branch,
                "region": region,
            }
        }

    # Return immediately without waiting
    return {
        "cicd": {
            "project_name": project_name,
            "repository_name": repository_name,
            "pipeline_id": pipeline_id,
            "pipeline_name": pipeline_name,
            "run_id": run_id,
            "status": "TRIGGERED",
            "repo_url": repo_url,
            "branch": branch,
            "region": region,
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run complete CI/CD pipeline")
    parser.add_argument("--project-name", required=True, help="CodeArts project name")
    parser.add_argument("--repository-name", required=True, help="Repository name")
    parser.add_argument("--branch", default="main", help="Branch to build")
    parser.add_argument("--region", default="cn-north-4", help="Huawei Cloud region")
    parser.add_argument("--pipeline-name", default="", help="Pipeline name (default: {repo}-pipeline)")
    parser.add_argument("--template-id", default="", help="Pipeline template ID")
    parser.add_argument("--cce-cluster", default="", help="CCE cluster name/ID")
    parser.add_argument("--cce-namespace", default="default", help="CCE namespace")
    parser.add_argument("--no-wait", action="store_true", help="Do not wait for completion")
    parser.add_argument("--timeout", type=int, default=30, help="Wait timeout in minutes")
    args = parser.parse_args()

    _log(
        f"CLI invoked with: project={args.project_name}, repo={args.repository_name}, "
        f"branch={args.branch}, region={args.region}"
    )
    result = run_cicd_pipeline(
        project_name=args.project_name,
        repository_name=args.repository_name,
        branch=args.branch,
        region=args.region,
        pipeline_name=args.pipeline_name,
        template_id=args.template_id,
        cce_cluster=args.cce_cluster,
        cce_namespace=args.cce_namespace,
        wait_for_completion=not args.no_wait,
        timeout_minutes=args.timeout,
    )
    _log("Outputting result as JSON")
    print(json.dumps(result, ensure_ascii=False, indent=2))
