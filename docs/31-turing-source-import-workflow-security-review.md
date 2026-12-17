# Turing Source Import Workflow Security Review

- Date: 2026-12-17
- Workflow: `.github/workflows/import-turing-source.yml`
- Branch: `feature/turing-multitenant-fork`
- Change commit: `e17adb39dbcff0e9b237b07a643a729d9a55662f`
- Status: workflow hardening committed; execution remains blocked pending an approved trigger path

## 1. Changes made

The import workflow now:

1. Accepts only HTTPS GitHub user-attachment URLs under `/user-attachments/files/`.
2. Rejects URL credentials, fragments, and non-HTTPS/non-standard ports.
3. Resolves the attachment redirect before downloading the archive payload.
4. Allows only the explicitly listed GitHub attachment/CDN destination hosts.
5. Downloads from the validated final URL without following another redirect.
6. Enforces the 40 MiB archive download limit and a non-empty output file.
7. Validates the expected SHA-256 input as exactly 64 lowercase hexadecimal characters before checksum verification.
8. Adds a 20-minute job timeout.

This closes the prior ordering weakness where the workflow downloaded the redirected response before validating the final redirect host.

## 2. Existing safety controls retained

- Workflow job is restricted to `feature/turing-multitenant-fork`.
- Only the repository contents write permission is granted.
- Importer performs its own manifest/hash/path/symlink/credential checks.
- Importer refuses overwrites and excludes environment files.
- Dry-run precedes apply.
- Git diff checks and migration unit tests run before the import commit.
- The workflow pushes only to `feature/turing-multitenant-fork`.

## 3. Execution availability limitation

The workflow file currently exists only on `feature/turing-multitenant-fork`. The repository default branch is `main`, and the workflow file is not present there.

GitHub's manual `workflow_dispatch` trigger requires the workflow definition to exist on the default branch before it can be dispatched. Therefore this change alone does not make the Actions UI/API trigger available.

No changes were made to `main`. Do not merge or copy the workflow to `main` without explicit authorization.

## 4. Remaining steps

1. Obtain an approved way to make the workflow dispatchable without violating the no-write-to-main constraint, or run the importer from a local checkout.
2. Provide the V3 archive through a GitHub user-attachment URL if using the workflow path.
3. Use archive SHA-256:
   `44a79944057300b1e3000480bda462f678c1e3d220a79855d9d2edaaf9fe085e`
4. Execute dry-run and apply.
5. Inspect imported source diff, then run full secret scanning, Java/backend and frontend builds, browser E2E, and medical multi-tenant negative tests.

## 5. Status statement

The workflow hardening is committed. The V3 archive remains preflight-verified. The Turing source files have **not** been imported, and no source migration commit or source migration PR has been created.
