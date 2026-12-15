import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.migration.import_staged_turing_archive import (
    MANIFEST,
    validate_path,
    verify_archive,
)


class StagedArchiveTests(unittest.TestCase):
    def _archive(self, entries):
        temp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
        temp.close()
        path = Path(temp.name)
        with zipfile.ZipFile(path, "w") as zf:
            for name, data in entries.items():
                zf.writestr(name, data)
        self.addCleanup(path.unlink, missing_ok=True)
        return path

    def test_all_dotenv_variants_are_rejected(self):
        for name in (
            "frontend/.env",
            "frontend/.env.analyze",
            "frontend/.env.development",
            "frontend/.env.test.local",
        ):
            with self.subTest(name=name):
                self.assertFalse(validate_path(name))

    def test_only_approved_roots_are_allowed(self):
        self.assertTrue(validate_path("backend/src/main/App.java"))
        self.assertTrue(validate_path("frontend/apps/base-web/src/main.ts"))
        self.assertFalse(validate_path("turing-single-admin/backend/App.java"))
        self.assertFalse(validate_path("backend/db/schema.sql"))
        self.assertFalse(validate_path("../outside.txt"))

    def test_manifest_hashes_are_verified(self):
        payload = b"safe source file"
        digest = hashlib.sha256(payload).hexdigest()
        manifest = f"{digest}  backend/src/App.java  (source: turing-tenant-admin/backend/src/App.java)\n".encode()
        archive = self._archive({
            "backend/src/App.java": payload,
            MANIFEST: manifest,
        })
        result, skipped = verify_archive(archive)
        self.assertEqual(result, [("backend/src/App.java", payload)])
        self.assertEqual(skipped, [])

    def test_dotenv_is_hash_checked_but_not_imported(self):
        payload = b"VITE_BASE=/\\n"
        digest = hashlib.sha256(payload).hexdigest()
        manifest = f"{digest}  frontend/.env.analyze  (source: source/.env.analyze)\\n".encode()
        archive = self._archive({
            "frontend/.env.analyze": payload,
            MANIFEST: manifest,
        })
        result, skipped = verify_archive(archive)
        self.assertEqual(result, [])
        self.assertEqual(skipped, ["frontend/.env.analyze"])

    def test_manifest_hash_mismatch_fails(self):
        manifest = ("0" * 64 + "  backend/src/App.java  (source: source.java)\n").encode()
        archive = self._archive({
            "backend/src/App.java": b"tampered",
            MANIFEST: manifest,
        })
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            verify_archive(archive)

    def test_manifest_must_cover_every_file(self):
        archive = self._archive({
            "backend/src/App.java": b"unlisted",
            MANIFEST: b"",
        })
        with self.assertRaisesRegex(ValueError, "Manifest/archive mismatch"):
            verify_archive(archive)


if __name__ == "__main__":
    unittest.main()
