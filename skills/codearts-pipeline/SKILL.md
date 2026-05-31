---
name: codearts-pipeline
description: Based on CodeArts Repo code repository, create CodeArts Pipeline CI/CD pipeline from template, implement compile build, security scan, deploy to CCE and CCI
version: 1.0.0
author: alex
---

## Tools

- `create_pipeline`: Create pipeline from template (default: Python build container image)
- `trigger_pipeline`: Trigger pipeline execution
- `get_pipeline_status`: Query pipeline execution status
- `get_deployment_status`: Get CCE and CCI deployment status

## Authentication

This Skill uses **Huawei Cloud AK/SK Signature Authentication** (SDK-HMAC-SHA256).

Create a `.credentials` file in your project root with the following content:

```ini
HWCLOUD_ACCESS_KEY=your-access-key
HWCLOUD_SECRET_KEY=your-secret-key
HWCLOUD_REGION=cn-north-4
```

The skill reads credentials **exclusively from the `.credentials` file**. It does not fall back to environment variables.

The skill will automatically sign each API request with AK/SK. No IAM Token is required.
