# 图灵标准工程源码审计与 OpenDoctor 采用矩阵

> 编号：OD-ENG-021  
> 版本：0.1.0  
> 状态：Draft / 源码审计记录  
> 审计日期：2026-12-15  
> 上游仓库：`turing-base-admin`（Codeup）  
> 上游快照：压缩包文件名对应提交 `ed78a6aeca5d1fb181b8ddfede977b1741370248`  
> 本文基于用户上传的源码 ZIP 实际检查，不代表已将整个上游代码仓库复制到 OpenDoctor。

---

## 1. 源码包核验结果

| 项目 | 结果 |
|---|---:|
| ZIP 内条目 | 4,941 |
| 文件数 | 3,488 |
| 解压后文件体积 | 约 22.76 MB |
| 多租户工程文件 | 1,907 |
| 单租户工程文件 | 1,558 |
| 通用 Wiki | 14 |
| Qoder Skill 文件及脚本 | 5 |
| 根级工程规则 | `AGENTS.md`、`lefthook.yml`、`README.md` |

压缩包包含完整的前后端源码、工程规则、UI Kit、主题、Wiki、Skill、SQL、配置与许可证文件。压缩包没有提供可直接沿用的 Git 历史目录；上游基线按压缩包名称中的提交标识登记，后续仍应以 Codeup 远端 commit 核验为准。

## 2. 工程选择结论

**OpenDoctor 采用 `turing-tenant-admin` 作为唯一管理后台与后端基础工程派生源。**

不复制 `turing-single-admin`，避免同时维护两套后台框架。上游派生指南明确要求只复制所选项目的 backend/frontend，另一项目不带；根级文档、Wiki、Skills 作为改写底稿，而不是原样复制。

### 2.1 上游多租户技术栈（源码与项目文档确认）

| 层 | 上游实现 |
|---|---|
| 后端框架 | RuoYi-Vue-Plus 5.6.2 |
| Java | Java 17 |
| Spring Boot | 3.5 |
| 认证 | Sa-Token |
| ORM | MyBatis-Plus |
| 数据库 | MySQL（文档基线），并有多数据源扩展 |
| 缓存 | Redis / Redisson |
| 前端 | Vben Admin 5.7.0 monorepo |
| 前端语言 | Vue 3 + TypeScript |
| 包管理 | pnpm 10.33.4 |
| Node | `^22.18.0 || ^24.0.0` |
| 构建 | Turbo |
| UI 应用 | `frontend/apps/base-web` |
| UI Kit | `frontend/packages/@base/ui-kit` |
| 主题 | `frontend/packages/@base/theme` |
| 主表格 | vxe-table（经 Vben 插件适配） |
| 业务控件视觉体系 | Ant Design Vue |
| 工作流 | Flowable |
| 定时任务 | SnailJob |

版本和运行命令应以选定源码内的 `pom.xml`、`package.json`、lockfile、配置文件为准。不得将单租户项目 Spring Boot 4 世代依赖混入多租户工程。

### 2.2 上游后端模块结构

已确认多租户后端包含：
- `ruoyi-admin`
- `ruoyi-common`，其下含 core、tenant、mybatis、satoken、log、oss、encrypt 等基础模块
- `ruoyi-modules/ruoyi-system`
- `ruoyi-modules/ruoyi-generator`
- `ruoyi-modules/ruoyi-job`
- `ruoyi-modules/ruoyi-demo`
- `ruoyi-modules/ruoyi-flowable`
- `ruoyi-modules/ruoyi-business`
- `ruoyi-extend/ruoyi-monitor-admin`
- `ruoyi-extend/ruoyi-snailjob-server`

OpenDoctor 派生时保留必要的框架模块和构建接线；采购审批、通用 Demo 等业务模块须经过清理或替换，不可直接作为医疗业务模块使用。医疗领域模块应按上游模块范式新增，并由医疗领域模型和 API 契约约束。

## 3. 多租户机制源码审计

### 3.1 已确认的框架实现

上游不只是登录页携带租户号，源码中存在完整的多租户基础模块：
- `ruoyi-common-tenant`：租户框架模块。
- `TenantConfig`：配置 MyBatis-Plus 租户拦截器。
- `PlusTenantLineHandler`：租户行处理器。
- `TenantEntity`：租户业务实体基类。
- `TenantHelper`：租户开关、上下文及动态租户辅助能力。
- `TenantKeyPrefixHandler`、`TenantSpringCacheManager`：租户缓存键/缓存管理相关能力。
- `LoginUser`：登录用户上下文包含 tenantId。
- `SysLoginService`、`AuthController`：登录时校验租户，并支持租户号登录流程。
- `SysTenantController`、`SysTenantServiceImpl`：租户管理能力。
- `application.yml`：存在 `tenant.enable: true` 和租户排除表配置。
- 业务实体示例（如采购申请、Demo 实体）继承 `TenantEntity`。

### 3.2 租户插件配置边界

上游配置已启用租户拦截器，且存在显式排除表清单。排除清单包括系统全局菜单、租户主表、租户套餐、部分用户角色关系和客户端/对象存储配置表等。

**OpenDoctor 不得直接照搬排除清单。** 每张表必须根据数据归属分类：
1. 平台全局元数据；
2. 医疗机构租户元数据；
3. 机构医疗业务数据；
4. 患者跨机构身份映射；
5. 监管/审计/平台运维数据。

医疗业务表必须明确租户归属和隔离方式。租户插件只能作为 ORM 查询的一层防护，不代表所有 SQL、动态表、文件、缓存、消息、搜索、导出、异步任务和跨库访问都自动安全。

### 3.3 上游机制不能直接等同于医疗隔离

上游实现面向通用 SaaS 多租户。OpenDoctor 必须额外验证：
- 所有 Mapper / XML SQL 是否经过租户拦截。
- Join、子查询、Union、批量更新/删除、原生 SQL 是否正确注入租户条件。
- 被排除表是否存在间接患者或医疗信息。
- 动态租户切换和超级管理员上下文是否可能绕过机构范围。
- 缓存、对象存储、文件下载、消息、定时任务、Flowable、导出与报表是否串租户。
- 机构暂停、迁移、备份恢复和数据退出流程是否保留医疗记录保存义务。

生产上线前必须由安全工程与医疗信息管理人员完成专项审查和负向测试。

## 4. 前端 UI Kit 与强制设计规范

### 4.1 工程目录

多租户前端是 Vben Admin 5.7 monorepo：
- 主业务应用：`frontend/apps/base-web`
- 主题：`frontend/packages/@base/theme`
- UI Kit：`frontend/packages/@base/ui-kit`
- 组件适配：`apps/base-web/src/adapter/`
- UI 规范权威文本：`frontend/docs/UI规范.md`
- 另有根 `wiki/通用/UI规范.md` 与之同源。

### 4.2 已核验 UI 规则

1. 浅色模式内容区统一为白底圆角卡片，业务区块使用实底白色与细边框；禁止半透明玻璃卡片。
2. 业务页面不渲染页面级标题；页面身份由菜单和顶部导航表达，页面操作放统一 action bar。
3. 表单控件统一 100% 宽度，textarea 除外；查询表单采用统一网格模板。
4. 简单编辑/详情使用 Ant Design Modal，并按字段数量归档 sm/md/lg；快捷审批使用 Drawer。
5. 大字段数、需要 URL 可访问或复杂数据联动的内容才使用独立详情页。
6. 表单网格使用 `base-form-grid-1/2/3/4` 和 `base-col-span-full`，不得随意手写列数。
7. 业务页面使用 Ant Design Vue + `@base/ui-kit` 模板 + vxe-table；Vben shadcn 风格控件只允许在框架核心页面和布局中使用。
8. 主数据表格使用 vxe-table；少量关联勾选/监控明细可使用 Ant Design Table。
9. 菜单图标通过 iconMap 映射，新增图标需登记并保持菜单与前端一致。
10. 共享组件、主题令牌和适配器不得直接修改 Vben 核心基线，应在 `@base/ui-kit`、`@base/theme` 和 adapter 扩展。

### 4.3 医疗业务扩展要求

- 管理端默认中文。
- 医疗业务页面必须显示当前机构上下文。
- 医生工作站的患者身份、机构身份、执业资质和关键临床操作必须明确呈现。
- 高风险操作必须有确认、权限校验、审计和可追溯状态。
- 医疗状态不能只用颜色区分。
- 患者端、医生端可以拥有场景专用组件，但必须遵循统一设计令牌、可访问性和质量门禁。

## 5. 上游 Agent 规则与 Skills

### 5.1 根级 AGENTS 规则结构

已检查上游根 `AGENTS.md`，规则覆盖：
- 仓库结构和项目定位；
- 前端定制铁律；
- UI 规范；
- 派生项目流程；
- 业务功能开发流程；
- 菜单图标规范；
- 演示数据规范；
- 验收与自动化；
- AI 同步规则；
- 文档分层；
- 提交约定和开发环境。

OpenDoctor 已建立自己的根级 `AGENTS.md`，按医疗场景重新定义这些约束；不得原样照搬上游的双项目同步规则、企业演示人设、默认账号或本机绝对路径。

### 5.2 上游 Skills

压缩包包含：
- `.qoder/skills/fork-project/SKILL.md`
- `.qoder/skills/new-feature/SKILL.md`
- `.qoder/skills/start-acceptance/SKILL.md`
- `.qoder/skills/sync-check/SKILL.md`
- `.qoder/skills/sync-check/scripts/drift-check.sh`

OpenDoctor 采用其中可复用的开发、验收、项目派生和漂移检查流程，但须改写医疗安全检查、租户隔离测试、真实患者数据禁用规则和医疗业务验收边界。OpenDoctor 是独立派生项目，不承担上游单租户/多租户双项目同步义务。

## 6. 必须阻断迁移的安全事项

在压缩包中发现以下配置或演示约定，**不得直接进入 OpenDoctor 生产环境**：

1. 配置文件中存在示例性质的 JWT 秘钥和 API 加解密密钥材料。迁移时必须改为环境注入/密钥管理服务，生成独立强随机密钥，禁止提交真实私钥。
2. 上游演示账号使用统一弱初始密码，文档和种子 SQL 中含演示账号。OpenDoctor 不得复制默认密码、密码哈希或演示账号进入生产。
3. `application.yml` 中存在宽泛 Actuator 暴露、健康详情显示、WebSocket 通配来源等配置；生产环境必须按网络边界、认证、来源白名单和最小暴露重新配置。
4. Flowable 自动建表/更新配置必须在受控迁移流程中评估，不能未经验证在生产启动时自动修改医疗数据库结构。
5. API 加解密示例配置不能代替 TLS、密钥轮换、访问控制和数据加密方案。
6. 上游演示数据包含企业人设和个人联系方式，不得迁入医疗生产数据。
7. 上游基础库/全量库 SQL 的演示数据约定需要改写为 OpenDoctor 的虚构医疗场景；不得使用真实患者数据作为测试种子。
8. 上游代码与其依赖的第三方许可证必须保留并逐项核验；派生时不能删除版权和许可证声明。

这些是源码审计发现的迁移风险，不代表已经完成渗透测试或生产安全认证。

## 7. OpenDoctor 文件级采用矩阵

| 上游资产 | OpenDoctor 处置 | 当前状态 |
|---|---|---|
| 多租户 backend | 作为后端派生主体，保留必要基础模块 | 待迁入 |
| 多租户 frontend | 作为管理端派生主体 | 待迁入 |
| `@base/ui-kit` | 受控迁入，保持组件与模板约束 | 规则已审计，源码待迁入 |
| `@base/theme` | 受控迁入，品牌变量医疗化 | 规则已审计，源码待迁入 |
| 根 `AGENTS.md` | 医疗化重写 | OpenDoctor 根规则已建立 |
| 多租户 `AGENTS.md` | 转为管理端项目规则 | 待建立 |
| 通用 Wiki | 保留有价值的工程内容并改写 | 已建立采用矩阵 |
| 标准项目 Wiki | 不原样迁移，转为 OpenDoctor 自己的工程流程 | 已建立采用矩阵 |
| `new-feature` Skill | 改写为医疗业务开发流程 | 已建立首版 |
| `start-acceptance` Skill | 改写为本地环境与验收流程 | 待建立 |
| `sync-check` Skill | 改写为上游差异审计工具 | 待建立 |
| `fork-project` Skill | 只保留可复用派生原则 | 不作为 OpenDoctor 日常开发入口 |
| 企业演示 SQL/账号 | 删除并重新设计虚构医疗演示数据 | 禁止直接迁入 |
| 上游密钥/本机配置 | 全部清理并改环境注入 | 禁止直接迁入 |
| LICENSE/NOTICE | 保留并审查 | 待迁入时核验 |

## 8. 实施决策

1. 后端与管理端只从 `turing-tenant-admin` 派生。
2. 多租户功能在工程基线中启用；生产租户类型为医疗机构，不把平台运营组织当作医疗服务机构。
3. 采用上游 UI Kit 和主题实现，不另造一套管理端组件库。
4. 清理采购、企业演示、Demo 和不适用的账号种子；保留经评审仍需要的通用工作流/基础能力。
5. 建立医疗机构租户生命周期、机构资质核验、人员资质、租户上下文和医疗数据隔离测试。
6. 平台控制面只管理租户元数据和软件服务；不默认获得患者病历读取权限。
7. 机构独立部署作为 V1 优先模式；共享数据库托管须经过专项评审后才能启用。
8. 上游源代码逐批迁入 OpenDoctor 时，每批保留来源、上游路径、commit、许可证和差异记录。

## 9. 当前完成状态

- [x] ZIP 可读取并完成文件数量、目录和关键配置盘点。
- [x] 确认唯一派生主体为 `turing-tenant-admin`。
- [x] 核验多租户框架关键类和租户登录路径。
- [x] 核验 Vben、UI Kit、主题和页面组件规范。
- [x] 核验根级 AGENTS、项目级 AGENTS、Wiki 和 Skills 结构。
- [x] 识别演示账号、密钥材料及生产配置风险。
- [ ] 将选定后端/前端完整源码迁入 OpenDoctor。
- [ ] 将 UI Kit、主题、Agent Skills 和工程规则完整迁入并医疗化。
- [ ] 完成医疗租户领域模块和数据库迁移。
- [ ] 完成租户隔离负向测试和 CI。
- [ ] 完成前后端构建与本地启动验收。

本审计记录仅证明完成源码阅读和迁移规划。所有未勾选项均不得宣称完成。
