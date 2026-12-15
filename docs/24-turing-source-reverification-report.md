# 第 24 阶段：turing-base-admin 上传源码复核报告

> 状态：源码审计完成；代码迁入尚未完成。本文仅记录本次实际上传 ZIP 可验证的事实。所有结论均为工程审计，不代表医疗合规认证或生产安全验收。

## 1. 本次输入基线

- 输入文件：用户本轮上传的 `turing-base-admin-main-ed78a6aeca5d1fb181b8ddfede977b1741370248(1).zip`
- ZIP 大小：10,315,013 bytes
- ZIP 条目：4,941（包含目录项）
- 文件数：3,488
- 解压文件总大小：23,860,926 bytes
- 根目录快照标识：`ed78a6aeca5d1fb181b8ddfede977b1741370248`
- ZIP 不包含 Git 元数据；不能据此恢复上游分支、提交历史或 remote。
- 与上一轮统计的文件数一致；本轮 ZIP 条目数增加主要来自目录项，不能误判为新增 1,453 个源文件。

## 2. 目录核验

| 范围 | 文件数 | 解压大小 | OpenDoctor 处理 |
| --- | ---: | ---: | --- |
| `turing-tenant-admin/` | 1,907 | 16,939,383 bytes | 选为派生主体 |
| `turing-single-admin/` | 1,558 | 6,741,708 bytes | 不迁入 |
| `wiki/` | 14 | 127,620 bytes | 按通用/标准项目矩阵筛选改写 |
| `.qoder/skills/` | 5 | — | 选取并改写适用流程 |
| 根 `AGENTS.md`、`README.md`、`lefthook.yml`、`.gitignore` | 4 | — | 改写后采用 |

**重要：**本次审计确认压缩包包含完整的多租户工程源文件，但当前尚未将 1,907 个多租户工程文件写入 OpenDoctor 仓库。不能将“已审计”表述为“已迁移”。

## 3. 已核实的技术基线

### 3.1 前端

- Vben Admin 5.7 monorepo，pnpm + turbo。
- 业务主应用：`frontend/apps/base-web`。
- Vue 3 + TypeScript + Ant Design Vue。
- UI 定制层：`frontend/packages/@base/ui-kit`、`frontend/packages/@base/theme`、`apps/base-web/src/adapter`。
- 业务页面使用 Ant Design Vue、UI Kit 页面模板和 vxe-table；禁止直接修改 Vben 核心基线包，定制经 `@base` 与 adapter 承载。
- 根 AGENTS 对页面白底内容区、无页面标题、控件等宽、Modal 分档、表单网格和业务视图禁止引用部分 Vben/shadcn 风格组件作了明确约束。

### 3.2 后端

- RuoYi-Vue-Plus 5.6.2、Java 17、Spring Boot 3.5。
- 多模块结构包含 `ruoyi-admin`、`ruoyi-common`、`ruoyi-modules`、`ruoyi-extend`。
- 业务开发范式为 Sa-Token 权限、BO/VO、BaseMapperPlus，领域实体按框架约定继承 TenantEntity。
- 包含 Flowable 流程模块、SnailJob 扩展、OSS、Redis/Redisson、动态数据源及 MyBatis-Plus 数据权限能力。
- 实际依赖和构建是否成功仍需在迁移后的仓库执行 Maven 与前端构建验证。

## 4. 多租户实现核验

本次直接检查到以下实现：

1. `tenant.enable` 配置项在上传版本的主配置中为开启状态。
2. `TenantConfig` 在启用条件满足时装配 MyBatis-Plus `TenantLineInnerInterceptor`。
3. 租户拦截器在 `MybatisPlusConfig` 中被放置在其他 MyBatis-Plus 内部拦截器之前。
4. 租户配置还对 Redisson key namespace、Spring Cache 与 Sa-Token DAO 提供租户化实现。
5. 系统域存在租户与租户套餐相关控制器、实体、服务和数据表。
6. 项目级登录上下文、租户成员归属、切换租户授权和异步任务上下文仍需逐链路测试；不能仅凭 SQL 拦截器存在就认定整个系统已实现安全隔离。

### 4.1 当前租户排除表清单

上传版本的配置排除表包括：

- `sys_menu`
- `sys_tenant`
- `sys_tenant_package`
- `sys_role_dept`
- `sys_role_menu`
- `sys_user_post`
- `sys_user_role`
- `sys_client`
- `sys_oss_config`

这些排除项是上游框架事实，不是 OpenDoctor 最终白名单。迁移后必须按数据归属重新分类：平台控制面全局数据、机构级数据、用户身份关联数据、机构共享字典，以及需要独立存储的数据。医疗核心业务表不得因为沿用上游排除配置而失去租户约束。

### 4.2 OpenDoctor 必须补足的隔离面

- 机构租户与平台运营主体分离；平台技术运维角色默认不可读取病历、处方、问诊内容。
- 机构成员关系由服务端校验；客户端提交 tenantId 不能成为授权依据。
- 患者跨机构就诊关系必须显式授权和留痕，不能把“同一患者”当作跨租户自由访问理由。
- 文件对象存储路径、预签名 URL、缓存键、消息主题、任务队列、导出文件、全文检索、审计日志、WebSocket/SSE 订阅均纳入租户隔离。
- MyBatis-Plus 自动注入之外，补充数据库约束、对象级授权和原生 SQL/XML/批处理绕过检查。
- V1 默认优先机构独立部署/独立数据资源；共享数据库模式必须经额外威胁建模和跨租户负向测试批准。

## 5. 本次发现的生产安全阻断项

上传工程包含开发/示例性质配置，不能原样进入医疗生产环境：

1. 主配置中存在示例 JWT 秘钥与 API 加解密密钥配置；迁移必须全部替换为运行时 Secret 注入，历史样例密钥视为公开，不得复用。
2. 生产配置文件中仍存在示例数据库、Redis 和 SnailJob 连接凭据/令牌配置；全部改为 Secret 管理，禁止提交真实凭据。
3. Actuator 配置存在较宽的端点暴露与健康详情可见设置；生产需最小化暴露、鉴权并限制网络可达范围。
4. API 文档与调试端点需按环境关闭或实施强鉴权，不能面向公网默认开放。
5. 数据库初始化脚本和 README 包含默认演示账号信息；生产基础库不得创建可被外部直接利用的通用默认口令。
6. 上传版本含有个人/组织演示数据及演示账号内容；禁止导入真实医疗生产环境。迁移时需对 SQL 做内容扫描与脱敏/删除。
7. Flowable schema 自动更新、数据库 DDL 执行权限和生产迁移策略需要单独审查；生产不应由应用启动时以高权限自动修改数据库结构。
8. CORS、WebSocket Origin、文件下载授权、对象存储访问策略和日志脱敏仍需独立专项核验；当前只列为待验证项，不视为已通过。
9. 多租户 Redis 前缀不等于 Redis ACL 或物理隔离；敏感医疗数据缓存应按部署隔离策略设计。

本报告不复述任何密钥、口令或令牌原文。

## 6. 迁移范围与排除规则

### 必须纳入

- `turing-tenant-admin/backend/`
- `turing-tenant-admin/frontend/`
- 对应 LICENSE/第三方许可证/NOTICE 与版权声明
- 根 AGENTS、项目 AGENTS、README 的 OpenDoctor 化改写版本
- 通用 Wiki 中与前后端工程、UI Kit、构建、开发范式相关的内容，经医疗场景改写后纳入
- `new-feature`、`start-acceptance` 等适用 Skill 的改写版
- Playwright 无头浏览器测试配置和跨租户负向测试

### 不得纳入

- `turing-single-admin/` 全目录
- 上游标准项目专用的双项目同步规则、单/多租户对照材料、派生项目流程和演示数据规范原文
- 上游默认账号、默认口令、示例密钥、个人演示数据、生产连接凭据
- 未经审查的外部监控管理入口和公网调试端点默认配置

### 许可证

保留各上游模块原有 LICENSE、版权头、NOTICE 与依赖许可证信息；不得因派生项目而删除或伪造授权声明。正式发布前需要生成依赖许可证清单。

## 7. 迁移执行门禁

| 门禁 | 通过条件 | 当前状态 |
| --- | --- | --- |
| 源码输入核验 | ZIP 可读、目录和文件数已记录 | 已通过 |
| 上游工程审计 | 技术栈、租户实现、风险配置已记录 | 已通过（初审） |
| 源码写入 OpenDoctor 分支 | 多租户工程与选定资产实际提交并核验 | 未完成 |
| 安全清理 | 密钥、演示数据、默认凭据、高风险配置已处理 | 未完成 |
| 工程构建 | pnpm install/lint/typecheck/build 与 Maven tests/package 通过 | 未运行 |
| 租户专项测试 | Tenant-A/B API、数据、文件、缓存、任务、事件隔离通过 | 未运行 |
| 浏览器验收 | Playwright Chromium 核心业务 E2E 通过 | 未运行 |
| 医疗业务评审 | 医疗、病案、药事、隐私、安全与机构评审留痕 | 未完成 |

## 8. 下一步执行顺序

1. 将多租户工程以独立提交批次导入 `feature/turing-multitenant-fork`，保留许可文件。
2. 改写根规则、项目规则、Wiki、Skills 和 README，删除双项目语义。
3. 对所有配置与 SQL 执行 secret/default-account/demo-data 扫描；先清理再运行。
4. 建立机构、机构成员、患者授权关系与平台运营隔离模型。
5. 补齐 SQL/XML、文件、缓存、消息、任务、导出与实时事件的租户隔离。
6. 建立 CI 与 Playwright 无头浏览器测试，执行跨租户拒绝访问专项。
7. 全部门禁通过后创建 PR，提交医疗与安全评审；未经评审不得宣称可直接用于真实诊疗生产。

## 9. 结论

本次上传包确认包含可供派生的完整多租户工程和生产规范资产。其前端 UI Kit 与后端租户框架可作为 OpenDoctor 的工程起点，但上游默认配置并非医疗生产安全基线。当前阶段完成了源码复核与风险识别；源码导入、医疗化改造、构建和自动化验收仍是后续工作，不能提前标记完成。
