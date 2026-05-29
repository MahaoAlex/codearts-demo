# CodeArts 智能 DevOps Skills 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现两个 Claude Code Skill（`codearts-req` 和 `codearts-pipeline`）以及配套的 Web 服务、压测客户端应用，构建完整的华为云 DevOps 演示链路。

**Architecture:** 采用独立 Skill 组合方式，每个 Skill 包含 `skill.yaml` 元数据和 Python Tool 脚本。应用代码（Web 服务 + 压测客户端）作为独立目录放置，与 Skill 分离。认证统一通过 hcloud CLI 凭证文件读取。

**Tech Stack:** Python 3.11, Claude Code Skill 规范, 华为云 CodeArts/CCE/CCI/SWR API

---

## 文件结构

```
/home/alex/codebase/codearts-demo/
├── .claude/
│   └── skills/
│       ├── codearts-req/
│       │   ├── skill.yaml
│       │   ├── tools/
│       │   │   ├── list_requirements.py
│       │   │   └── get_requirement_detail.py
│       │   └── README.md
│       └── codearts-pipeline/
│           ├── skill.yaml
│           ├── tools/
│           │   ├── create_pipeline.py
│           │   ├── trigger_pipeline.py
│           │   ├── get_pipeline_status.py
│           │   └── get_deployment_status.py
│           └── README.md
├── apps/
│   ├── web-service/
│   │   ├── app.py
│   │   ├── requirements.txt
│   │   ├── Dockerfile
│   │   └── k8s/
│   │       ├── deployment.yaml
│   │       ├── service.yaml
│   │       └── hpa.yaml
│   └── loadtest-client/
│       ├── locustfile.py
│       ├── requirements.txt
│       ├── Dockerfile
│       └── k8s/
│           └── cci-job.yaml
├── config/
│   └── example-config.yaml
└── README.md
```

---

## Task 1: 项目基础结构与共享认证模块

**Files:**
- Create: `config/example-config.yaml`
- Create: `.claude/skills/codearts-req/skill.yaml`
- Create: `.claude/skills/codearts-pipeline/skill.yaml`
- Create: `.claude/skills/common/auth.py`
- Create: `.claude/skills/common/__init__.py`

- [ ] **Step 1: 创建共享认证模块 `common/auth.py`**

```python
"""Shared authentication module for CodeArts Skills."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path


class AuthError(Exception):
    """Authentication related errors."""
    pass


class Credentials:
    """Huawei Cloud credentials loaded from hcloud CLI cache."""

    def __init__(self, token: str, token_type: str, region: str, project_id: str):
        self.token = token
        self.token_type = token_type
        self.region = region
        self.project_id = project_id

    @property
    def auth_header(self) -> dict:
        return {"Authorization": f"{self.token_type} {self.token}"}


def _get_credentials_path() -> Path:
    """Return the path to the credentials file."""
    return Path.home() / ".huawei" / "codearts-skills" / "credentials.json"


def load_credentials() -> Credentials:
    """Load credentials from hcloud CLI cache file.

    Raises:
        AuthError: If file not found, permission error, or token expired.
    """
    creds_path = _get_credentials_path()

    if not creds_path.exists():
        raise AuthError(
            "Credentials file not found. "
            "Please run 'hcloud auth login' first."
        )

    # Check file permissions (should be 600)
    mode = os.stat(creds_path).st_mode
    if mode & 0o077:
        raise AuthError(
            f"Permission denied: {creds_path} permissions should be 600."
        )

    with open(creds_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    creds = data.get("credentials", {})
    token = creds.get("token", "")
    token_type = creds.get("token_type", "Bearer")
    region = creds.get("region", "cn-north-4")
    project_id = creds.get("project_id", "")

    if not token:
        raise AuthError("Token not found in credentials file.")

    # Check expiration
    expires_at_str = creds.get("expires_at", "")
    if expires_at_str:
        expires_at = datetime.fromisoformat(expires_at_str.replace("Z", "+00:00"))
        if datetime.now(timezone.utc) > expires_at:
            raise AuthError(
                "Token expired. Please run 'hcloud auth login' to refresh."
            )

    return Credentials(
        token=token,
        token_type=token_type,
        region=region,
        project_id=project_id,
    )
```

- [ ] **Step 2: 创建 `common/__init__.py`**

```python
"""Common utilities for CodeArts Skills."""

from .auth import load_credentials, AuthError, Credentials

__all__ = ["load_credentials", "AuthError", "Credentials"]
```

- [ ] **Step 3: 创建 `config/example-config.yaml`**

```yaml
# 华为云基础配置
huaweicloud:
  region: cn-north-4
  project_id: "your-project-id"

# 凭证配置（只读，指向凭证文件）
auth:
  credentials_file: "~/.huawei/codearts-skills/credentials.json"

# CodeArts 服务配置
codearts:
  req:
    issue_type: "Story"
    status_filter: ["New", "In Progress"]
  repo:
    default_branch: "main"
  pipeline:
    default_trigger: "manual"
    swr_region: "cn-north-4"

# CCE/CCI 配置
kubernetes:
  cce_cluster: "your-cluster-name"
  cce_namespace: "default"
  cci_namespace: "your-cci-ns"
```

- [ ] **Step 4: 创建 `codearts-req/skill.yaml`**

```yaml
name: codearts-req
description: 从华为云 CodeArts 软件开发生产线获取需求列表，支持用户选择并返回完整需求描述
version: 1.0.0
author: alex
tools:
  - name: list_requirements
    description: 获取指定项目下的需求列表
    input_schema:
      type: object
      properties:
        project_name:
          type: string
          description: CodeArts 项目名称
        region:
          type: string
          description: 华为云区域，默认 cn-north-4
        limit:
          type: integer
          description: 获取需求数量上限，默认 20
      required: [project_name]
  - name: get_requirement_detail
    description: 获取指定需求的完整描述
    input_schema:
      type: object
      properties:
        project_name:
          type: string
          description: CodeArts 项目名称
        issue_id:
          type: string
          description: 需求工作项 ID
        region:
          type: string
          description: 华为云区域，默认 cn-north-4
      required: [project_name, issue_id]
```

- [ ] **Step 5: 创建 `codearts-pipeline/skill.yaml`**

```yaml
name: codearts-pipeline
description: 基于 CodeArts Repo 代码仓库，创建 CodeArts Pipeline 流水线，实现编译构建、安全扫描、部署到 CCE 和 CCI
version: 1.0.0
author: alex
tools:
  - name: create_pipeline
    description: 创建 CodeArts Pipeline 流水线
    input_schema:
      type: object
      properties:
        repo_url:
          type: string
          description: CodeArts Repo 仓库地址
        project_name:
          type: string
          description: CodeArts 项目名称
        branch:
          type: string
          description: 代码分支，默认 main
        region:
          type: string
          description: 华为云区域，默认 cn-north-4
        cce_cluster:
          type: string
          description: CCE 集群名称/ID
        cce_namespace:
          type: string
          description: CCE 命名空间，默认 default
        cci_namespace:
          type: string
          description: CCI 命名空间
        trigger_mode:
          type: string
          enum: [manual, webhook, tag, scheduled]
          description: 触发方式，默认 manual
      required: [repo_url, project_name, cce_cluster, cci_namespace]
  - name: trigger_pipeline
    description: 触发流水线执行
    input_schema:
      type: object
      properties:
        project_name:
          type: string
          description: CodeArts 项目名称
        pipeline_id:
          type: string
          description: 流水线 ID
        branch:
          type: string
          description: 代码分支，默认 main
        region:
          type: string
          description: 华为云区域，默认 cn-north-4
      required: [project_name, pipeline_id]
  - name: get_pipeline_status
    description: 查询流水线执行状态
    input_schema:
      type: object
      properties:
        project_name:
          type: string
          description: CodeArts 项目名称
        pipeline_id:
          type: string
          description: 流水线 ID
        run_id:
          type: string
          description: 执行记录 ID
        region:
          type: string
          description: 华为云区域，默认 cn-north-4
      required: [project_name, pipeline_id, run_id]
  - name: get_deployment_status
    description: 获取 CCE 和 CCI 部署状态
    input_schema:
      type: object
      properties:
        cce_cluster:
          type: string
          description: CCE 集群名称/ID
        cce_namespace:
          type: string
          description: CCE 命名空间，默认 default
        cci_namespace:
          type: string
          description: CCI 命名空间
        region:
          type: string
          description: 华为云区域，默认 cn-north-4
      required: [cce_cluster, cci_namespace]
```

- [ ] **Step 6: 提交 Task 1**

```bash
git add .claude/skills/common/ .claude/skills/codearts-req/skill.yaml .claude/skills/codearts-pipeline/skill.yaml config/
git commit -m "feat: add shared auth module and skill metadata"
```

---

## Task 2: Skill 1 — `codearts-req` 工具实现

**Files:**
- Create: `.claude/skills/codearts-req/tools/list_requirements.py`
- Create: `.claude/skills/codearts-req/tools/get_requirement_detail.py`
- Create: `.claude/skills/codearts-req/tools/__init__.py`
- Create: `.claude/skills/codearts-req/README.md`

- [ ] **Step 1: 创建 `tools/list_requirements.py`**

```python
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
                "title": "实现用户登录功能",
                "priority": "高",
                "status": "进行中",
                "created_at": "2026-05-20T10:00:00Z",
            },
            {
                "id": "12346",
                "title": "实现商品列表展示",
                "priority": "中",
                "status": "待处理",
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
```

- [ ] **Step 2: 创建 `tools/get_requirement_detail.py`**

```python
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
```

- [ ] **Step 3: 创建 `tools/__init__.py`**

```python
"""CodeArts Req Skill tools."""

from .list_requirements import list_requirements
from .get_requirement_detail import get_requirement_detail

__all__ = ["list_requirements", "get_requirement_detail"]
```

- [ ] **Step 4: 创建 `README.md`**

```markdown
# codearts-req Skill

从华为云 CodeArts 软件开发生产线获取需求列表，支持用户选择并返回完整需求描述。

## Tools

- `list_requirements`: 获取指定项目下的需求列表
- `get_requirement_detail`: 获取指定需求的完整描述

## 认证

本 Skill 读取 `~/.huawei/codearts-skills/credentials.json` 中的 hcloud CLI 凭证。
请预先执行 `hcloud auth login` 生成凭证文件。

## 使用示例

```bash
python tools/list_requirements.py --project-name codearts-demo
python tools/get_requirement_detail.py --project-name codearts-demo --issue-id 12345
```
```

- [ ] **Step 5: 提交 Task 2**

```bash
git add .claude/skills/codearts-req/
git commit -m "feat: implement codearts-req skill tools"
```

---

## Task 3: Skill 2 — `codearts-pipeline` 工具实现

**Files:**
- Create: `.claude/skills/codearts-pipeline/tools/create_pipeline.py`
- Create: `.claude/skills/codearts-pipeline/tools/trigger_pipeline.py`
- Create: `.claude/skills/codearts-pipeline/tools/get_pipeline_status.py`
- Create: `.claude/skills/codearts-pipeline/tools/get_deployment_status.py`
- Create: `.claude/skills/codearts-pipeline/tools/__init__.py`
- Create: `.claude/skills/codearts-pipeline/README.md`

- [ ] **Step 1: 创建 `tools/create_pipeline.py`**

```python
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
```

- [ ] **Step 2: 创建 `tools/trigger_pipeline.py`**

```python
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
```

- [ ] **Step 3: 创建 `tools/get_pipeline_status.py`**

```python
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
```

- [ ] **Step 4: 创建 `tools/get_deployment_status.py`**

```python
"""Tool: get_deployment_status - Get CCE and CCI deployment status."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.auth import load_credentials, AuthError


def get_deployment_status(
    cce_cluster: str,
    cci_namespace: str,
    cce_namespace: str = "default",
    region: str = "cn-north-4",
) -> dict:
    """Get deployment status from CCE and CCI.

    Args:
        cce_cluster: CCE cluster name/ID.
        cci_namespace: CCI namespace.
        cce_namespace: CCE namespace.
        region: Huawei Cloud region.

    Returns:
        dict with deployment info or error.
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

    # TODO: Replace with actual CCE/CCI API calls
    return {
        "deployments": {
            "cce": {
                "cluster": cce_cluster,
                "namespace": cce_namespace,
                "service_url": "http://1.2.3.4:80",
                "pods": [
                    {
                        "name": "web-7d9f4b8c5-x2abc",
                        "status": "Running",
                        "cpu": "45%",
                        "memory": "128Mi",
                    }
                ],
            },
            "cci": {
                "namespace": cci_namespace,
                "job_name": "loadtest-client",
                "status": "Running",
                "target": "http://1.2.3.4:80",
                "concurrent_users": 50,
            },
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Get deployment status")
    parser.add_argument("--cce-cluster", required=True)
    parser.add_argument("--cce-namespace", default="default")
    parser.add_argument("--cci-namespace", required=True)
    parser.add_argument("--region", default="cn-north-4")
    args = parser.parse_args()

    result = get_deployment_status(
        cce_cluster=args.cce_cluster,
        cce_namespace=args.cce_namespace,
        cci_namespace=args.cci_namespace,
        region=args.region,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
```

- [ ] **Step 5: 创建 `tools/__init__.py`**

```python
"""CodeArts Pipeline Skill tools."""

from .create_pipeline import create_pipeline
from .trigger_pipeline import trigger_pipeline
from .get_pipeline_status import get_pipeline_status
from .get_deployment_status import get_deployment_status

__all__ = [
    "create_pipeline",
    "trigger_pipeline",
    "get_pipeline_status",
    "get_deployment_status",
]
```

- [ ] **Step 6: 创建 `README.md`**

```markdown
# codearts-pipeline Skill

基于 CodeArts Repo 代码仓库，创建 CodeArts Pipeline 流水线，实现编译构建、安全扫描、部署到 CCE 和 CCI。

## Tools

- `create_pipeline`: 创建流水线（含编译构建、质量检查、镜像构建、部署 CCE、部署 CCI 五个阶段）
- `trigger_pipeline`: 触发流水线执行
- `get_pipeline_status`: 查询流水线执行状态
- `get_deployment_status`: 获取 CCE 和 CCI 部署状态

## 认证

本 Skill 读取 `~/.huawei/codearts-skills/credentials.json` 中的 hcloud CLI 凭证。
请预先执行 `hcloud auth login` 生成凭证文件。

## 使用示例

```bash
python tools/create_pipeline.py \
  --repo-url https://codearts.cn-north-4.myhuaweicloud.com/demo/repo.git \
  --project-name codearts-demo \
  --cce-cluster my-cluster \
  --cci-namespace my-ns

python tools/trigger_pipeline.py --project-name codearts-demo --pipeline-id pipeline-demo-001
```
```

- [ ] **Step 7: 提交 Task 3**

```bash
git add .claude/skills/codearts-pipeline/
git commit -m "feat: implement codearts-pipeline skill tools"
```

---

## Task 4: Web 服务应用（CCE 部署目标）

**Files:**
- Create: `apps/web-service/app.py`
- Create: `apps/web-service/requirements.txt`
- Create: `apps/web-service/Dockerfile`
- Create: `apps/web-service/k8s/deployment.yaml`
- Create: `apps/web-service/k8s/service.yaml`
- Create: `apps/web-service/k8s/hpa.yaml`

- [ ] **Step 1: 创建 `app.py`**

```python
"""Flask Web Service for CodeArts DevOps Demo."""

import math
import os
import socket
import time

import psutil
from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

# Prometheus metrics
REQUEST_COUNT = Counter("http_requests_total", "Total requests", ["method", "endpoint"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "Request latency")


@app.route("/")
def index():
    REQUEST_COUNT.labels(method="GET", endpoint="/").inc()
    return jsonify({
        "service": "codearts-demo-web",
        "version": "1.0.0",
        "pod_ip": socket.gethostbyname(socket.gethostname()),
        "hostname": socket.gethostname(),
    })


@app.route("/health")
def health():
    REQUEST_COUNT.labels(method="GET", endpoint="/health").inc()
    return jsonify({"status": "ok"})


@app.route("/api/info")
def info():
    REQUEST_COUNT.labels(method="GET", endpoint="/api/info").inc()
    return jsonify({
        "hostname": socket.gethostname(),
        "pod_ip": socket.gethostbyname(socket.gethostname()),
        "cpu_percent": psutil.cpu_percent(interval=1),
        "memory_percent": psutil.virtual_memory().percent,
    })


@app.route("/api/compute", methods=["POST"])
def compute():
    REQUEST_COUNT.labels(method="POST", endpoint="/api/compute").inc()
    data = request.get_json() or {}
    duration = data.get("duration", 5)
    complexity = data.get("complexity", 10000)

    start = time.time()
    while time.time() - start < duration:
        [math.sqrt(i) for i in range(complexity)]

    return jsonify({
        "task": "compute",
        "duration": duration,
        "complexity": complexity,
        "status": "completed",
    })


@app.route("/api/memory", methods=["POST"])
def memory():
    REQUEST_COUNT.labels(method="POST", endpoint="/api/memory").inc()
    data = request.get_json() or {}
    size_mb = data.get("size_mb", 100)
    duration = data.get("duration", 10)

    buffer = bytearray(size_mb * 1024 * 1024)
    time.sleep(duration)
    del buffer

    return jsonify({
        "task": "memory",
        "size_mb": size_mb,
        "duration": duration,
        "status": "completed",
    })


@app.route("/metrics")
def metrics():
    REQUEST_COUNT.labels(method="GET", endpoint="/metrics").inc()
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)
```

- [ ] **Step 2: 创建 `requirements.txt`**

```
flask==3.0.3
prometheus-client==0.20.0
psutil==5.9.8
```

- [ ] **Step 3: 创建 `Dockerfile`**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

EXPOSE 8080

CMD ["python", "app.py"]
```

- [ ] **Step 4: 创建 `k8s/deployment.yaml`**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: codearts-demo-web
  namespace: default
  labels:
    app: codearts-demo-web
spec:
  replicas: 2
  selector:
    matchLabels:
      app: codearts-demo-web
  template:
    metadata:
      labels:
        app: codearts-demo-web
    spec:
      containers:
        - name: web
          image: swr.cn-north-4.myhuaweicloud.com/{project}/codearts-demo-web:latest
          ports:
            - containerPort: 8080
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              cpu: 500m
              memory: 512Mi
          livenessProbe:
            httpGet:
              path: /health
              port: 8080
            initialDelaySeconds: 10
            periodSeconds: 10
          readinessProbe:
            httpGet:
              path: /health
              port: 8080
            initialDelaySeconds: 5
            periodSeconds: 5
```

- [ ] **Step 5: 创建 `k8s/service.yaml`**

```yaml
apiVersion: v1
kind: Service
metadata:
  name: codearts-demo-web
  namespace: default
  labels:
    app: codearts-demo-web
spec:
  type: LoadBalancer
  selector:
    app: codearts-demo-web
  ports:
    - port: 80
      targetPort: 8080
      protocol: TCP
```

- [ ] **Step 6: 创建 `k8s/hpa.yaml`**

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: codearts-demo-web-hpa
  namespace: default
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: codearts-demo-web
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
```

- [ ] **Step 7: 提交 Task 4**

```bash
git add apps/web-service/
git commit -m "feat: add web service app for CCE deployment"
```

---

## Task 5: 压测客户端应用（CCI 部署目标）

**Files:**
- Create: `apps/loadtest-client/locustfile.py`
- Create: `apps/loadtest-client/requirements.txt`
- Create: `apps/loadtest-client/Dockerfile`
- Create: `apps/loadtest-client/k8s/cci-job.yaml`

- [ ] **Step 1: 创建 `locustfile.py`**

```python
"""Locust load test for CodeArts Demo Web Service."""

import os
import random

from locust import HttpUser, between, task


class WebServiceUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        self.client.get("/")

    @task(5)
    def health_check(self):
        self.client.get("/health")

    @task(3)
    def get_info(self):
        self.client.get("/api/info")

    @task(2)
    def cpu_load(self):
        self.client.post(
            "/api/compute",
            json={
                "duration": random.randint(3, 8),
                "complexity": random.randint(5000, 15000),
            },
        )

    @task(1)
    def memory_load(self):
        self.client.post(
            "/api/memory",
            json={
                "size_mb": random.randint(50, 200),
                "duration": random.randint(5, 15),
            },
        )
```

- [ ] **Step 2: 创建 `requirements.txt`**

```
locust==2.24.1
```

- [ ] **Step 3: 创建 `Dockerfile`**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY locustfile.py .

ENV TARGET_URL=http://codearts-demo-web.default.svc.cluster.local:8080
ENV LOCUST_OPTS="--headless -u 50 -r 5 --run-time 30m"

CMD locust -f locustfile.py --host "$TARGET_URL" $LOCUST_OPTS
```

- [ ] **Step 4: 创建 `k8s/cci-job.yaml`**

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: loadtest-client
  namespace: default
spec:
  template:
    spec:
      containers:
        - name: locust
          image: swr.cn-north-4.myhuaweicloud.com/{project}/loadtest-client:latest
          env:
            - name: TARGET_URL
              value: "http://codearts-demo-web.default.svc.cluster.local:8080"
            - name: LOCUST_OPTS
              value: "--headless -u 50 -r 5 --run-time 30m"
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              cpu: 500m
              memory: 512Mi
      restartPolicy: Never
  backoffLimit: 2
```

- [ ] **Step 5: 提交 Task 5**

```bash
git add apps/loadtest-client/
git commit -m "feat: add loadtest client app for CCI deployment"
```

---

## Task 6: 项目 README 与需求文档

**Files:**
- Create: `README.md`
- Create: `docs/requirements.md`

- [ ] **Step 1: 创建 `README.md`**

```markdown
# CodeArts 智能 DevOps Skills

本项目实现一组 Claude Code Skill，串联华为云 CodeArts、CCE、CCI 等服务，构建完整的 DevOps 演示流程。

## 项目结构

```
.claude/skills/
  codearts-req/          # Skill 1: 需求获取
  codearts-pipeline/     # Skill 2: 流水线创建与部署
apps/
  web-service/           # CCE Web 服务（Python Flask）
  loadtest-client/       # CCI 压测客户端（Locust）
config/
  example-config.yaml    # 配置示例
docs/
  superpowers/
    specs/               # 设计文档
    plans/               # 实现计划
```

## 快速开始

### 1. 配置认证

```bash
hcloud auth login
```

凭证将缓存到 `~/.huawei/codearts-skills/credentials.json`。

### 2. 使用 Skill

在 Claude Code 或 CodeArts 码道中加载对应 Skill，按提示输入项目名等参数即可。

## 工作流程

1. **codearts-req**: 获取 CodeArts 需求列表 → 用户选择 → 返回需求描述
2. **码道 Vibe Coding**: 基于需求描述开发代码
3. **codearts-pipeline**: 创建流水线 → 编译构建 → 质量检查 → 构建镜像 → 部署 CCE + CCI

## 技术栈

- Python 3.11
- Flask / Locust
- Docker / Kubernetes
- 华为云 CodeArts / CCE / CCI / SWR
```

- [ ] **Step 2: 创建 `docs/requirements.md`**

将设计文档第 7 章需求文档内容复制到 `docs/requirements.md`，作为可直接录入 CodeArts Req 的源文件。

内容包含：
- 基本信息（Story / 高优先级）
- 背景与目标
- 功能需求（REQ-001 Web 服务、REQ-002 压测客户端、REQ-003 容器化与部署）
- 流水线需求（CI/CD 阶段、触发方式）
- 验收标准（功能 + 非功能）
- 依赖与风险
- 附录（技术栈、参考文档）

- [ ] **Step 3: 提交 Task 6**

```bash
git add README.md docs/requirements.md
git commit -m "docs: add project README and requirements document"
```

---

## Spec Coverage 自检

| 设计章节 | 对应 Task | 状态 |
|----------|-----------|------|
| 3.1 Skill 1 (codearts-req) | Task 2 | 已覆盖 |
| 3.2 Skill 2 (codearts-pipeline) | Task 3 | 已覆盖 |
| 4. 认证与配置 | Task 1 | 已覆盖 |
| 5. 错误处理 | Task 1-3 (AuthError) | 基础覆盖，API 错误待接入真实 API 后完善 |
| 6.2 CCE Web 服务 | Task 4 | 已覆盖 |
| 6.3 CCI 压测客户端 | Task 5 | 已覆盖 |
| 7. 需求文档 | Task 6 | 已覆盖 |
| 8.2 文件结构规划 | 全部 Tasks | 已覆盖 |

## Placeholder 扫描

- 所有 Tool 中的 `# TODO: Replace with actual API call` 是有意保留的占位符，因为真实华为云 API 需要实际环境测试和 AK/SK 或 Token。当前实现返回符合 spec 格式的 mock 数据，确保 Skill 框架和交互流程可运行。
- 无其他 "TBD" / "implement later" / "add appropriate error handling" 等不合格占位符。

## Type Consistency

- `load_credentials()` 返回 `Credentials` 对象，所有 Tool 统一使用。
- `AuthError` 统一捕获并返回标准错误 JSON 格式。
- 所有 Tool 的 CLI 参数名与 `skill.yaml` 中定义的 `input_schema` 属性名一致。
