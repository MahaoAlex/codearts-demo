---
name: codearts-cicd
description: Orchestrate complete CI/CD pipeline for Python project - code check, containerize, deploy to CCE
version: 1.0.0
author: alex
---

## Tools

- `run_cicd_pipeline`: Run complete CI/CD pipeline for Python project

## Workflow

1. **Get repository info** from codearts-repo skill
2. **Create pipeline** from template using codearts-pipeline skill
3. **Trigger pipeline** execution
4. **Wait for completion** and get status (optional)

## Parameters

### Required

| Parameter | Description |
|-----------|-------------|
| `project_name` | CodeArts project name |
| `repository_name` | Repository name |

### Optional

| Parameter | Default | Description |
|-----------|---------|-------------|
| `branch` | `main` | Branch to build |
| `region` | `cn-north-4` | Huawei Cloud region |
| `pipeline_name` | `{repo}-pipeline` | Pipeline name |
| `template_id` | Python build image | Pipeline template ID |
| `cce_cluster` | - | CCE cluster for deployment |
| `cce_namespace` | `default` | CCE namespace |
| `no_wait` | `false` | Do not wait for completion |
| `timeout` | `30` | Wait timeout in minutes |

## Authentication

This Skill uses **Huawei Cloud AK/SK Signature Authentication** (SDK-HMAC-SHA256).

Create a `.credentials` file in your project root with the following content:

```ini
HWCLOUD_ACCESS_KEY=your-access-key
HWCLOUD_SECRET_KEY=your-secret-key
HWCLOUD_REGION=cn-north-4
```

## Dependencies

This skill depends on:
- `codearts-repo` skill (for repository operations)
- `codearts-pipeline` skill (for pipeline operations)

Ensure both skills are installed in the same directory.
