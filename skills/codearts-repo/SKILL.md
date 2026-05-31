---
name: codearts-repo
description: Manage CodeArts Repo repositories - create repositories, check creation status, and lookup repository IDs
version: 1.0.0
author: alex
---

## Tools

- `create_repository`: Create a new CodeArts Repo repository in a project
- `get_repository_status`: Check the creation status of a repository by UUID
- `get_repo_id`: Get repository numeric ID by group name and repository name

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
