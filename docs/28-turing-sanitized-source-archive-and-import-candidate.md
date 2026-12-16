# 第 28 阶段：Turing 源码包安全整改与最终导入候选包

**状态：已生成并复核安全整改版 ZIP；尚未写入 OpenDoctor Git 工作树。**

## 1. 最终候选包

文件：`opendoctor-turing-tenant-source-sanitized-v2.zip`

- SHA-256：`6277251557751d574f6b73ea1bc8835d3eac02e75a721e4e9efcb657967f70c7`
- ZIP 文件条目：1,924（含 manifest）
- manifest 覆盖源文件：1,923
- 源文件总字节：16,352,044
- manifest：475,711 bytes
- 导入时排除 dotenv：2 个文件，409 bytes
- **预计实际导入：1,921 个文件，16,351,635 bytes**

对 manifest 覆盖的 1,923 个源文件逐个重新计算 SHA-256，全部匹配。ZIP 结构与文件数量完整。

## 2. 已执行的安全整改

### 2.1 短信供应商配置

开发和生产 YAML 中的两组供应商配置分别改为独立环境变量：

- 阿里云短信：`ALIYUN_SMS_ACCESS_KEY_ID`、`ALIYUN_SMS_ACCESS_KEY_SECRET`
- 腾讯短信：`TENCENT_SMS_ACCESS_KEY_ID`、`TENCENT_SMS_ACCESS_KEY_SECRET`

不保留原始字面量值；开发和生产环境都必须由部署环境注入各自的凭据。

### 2.2 Docker Compose

- `MYSQL_ROOT_PASSWORD` 改为必填环境变量插值；未提供时 Compose 配置解析失败。
- `MINIO_ROOT_PASSWORD` 改为必填环境变量插值；未提供时 Compose 配置解析失败。

不得使用弱默认值或把真实凭据写入仓库。

### 2.3 WebSocket 来源策略

修改 `WebSocketConfig`：

- 删除允许来源为空时自动设置为 `*` 的行为；
- 允许来源为空或包含通配符时直接抛出配置异常；
- 仅将明确配置的允许来源传给 WebSocket 注册器。

这是一项平台安全基线调整。迁入后仍需补充基于实际 Spring 上下文的测试，并确认反向代理、鉴权、机构租户上下文和 WebSocket 握手拦截器行为。

## 3. 复核结果

对安全整改版执行的复核：

| 检查项 | 结果 |
|---|---|
| ZIP SHA-256 | 已记录 |
| ZIP 条目和 manifest 覆盖数 | 1,924 / 1,923 |
| manifest 哈希逐文件核验 | 1,923 项全部通过 |
| 活动配置字面量凭据轻量扫描 | 0 项 |
| dotenv 文件 | 2 项，导入器会排除 |
| WebSocket 通配来源 fallback | 已移除 |
| 原始暂存 ZIP | 未修改，保留原始哈希和来源 |
| 源码写入 OpenDoctor | **尚未执行** |

“活动配置字面量凭据 0 项”仅指导入器所覆盖的配置键和文件类型；不代表 Java/TypeScript 业务代码、二进制、Git 历史或依赖包已经完成专业秘密扫描。

## 4. 导入方式

将该 ZIP 放在 OpenDoctor 仓库根目录可访问的位置，在目标分支执行：

```bash
git checkout feature/turing-multitenant-fork

python3 tools/migration/import_staged_turing_archive.py \
  /path/to/opendoctor-turing-tenant-source-sanitized-v2.zip --dry-run

python3 tools/migration/import_staged_turing_archive.py \
  /path/to/opendoctor-turing-tenant-source-sanitized-v2.zip --apply

git diff --check
python -m unittest discover -s tools/migration -p "test_*.py" -v
git diff --stat
```

导入器应显示 1,921 个导入文件，并明确列出两个 dotenv 排除项。若输出不同，立即停止，不要提交。

仓库当前新增的 `.github/workflows/import-turing-source.yml` 可在未来通过 GitHub 附件 URL 和预期 SHA-256 辅助导入；但它尚未进入默认分支，不能从当前 GitHub Actions 页面手动触发。按既定策略，不会擅自把它合并到 main。

## 5. 后续门禁

导入后必须继续完成：

1. gitleaks / GitHub Secret Scanning；
2. Maven Java 17 构建和测试；
3. Node 22.18+、pnpm 10.33.4 安装、lint、typecheck、build；
4. WebSocket 来源策略测试；
5. Playwright Chromium headless；
6. 医疗多机构租户隔离、跨租户负向测试；
7. 临床、病案、药事、合规、信息安全和试点机构评审。

**源码包完成安全整改不代表医疗业务或互联网诊疗监管合规已经通过。**
