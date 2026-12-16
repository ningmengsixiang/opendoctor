#!/usr/bin/env python3
"""Import the pre-staged, manifest-verified Turing tenant source archive.

This is for opendoctor-turing-tenant-source-stage.zip, whose entries are already
mapped to their final repository paths. It is deliberately separate from the
upstream-archive importer.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import zipfile
from pathlib import Path, PurePosixPath

MANIFEST = "docs/25-turing-source-import-manifest.sha256"
ALLOWED_PREFIXES = (
    "backend/",
    "frontend/",
    "wiki/turing-base-admin/",
    ".qoder/skills/turing-base-admin/",
    "upstream/turing-base-admin/",
    "upstream/turing-tenant-admin/",
)
MAX_ARCHIVE_BYTES = 40 * 1024 * 1024
MAX_FILE_BYTES = 20 * 1024 * 1024


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_path(name: str) -> bool:
    path = PurePosixPath(name)
    if path.is_absolute() or not path.parts or ".." in path.parts or "\\" in name:
        return False
    if name == MANIFEST:
        return True
    if not any(name.startswith(prefix) for prefix in ALLOWED_PREFIXES):
        return False
    basename = path.name
    if basename == ".env" or basename.startswith(".env."):
        return False
    if basename.endswith((".sql", ".log", ".dump", ".bak", ".tmp")):
        return False
    if any(part in {"node_modules", "target", "dist", "build", ".git", "__pycache__"} for part in path.parts):
        return False
    return True


def sensitive_config_findings(path: str, data: bytes):
    """Return active literal credential assignments in deployable config files.

    Values are never returned or printed. Environment placeholders and encrypted
    ENC(...) values are accepted; empty/null values are accepted for optional keys.
    """
    suffix = PurePosixPath(path).suffix.lower()
    if suffix not in {".yml", ".yaml", ".properties", ".conf"}:
        return []
    text = data.decode("utf-8", errors="replace")
    findings = []
    key_pattern = re.compile(
        r"(?i)^\s*([A-Za-z0-9_.-]+)\s*(?::|=)\s*(.*?)\s*$"
    )
    sensitive_suffix = re.compile(
        r"(?i)(?:password|passwd|secret|private[-_.]?key|access[-_.]?token|"
        r"jwt[-_.]?secret|signing[-_.]?key|api[-_.]?key)$"
    )
    for line_no, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#") or stripped.startswith("!"):
            continue
        match = key_pattern.match(line)
        if not match:
            continue
        key, value = match.groups()
        if not sensitive_suffix.search(key):
            continue
        value = value.split(" #", 1)[0].strip()
        unquoted = value.strip().strip('"').strip("'").strip()
        if not unquoted or unquoted.lower() in {"null", "~"}:
            continue
        if unquoted.startswith("$" + "{") or unquoted.startswith("ENC("):
            continue
        findings.append((line_no, key))
    return findings


def verify_archive(archive: Path):
    with zipfile.ZipFile(archive) as zf:
        infos = [item for item in zf.infolist() if not item.is_dir()]
        if sum(item.file_size for item in infos) > MAX_ARCHIVE_BYTES:
            raise ValueError("Archive exceeds the configured uncompressed-size limit.")
        names = [item.filename for item in infos]
        if len(names) != len(set(names)):
            raise ValueError("Archive contains duplicate paths.")
        if MANIFEST not in names:
            raise ValueError(f"Required manifest missing: {MANIFEST}")
        for item in infos:
            dotenv_excluded = (
                PurePosixPath(item.filename).name == ".env"
                or PurePosixPath(item.filename).name.startswith(".env.")
            )
            if not validate_path(item.filename) and not dotenv_excluded:
                raise ValueError(f"Path is outside the approved import scope: {item.filename}")
            if item.file_size > MAX_FILE_BYTES:
                raise ValueError(f"File exceeds size limit: {item.filename}")
            mode = (item.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise ValueError(f"Symlinks are not allowed: {item.filename}")

        manifest_text = zf.read(MANIFEST).decode("utf-8")
        expected = {}
        line_pattern = re.compile(r"^([0-9a-f]{64})  (.+?)  \(source: .+\)$")
        for line in manifest_text.splitlines():
            match = line_pattern.fullmatch(line)
            if not match:
                raise ValueError("Manifest contains a malformed line.")
            digest, path = match.groups()
            if path in expected:
                raise ValueError(f"Manifest contains duplicate path: {path}")
            expected[path] = digest

        actual = {name for name in names if name != MANIFEST}
        if actual != set(expected):
            missing = sorted(set(expected) - actual)[:10]
            extra = sorted(actual - set(expected))[:10]
            raise ValueError(f"Manifest/archive mismatch; missing={missing}, extra={extra}")

        payload = []
        skipped = []
        for name in sorted(actual):
            data = zf.read(name)
            if sha256(data) != expected[name]:
                raise ValueError(f"SHA-256 mismatch: {name}")
            if not validate_path(name):
                # Verify dotenv bytes against the manifest, but never import them.
                skipped.append(name)
                continue
            findings = sensitive_config_findings(name, data)
            if findings:
                details = ", ".join(f"line {line_no} key {key}" for line_no, key in findings[:10])
                raise ValueError(
                    f"Active literal credential assignment detected in {name}: {details}. "
                    "Replace with an environment-variable placeholder before importing."
                )
            payload.append((name, data))
        return payload, skipped


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    branch = subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True)
    if branch.returncode or branch.stdout.strip() != "feature/turing-multitenant-fork":
        raise SystemExit("Run only on feature/turing-multitenant-fork.")
    if not args.archive.is_file():
        parser.error(f"archive not found: {args.archive}")

    payload, skipped = verify_archive(args.archive.resolve())
    collisions = [name for name, _ in payload if (Path.cwd() / name).exists()]
    if collisions:
        raise SystemExit("Refusing to overwrite existing paths: " + ", ".join(collisions[:20]))

    total = sum(len(data) for _, data in payload)
    print(f"Verified import files: {len(payload)}; bytes: {total:,}; excluded environment files: {len(skipped)}")
    for name in skipped:
        print(f"EXCLUDED: {name}")
    for name, data in payload[:50]:
        print(f"{name} [{len(data):,} bytes sha256={sha256(data)[:12]}]")
    if len(payload) > 50:
        print(f"... {len(payload) - 50} more files")
    if args.dry_run:
        print("DRY RUN: no files written.")
        return 0

    for name, data in payload:
        target = Path.cwd() / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    print(f"Imported {len(payload)} manifest-verified files. Review diff and run security/build gates.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
