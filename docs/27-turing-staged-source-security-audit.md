# 第 27 阶段：Turing 暂存源码包静态安全审查

**状态：包级静态检查已完成；发现配置整改项；源码迁移仍未执行。**  
本报告只记录对当前暂存 ZIP 的静态检查结果，不构成完整 SAST、依赖漏洞扫描、密钥扫描或医疗合规认证。

## 1. 审查对象与文件清单

审查对象：`opendoctor-turing-tenant-source-stage.zip`

- SHA-256：`390c5bbb757620d3b5d9ae14ef627d477484d3ffd80f04e7468e32d20b1acef1`
- ZIP 文件条目：1,924（含 manifest）
- ZIP 解压总字节：16,827,424
- 源文件：1,923 个，16,351,713 bytes
- dotenv：2 个，409 bytes，导入时跳过
- 预计导入文件：1,921 个，16,351,304 bytes

源文件根目录分布（不含 manifest）：

| 目录 | 文件数 |
|---|---:|
| backend | 751 |
| frontend | 1,149 |
| wiki | 14 |
| .qoder | 5 |
| upstream | 4 |
| **合计** | **1,923** |

类型分布以 Java（600）、TypeScript（512）、Vue（409）为主。包中没有 `turing-single-admin`、SQL 文件、符号链接或明显私钥文件名；这只是文件名和 ZIP 元数据层面的检查，不代表文件内容无风险。

## 2. 配置凭据发现

原始暂存 ZIP 发现 6 处活动的静态凭据赋值：开发和生产配置中 4 处 `access-key-secret`，Docker Compose 中 2 处数据库/对象存储根密码。本报告不展示任何配置值。已在第 28 阶段安全整改版 ZIP 中全部替换为必需环境变量，并重新生成 manifest；整改版轻量扫描为 0 项活动配置字面量凭据。

处置要求：

1. 不得将这些字面量带入 OpenDoctor；
2. 由部署负责人为 4 处对象存储密钥分别定义独立环境变量；Docker Compose 中数据库和对象存储根密码必须移除默认值并改为强制环境变量，避免多个存储账号错误共用同一变量；
3. 修改后重新生成 SHA-256 manifest；
4. 重新运行导入器 dry-run 和配置凭据门禁；
5. 迁入后再运行仓库级 Secret Scanning / gitleaks，并审查 Git 历史是否有泄漏。

导入器现已加入配置门禁：扫描 YAML、Properties、CONF 中活动的 password、secret、access-key、token、private-key 等赋值。环境变量占位符、空值和 ENC(...) 值可通过；发现活动字面量时仅输出文件路径、行号和配置键名，不输出值，并拒绝导入。

注意：该门禁是保守的轻量检查，不是完整 YAML 解析器，也不能替代专业秘密扫描工具。

## 3. WebSocket 来源策略

后端 WebSocket 配置在允许来源为空时，代码路径会回退到通配来源 `*`。即使当前 YAML 配置使用环境变量占位符，这个代码级 fallback 仍然存在。

整改要求：

- 生产环境禁止默认回退为 `*`；
- 缺少 `OPENDOCTOR_ALLOWED_ORIGINS` 时生产启动失败（fail closed）；
- 开发环境如确需宽松来源，必须通过显式 profile 开启；
- 增加配置测试：生产配置缺失、空字符串、通配符均应失败；仅允许明确列出的 HTTPS 来源；
- WebSocket 鉴权和机构租户上下文必须与 HTTP 请求一致，不能仅依赖 Origin 校验。

## 4. 已观察到的正向配置

当前暂存包主配置中已观察到：

- Actuator endpoint include 收敛到 health/info；
- health details 不向未授权调用者公开；
- Flowable 数据库 schema 自动更新配置为关闭；
- API 来源配置采用环境变量占位符。

这些仅表示静态配置文件的当前内容，不代表部署运行时已正确设置，也不代表所有管理端点和反向代理已安全配置。

## 5. 轻量扫描结果与边界

- 未发现明显 PEM 私钥块、常见 AWS Access Key ID 或 GitHub token 格式；
- 通用 password 字段模式命中 10 个文件，进一步检查后属于字段定义、演示加密类、输入控件或本地化文案等，不应直接当成凭据泄漏；
- 两个 dotenv 文件虽未发现明确凭据，仍按策略排除；
- 本环境没有 gitleaks / trufflehog 可执行文件，未完成专业秘密扫描；
- 未运行 SCA、SAST、容器镜像扫描或运行时渗透测试。

## 6. 导入器 CI

- run #19：成功，13 个迁移工具单元测试全部通过。
- run #18：失败，原因是配置扫描器正则及测试样例问题；后续修复已由 run #19 覆盖验证。
- 导入器当前会在静态配置凭据门禁失败时拒绝整个 ZIP，不会自动改写配置文件。

## 7. 远程导入辅助工作流\n\n已新增 `.github/workflows/import-turing-source.yml`，支持通过 GitHub 附件 URL + 预期 SHA-256 下载、校验、dry-run、导入、运行迁移测试并提交到目标分支。该工作流目前只在功能分支；GitHub 的手动触发工作流必须先存在于默认分支，因此当前尚不可从 Actions 页面直接触发。按既定分支策略，不会为了启用它而擅自合并到 main。\n\n## 8. 当前门禁状态

| 门禁 | 状态 |
|---|---|
| ZIP 哈希、条目数、大小 | 已核验 |
| manifest 与源文件清单 | 已核验 |
| dotenv 排除 | 已实现并通过测试 |
| 静态配置凭据门禁 | 已实现并通过测试 |
| 原始暂存包凭据问题 | 已在第 28 阶段整改版 ZIP 中处理；新包待实际导入 |
| WebSocket 通配来源 fallback 整改 | 已在第 28 阶段整改版 ZIP 中移除；迁入后仍需测试 |
| 源码迁入 OpenDoctor | **未完成** |
| gitleaks / Secret Scanning | 未执行 |
| Java / Maven、Node / pnpm 构建 | 未执行 |
| Playwright Chromium headless | 未执行 |
| 医疗租户隔离负向测试 | 未执行 |

## 9. 下一步执行顺序

1. 在源代码包中将两处静态对象存储密钥改为各自独立的环境变量占位符，并重新生成 manifest。
2. 修改 WebSocket 生产配置为 fail-closed，补齐单元测试。
3. 对修改后的 ZIP 重新计算 SHA-256，执行导入器 dry-run。
4. 在 `feature/turing-multitenant-fork` 实际导入；禁止覆盖现有文件。
5. 迁入后运行全仓库 Secret Scanning、依赖扫描、Maven 和 pnpm 检查。
6. 通过构建后才进入无头浏览器验收和多机构租户隔离测试。

**安全边界：配置检查通过不等于系统安全验收通过；构建通过不等于互联网诊疗资质或医疗监管合规通过。**
