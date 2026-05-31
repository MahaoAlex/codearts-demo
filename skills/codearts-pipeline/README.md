# codearts-pipeline Skill

Based on CodeArts Repo code repository, create CodeArts Pipeline CI/CD pipeline from template.

## Tools

- `create_pipeline`: Create pipeline from template (default: Python build container image)
- `trigger_pipeline`: Trigger pipeline execution
- `get_pipeline_status`: Query pipeline execution status
- `get_deployment_status`: Get CCE and CCI deployment status

## Authentication

This Skill reads credentials from a `.credentials` file in the project root:

```bash
HWCLOUD_ACCESS_KEY=your-access-key
HWCLOUD_SECRET_KEY=your-secret-key
HWCLOUD_REGION=cn-north-4
```

Create a `.credentials` file in your project root with the above variables.

## Usage Example

```bash
# Create pipeline from default template (Python build container image)
python tools/create_pipeline.py \
  --repo-url https://codearts.cn-north-4.myhuaweicloud.com/demo/repo.git \
  --project-name codearts-demo \
  --cce-cluster my-cluster \
  --cci-namespace my-ns

# Create pipeline from custom template
python tools/create_pipeline.py \
  --repo-url https://codearts.cn-north-4.myhuaweicloud.com/demo/repo.git \
  --project-name codearts-demo \
  --cce-cluster my-cluster \
  --cci-namespace my-ns \
  --template-id your-template-id

python tools/trigger_pipeline.py --project-name codearts-demo --pipeline-id pipeline-demo-001
```
