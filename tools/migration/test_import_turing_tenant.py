import unittest

from tools.migration.import_turing_tenant import safe_member, scrub_text


class ImporterSafetyTests(unittest.TestCase):
    def test_rejects_sql_and_local_artifacts(self):
        for path in (
            "backend/script/sql/base/schema.sql",
            "frontend/node_modules/pkg/index.js",
            "frontend/.env.production",
            "frontend/.env.analyze",
            "frontend/.env.development",
            "frontend/.env.test.local",
            "backend/target/classes/App.class",
            "../outside.txt",
            "/absolute/path.txt",
            "backend\\\\windows-style.txt",
        ):
            with self.subTest(path=path):
                self.assertFalse(safe_member(path))

    def test_allows_source_and_ui_kit(self):
        self.assertTrue(safe_member("frontend/packages/@base/ui-kit/src/index.ts"))
        self.assertTrue(safe_member("backend/ruoyi-admin/src/main/java/App.java"))

    def test_scrubs_credentials_and_restricts_runtime_defaults(self):
        source = """sa-token:
  jwt-secret-key: sample-jwt
spring:
  datasource:
    password: sample-db-password
api-decrypt:
  enabled: true
springdoc:
  api-docs:
    enabled: true
management:
  endpoints:
    web:
      exposure:
        include: '*'
  endpoint:
    health:
      show-details: ALWAYS
websocket:
  allowedOrigins: '*'
flowable:
  database-schema-update: true
"""
        result, edits = scrub_text("application.yml", source.encode())
        text = result.decode()
        self.assertNotIn("sample-jwt", text)
        self.assertNotIn("sample-db-password", text)
        self.assertIn("${OPENDOCTOR_JWT_SECRET}", text)
        self.assertIn("OPENDOCTOR_SECRET_", text)
        self.assertIn("enabled: false", text)
        self.assertIn("include: health,info", text)
        self.assertIn("show-details: never", text)
        self.assertIn("allowedOrigins: ${OPENDOCTOR_ALLOWED_ORIGINS}", text)
        self.assertIn("database-schema-update: false", text)
        self.assertGreaterEqual(len(edits), 5)

    def test_does_not_rewrite_application_source(self):
        source = 'const form = { password: "placeholder", token: "session" };'
        result, edits = scrub_text("frontend/src/form.ts", source.encode())
        self.assertEqual(result.decode(), source)
        self.assertEqual(edits, [])


if __name__ == "__main__":
    unittest.main()
