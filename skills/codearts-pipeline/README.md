# codearts-pipeline Skill

Based on CodeArts Repo code repository, create CodeArts Pipeline CI/CD pipeline, implement compile build, security scan, deploy to CCE and CCI.

## Tools

- `create_pipeline`: Create pipeline (includes compile build, quality check, image build, deploy CCE, deploy CCI five stages)
- `trigger_pipeline`: Trigger pipeline execution
- `get_pipeline_status`: Query pipeline execution status
- `get_deployment_status`: Get CCE and CCI deployment status

## Authentication

This Skill reads hcloud CLI credentials from `~/.huawei/codearts-skills/credentials.json`.
Please run `hcloud auth login` first to generate the credentials file.

## Usage Example

```bash
python tools/create_pipeline.py \
  --repo-url https://codearts.cn-north-4.myhuaweicloud.com/demo/repo.git \
  --project-name codearts-demo \
  --cce-cluster my-cluster \
  --cci-namespace my-ns

python tools/trigger_pipeline.py --project-name codearts-demo --pipeline-id pipeline-demo-001
```
