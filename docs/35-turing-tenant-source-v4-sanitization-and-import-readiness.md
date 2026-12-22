# Turing Tenant Source V4 Sanitization and Import Readiness

**Status:** Sanitized archive prepared; source import not yet executed.  
**Target branch:** `feature/turing-multitenant-fork`  
**Source selection:** `turing-tenant-admin` only. The `turing-single-admin` tree is excluded.

## Input and output integrity

- Uploaded input archive: `turing-base-admin-main-ed78a6aeca5d1fb181b8ddfede977b1741370248(2).zip`
- Input SHA-256: `a0f3cbd233b9518deab832a899049ff0beb05c68b2ff2e289a1d1b112f1e18f7`
- Sanitized output: `opendoctor-turing-tenant-source-sanitized-v4.zip`
- Output SHA-256: `12ec18adb6975ff635ef1c406c406c976ce0c8b96cd7f6bd82b9ef7eed23ef33`
- Manifest: `docs/25-turing-source-import-manifest.sha256` (included in archive)
- Payload files: **1,901**
- Payload bytes: **16,178,450**
- Compressed archive bytes: **6,436,970**

## Scope and exclusions

The input tenant tree contained 1,907 non-directory files. The candidate retains 1,901 files and excludes:
- Four environment files: `.env`, `.env.analyze`, `.env.development`, `.env.production`.
- Two upstream SQL initialization scripts. They are not imported; database schema adoption must be separately reviewed and authored as OpenDoctor-controlled migrations.

No files from `turing-single-admin` are included.

## Sanitization applied

- Replaced active hard-coded password, Redis, database, object-storage, SMS and OAuth client-secret values in deployable configuration with environment-variable placeholders.
- Replaced the default JWT signing secret with `${OPENDOCTOR_JWT_SECRET:}`.
- Kept MyBatis field encryption disabled and removed embedded key material from the API-decryption configuration; API decryption is disabled in the imported baseline.
- Quoted Maven-filter placeholders in YAML scalar positions so the unfiltered configuration remains valid YAML.
- Preserved the configuration keys and overall configuration structure rather than deleting configuration sections.
- Preserved source licenses and notices present in the selected tenant tree.

## Validation results

Validation was run against the generated V4 ZIP:
- ZIP entries: **1,902** including the manifest; no duplicate paths.
- Manifest entries: **1,901**; exact match with payload paths.
- SHA-256 manifest verification: **1,901/1,901 passed**.
- YAML/YML files parsed with multi-document YAML loading: **39/39 passed**.
- Active literal credential findings using the repository importer's config scan: **0**.
- PEM private-key markers: **0**.
- Environment files and SQL files in output: **0**.
- Path traversal, absolute path and backslash path findings: **0**.
- Archive size is below the importer's 40 MiB uncompressed archive limit; all files are below its 20 MiB per-file limit.

These checks establish archive-level readiness only. They do not establish that the application builds, that runtime integrations work, or that the resulting system is clinically or regulatorily approved.

## CI status

- Migration importer safety test workflow run `50586975873`: **success**.
- Python CodeQL workflow run `50586975845`: **queued** at the time this report was written; no success is claimed.
- Java and frontend build/test validation must run after source import.

## Remaining import gate

The repository workflow `.github/workflows/import-turing-source.yml` requires a GitHub user-attachment HTTPS URL and the exact archive SHA-256. The available GitHub integration can write UTF-8 text files but cannot upload this binary ZIP or dispatch the workflow. Therefore this report does **not** claim that the 1,901 source files have been committed.

To complete the import, upload the sanitized ZIP as a GitHub issue/comment attachment in the `ningmengsixiang/opendoctor` repository, then dispatch **Import Turing Tenant Source Archive** on `feature/turing-multitenant-fork` with:
- `archive_url`: the generated `https://github.com/user-attachments/files/...` attachment URL.
- `archive_sha256`: `12ec18adb6975ff635ef1c406c406c976ce0c8b96cd7f6bd82b9ef7eed23ef33`.

The workflow performs a dry-run, manifest and credential validation, importer unit tests, diff checks, and commits the source only if all gates pass.
