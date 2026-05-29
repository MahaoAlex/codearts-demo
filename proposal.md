# Proposal

## Introduction

我打算实现一个或者多个Skill，将华为云的多个服务串联起来，涉及到的服务有：

- 华为云的容器服务CCE
  - 服务说明：https://support.huaweicloud.com/productdesc-cce/cce_productdesc_0001.html?utm_source=cce_Growth_map&utm_medium=display&utm_campaign=help_center&utm_content=Growth_map
- 华为云的容器服务CCI
  - 服务说明：https://support.huaweicloud.com/productdesc-cci2/cci_03_1001.html
- 华为云的软件开发生产线CodeArts服务
  - 服务说明：https://support.huaweicloud.com/productdesc-devcloud/devcloud_pdtd_00001.html
- 华为云CodeArts 码道
  - 服务说明：https://support.huaweicloud.com/productdesc-codeartssnap/codeartsdoer_pd_0001.html

我希望设计的工作流程如下：

1. 在华为云CodeArts码道中创建一个工程，在该工程中通过Vibe Coding的方式实现一个基础功能。码道CodeArts是华为云打造的智能编码产品，深度融合IDE、自主开发模式与代码大模型能力，支持项目级代码生成、代码续写、研发知识问答、单元测试用例生成等核心功能，可高效提升开发者研发效率，带来优质的智能化编码体验。
2. 这个功能的输入信息，来自于华为云软件开发生产线CodeArts服务。此处应用到Skill #1 的功能，码道CodeArts加载该Skill后可以从软件开发生产线CodeArts服务，获取到软件开发生产线CodeArts服务对应的CodeArts Req需求管理能力，获取需求描述
3. 基于获取到的需求描述，实现对应的需求功能。在需求功能本地测试完备后，使用Skill #2 推送到CodeArts Repo，创建一个关联的代码仓
4. 基于该代码仓库，使用Skill #3 搭建一个CodeArts Pipeline的流水线，将Vibe Coding的代码编译构建后，打包成容器镜像，并发布到CCE服务 和 CCI服务。
5. CodeArts Pipeline的流水线中，可以实现对构建软件包的编译测试、漏洞扫描、安全扫描、代码质量检查等功能、部署等动作。
6. 部署到CCE的可以是一个Web服务，部署到CCI的可以是一个压测的客户端。同时拉起后，可以出发一次在VPC范围内的压测，然后可以在CCE界面查看到详细的监控数据。

当前项目需要实现的是：

1. 输出一份需求涉及到文档，方便我录入到软件开发生产线CodeArts的需求管理系统中，作为后续码道CodeArts Vibe Coding的输入
2. 实现上面提及到的Skills的功能。
