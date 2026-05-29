# codearts-pipeline Skill

基于 CodeArts Repo 代码仓库，创建 CodeArts Pipeline 流水线，实现编译构建、安全扫描、部署到 CCE 和 CCI。

## Tools

- `create_pipeline`: 创建流水线（含编译构建、质量检查、镜像构建、部署 CCE、部署 CCI 五个阶段）
- `trigger_pipeline`: 触发流水线执行
- `get_pipeline_status`: 查询流水线执行状态
- `get_deployment_status`: 获取 CCE 和 CCI 部署状态

## 认证

本 Skill 读取 `~/.huawei/codearts-skills/credentials.json` 中的 hcloud CLI 凭证。
请预先执行 `hcloud auth login` 生成凭证文件。

## 使用示例

```bash
python tools/create_pipeline.py \\
  --repo-url https://codearts.cn-north-4.myhuaweicloud.com/demo/repo.git \\
  --project-name codearts-demo \\
  --cce-cluster my-cluster \\
  --cci-namespace my-ns

python tools/trigger_pipeline.py --project-name codearts-demo --pipeline-id pipeline-demo-001
```
