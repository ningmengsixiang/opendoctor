# 第 25 阶段：源码迁入自动化工具与安全预处理

**状态：迁移工具已提交；源码尚未写入仓库；本阶段未通过构建或医疗安全验收。**

## 1. 本轮源码包基线

本轮使用用户重新上传的 ZIP 文件，不沿用旧 ZIP 的文件清单。复核结果：

| 项目 | 文件数 |
|---|---:|
| `turing-tenant-admin/backend` | 753 |
| `turing-tenant-admin/frontend` | 1,151 |
| 租户工程级 `AGENTS.md` | 1 |
| `wiki/` | 14 |
| `.qoder/skills/` | 5 |
| 根级 `AGENTS.md`、`lefthook.yml`、`.gitignore` | 3 |
| **批准迁移候选** | **1,927** |

按迁移脚本过滤规则排除 4 个后端/前端文件（主要是 SQL 文件及生成/本地文件），预计暂存 **1,923 个文件，约 16.35 MB**。实际已生成迁移暂存包：1,923 个文件，原始暂存内容 16,351,713 bytes，压缩包 6,521,170 bytes（约 6.22 MiB）；另含 SHA-256 manifest。暂存包 SHA-256：`390c5bbb757620d3b5d9ae14ef627d477484d3ffd80f04e7468e32d20b1acef1`。

明确不迁入：
- `turing-single-admin/`；
- SQL 文件及初始化/演示数据（待单独做数据库结构与种子数据审查）；
- `.env*`、日志、备份、构建产物、依赖目录和本地 IDE 文件；
- 上游根 README（包含上游项目使用说明，不作为 OpenDoctor 项目说明）。

## 2. 自动化导入工具

新增脚本：

- `tools/migration/import_turing_tenant.py`
- `tools/migration/test_import_turing_tenant.py`（安全过滤与配置预处理单元测试）
- `.github/workflows/migration-tool-tests.yml`（变更触发的 Python 单元测试工作流）

脚本功能：
1. 只接受一个 ZIP 根目录，并仅选取多租户工程 backend/frontend、Wiki、Qoder Skills 和必要根级规范文件。
2. 不覆盖目标仓库已有文件；遇到路径冲突立即终止。
3. 排除单租户工程、SQL、环境文件、构建输出、依赖目录和本地文件。
4. 对常见 YAML 凭据字段做环境变量化，并记录每一处修改。
5. 对高风险默认项做安全收敛：Actuator 不再暴露全部端点、健康详情不公开、WebSocket 不使用通配来源、Flowable 不在启动时自动改表、API 加解密在项目密钥对配置前关闭、OpenAPI 文档默认关闭。
6. 成功暂存后生成 `docs/25-turing-source-import-manifest.sha256`，记录每个迁入文件的 SHA-256 和源路径。

本轮已按同一规则生成暂存包，累计执行 20 组配置安全预处理规则；只对 YAML、Properties 等部署配置文件执行凭据预处理，不改写 TypeScript/Vue 业务源码；已对三份关键前端业务源码做字节级比对，确认保持原样；部署配置凭据扫描通过。包级检查确认未包含 SQL 文件、PEM 私钥材料、未替换的 JWT 默认密钥或未替换的后端 privateKey 值。该检查不等同于全仓库 Secret Scanning。

在 OpenDoctor 仓库根目录运行：

```bash
python3 tools/migration/import_turing_tenant.py /path/to/turing-base-admin.zip --dry-run
```

检查预览、冲突、过滤项和凭据修改清单后，再执行：

```bash
python3 tools/migration/import_turing_tenant.py /path/to/turing-base-admin.zip --apply
git status --short
git diff --stat
git diff --check
```

请在 `feature/turing-multitenant-fork` 分支执行。检查无误后再提交和推送，不要直接合并 main。

## 3. 安全预处理边界

脚本是第一层机械化预处理，不是完整的秘密扫描器或合规认证。它不能证明仓库中不存在硬编码凭据、测试账号、个人信息、医疗数据或危险默认值。

迁入后仍必须完成：
- 全仓库 Secret Scanning / gitleaks 或同等级扫描；
- 检查所有 profile、部署 workflow、Docker、Helm、Nginx、任务服务和对象存储配置；
- 检查前端加密公钥与后端密钥配置是否匹配；在项目自有密钥管理和联调完成前，不得启用全局 API 加解密；
- 检查数据库 SQL，分离 DDL、基础字典、系统角色菜单、演示数据和个人信息；本阶段脚本不导入任何 SQL；
- 检查 Actuator、SpringDoc、WebSocket、SSE、Flowable、SnailJob、文件上传和日志中是否暴露敏感信息；
- 将所有凭据改为部署环境注入，并确保真实密钥不进入 Git。

## 4. 医疗多租户后续改造门禁

上游通用租户隔离不能直接等同于医疗机构数据隔离。代码迁入后必须逐模块审查：
- 机构租户身份必须由服务端认证上下文确定，不接受客户端任意指定 tenantId；
- 医生、护士、药师、管理员等人员必须验证机构成员关系、执业/岗位授权和当前业务范围；
- 患者跨机构就诊、转诊、授权共享必须采用显式授权模型，不允许简单以 tenantId 相同作为唯一访问依据；
- 病历、处方、检验检查、影像、附件、消息、缓存、搜索索引、异步任务和审计事件均需纳入隔离矩阵；
- 平台运维身份默认无权读取机构病历正文；紧急访问必须有受控授权、理由、时限和审计；
- 跨租户负向测试必须证明 Tenant-A 无法读取、修改、导出 Tenant-B 的任何医疗对象。

## 5. 验收状态

| 验收项 | 当前状态 |
|---|---|
| ZIP 文件可读取、结构复核 | 已完成 |
| 迁移范围和过滤规则定义 | 已完成 |
| 导入脚本与单元测试/CI 工作流提交 | 已完成 |
| 脚本单元测试实际运行 | 已通过 GitHub Actions（run #7） |
| 迁移暂存包生成与包级检查 | 已完成 |
| 暂存包应用到 GitHub 分支 | 待执行 |
| 源码导入及 SHA-256 manifest | 待执行 |
| 前端 pnpm install / lint / typecheck / build | 未执行 |
| 后端 Maven test / package | 未执行 |
| Secret scanning | 未执行 |
| Playwright headless E2E | 未执行 |
| 医疗租户隔离负向测试 | 未执行 |

**不得把脚本已提交描述为源码已迁入，也不得把未执行的检查标记为通过。**
