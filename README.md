# OpenDoctor

**开放、公益、安全、合规的互联网医疗基础设施**

OpenDoctor 是一个面向中国医疗服务场景建设的开源公益软件项目，致力于通过软件、人工智能与互联网技术，降低医疗服务获取门槛，帮助医疗机构以更低的信息化成本开展合规的数字化医疗服务，帮助医生更高效地服务患者，尤其关注医疗资源不足和经济困难人群。

## 公益使命

- 医疗机构：免费使用 OpenDoctor 开源软件。
- 医务人员：在合作医疗机构授权和管理下免费使用平台工作能力。
- 患者：平台不向患者收取软件使用费或在线问诊平台服务费。
- 社区：鼓励医院、医生、开发者、公益组织共同参与建设和改进。

> 免费承诺针对 OpenDoctor 软件及平台服务本身，不代表医疗机构依法开展诊疗所产生的医疗费用、药品费用、检查费用或第三方基础设施费用当然免费。项目不得以公益名义误导患者或规避医疗服务收费、价格公示及医保管理要求。

## 合规边界

OpenDoctor 是软件系统和技术协作平台，不是医疗机构，不持有医疗机构执业许可，也不以软件平台身份独立开展诊疗。实际互联网诊疗服务必须由依法设立并具备相应资质的医疗机构组织实施，由符合条件的医务人员在执业范围内完成。各部署机构应完成属地审批、备案、接入、人员资质审核和监管要求。

AI 功能定位为医疗辅助与管理辅助，不替代医师诊断、处方、知情同意和临床决策。

## V1.0 建设目标

1. 建立清晰的产品边界、法规标准矩阵和风险控制体系。
2. 建立多医疗机构隔离的患者端、医生工作站和机构管理能力。
3. 支持合规互联网诊疗业务所需的身份核验、医师资质管理、问诊记录、电子病历、处方流程、随访、投诉与质量管理。
4. 建立隐私保护、数据安全、审计追踪、备份恢复和安全运维能力。
5. 建立 AI 辅助能力的安全边界、人工复核和全程留痕机制。
6. 支持开源部署、机构自治、标准化接口和可持续社区协作。

## 文档导航

- [项目章程与产品原则](docs/00-project-charter.md)
- [法规与标准合规框架](docs/01-compliance-framework.md)
- [V1.0 产品范围与业务边界](docs/02-v1-scope.md)

## 开发原则

- 先法规与业务边界，后功能实现。
- 先医疗安全闭环，后规模化接入。
- 先定义数据责任和权限，后建设数据共享。
- 任何 AI 输出进入医疗记录或影响诊疗流程前，必须明确责任人、复核方式和审计记录。
- 每个需求必须有验收标准、风险等级和可追溯的需求编号。
- 不以“功能已开发”替代“临床流程已验证”和“合规条件已满足”。

## 重要声明

本文档是项目产品与工程设计基线，不构成法律意见、医疗建议或监管批准。法规适用性、医疗服务准入、信息系统定级备案、数据处理角色及具体业务流程，必须由部署机构结合所在地监管要求进行法律、合规、医疗质量和信息安全审查。

## V1.0 设计文档

- [项目章程与产品原则](docs/00-project-charter.md)
- [法规与标准合规框架](docs/01-compliance-framework.md)
- [V1.0 产品范围与业务边界](docs/02-v1-scope.md)
- [医疗业务领域模型](docs/03-domain-model.md)
- [总体技术架构](docs/04-system-architecture.md)
- [API 与系统集成标准](docs/05-api-and-integration-standards.md)
- [国家卫生健康标准依据与落地基线](docs/06-national-health-standards-baseline.md)
- [OpenDoctor 总体规划与总体设计](docs/07-overall-project-blueprint.md)
- [国家标准适用性与条款追踪矩阵](docs/08-standard-traceability-matrix.md)
- [医疗核心数据标准化与数据字典设计规范](docs/09-medical-data-dictionary.md)
- [医疗核心数据库设计规范](docs/10-database-physical-design.md)
- [身份认证与医疗权限控制体系](docs/11-identity-access-control.md)
- [隐私保护与医疗数据安全体系](docs/12-privacy-and-medical-data-security.md)
- [医疗质量管理与医疗安全事件体系](docs/13-medical-quality-and-safety-management.md)
- [医疗核心业务流程与状态机规范](docs/14-core-medical-workflows-and-state-machines.md)
- [患者端产品功能与交互规范](docs/15-patient-portal-product-and-interaction-spec.md)
- [医生工作站产品与交互规范](docs/16-clinician-workstation-product-and-interaction-spec.md)
- [医疗机构管理后台产品与交互规范](docs/17-medical-institution-admin-product-and-interaction-spec.md)


- [25. 源码迁入自动化工具与安全预处理](docs/25-turing-source-import-automation-and-security-preflight.md) — 提供受控源码导入脚本、文件过滤、凭据预处理、配置安全收敛和迁移验收状态。
- [24. turing-base-admin 上传源码复核报告](docs/24-turing-source-reverification-report.md) — 本轮 ZIP 目录核验、多租户实现复核、生产安全阻断项和源码迁移门禁。


以上文档均为设计基线草案，须经过医疗、法规合规、信息安全和试点机构评审后，才能作为生产实施依据。

## 文档目录

- [18. 平台运营管理后台产品与交互规范](docs/18-platform-operations-console-product-and-interaction-spec.md) — 平台控制面、机构接入、租户治理、发布运维、安全审计与公益运营。
- [19. 平台技术架构与部署实施规范](docs/19-platform-technical-architecture-and-deployment-spec.md) — 三平面架构、模块边界、机构独立部署、网络与数据安全、CI/CD、灾备和实施路线。
- [20. 图灵生产规范接入与多租户工程基线](docs/20-turing-production-standard-adoption-and-multitenant-engineering-baseline.md) — 采用 turing-base-admin 多租户工程、前后端与 UI Kit 规范，定义医疗机构租户模型、数据隔离、权限和 Agent 规则。
- [21. 图灵标准工程源码审计与 OpenDoctor 采用矩阵](docs/21-turing-base-admin-source-audit-and-adoption-matrix.md) — 基于用户上传源码核验多租户实现、UI Kit、Agent 规则与迁移风险。
- [22. 工程派生实施清单与迁移门禁](docs/22-engineering-fork-and-migration-gates.md) — 明确源码迁入范围、UI Kit 执行规则、多租户全链路隔离、迁移顺序与验收证据。
- [23. 无头浏览器自动验收与 E2E 测试方案](docs/23-headless-browser-acceptance-and-e2e-test-plan.md) — 用户已选择 AI 自动化验收，定义浏览器测试、跨租户负向测试和 CI 门禁。
