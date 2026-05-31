# CodeArts CICD Skill

Orchestrate complete CI/CD pipeline for Python project.

## Features

- **Code Check**: Static analysis and quality gate
- **Containerize**: Build Docker image and push to SWR
- **Deploy**: Deploy to CCE cluster as Kubernetes Deployment

## Tools

### run_cicd_pipeline

Run complete CI/CD pipeline.

```bash
python tools/run_cicd_pipeline.py \
  --project-name "codearts-show" \
  --repository-name "hello-world" \
  --branch "main" \
  --pipeline-name "hello-world-pipeline" \
  --cce-cluster "cce-demo-cluster" \
  --cce-namespace "default"
```

## Workflow

1. Get repository clone URL from codearts-repo
2. Create pipeline from template using codearts-pipeline
3. Trigger pipeline execution
4. Wait for completion and get status

## Authentication

Create a `.credentials` file in your project root:

```ini
HWCLOUD_ACCESS_KEY=your-access-key
HWCLOUD_SECRET_KEY=your-secret-key
HWCLOUD_REGION=cn-north-4
```

## Dependencies

- codearts-repo skill
- codearts-pipeline skill
