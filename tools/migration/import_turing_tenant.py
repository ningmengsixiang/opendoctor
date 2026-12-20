#!/usr/bin/env python3
"""Stage the reviewed turing-tenant-admin source tree into OpenDoctor.

Run from the OpenDoctor repository root:
  python3 tools/migration/import_turing_tenant.py /path/to/turing-base-admin.zip --dry-run
  python3 tools/migration/import_turing_tenant.py /path/to/turing-base-admin.zip --apply

The importer intentionally excludes turing-single-admin, SQL/seed data, runtime
secrets, build outputs, local environments, and generated dependencies. It never
overwrites existing destination paths.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
import subprocess
import zipfile
from pathlib import Path, PurePosixPath

SOURCE_DIR = "turing-tenant-admin/"
MAX_ARCHIVE_BYTES = 100 * 1024 * 1024
MAX_FILE_BYTES = 30 * 1024 * 1024
DEST_MAP = (("backend/", "backend/"), ("frontend/", "frontend/"))
AUX_MAP = (
    ("wiki/", "wiki/turing-base-admin/"),
    (".qoder/skills/", ".qoder/skills/turing-base-admin/"),
)
ROOT_FILES = ("AGENTS.md", "lefthook.yml", ".gitignore")
TENANT_AGENT = ("turing-tenant-admin/AGENTS.md", "upstream/turing-tenant-admin/AGENTS.md")
SKIP_PARTS = {
    "node_modules", "target", "dist", "build", ".turbo", ".vite",
    ".idea", ".vscode", ".git", "__pycache__", ".pytest_cache",
}
SKIP_NAMES = {".DS_Store", "Thumbs.db", ".env", ".env.local", ".env.production"}
SECRET_PATTERNS = [
    (re.compile(r"(?im)^(\s*jwt-secret-key\s*:\s*).+$"), r"\1${OPENDOCTOR_JWT_SECRET}"),
    (re.compile(r"(?im)^(\s*privateKey\s*:\s*).+$"), r"\1${OPENDOCTOR_API_PRIVATE_KEY}"),

]

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def safe_member(name: str) -> bool:
    p = PurePosixPath(name)
    if not name or "\\\\" in name or p.is_absolute() or ".." in p.parts:
        return False
    if any(part in SKIP_PARTS for part in p.parts):
        return False
    # Exclude every dotenv variant, not only a short allowlist. Some tooling
    # uses names such as .env.analyze, .env.test.local, and .env.staging.
    if p.name in SKIP_NAMES or p.name == ".env" or p.name.startswith(".env."):
        return False
    if p.name.endswith((".log", ".dump", ".bak", ".tmp", ".sql")):
        return False
    return True

def scrub_text(path: str, data: bytes) -> tuple[bytes, list[str]]:
    # Only mutate deployment/config files. Application source code may legitimately
    # contain password/token fields and must never be rewritten by this scrubber.
    config_suffixes = {".yml", ".yaml", ".properties", ".toml", ".ini", ".conf"}
    if Path(path).suffix.lower() not in config_suffixes:
        return data, []
    try:
        value = data.decode("utf-8")
    except UnicodeDecodeError:
        return data, []
    edits = []
    for pattern, replacement in SECRET_PATTERNS:
        value, count = pattern.subn(replacement, value)
        if count:
            edits.append(f"{path}: replaced {count} credential-like value(s)")
    secret_counter = 0
    secret_scope = hashlib.sha256(path.encode("utf-8")).hexdigest()[:8].upper()
    password_pattern = re.compile(r"(?im)^(\s*(?:password|passwd|access-key|secret-key|client-secret|token)\s*:\s*)(?!\s*$).+$")
    def unique_secret(match):
        nonlocal secret_counter
        secret_counter += 1
        variable = f"OPENDOCTOR_SECRET_{secret_scope}_{secret_counter:02d}"
        return match.group(1) + "$" + "{" + variable + "}"
    value, count = password_pattern.subn(unique_secret, value)
    if count:
        edits.append(f"{path}: externalized {count} credential value(s) to distinct environment variables")
    if "abcdefghijklmnopqrstuvwxyz" in value and "jwt-secret-key" in value:
        value = value.replace("abcdefghijklmnopqrstuvwxyz", "${OPENDOCTOR_JWT_SECRET}")
        edits.append(f"{path}: replaced upstream JWT placeholder")
    hardening = [
        (re.compile(r"(?im)^(\s*include\s*:\s*)['\"]?\*['\"]?\s*$"), r"\1health,info", "restricted actuator exposure"),
        (re.compile(r"(?im)^(\s*show-details\s*:\s*)ALWAYS\s*$"), r"\1never", "disabled detailed health output"),
        (re.compile(r"(?im)^(\s*allowedOrigins\s*:\s*)['\"]?\*['\"]?\s*$"), r"\1" + "$" + "{OPENDOCTOR_ALLOWED_ORIGINS}", "removed wildcard websocket origin"),
        (re.compile(r"(?im)^(\s*database-schema-update\s*:\s*)true\s*$"), r"\1false", "disabled automatic Flowable schema mutation"),
    ]
    for pattern, replacement, label in hardening:
        value, count = pattern.subn(replacement, value)
        if count:
            edits.append(f"{path}: {label} ({count})")
    # Disable global request/response encryption until a project-owned keypair is provisioned.
    api_block = re.compile(r"(?ims)(^api-decrypt:\s*\n(?:(?!^\S)[^\n]*(?:\n|$))*?^\s*enabled:\s*)true")
    value, count = api_block.subn(r"\1false", value)
    if count:
        edits.append(f"{path}: disabled API encryption pending managed keypair ({count})")
    # OpenAPI docs are not exposed by default in production-derived configs.
    springdoc_block = re.compile(r"(?ims)(^springdoc:\s*\n(?:(?!^\S)[^\n]*(?:\n|$))*?^\s*enabled:\s*)true")
    value, count = springdoc_block.subn(r"\1false", value)
    if count:
        edits.append(f"{path}: disabled public API docs by default ({count})")
    return value.encode("utf-8"), edits

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    branch = subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True)
    if branch.returncode != 0 or branch.stdout.strip() != "feature/turing-multitenant-fork":
        raise SystemExit("Run this importer from the OpenDoctor feature/turing-multitenant-fork branch.")
    archive = args.archive.expanduser().resolve()
    if not archive.is_file():
        parser.error(f"archive not found: {archive}")

    planned = []
    skipped = []
    edits = []
    with zipfile.ZipFile(archive) as zf:
        members = [item for item in zf.infolist() if not item.is_dir()]
        if sum(item.file_size for item in members) > MAX_ARCHIVE_BYTES:
            raise SystemExit("Archive exceeds the configured uncompressed-size limit.")
        names = [item.filename for item in members]
        if len(names) != len(set(names)):
            raise SystemExit("Archive contains duplicate member paths.")
        for item in members:
            if item.file_size > MAX_FILE_BYTES:
                raise SystemExit(f"Archive member exceeds size limit: {item.filename}")
            mode = (item.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise SystemExit(f"Archive symlinks are not allowed: {item.filename}")
            if not safe_member(item.filename):
                raise SystemExit(f"Unsafe archive member path: {item.filename}")
        roots = {PurePosixPath(item.filename).parts[0] for item in members}
        if len(roots) != 1:
            raise SystemExit(f"Unexpected archive root layout: {sorted(roots)}")
        root = next(iter(roots)) + "/"
        for item in members:
            if not item.filename.startswith(root):
                continue
            relative = item.filename[len(root):]
            destination = None
            if relative.startswith(SOURCE_DIR):
                source_relative = relative[len(SOURCE_DIR):]
                if source_relative == "AGENTS.md":
                    destination = TENANT_AGENT[1]
                else:
                    for source_prefix, destination_prefix in DEST_MAP:
                        if source_relative.startswith(source_prefix):
                            destination = destination_prefix + source_relative[len(source_prefix):]
                            break
                if destination is None:
                    skipped.append((relative, "outside backend/frontend/agent scope"))
                    continue
            else:
                for source_prefix, destination_prefix in AUX_MAP:
                    if relative.startswith(source_prefix):
                        destination = destination_prefix + relative[len(source_prefix):]
                        break
                if destination is None and relative in ROOT_FILES:
                    destination = "upstream/turing-base-admin/" + relative
            if destination is None:
                skipped.append((relative, "not in approved migration scope"))
                continue
            if not safe_member(relative):
                skipped.append((relative, "SQL, generated, local, or sensitive file"))
                continue
            raw = zf.read(item)
            clean, changes = scrub_text(relative, raw)
            edits.extend(changes)
            planned.append((destination, relative, clean))

    collisions = [dest for dest, _, _ in planned if (Path.cwd() / dest).exists()]
    if collisions:
        raise SystemExit("Refusing to overwrite existing paths: " + ", ".join(collisions[:20]))

    total_bytes = sum(len(data) for _, _, data in planned)
    print(f"Archive: {archive.name}")
    print(f"Files planned: {len(planned)}; bytes: {total_bytes:,}; skipped: {len(skipped)}")
    print(f"Credential-like config edits: {len(edits)}")
    for entry in edits:
        print("REVIEW:", entry)
    for destination, source, data in planned[:60]:
        print(f"{source} -> {destination} [{len(data):,} bytes sha256={digest(data)[:12]}]")
    if len(planned) > 60:
        print(f"... {len(planned) - 60} more files")
    if args.dry_run:
        print("DRY RUN: no files written.")
        return 0

    for destination, _, data in planned:
        target = Path.cwd() / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    manifest = [
        f"{digest(data)}  {destination}  (source: {source})"
        for destination, source, data in sorted(planned)
    ]
    manifest_path = Path("docs/25-turing-source-import-manifest.sha256")
    if manifest_path.exists():
        raise SystemExit(f"Refusing to overwrite {manifest_path}")
    manifest_path.write_text("\n".join(manifest) + "\n", encoding="utf-8")
    print(f"Staged {len(planned)} files. Review the diff and security/build gates before committing.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
