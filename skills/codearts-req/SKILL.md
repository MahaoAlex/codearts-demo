---
name: codearts-req
description: Fetch requirement list from Huawei Cloud CodeArts software development pipeline, support user selection and return full requirement description
version: 1.0.0
author: alex
---

## Tools

- `list_requirements`: Get requirement list under specified project
- `get_requirement_detail`: Get full description of specified requirement

## Authentication

This Skill uses **Huawei Cloud AK/SK Signature Authentication** (SDK-HMAC-SHA256) to call CodeArts ProjectMan API.

Create a `.credentials` file in your project root with the following content:

```ini
HWCLOUD_ACCESS_KEY=your-access-key
HWCLOUD_SECRET_KEY=your-secret-key
HWCLOUD_REGION=cn-north-4
```

The skill reads credentials **exclusively from the `.credentials` file**. It does not fall back to environment variables.

The skill will automatically sign each API request with AK/SK. No IAM Token is required.

### How it works

1. The skill searches for `.credentials` file starting from the script directory, up to 5 parent directories
2. Each HTTP request to ProjectMan API is signed with `SDK-HMAC-SHA256` algorithm
3. The signature is added to the `Authorization` and `X-Sdk-Date` headers
4. ProjectMan API verifies the signature and processes the request

Reference: https://support.huaweicloud.com/api-projectman/projectman_03_0008.html

## Usage Example

```bash
python tools/list_requirements.py --project-name codearts-demo
python tools/get_requirement_detail.py --project-name codearts-demo --issue-id 12345
```
