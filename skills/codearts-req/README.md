# codearts-req Skill

Fetch requirement list from Huawei Cloud CodeArts software development pipeline, support user selection and return full requirement description.

## Tools

- `list_requirements`: Get requirement list under specified project
- `get_requirement_detail`: Get full description of specified requirement

## Authentication

This Skill reads credentials from a `.env` file in the project root or environment variables:

```bash
HWCLOUD_ACCESS_KEY=your-access-key
HWCLOUD_SECRET_KEY=your-secret-key
HWCLOUD_REGION=cn-north-4
```

Create a `.env` file in your project root with the above variables.

## Usage Example

```bash
python tools/list_requirements.py --project-name codearts-demo
python tools/get_requirement_detail.py --project-name codearts-demo --issue-id 12345
```
