# CodeArts 智能 DevOps Skills

本项目实现一组 Claude Code Skill，串联华为云 CodeArts、CCE、CCI 等服务，构建完整的 DevOps 演示流程。

## 项目结构

```
.claude/skills/
  codearts-req/          # Skill 1: 需求获取
  codearts-pipeline/     # Skill 2: 流水线创建与部署
apps/
  web-service/           # CCE Web 服务（Python Flask）
  loadtest-client/       # CCI 压测客户端（Locust）
config/
  example-config.yaml    # 配置示例
docs/
  superpowers/
    specs/               # 设计文档
    plans/               # 实现计划
```

## 快速开始

### 1. 配置认证

```bash
hcloud auth login
```

凭证将缓存到 `~/.huawei/codearts-skills/credentials.json`。

### 2. 使用 Skill

在 Claude Code 或 CodeArts 码道中加载对应 Skill，按提示输入项目名等参数即可。

## 工作流程

1. **codearts-req**: 获取 CodeArts 需求列表 → 用户选择 → 返回需求描述
2. **码道 Vibe Coding**: 基于需求描述开发代码
3. **codearts-pipeline**: 创建流水线 → 编译构建 → 质量检查 → 构建镜像 → 部署 CCE + CCI

## 技术栈

- Python 3.11
- Flask / Locust
- Docker / Kubernetes
- 华为云 CodeArts / CCE / CCI / SWR
