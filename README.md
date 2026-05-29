# CodeArts Smart DevOps Skills

This project implements a set of Claude Code Skills that connect Huawei Cloud CodeArts, CCE, CCI and other services to build a complete DevOps demonstration pipeline.

## Project Structure

```
.claude/skills/
  codearts-req/          # Skill 1: Requirement fetching
  codearts-pipeline/     # Skill 2: Pipeline creation and deployment
apps/
  web-service/           # CCE Web service (Python Flask)
  loadtest-client/       # CCI load test client (Locust)
config/
  example-config.yaml    # Configuration example
docs/
  superpowers/
    specs/               # Design documents
    plans/               # Implementation plans
```

## Quick Start

### 1. Configure Authentication

```bash
hcloud auth login
```

Credentials will be cached to `~/.huawei/codearts-skills/credentials.json`.

### 2. Use Skills

Load the corresponding Skill in Claude Code or CodeArts Doer, then enter project name and other parameters as prompted.

## Workflow

1. **codearts-req**: Fetch CodeArts requirement list -> User selects -> Return requirement description
2. **Doer Vibe Coding**: Develop code based on requirement description
3. **codearts-pipeline**: Create pipeline -> Compile build -> Quality check -> Build image -> Deploy CCE + CCI

## Tech Stack

- Python 3.11
- Flask / Locust
- Docker / Kubernetes
- Huawei Cloud CodeArts / CCE / CCI / SWR
