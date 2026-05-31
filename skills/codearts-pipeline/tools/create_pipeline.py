"""Tool: create_pipeline - Create a CodeArts Pipeline from template."""

import json
import sys

from auth import load_credentials, AuthError, resolve_project_id, _api_request, _get_pipeline_endpoint


def _log(msg: str) -> None:
    """Print log message to stderr for debugging."""
    print(f"[CREATE_PIPELINE] {msg}", file=sys.stderr, flush=True)


# Default template for Python build container image
DEFAULT_TEMPLATE_ID = "46796fa588de42c99577b1762e4f5bf8"
DEFAULT_TEMPLATE_NAME = "Python构建容器镜像"


def create_pipeline(
    repo_url: str,
    project_name: str,
    branch: str = "main",
    region: str = "cn-north-4",
    template_id: str = "",
    repo_name: str = "",
    codehub_id: str = "",
    pipeline_name: str = "",
) -> dict:
    """Create a CodeArts Pipeline from template.

    Uses CreatePipelineByTemplateId API:
    POST /v5/{project_id}/api/pipeline-templates/{template_id}/create-pipeline

    Args:
        repo_url: CodeArts Repo URL.
        project_name: CodeArts project name.
        branch: Default branch.
        region: Huawei Cloud region.
        template_id: Pipeline template ID (default: Python build container image).
        repo_name: Repository name (auto-detect from URL if not provided).
        codehub_id: CodeArts Repo ID (optional, obtained from codearts-repo skill).
        pipeline_name: Pipeline name (default: deploy-{project_name}).

    Returns:
        dict with pipeline info or error.
    """
    # Use default pipeline name if not specified
    if not pipeline_name:
        pipeline_name = f"deploy-{project_name}"
        _log(f"Using default pipeline name: {pipeline_name}")

    _log(
        f"Starting create_pipeline: repo_url={repo_url}, project_name={project_name}, "
        f"branch={branch}, region={region}, "
        f"template_id={template_id or DEFAULT_TEMPLATE_ID}, repo_name={repo_name}, codehub_id={codehub_id}, "
        f"pipeline_name={pipeline_name}"
    )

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

    # Auto-detect repo_name from URL if not provided
    if not repo_name:
        # Extract repo name from URL like: .../project-id/repo-name.git
        repo_name = repo_url.rstrip("/").split("/")[-1].replace(".git", "")
        _log(f"Auto-detected repo_name from URL: {repo_name}")

    # Use default template if not specified
    if not template_id:
        template_id = DEFAULT_TEMPLATE_ID
        _log(f"Using default template: {DEFAULT_TEMPLATE_NAME} (id={template_id})")

    endpoint = _get_pipeline_endpoint(region)
    # CreatePipelineByTemplateId API endpoint
    url = f"{endpoint}/v5/{project_id}/api/pipeline-templates/{template_id}/create-pipeline"
    headers = {"Content-Type": "application/json"}

    # Build source params
    source_params = {
        "git_type": "codehub",
        "git_url": repo_url,
        "default_branch": branch,
        "endpoint_id": "",
        "alias": "",
        "repo_name": repo_name,
    }

    # Add codehub_id if provided (from codearts-repo skill)
    if codehub_id:
        source_params["codehub_id"] = codehub_id
        _log(f"Using codehub_id: {codehub_id}")

    body = {
        "name": pipeline_name,
        "description": f"Pipeline for {project_name}",
        "is_publish": True,
        "sources": [{
            "type": "code",
            "params": source_params,
        }],
    }

    data = json.dumps(body).encode("utf-8")

    _log(f"Creating pipeline at: {url}")
    _log(f"Request headers: {json.dumps(headers, ensure_ascii=False)}")
    _log(f"Request body (raw JSON): {json.dumps(body, ensure_ascii=False, indent=2)}")
    _log(f"Request body (bytes length): {len(data)}")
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

    _log(f"API response: {json.dumps(result, ensure_ascii=False)}")

    # Check for API error codes
    if "error_code" in result:
        error_code = result.get("error_code", "")
        error_msg = result.get("error_msg", "Unknown error")
        _log(f"API returned error: {error_code} - {error_msg}")
        return {
            "error": {
                "code": error_code,
                "message": error_msg,
                "retryable": error_code in ["DEVPIPE.00011127"],
            }
        }

    pipeline_id = result.get("pipeline_id", "")
    _log(f"Pipeline created: id={pipeline_id}")

    return {
        "pipeline": {
            "id": pipeline_id,
            "name": pipeline_name,
            "repo_url": repo_url,
            "branch": branch,
            "template_id": template_id,
            "template_name": DEFAULT_TEMPLATE_NAME if template_id == DEFAULT_TEMPLATE_ID else "",
            "region": region,
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Create CodeArts Pipeline from template")
    parser.add_argument("--repo-url", required=True)
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--branch", default="main")
    parser.add_argument("--region", default="cn-north-4")
    parser.add_argument("--template-id", default="",
                        help=f"Pipeline template ID (default: {DEFAULT_TEMPLATE_ID})")
    parser.add_argument("--repo-name", default="",
                        help="Repository name (auto-detected from URL if not provided)")
    parser.add_argument("--codehub-id", default="",
                        help="CodeArts Repo ID (optional, obtained from codearts-repo skill)")
    parser.add_argument("--pipeline-name", default="",
                        help="Pipeline name (default: deploy-{project_name})")
    args = parser.parse_args()

    _log(
        f"CLI invoked with: repo_url={args.repo_url}, project_name={args.project_name}, "
        f"branch={args.branch}, region={args.region}, template_id={args.template_id}, "
        f"repo_name={args.repo_name}, codehub_id={args.codehub_id}, pipeline_name={args.pipeline_name}"
    )
    result = create_pipeline(
        repo_url=args.repo_url,
        project_name=args.project_name,
        branch=args.branch,
        region=args.region,
        template_id=args.template_id,
        repo_name=args.repo_name,
        codehub_id=args.codehub_id,
        pipeline_name=args.pipeline_name,
    )
    _log("Outputting result as JSON")
    print(json.dumps(result, ensure_ascii=False, indent=2))
