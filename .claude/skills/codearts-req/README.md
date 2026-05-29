# codearts-req Skill

Fetch requirement list from Huawei Cloud CodeArts software development pipeline, support user selection and return full requirement description.

## Tools

- `list_requirements`: Get requirement list under specified project
- `get_requirement_detail`: Get full description of specified requirement

## Authentication

This Skill reads hcloud CLI credentials from `~/.huawei/codearts-skills/credentials.json`.
Please run `hcloud auth login` first to generate the credentials file.

## Usage Example

```bash
python tools/list_requirements.py --project-name codearts-demo
python tools/get_requirement_detail.py --project-name codearts-demo --issue-id 12345
```
