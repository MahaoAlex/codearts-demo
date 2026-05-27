# 方案设计文档：CodeArts 智能 DevOps Skills

**日期**：2026-05-27  
**版本**：v1.0  
**作者**：alex  
**状态**：待评审

---

## 目录

1. [项目概述](#1-项目概述)
2. [总体架构](#2-总体架构)
3. [Skill 详细设计](#3-skill-详细设计)
4. [认证与配置](#4-认证与配置)
5. [错误处理与重试策略](#5-错误处理与重试策略)
6. [业务应用设计](#6-业务应用设计)
7. [需求文档](#7-需求文档)
8. [附录](#8-附录)

---

## 1. 项目概述

### 1.1 背景

本项目旨在实现一组 Claude Code Skill，串联华为云多个服务，构建完整的 DevOps 演示流程。涉及的服务包括：

- **华为云容器服务 CCE**：托管 Kubernetes 服务，部署 Web 服务
- **华为云容器服务 CCI**：Serverless 容器服务，部署压测客户端
- **华为云软件开发生产线 CodeArts**：提供 Req 需求管理、Repo 代码托管、Pipeline 流水线
- **CodeArts 码道**：智能编码 IDE，支持 Vibe Coding 和加载 Agent Skill

### 1.2 目标

1. **Skill 1 (`codearts-req`)**：从 CodeArts 软件开发生产线获取需求列表，供用户选择，返回完整需求描述
2. **Skill 2 (`codearts-pipeline`)**：基于 CodeArts Repo 代码仓库，创建 CodeArts Pipeline 流水线，实现编译构建、安全扫描、部署到 CCE 和 CCI
3. **需求文档**：输出结构化需求文档，可直接录入 CodeArts Req 需求管理系统

### 1.3 工作流程

```
┌─────────────────────────────────────────────────────────────┐
│                    CodeArts 码道                             │
│                      (入口 / 用户交互)                        │
└──────────────────────┬──────────────────────────────────────┘
                       │
         ┌─────────────┼─────────────┐
         ▼             ▼             ▼
   ┌──────────┐  ┌──────────┐  ┌──────────────┐
   │ Skill 1  │  │ 码道内置  │  │   Skill 2    │
   │codearts- │  │ Vibe     │  │ codearts-    │
   │  req     │  │ Coding   │  │  pipeline    │
   │          │  │          │  │              │
   │获取需求列表│  │基于需求   │  │创建流水线   │
   │用户选择   │  │开发代码   │  │构建镜像     │
   │获取描述   │  │本地测试   │  │部署CCE+CCI  │
   └──────────┘  └──────────┘  └──────────────┘
        │              │              │
        ▼              ▼              ▼
   ┌──────────┐  ┌──────────┐  ┌──────────────┐
   │CodeArts  │  │推送代码到 │  │   CodeArts   │
   │  Req     │  │CodeArts  │  │   Pipeline   │
   │          │  │  Repo    │  │              │
   └──────────┘  └──────────┘  └──────┬───────┘
                                      │
                              ┌───────┴───────┐
                              ▼               ▼
                         ┌─────────┐     ┌─────────┐
                         │   CCE   │◄────│   CCI   │
                         │(Web服务)│ 压测 │(压测客户端)│
                         └─────────┘     └─────────┘
```

---

## 2. 总体架构

### 2.1 架构选型

采用**独立 Skill 组合**方式：

- **Skill 1 (`codearts-req`)**：独立执行，负责需求获取
- **Skill 2 (`codearts-pipeline`)**：独立执行，负责流水线创建与部署
- 两个 Skill 之间无直接依赖，通过用户操作串联

### 2.2 数据流

1. **Skill 1 执行**：
   - 输入：`project_name`
   - 从 CodeArts Req 获取需求列表
   - 用户选择需求，获取完整需求描述
   - 输出：需求描述文本（供码道 Vibe Coding 使用）

2. **码道 Vibe Coding**（用户手动操作，Skill 提供上下文）：
   - 基于需求描述在码道内开发代码
   - 本地测试完成后，推送到预创建的 CodeArts Repo

3. **Skill 2 执行**：
   - 输入：`repo_url`, `project_name`, 触发方式配置
   - 创建 CodeArts Pipeline
   - 配置触发器（手动 / Webhook / Tag / 定时）
   - 触发执行（手动模式下）
   - 轮询状态，返回部署结果

### 2.3 职责边界

| Skill | 职责 | 输入 | 输出 |
|-------|------|------|------|
| `codearts-req` | 需求获取与选择 | `project_name` | 需求描述文本 |
| `codearts-pipeline` | 流水线创建与部署 | `repo_url`, `project_name`, 触发配置 | 部署状态、访问地址 |

---

## 3. Skill 详细设计

### 3.1 Skill 1: `codearts-req`

#### 3.1.1 Skill 元数据

```yaml
name: codearts-req
description: 从华为云 CodeArts 软件开发生产线获取需求列表，支持用户选择并返回完整需求描述
version: 1.0.0
author: alex
```

#### 3.1.2 输入参数

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `project_name` | string | 是 | CodeArts 项目名称 |
| `region` | string | 否 | 华为云区域，默认 `cn-north-4` |
| `limit` | int | 否 | 获取需求数量上限，默认 20 |

#### 3.1.3 工具定义

**Tool 1: `list_requirements`**

- 功能：获取指定项目下的需求列表
- 调用：华为云 CodeArts Req API `GET /v1/{project_id}/issues`
- 过滤条件：工作项类型 = 需求 (Story/Feature)，状态 = 进行中/待处理
- 返回：需求列表（ID、标题、优先级、状态、创建时间）

**Tool 2: `get_requirement_detail`**

- 功能：获取指定需求的完整描述
- 调用：华为云 CodeArts Req API `GET /v1/{project_id}/issues/{issue_id}`
- 返回：需求标题、详细描述、验收标准、优先级、创建人

#### 3.1.4 交互流程

```
┌─────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   用户输入   │────▶│  list_requirements│───▶│  展示需求列表   │
│ project_name│     │   (调用API)      │     │ (码道UI渲染)   │
└─────────────┘     └─────────────────┘     └────────┬────────┘
                                                     │
                              ┌──────────────────────┘
                              ▼
                       ┌──────────────┐
                       │  用户选择需求 │
                       │  (点击/输入ID)│
                       └──────┬───────┘
                              ▼
                       ┌─────────────────┐
                       │get_requirement_ │
                       │    detail       │
                       │  (调用API)      │
                       └────────┬────────┘
                                ▼
                       ┌─────────────────┐
                       │ 返回完整需求描述 │
                       │ (供Vibe Coding) │
                       └─────────────────┘
```

#### 3.1.5 输出格式

```json
{
  "requirement": {
    "id": "12345",
    "title": "实现用户登录功能",
    "description": "作为用户，我希望能够通过用户名和密码登录系统...",
    "acceptance_criteria": "1. 支持用户名/密码登录\n2. 登录失败3次锁定账户...",
    "priority": "高",
    "status": "进行中"
  }
}
```

#### 3.1.6 错误处理

| 错误场景 | 处理策略 |
|----------|----------|
| 项目不存在 | 返回明确错误，提示检查 `project_name` |
| 无可用需求 | 返回提示，建议检查需求状态或创建新需求 |
| API 调用失败 | 重试 3 次，仍失败则返回错误详情 |
| 认证失败 | 返回提示，检查 IAM Token 是否过期 |

---

### 3.2 Skill 2: `codearts-pipeline`

#### 3.2.1 Skill 元数据

```yaml
name: codearts-pipeline
description: 基于 CodeArts Repo 代码仓库，创建 CodeArts Pipeline 流水线，实现编译构建、安全扫描、部署到 CCE 和 CCI
version: 1.0.0
author: alex
```

#### 3.2.2 输入参数

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `repo_url` | string | 是 | CodeArts Repo 仓库地址（HTTPS/SSH） |
| `project_name` | string | 是 | CodeArts 项目名称 |
| `branch` | string | 否 | 代码分支，默认 `main` |
| `region` | string | 否 | 华为云区域，默认 `cn-north-4` |
| `cce_cluster` | string | 是 | CCE 集群名称/ID |
| `cce_namespace` | string | 否 | CCE 命名空间，默认 `default` |
| `cci_namespace` | string | 是 | CCI 命名空间 |
| `trigger_mode` | enum | 否 | 触发方式：`manual`（默认）, `webhook`, `tag`, `scheduled` |
| `webhook_branch` | string | 否 | Webhook 监听分支，默认 `main` |
| `tag_pattern` | string | 否 | Tag 匹配规则，默认 `v*` |

#### 3.2.3 工具定义

**Tool 1: `create_pipeline`**

- 功能：创建 CodeArts Pipeline 流水线
- 调用：CodeArts Pipeline API `POST /v1/{project_id}/pipelines`
- 流水线阶段配置：
  - **阶段 1：编译构建**
    - 任务：Maven/Gradle/npm 构建（根据代码自动检测）
    - 输出：构建产物
  - **阶段 2：质量检查**
    - 任务：代码质量扫描（CodeCheck）
    - 任务：漏洞扫描（Vulnerability Scan）
  - **阶段 3：构建镜像**
    - 任务：Docker 构建
    - 推送：SWR（华为云容器镜像服务）
  - **阶段 4：部署 CCE**
    - 任务：部署 Web 服务到 CCE（Kubernetes Deployment + Service）
  - **阶段 5：部署 CCI**
    - 任务：部署压测客户端到 CCI（Serverless Container）
- 触发器配置：根据 `trigger_mode` 配置对应触发器

**Tool 2: `trigger_pipeline`**

- 功能：触发流水线执行
- 调用：`POST /v1/{project_id}/pipelines/{pipeline_id}/run`
- 参数：代码分支、构建参数
- 仅在 `trigger_mode=manual` 时调用

**Tool 3: `get_pipeline_status`**

- 功能：查询流水线执行状态
- 调用：`GET /v1/{project_id}/pipelines/{pipeline_id}/runs/{run_id}`
- 返回：各阶段状态、日志链接、耗时

**Tool 4: `get_deployment_status`**

- 功能：获取 CCE 和 CCI 部署状态
- 调用：CCE API + CCI API
- 返回：Pod 状态、服务地址、资源使用

#### 3.2.4 流水线阶段详解

```
┌─────────────────────────────────────────────────────────────┐
│              CodeArts Pipeline 流水线                        │
├─────────────────────────────────────────────────────────────┤
│  Stage 1: 编译构建 (Build)                                   │
│  ├── 检出代码 (Checkout)                                     │
│  ├── 依赖安装 (Install)                                      │
│  ├── 编译打包 (Compile)                                      │
│  └── 单元测试 (Unit Test)                                    │
├─────────────────────────────────────────────────────────────┤
│  Stage 2: 质量检查 (Quality Gate)                            │
│  ├── 代码质量扫描 (CodeCheck)                                │
│  ├── 安全漏洞扫描 (Vulnerability Scan)                       │
│  └── 许可证检查 (License Check)                              │
├─────────────────────────────────────────────────────────────┤
│  Stage 3: 构建镜像 (Containerize)                            │
│  ├── Docker Build (Web 服务镜像)                             │
│  ├── Docker Build (压测客户端镜像)                           │
│  └── 推送到 SWR 镜像仓库                                     │
├─────────────────────────────────────────────────────────────┤
│  Stage 4: 部署 CCE (Deploy to CCE)                          │
│  ├── 创建/更新 Deployment                                    │
│  ├── 创建/更新 Service (LoadBalancer)                        │
│  └── 健康检查 (Health Check)                                 │
├─────────────────────────────────────────────────────────────┤
│  Stage 5: 部署 CCI (Deploy to CCI)                          │
│  ├── 创建 CCI 作业 (Job)                                     │
│  ├── 配置压测参数 (目标地址=CCE Service)                      │
│  └── 启动压测任务                                            │
└─────────────────────────────────────────────────────────────┘
```

#### 3.2.5 触发方式设计

| 触发方式 | 适用场景 | 说明 |
|----------|----------|------|
| **手动触发**（Skill Tool） | 演示/调试 | 用户执行 Skill 后，Skill 调用 `trigger_pipeline` 立即触发 |
| **代码推送自动触发** | 日常开发 | Pipeline 配置 Webhook，代码 Push 到指定分支自动触发 |
| **Tag 打标签触发** | 发布流程 | 打 `v*` 标签时自动触发，适合正式版本发布 |
| **定时触发** | 定时任务 | 配置 Cron 表达式，定时执行（如 nightly build） |

**交互流程**：

```
┌─────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   用户输入   │────▶│  create_pipeline │───▶│  创建流水线配置  │
│ repo_url等  │     │   (调用API)      │     │  + 配置触发器   │
└─────────────┘     └─────────────────┘     └────────┬────────┘
                                                     │
                              ┌──────────────────────┘
                              │
                    ┌─────────┴─────────┐
                    ▼                   ▼
              trigger_mode=        trigger_mode=
                manual            webhook/tag/
                    │               scheduled
                    ▼                   │
            ┌──────────────┐            │
            │ trigger_     │            │
            │  pipeline    │            │
            │ (立即执行)   │            │
            └──────┬───────┘            │
                   │                    │
                   └────────┬───────────┘
                            ▼
                     ┌─────────────────┐
                     │ get_pipeline_   │
                     │    status       │
                     │  (轮询/等待回调) │
                     └────────┬────────┘
                              ▼
                     ┌─────────────────┐
                     │  返回部署结果   │
                     └─────────────────┘
```

#### 3.2.6 输出格式

```json
{
  "pipeline": {
    "id": "pipeline-12345",
    "name": "deploy-web-and-loadtest",
    "status": "success",
    "stages": [
      {"name": "build", "status": "success", "duration": "2m30s"},
      {"name": "quality_gate", "status": "success", "duration": "3m15s"},
      {"name": "containerize", "status": "success", "duration": "4m20s"},
      {"name": "deploy_cce", "status": "success", "duration": "2m10s"},
      {"name": "deploy_cci", "status": "success", "duration": "1m45s"}
    ]
  },
  "deployments": {
    "cce": {
      "service_url": "http://1.2.3.4:80",
      "namespace": "default",
      "pods": [
        {"name": "web-7d9f4b8c5-x2abc", "status": "Running", "cpu": "45%", "memory": "128Mi"}
      ]
    },
    "cci": {
      "job_name": "loadtest-client",
      "status": "Running",
      "target": "http://1.2.3.4:80",
      "concurrent_users": 50
    }
  }
}
```

#### 3.2.7 错误处理

| 错误场景 | 处理策略 |
|----------|----------|
| 流水线创建失败 | 返回错误详情，检查项目权限 |
| 构建失败 | 返回构建日志链接，提示检查代码 |
| 质量检查不通过 | 返回扫描报告，由用户决定是否继续 |
| 部署失败 | 返回 Pod 事件日志，检查资源配额 |
| CCI 压测启动失败 | 检查 CCI 配额和网络连通性 |

---

## 4. 认证与配置

### 4.1 认证架构

采用 **hcloud CLI 凭证文件** 作为唯一认证来源：

```
┌─────────────────────────────────────────────────────────────┐
│                    认证方式                                   │
├─────────────────────────────────────────────────────────────┤
│  唯一方式：hcloud CLI 凭证缓存文件                           │
│  ├── 位置：~/.huawei/codearts-skills/credentials.json        │
│  ├── 内容：加密存储的临时 Token                               │
│  └── 生成：由 hcloud CLI 预先写入                             │
└─────────────────────────────────────────────────────────────┘
```

**禁止的方式**：
- 不再支持直接输入 IAM 用户名/密码
- 不再支持直接输入 AK/SK
- 不再支持环境变量传递密码/SK

### 4.2 凭证文件生成方式

凭证文件由**外部安全工具**预先生成，Skill 只读取不写入：

| 生成方式 | 说明 | 适用场景 |
|----------|------|----------|
| **hcloud CLI 登录** | 执行 `hcloud auth login` 后自动写入 | 本地开发 |
| **企业 SSO 工具** | 企业统一认证工具生成 | 企业环境 |
| **手动配置（管理员）** | 管理员使用加密工具生成 | 服务器/CI |

### 4.3 凭证文件格式

**文件位置**：`~/.huawei/codearts-skills/credentials.json`

```json
{
  "version": "1.0",
  "created_at": "2026-05-27T10:00:00Z",
  "credentials": {
    "token": "encrypted:xxxxxxxxx",
    "token_type": "Bearer",
    "expires_at": "2026-05-28T10:00:00Z",
    "region": "cn-north-4",
    "project_id": "your-project-id"
  }
}
```

**安全要求**：
- 文件权限：`600`（仅所有者可读写）
- Token 加密：使用 AES-256 加密存储
- 过期检查：Skill 读取时检查 `expires_at`，过期则报错提示重新生成

### 4.4 Skill 配置 Schema

**配置文件位置**：`~/.huawei/codearts-skills/config.yaml`

```yaml
# 华为云基础配置
huaweicloud:
  region: cn-north-4           # 默认区域，可被凭证文件覆盖
  project_id: "your-project-id" # 项目 ID，可被凭证文件覆盖

# 凭证配置（只读，指向凭证文件）
auth:
  credentials_file: "~/.huawei/codearts-skills/credentials.json"

# CodeArts 服务配置
codearts:
  req:
    issue_type: "Story"
    status_filter: ["New", "In Progress"]
  repo:
    default_branch: "main"
  pipeline:
    default_trigger: "manual"
    swr_region: "cn-north-4"

# CCE/CCI 配置
kubernetes:
  cce_cluster: "your-cluster-name"
  cce_namespace: "default"
  cci_namespace: "your-cci-ns"
```

### 4.5 认证流程

```
┌─────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Skill 启动  │────▶│ 读取凭证文件    │────▶│ 检查 Token 状态 │
│             │     │ credentials.json│     │                 │
└─────────────┘     └─────────────────┘     └────────┬────────┘
                                                     │
                              ┌──────────────────────┘
                              │
                    ┌─────────┴─────────┐
                    ▼                   ▼
              Token 有效            Token 过期/无效
                    │                   │
                    ▼                   ▼
            ┌──────────────┐    ┌─────────────────┐
            │ 使用 Token    │    │ 报错提示用户    │
            │ 调用 API      │    │ 重新生成凭证文件 │
            └──────────────┘    └─────────────────┘
```

### 4.6 错误处理

| 错误场景 | 错误信息 | 处理建议 |
|----------|----------|----------|
| 凭证文件不存在 | `Credentials file not found` | 提示执行 `hcloud auth login` 或联系管理员 |
| 凭证文件权限错误 | `Permission denied` | 提示检查文件权限应为 600 |
| Token 过期 | `Token expired` | 提示重新生成凭证文件 |
| Token 解密失败 | `Failed to decrypt token` | 提示凭证文件损坏，重新生成 |

---

## 5. 错误处理与重试策略

### 5.1 错误分类体系

```
┌─────────────────────────────────────────────────────────────┐
│                      错误分类                                 │
├─────────────────────────────────────────────────────────────┤
│  L1: 认证/授权错误 (AuthError)                               │
│  ├── 凭证文件不存在/损坏                                     │
│  ├── Token 过期                                              │
│  └── 权限不足 (IAM 策略限制)                                 │
├─────────────────────────────────────────────────────────────┤
│  L2: 网络/连接错误 (NetworkError)                            │
│  ├── 超时 (Timeout)                                          │
│  ├── DNS 解析失败                                            │
│  └── 华为云服务不可用                                        │
├─────────────────────────────────────────────────────────────┤
│  L3: API 业务错误 (APIError)                                 │
│  ├── 参数错误 (400)                                          │
│  ├── 资源不存在 (404)                                        │
│  ├── 资源冲突 (409)                                          │
│  └── 服务端错误 (500/502/503)                                │
├─────────────────────────────────────────────────────────────┤
│  L4: 业务逻辑错误 (BusinessError)                            │
│  ├── 需求列表为空                                            │
│  ├── 流水线配置错误                                          │
│  └── 部署失败 (Pod 启动失败等)                               │
└─────────────────────────────────────────────────────────────┘
```

### 5.2 重试策略

| 错误类型 | 重试次数 | 退避策略 | 说明 |
|----------|----------|----------|------|
| NetworkError (超时) | 3 次 | 指数退避 (1s, 2s, 4s) | 网络抖动常见 |
| APIError (500/503) | 3 次 | 固定间隔 2s | 服务端临时故障 |
| APIError (429 Rate Limit) | 5 次 | 指数退避 + 随机抖动 | 避免雪崩 |
| AuthError | 0 次 | 不重试 | 立即报错，需用户介入 |
| APIError (400/404/409) | 0 次 | 不重试 | 请求参数问题 |

### 5.3 重试流程

```
┌─────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   API 调用   │────▶│   检查响应状态   │────▶│    成功？       │
│             │     │                 │     │                 │
└─────────────┘     └─────────────────┘     └────────┬────────┘
                                                     │
                              ┌──────────────────────┘
                              │
                    ┌─────────┴─────────┐
                    ▼                   ▼
                  成功                失败
                    │                   │
                    ▼                   ▼
            ┌──────────────┐    ┌─────────────────┐
            │ 返回结果      │    │ 分类错误类型    │
            └──────────────┘    └────────┬────────┘
                                         │
                              ┌─────────┴─────────┐
                              ▼                   ▼
                          可重试错误           不可重试错误
                              │                   │
                              ▼                   ▼
                    ┌─────────────────┐    ┌─────────────────┐
                    │ 检查重试次数     │    │ 立即返回错误    │
                    │ < 最大次数？     │    │ 提示用户解决    │
                    └────────┬────────┘    └─────────────────┘
                             │
                    ┌────────┴────────┐
                    ▼                 ▼
                  是                否
                    │                 │
                    ▼                 ▼
            ┌──────────────┐   ┌─────────────────┐
            │ 等待退避时间  │   │ 返回最终错误    │
            │ 重新调用 API  │   │ (已达最大重试)  │
            └──────────────┘   └─────────────────┘
```

### 5.4 错误信息规范

所有错误返回统一格式：

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "用户友好的错误描述",
    "detail": "技术详情（可选，调试用）",
    "suggestion": "建议的解决步骤",
    "retryable": false,
    "docs_url": "https://support.huaweicloud.com/..."
  }
}
```

**错误码示例**：

| 错误码 | 场景 | 用户提示 |
|--------|------|----------|
| `AUTH_TOKEN_EXPIRED` | Token 过期 | "凭证已过期，请执行 `hcloud auth login` 重新登录" |
| `AUTH_FILE_NOT_FOUND` | 凭证文件不存在 | "未找到凭证文件，请先执行 `hcloud auth login`" |
| `PROJECT_NOT_FOUND` | 项目不存在 | "项目 '{name}' 不存在，请检查项目名称或区域设置" |
| `REQ_LIST_EMPTY` | 需求列表为空 | "项目 '{name}' 中没有符合条件的需求" |
| `PIPELINE_CREATE_FAILED` | 流水线创建失败 | "流水线创建失败：{detail}，请检查项目权限" |
| `DEPLOY_TIMEOUT` | 部署超时 | "部署超时，请检查 CCE 集群资源是否充足" |
| `RATE_LIMITED` | 请求频率限制 | "请求过于频繁，请稍后重试" |

### 5.5 流水线阶段错误处理

```
┌─────────────────────────────────────────────────────────────┐
│              流水线阶段错误处理                               │
├─────────────────────────────────────────────────────────────┤
│  Stage 1: 编译构建                                           │
│  ├── 构建失败 → 返回构建日志，提示检查代码/依赖               │
│  └── 测试失败 → 返回测试报告，提示修复单元测试                │
├─────────────────────────────────────────────────────────────┤
│  Stage 2: 质量检查                                           │
│  ├── 质量门禁未通过 → 返回扫描报告，由用户决定是否继续          │
│  └── 安全漏洞发现 → 返回漏洞详情，建议修复后重试              │
├─────────────────────────────────────────────────────────────┤
│  Stage 3: 构建镜像                                           │
│  ├── Dockerfile 不存在 → 提示创建 Dockerfile                  │
│  └── 镜像推送失败 → 检查 SWR 仓库权限                         │
├─────────────────────────────────────────────────────────────┤
│  Stage 4: 部署 CCE                                           │
│  ├── 镜像拉取失败 → 检查镜像地址和拉取凭证                     │
│  ├── Pod 启动失败 → 返回 Pod 事件日志                         │
│  └── 健康检查失败 → 检查服务端口和探针配置                     │
├─────────────────────────────────────────────────────────────┤
│  Stage 5: 部署 CCI                                           │
│  ├── 配额不足 → 提示申请 CCI 配额                             │
│  └── 网络不通 → 检查 VPC 和安全组配置                         │
└─────────────────────────────────────────────────────────────┘
```

### 5.6 用户交互式错误恢复

对于可恢复的错误，Skill 提供交互式选项：

```
❌ 错误：质量门禁未通过
   代码质量评分：72/100（要求 ≥ 80）

请选择处理方式：
1. 查看详细报告
2. 忽略门禁，继续部署（不推荐）
3. 取消部署，修复代码后重试
```

---

## 6. 业务应用设计

### 6.1 设计目标

- **CCE Web 服务**：提供可观测的 HTTP 服务，响应压测流量，展示 CPU/Mem 监控
- **CCI 压测客户端**：产生持续 HTTP 请求，模拟真实负载
- **两者配合**：形成完整的"请求-响应-监控"演示闭环

### 6.2 CCE Web 服务设计

**应用类型**：Python Flask HTTP 服务（轻量、易理解）

**功能端点**：

| 端点 | 方法 | 说明 | 用途 |
|------|------|------|------|
| `/` | GET | 首页，返回服务信息 | 健康检查 |
| `/health` | GET | 健康检查，返回 `{"status": "ok"}` | 探针用 |
| `/api/info` | GET | 返回 Pod 信息（IP、主机名、资源使用） | 演示负载均衡 |
| `/api/compute` | POST | 执行 CPU 密集型计算（参数：duration, complexity） | 制造 CPU 负载 |
| `/api/memory` | POST | 分配内存（参数：size_mb, duration） | 制造内存负载 |
| `/metrics` | GET | Prometheus 格式指标 | 监控对接 |

**代码结构**：

```
web-service/
├── app.py              # Flask 主应用
├── requirements.txt    # 依赖：flask, prometheus-client, psutil
├── Dockerfile          # 容器镜像
└── k8s/
    ├── deployment.yaml  # K8s Deployment
    ├── service.yaml     # K8s Service (LoadBalancer)
    └── hpa.yaml         # 水平自动扩缩容（可选）
```

**关键代码示例**（`app.py`）：

```python
from flask import Flask, jsonify, request
import os
import socket
import psutil
import time
import math

app = Flask(__name__)

@app.route('/')
def index():
    return jsonify({
        "service": "codearts-demo-web",
        "version": "1.0.0",
        "pod_ip": socket.gethostbyname(socket.gethostname()),
        "hostname": socket.gethostname()
    })

@app.route('/health')
def health():
    return jsonify({"status": "ok"})

@app.route('/api/compute', methods=['POST'])
def compute():
    """CPU 密集型任务，制造负载"""
    data = request.get_json() or {}
    duration = data.get('duration', 5)  # 秒
    complexity = data.get('complexity', 10000)

    start = time.time()
    while time.time() - start < duration:
        [math.sqrt(i) for i in range(complexity)]

    return jsonify({
        "task": "compute",
        "duration": duration,
        "status": "completed"
    })

@app.route('/api/memory', methods=['POST'])
def memory():
    """内存分配任务，制造负载"""
    data = request.get_json() or {}
    size_mb = data.get('size_mb', 100)
    duration = data.get('duration', 10)

    buffer = bytearray(size_mb * 1024 * 1024)
    time.sleep(duration)
    del buffer

    return jsonify({
        "task": "memory",
        "size_mb": size_mb,
        "status": "completed"
    })
```

**Dockerfile**：

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
EXPOSE 8080
CMD ["python", "app.py"]
```

### 6.3 CCI 压测客户端设计

**应用类型**：Python Locust 压测工具（轻量、支持分布式）

**压测策略**：

| 参数 | 值 | 说明 |
|------|-----|------|
| 并发用户 | 50 | 模拟中等负载 |
| 每秒启动用户 | 5 | 渐进加压 |
| 持续时间 | 无限（或 30 分钟） | 持续产生流量 |
| 目标地址 | CCE Service URL | 动态注入 |

**压测任务**：

```python
from locust import HttpUser, task, between
import random

class WebServiceUser(HttpUser):
    wait_time = between(1, 3)  # 请求间隔 1-3 秒

    def on_start(self):
        """启动时获取服务信息"""
        self.client.get("/")

    @task(5)
    def health_check(self):
        """高频：健康检查"""
        self.client.get("/health")

    @task(3)
    def get_info(self):
        """中频：获取信息"""
        self.client.get("/api/info")

    @task(2)
    def cpu_load(self):
        """低频：触发 CPU 负载"""
        self.client.post("/api/compute", json={
            "duration": random.randint(3, 8),
            "complexity": random.randint(5000, 15000)
        })

    @task(1)
    def memory_load(self):
        """低频：触发内存负载"""
        self.client.post("/api/memory", json={
            "size_mb": random.randint(50, 200),
            "duration": random.randint(5, 15)
        })
```

**代码结构**：

```
loadtest-client/
├── locustfile.py       # 压测脚本
├── requirements.txt    # 依赖：locust
├── Dockerfile          # 容器镜像
└── k8s/
    └── cci-job.yaml    # CCI Job 定义
```

**CCI Job 定义**（`cci-job.yaml`）：

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: loadtest-client
spec:
  template:
    spec:
      containers:
      - name: locust
        image: swr.cn-north-4.myhuaweicloud.com/{project}/loadtest-client:latest
        env:
        - name: TARGET_URL
          value: "http://web-service.default.svc.cluster.local:8080"
        - name: LOCUST_OPTS
          value: "--headless -u 50 -r 5 --run-time 30m"
      restartPolicy: Never
```

### 6.4 部署架构

```
┌─────────────────────────────────────────────────────────────┐
│                         VPC                                  │
│  ┌─────────────────────────────────────────────────────┐    │
│  │                    CCE 集群                          │    │
│  │  ┌─────────────┐    ┌─────────────┐                │    │
│  │  │  Web Pod 1  │◄───│  Web Pod 2  │                │    │
│  │  │  (app.py)   │    │  (app.py)   │                │    │
│  │  └──────┬──────┘    └─────────────┘                │    │
│  │         │                                           │    │
│  │         ▼                                           │    │
│  │  ┌─────────────┐                                   │    │
│  │  │   Service   │◄────── 外部访问 (LoadBalancer IP)  │    │
│  │  │  (Port 80)  │                                   │    │
│  │  └─────────────┘                                   │    │
│  └─────────────────────────────────────────────────────┘    │
│                         ▲                                    │
│                         │ 压测流量                            │
│                         ▼                                    │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              CCI Serverless Container                │    │
│  │         ┌─────────────────────┐                     │    │
│  │         │   Locust 压测客户端  │                     │    │
│  │         │   (50 并发用户)      │                     │    │
│  │         └─────────────────────┘                     │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

### 6.5 监控演示效果

压测启动后，CCE 控制台应展示：

| 监控指标 | 预期变化 | 说明 |
|----------|----------|------|
| CPU 使用率 | 40% ~ 70% | `/api/compute` 触发 |
| 内存使用 | 100MB ~ 500MB | `/api/memory` 触发 |
| 网络入流量 | 持续有流量 | Locust 请求产生 |
| Pod 数量 | 2 个（固定） | 可开启 HPA 演示自动扩容 |

---

## 7. 需求文档

### 7.1 设计目标

- 输出**结构化需求文档**，可直接录入 CodeArts 软件开发生产线的 Req 需求管理系统
- 作为 CodeArts 码道 Vibe Coding 的输入，让 AI 理解要构建什么
- 覆盖 proposal 中提到的完整 DevOps 流程

### 7.2 需求文档结构（CodeArts Req 格式）

```markdown
# 需求文档：CodeArts 智能 DevOps 演示系统

## 基本信息

| 字段 | 值 |
|------|-----|
| 需求类型 | Story |
| 优先级 | 高 |
| 所属项目 | codearts-demo |
| 提出人 | alex |
| 提出日期 | 2026-05-27 |

---

## 1. 背景与目标

### 1.1 背景
当前团队需要验证华为云 CodeArts 全链路 DevOps 能力，包括从需求管理、智能编码、代码托管、流水线构建到容器化部署的完整流程。

### 1.2 目标
构建一个可演示的 Web 服务系统，验证以下能力：
- CodeArts 码道 Vibe Coding 智能编码
- CodeArts Repo 代码托管
- CodeArts Pipeline 流水线自动化
- CCE 容器服务部署
- CCI Serverless 容器部署
- 全链路监控观测

---

## 2. 功能需求

### 2.1 Web 服务功能（部署到 CCE）

**需求编号**：REQ-001
**需求名称**：基础 HTTP Web 服务

**描述**：
开发一个基于 Python Flask 的 HTTP Web 服务，提供以下能力：

| 端点 | 方法 | 功能 | 验收标准 |
|------|------|------|----------|
| `/` | GET | 返回服务基本信息 | 返回 JSON 包含服务名、版本、Pod IP |
| `/health` | GET | 健康检查 | 返回 `{"status": "ok"}`，HTTP 200 |
| `/api/info` | GET | 获取 Pod 信息 | 返回主机名、IP、资源使用情况 |
| `/api/compute` | POST | CPU 负载任务 | 接收 duration 和 complexity 参数，执行计算任务 |
| `/api/memory` | POST | 内存负载任务 | 接收 size_mb 和 duration 参数，分配内存 |
| `/metrics` | GET | Prometheus 指标 | 返回标准 Prometheus 格式指标 |

**非功能需求**：
- 服务端口：8080
- 日志格式：JSON
- 支持 Graceful Shutdown

---

### 2.2 压测客户端功能（部署到 CCI）

**需求编号**：REQ-002
**需求名称**：HTTP 压测客户端

**描述**：
开发一个基于 Locust 的压测客户端，对 CCE Web 服务产生持续负载：

| 压测场景 | 并发用户 | 请求频率 | 目标端点 |
|----------|----------|----------|----------|
| 健康检查 | 50 | 高频 | `/health` |
| 信息获取 | 50 | 中频 | `/api/info` |
| CPU 负载 | 50 | 低频 | `/api/compute` |
| 内存负载 | 50 | 低频 | `/api/memory` |

**非功能需求**：
- 支持无头模式运行（headless）
- 支持通过环境变量配置目标地址
- 支持配置并发用户数、启动速率、持续时间

---

### 2.3 容器化与部署

**需求编号**：REQ-003
**需求名称**：容器镜像构建与部署

**描述**：
- 为 Web 服务和压测客户端分别编写 Dockerfile
- 构建镜像并推送到华为云 SWR 镜像仓库
- 编写 Kubernetes 部署文件（Deployment、Service、HPA）
- 支持部署到 CCE 和 CCI

---

## 3. 流水线需求

### 3.1 CI/CD 流水线阶段

| 阶段 | 任务 | 工具 |
|------|------|------|
| 编译构建 | 代码编译、单元测试 | Maven/Gradle/npm（根据语言） |
| 质量检查 | 代码扫描、漏洞扫描 | CodeArts CodeCheck |
| 镜像构建 | Docker 构建、推送 SWR | Docker |
| 部署 CCE | 部署 Web 服务 | kubectl/Helm |
| 部署 CCI | 部署压测客户端 | kubectl |
| 冒烟测试 | 验证服务可用性 | curl/httpie |

### 3.2 触发方式
- 支持手动触发
- 支持代码 Push 自动触发
- 支持 Tag 触发

---

## 4. 验收标准

### 4.1 功能验收

| 验收项 | 验收标准 | 验收方式 |
|--------|----------|----------|
| Web 服务 | 所有端点正常响应 | 接口测试 |
| 压测客户端 | 产生持续流量 | 查看 CCE 监控 |
| 流水线 | 5 个阶段全部成功 | 查看 Pipeline 状态 |
| 监控 | CPU/Mem 有波动曲线 | CCE 控制台查看 |

### 4.2 非功能验收

| 验收项 | 验收标准 |
|--------|----------|
| 镜像大小 | Web 服务镜像 < 200MB |
| 启动时间 | Pod 启动 < 30 秒 |
| 资源使用 | 单 Pod CPU < 500m，内存 < 512Mi |

---

## 5. 依赖与风险

### 5.1 依赖
- 华为云 CCE 集群已创建
- 华为云 CCI 命名空间已配置
- CodeArts Repo 仓库已创建
- SWR 镜像仓库已配置

### 5.2 风险
| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| CCI 配额不足 | 压测客户端无法启动 | 提前申请配额 |
| VPC 网络不通 | CCE 与 CCI 无法通信 | 检查安全组配置 |
| 镜像拉取失败 | Pod 启动失败 | 配置 ImagePullSecret |

---

## 6. 附录

### 6.1 技术栈
- 语言：Python 3.11
- Web 框架：Flask
- 压测工具：Locust
- 容器：Docker
- 编排：Kubernetes

### 6.2 参考文档
- [Flask 官方文档](https://flask.palletsprojects.com/)
- [Locust 官方文档](https://docs.locust.io/)
- [华为云 CCE 文档](https://support.huaweicloud.com/cce/)
- [华为云 CCI 文档](https://support.huaweicloud.com/cci/)
```

### 7.3 录入 CodeArts Req 的操作步骤

```
步骤 1：登录 CodeArts 软件开发生产线
步骤 2：进入项目 codearts-demo
步骤 3：导航到"需求管理" → "需求"模块
步骤 4：点击"新建需求"
步骤 5：填写需求信息：
   - 类型：Story
   - 标题：CodeArts 智能 DevOps 演示系统
   - 描述：粘贴上方需求文档的"功能需求"部分
   - 优先级：高
步骤 6：创建子需求（将 REQ-001、REQ-002、REQ-003 作为子工作项）
步骤 7：保存并提交
```

### 7.4 需求与 Skill 的对应关系

| 需求 | Skill 1 (codearts-req) | Skill 2 (codearts-pipeline) |
|------|------------------------|------------------------------|
| REQ-001 | 获取需求描述 | 部署到 CCE |
| REQ-002 | 获取需求描述 | 部署到 CCI |
| REQ-003 | - | 构建镜像、配置流水线 |

---

## 8. 附录

### 8.1 技术栈汇总

| 层级 | 技术/服务 | 说明 |
|------|-----------|------|
| Skill 框架 | Claude Code Skill | 标准 Skill 格式，码道加载执行 |
| 认证 | hcloud CLI + IAM Token | 凭证文件加密存储 |
| 需求管理 | CodeArts Req | 华为云需求管理系统 |
| 代码托管 | CodeArts Repo | 华为云代码仓库 |
| 流水线 | CodeArts Pipeline | 华为云 CI/CD 流水线 |
| 容器服务 | CCE | 华为云托管 Kubernetes |
| Serverless 容器 | CCI | 华为云 Serverless 容器 |
| Web 框架 | Python Flask | 演示用 Web 服务 |
| 压测工具 | Locust | 演示用压测客户端 |
| 镜像仓库 | SWR | 华为云容器镜像服务 |

### 8.2 文件结构规划

```
/home/alex/codebase/codearts-demo/
├── .claude/
│   └── skills/
│       ├── codearts-req/
│       │   ├── skill.yaml          # Skill 元数据
│       │   ├── tools/
│       │   │   ├── list_requirements.py
│       │   │   └── get_requirement_detail.py
│       │   └── README.md
│       └── codearts-pipeline/
│           ├── skill.yaml          # Skill 元数据
│           ├── tools/
│           │   ├── create_pipeline.py
│           │   ├── trigger_pipeline.py
│           │   ├── get_pipeline_status.py
│           │   └── get_deployment_status.py
│           └── README.md
├── apps/
│   ├── web-service/
│   │   ├── app.py
│   │   ├── requirements.txt
│   │   ├── Dockerfile
│   │   └── k8s/
│   │       ├── deployment.yaml
│   │       ├── service.yaml
│   │       └── hpa.yaml
│   └── loadtest-client/
│       ├── locustfile.py
│       ├── requirements.txt
│       ├── Dockerfile
│       └── k8s/
│           └── cci-job.yaml
├── docs/
│   └── superpowers/
│       └── specs/
│           └── 2026-05-27-codearts-devops-skills-design.md  # 本文件
├── config/
│   └── example-config.yaml       # 配置示例
└── README.md
```

### 8.3 参考链接

- [华为云 CCE 产品介绍](https://support.huaweicloud.com/productdesc-cce/cce_productdesc_0001.html)
- [华为云 CCI 产品介绍](https://support.huaweicloud.com/productdesc-cci2/cci_03_1001.html)
- [华为云 CodeArts 产品介绍](https://support.huaweicloud.com/productdesc-devcloud/devcloud_pdtd_00001.html)
- [华为云 CodeArts 码道](https://support.huaweicloud.com/productdesc-codeartssnap/codeartsdoer_pd_0001.html)

---

**文档结束**

---

## 评审记录

| 评审人 | 日期 | 意见 | 状态 |
|--------|------|------|------|
| | | | |
| | | | |
| | | | |
