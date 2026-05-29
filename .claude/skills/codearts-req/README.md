# codearts-req Skill

从华为云 CodeArts 软件开发生产线获取需求列表，支持用户选择并返回完整需求描述。

## Tools

- `list_requirements`: 获取指定项目下的需求列表
- `get_requirement_detail`: 获取指定需求的完整描述

## 认证

本 Skill 读取 `~/.huawei/codearts-skills/credentials.json` 中的 hcloud CLI 凭证。
请预先执行 `hcloud auth login` 生成凭证文件。

## 使用示例

```bash
python tools/list_requirements.py --project-name codearts-demo
python tools/get_requirement_detail.py --project-name codearts-demo --issue-id 12345
```
