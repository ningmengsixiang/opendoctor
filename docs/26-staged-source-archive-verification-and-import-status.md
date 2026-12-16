# 第 26 阶段：暂存源码包复核、清单校验导入器与迁移状态

**状态：暂存包复核完成；导入器已新增并提交；源码仍未迁入 OpenDoctor。不得将本阶段描述为源码迁移完成。**

## 1. 暂存包统计口径复核

本轮重新读取 `/mnt/data/opendoctor-turing-tenant-source-stage.zip`，结果如下：

| 项目 | 实测结果 |
|---|---:|
| ZIP SHA-256 | `390c5bbb757620d3b5d9ae14ef627d477484d3ffd80f04e7468e32d20b1acef1` |
| ZIP 文件条目 | 1,924 |
| ZIP 解压总字节数 | 16,827,424 |
| SHA-256 manifest | 1 个，475,711 bytes |
| manifest 覆盖的源文件 | 1,923 |
| manifest 覆盖的源文件总字节数 | 16,351,713 |
| dotenv 文件 | 2 个，409 bytes |
| 预计实际导入文件（跳过 dotenv 后） | 1,921 |
| 预计实际导入字节数（跳过 dotenv 后） | 16,351,304 |

因此此前“1,923 个文件、16,351,713 bytes”指 manifest 覆盖的源文件；“1,924 个条目、16,827,424 bytes”指 ZIP 内所有文件条目（含 475,711-byte manifest）。两组统计并不矛盾。

## 2. 安全复核发现与处置

暂存包实际含有：

- `frontend/apps/base-web/.env.analyze`
- `frontend/apps/base-web/.env.development`

本轮读取到的两个文件只含前端构建、接口路径和开发工具开关等配置，没有发现凭据。但 dotenv 文件仍不应迁入 OpenDoctor。

因此，新的暂存包导入器采用以下策略：

1. manifest 中必须存在这些文件，逐一校验其 SHA-256，防止包内容被篡改；
2. 验证成功后仍将所有 `.env` / `.env.*` 文件列为 EXCLUDED，不写入工作树；
3. 对其余文件实施批准目录白名单、路径穿越拦截、重复路径拦截、符号链接拦截、文件尺寸限制；
4. 必须完整匹配 manifest 文件集合和实际 ZIP 文件集合；
5. 仅允许在 `feature/turing-multitenant-fork` 分支运行，并拒绝覆盖已有目标路径。

本轮使用简单凭据字段模式对暂存包做了初筛，发现的匹配项大多是已环境变量化的占位符，以及源码中的 password 字段等误报。该初筛不是 gitleaks/Secret Scanning，不能替代迁入后的全仓库秘密扫描。

## 3. 导入工具

新增：

- `tools/migration/import_staged_turing_archive.py`
- `tools/migration/test_import_staged_turing_archive.py`

该工具专门处理已经映射到最终仓库目录的暂存 ZIP；不要将它与 `import_turing_tenant.py` 的上游原始 ZIP 输入格式混用。

在 OpenDoctor 仓库根目录执行：

```bash
python3 tools/migration/import_staged_turing_archive.py /path/to/opendoctor-turing-tenant-source-stage.zip --dry-run
```

检查输出的文件数、排除项和冲突后：

```bash
python3 tools/migration/import_staged_turing_archive.py /path/to/opendoctor-turing-tenant-source-stage.zip --apply
git status --short
git diff --stat
git diff --check
```

必须先 dry-run；不得直接在 main 分支执行。

## 4. CI 状态

- dotenv 文件名过滤修复及对应测试已提交。
- 暂存 ZIP manifest 校验导入器和基础测试已提交。
- GitHub Actions run #11（新增暂存导入器）已通过。
- GitHub Actions run #12（manifest / 路径 / 哈希测试）已通过。
- run #13、#14 曾失败，分别暴露了返回值断言未同步和 dotenv fixture 转义问题；修复后 run #15 通过。\n- 后续增加静态配置凭据门禁，run #17、#18 曾因扫描器正则和测试 fixture 问题失败；修复后 run #19 通过，13 个单元测试全部通过。

## 5. 当前迁移门禁

| 门禁 | 状态 |
|---|---|
| 暂存 ZIP 哈希与统计复核 | 已完成 |
| manifest 覆盖范围和字节数复核 | 已完成 |
| dotenv 内容抽查 | 已完成；导入时必须跳过 |
| dotenv 全变体过滤测试 | 已通过 CI（run #15、#21） |
| 暂存 ZIP manifest 校验导入器与配置密钥门禁 | 已通过 CI（run #15、#19、#20、#21） |
| 安全整改版 ZIP 生成与 1,923 项哈希复核 | 已完成（见第 28 阶段） |\n| 源码写入 OpenDoctor 工作树 | **未完成** |
| SHA-256 导入 manifest 对照 | 待实际导入 |
| 暂存包配置凭据轻量门禁 | 已通过 CI（run #19）；原始暂存包的 6 处静态凭据已在第 28 阶段安全整改版 ZIP 中替换，并对 1,923 项重新生成和核验 manifest；WebSocket 通配来源 fallback 也已移除 |\n| 全仓库 Secret Scanning | 未执行 |
| Java / Maven 构建与测试 | 未执行 |
| Node / pnpm lint、typecheck、build | 未执行 |
| Playwright Chromium headless 验收 | 未执行 |
| 医疗多租户跨租户负向测试 | 未执行 |

## 6. 执行环境限制

本轮执行容器无法解析 `github.com`，因此不能通过 Git CLI clone OpenDoctor 并将本地 ZIP 推送到工作树。GitHub 连接器可正常提交代码和文档，但不提供将当前容器中的本地 ZIP 字节直接写入仓库的文件上传通道。

因此，源码迁入仍需在能够同时访问 OpenDoctor Git 仓库和该 ZIP 文件的环境中执行上述命令。迁入完成后，再继续构建、秘密扫描、无头浏览器和医疗租户隔离验收。

**医疗安全声明：源码导入和构建通过不等于互联网诊疗资质、医疗质量或监管合规验收。**
