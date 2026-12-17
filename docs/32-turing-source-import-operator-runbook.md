# Turing Tenant Source Import — Operator Runbook

- Date: 2026-12-17
- Target repository: `ningmengsixiang/opendoctor`
- Target branch: `feature/turing-multitenant-fork`
- Source package: sanitized V3 archive
- Status: ready for operator execution; this document does not claim the source has been imported.

## 1. Preconditions

1. Obtain a local checkout with push access to the repository.
2. Confirm the current branch is not `main`.
3. Confirm the working tree is clean before import.
4. Place the verified archive at a local path accessible to Python.
5. Verify the archive checksum exactly:

```bash
sha256sum opendoctor-turing-tenant-source-sanitized-v3.zip
```

Expected SHA-256:

```text
44a79944057300b1e3000480bda462f678c1e3d220a79855d9d2edaaf9fe085e
```

Do not use V2 or the original unsanitized ZIP.

## 2. Checkout and verify branch

```bash
git fetch origin
git switch feature/turing-multitenant-fork
git pull --ff-only origin feature/turing-multitenant-fork
git status --short
git branch --show-current
```

Stop if the branch is not exactly `feature/turing-multitenant-fork` or if the worktree is not clean.

## 3. Run the repository importer

Run the dry-run first. It must report the approved roots, manifest/hash verification, excluded environment files, and eligible file count.

```bash
python3 tools/migration/import_staged_turing_archive.py \
  ./opendoctor-turing-tenant-source-sanitized-v3.zip --dry-run
```

Expected preflight baseline (the local importer is authoritative and may reject if the repository has changed):

- Eligible files: 1,921
- Excluded dotenv files: 2
- No overwrites
- No manifest/hash/path/symlink/credential gate failures

Only after reviewing the dry-run output, apply:

```bash
python3 tools/migration/import_staged_turing_archive.py \
  ./opendoctor-turing-tenant-source-sanitized-v3.zip --apply
```

## 4. Mandatory post-import checks

```bash
git diff --check
python3 -m unittest discover -s tools/migration -p "test_*.py" -v
git status --short
git diff --stat
```

Then inspect the imported tree for secrets and unsafe files. Do not commit if any active credentials, private keys, real environment files, SQL dumps, generated build output, dependency directories, or unexpected paths appear.

Run a full repository secret scanner (for example, Gitleaks) against the diff and imported tree. A clean result from the importer's narrow configuration scanner is not a substitute for full secret scanning.

## 5. Commit only on the migration branch

After manual review and successful checks:

```bash
git add backend frontend wiki .qoder upstream docs/25-turing-source-import-manifest.sha256
git diff --cached --check
git diff --cached --stat
git commit -m "chore(migration): import Turing tenant production baseline"
git push origin HEAD:feature/turing-multitenant-fork
```

Do not merge into `main` and do not open a source migration PR until the imported source has passed the next validation gates.

## 6. Build and runtime validation gates

The source import is only the beginning. Record exact commands, tool versions, exit codes, and logs for:

- Backend: Java 17 and Maven wrapper/build; compile and unit tests.
- Frontend: Node 22.18+ (or 24.x) and pnpm 10.33.4; install with the repository lockfile and run typecheck, lint, and production build.
- Secret scanning: full Gitleaks scan.
- Browser: headless smoke and E2E tests for login, tenant selection, role permissions, and core admin flows.
- Tenant isolation: positive and negative tests for database queries, object/file storage, cache keys, message topics, scheduled/async jobs, exports, and audit logs.
- Medical boundary: platform operators must not gain default access to clinical records; organization clinical data must remain isolated; AI must not independently diagnose, prescribe, or submit prescriptions.

Do not treat a successful compile as proof of clinical, privacy, regulatory, or production readiness.

## 7. Evidence required to mark migration complete

Attach or record:

1. Import commit SHA and changed-file summary.
2. Importer dry-run and apply logs.
3. Migration unit-test result.
4. Full secret scan result.
5. Backend and frontend build/test results.
6. Browser E2E report.
7. Tenant-isolation negative-test report.
8. Clinical, privacy, security, and institution review status.

Until these artifacts exist, report the state as **source package preflight passed; repository import and runtime validation pending**.
