# GitHub 免费 CI 与安全扫描阶段报告

> 状态：阶段性记录；不是上线安全认证或医疗合规结论。

## 本轮新增配置

- `.github/dependabot.yml`：每周检查 GitHub Actions、pip、Maven、npm 依赖。
- `.github/workflows/codeql.yml`：CodeQL 安全扫描，当前仅启用 Python。
- `.github/workflows/dependency-review.yml`：PR 依赖变更审查，高危及以上依赖漏洞设为失败门槛。

## 实际运行观察

CodeQL 首次运行（run ID：50586626141）启动了 Python 与 JavaScript/TypeScript 两个分析任务。JavaScript/TypeScript 任务失败，原因是当前仓库没有可提取的 JavaScript/TypeScript 源代码；日志明确报告仅检测到 Python 与 GitHub Actions。该失败属于扫描语言配置与当前仓库源码构成不匹配，不是发现了代码漏洞。

已将 CodeQL 配置修正为只分析当前确实存在的 Python 源代码，修复提交：`02e4bfbad52a0c95431708f2b88e5357655cd590`。首次运行中的 Python 任务在查询时仍处于运行状态，因此其结果不在本报告中标记为通过。修复后的新运行结果也必须单独核实。

## 当前限制

1. Turing 后端和前端源码尚未导入 OpenDoctor 工作分支，因此暂不能对 Java、Vue/TypeScript 主业务代码执行真实构建、单元测试和 CodeQL 分析。
2. Dependabot 是否实际创建更新 PR，取决于 GitHub 对仓库生态系统的识别、依赖清单和仓库安全设置。
3. Dependency Review 需要实际 PR 事件才能验证。
4. GitHub Secret Scanning / Push Protection 是否可用，须在仓库 Settings → Security 核实计划与仓库可见性；Workflow 配置不能替代平台设置。
5. CI 绿色只表示已配置检查通过，不代表医疗监管认证、临床安全验收或正式执业许可。

## 后续门禁

- Python：迁移工具单测、CodeQL、格式与静态安全检查。
- Java：源码导入后启用 Maven 构建、单测、SpotBugs/Checkstyle 与 CodeQL。
- 前端：源码导入后启用 pnpm lockfile 安装、类型检查、ESLint、构建与 CodeQL。
- 全仓：依赖审查、密钥扫描、SBOM、容器扫描。
- 医疗专项：机构租户隔离、患者数据授权、处方与病历权限、审计日志等 P0 测试失败阻断发布。

## 变更边界

本阶段所有变更均在 `feature/turing-multitenant-fork`，未合并到 `main`。