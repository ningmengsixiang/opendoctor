# Turing Tenant Source Sanitized V3 Validation Report

- Status: validated archive candidate; **not yet imported into the repository**
- Date: 2026-12-17
- Source: sanitized V2 archive from the prior stage
- Output: `opendoctor-turing-tenant-source-sanitized-v3.zip`
- SHA-256: `44a79944057300b1e3000480bda462f678c1e3d220a79855d9d2edaaf9fe085e`

## 1. V2 defect remediation

The V2 review found that automated credential replacement had damaged YAML structure in `backend/ruoyi-admin/src/main/resources/application.yml`:

1. An unrelated placeholder was inserted under `user.password`, where the upstream configuration only defines retry and lock-time policy.
2. A secret placeholder was inserted as a sibling YAML scalar under `mybatis-encryptor`, rather than as a value of a configuration key.
3. A private-key placeholder was inserted at the document root.
4. A commented example private key remained in the source.

V3 corrects these items:
- Restores `user.password.maxRetryCount` and `lockTime` as the only nested values in that policy block.
- Leaves the disabled MyBatis encryptor password and keys unset.
- Removes the stray root-level scalar.
- Removes the commented private-key and public-key examples from the API encryption section.
- Leaves API decryption disabled and its private key unset.
- Quotes Maven resource-filter tokens in YAML scalar positions so YAML parsers can read the source files before Maven filtering.

## 2. Validation results

| Check | Result |
|---|---:|
| ZIP entries, including manifest | 1,924 |
| Manifest source entries | 1,923 |
| Source payload bytes | 16,351,286 |
| Manifest SHA-256 verification | PASS |
| YAML/YML parse across archive | PASS; 0 parse errors |
| Active credential scan in YAML/Properties/CONF | PASS; 0 findings |
| Private-key example lines in corrected application.yml | Removed |

Archive SHA-256:
`44a79944057300b1e3000480bda462f678c1e3d220a79855d9d2edaaf9fe085e`

## 3. Security interpretation and remaining gates

These checks are pre-import hygiene checks, not a complete security audit:
- The credential scan is a lightweight configuration scanner, not a substitute for Gitleaks or equivalent repository-wide secret scanning.
- No claim is made that all credentials, certificates, tokens, or private data have been eliminated from every file type.
- The YAML parse check does not prove Spring configuration binding or application startup.
- Maven resource filtering and Spring placeholder resolution still require runtime validation with externally supplied secrets.
- The archive still requires importer dry-run/apply, path and overwrite protections, source-level review, dependency/license review, Java/frontend builds, and Playwright headless acceptance.
- Multi-tenant medical-data isolation and authorization require dedicated negative tests across database, object storage, cache, messaging, scheduled jobs, and APIs.

## 4. Migration status

The V3 archive is a validated import candidate only. Source files have **not** yet been committed to this repository. Continue to use `feature/turing-multitenant-fork`; do not write to `main`. Do not open a source migration PR until import and the required test gates pass.
