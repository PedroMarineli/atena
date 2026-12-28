import re
from pathlib import Path
from django.conf import settings
from django.test import SimpleTestCase


EXACT_PIN_RE = re.compile(
    r"^[A-Za-z0-9_.-]+(\[[A-Za-z0-9_,.-]+\])?==[A-Za-z0-9_.+-]+$"
)


class InfrastructureConfigTests(SimpleTestCase):
    def test_requirements_all_dependencies_are_exact_pinned(self):
        requirements_path = Path(settings.BASE_DIR) / "requirements.txt"
        lines = [
            line.strip()
            for line in requirements_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]

        self.assertGreater(len(lines), 0)
        for line in lines:
            self.assertRegex(
                line,
                EXACT_PIN_RE,
                f"Dependency '{line}' must use an exact version pin (==).",
            )

    def test_docker_compose_reads_env_without_hardcoded_secrets(self):
        compose_path = Path(settings.BASE_DIR) / "docker-compose.yml"
        content = compose_path.read_text(encoding="utf-8")

        self.assertIn("env_file:", content)
        self.assertRegex(content, r"env_file:\s*\n\s*-\s*\.env\b")

        self.assertRegex(content, r"POSTGRES_PASSWORD:\s*\$\{POSTGRES_PASSWORD:\?[^}]+\}")
        self.assertRegex(content, r"SECRET_KEY:\s*\$\{SECRET_KEY:\?[^}]+\}")
        self.assertRegex(content, r"DATABASE_URL:\s*\$\{DATABASE_URL:\?[^}]+\}")
        self.assertRegex(content, r"ALLOWED_HOSTS:\s*\$\{ALLOWED_HOSTS:-[^}]+\}")

        self.assertNotIn("django-insecure-change-me-in-production", content)
        self.assertNotRegex(
            content,
            re.compile(r"POSTGRES_PASSWORD:\s*['\"]?password['\"]?\s*$", re.MULTILINE),
        )
        self.assertNotRegex(
            content,
            re.compile(r"ALLOWED_HOSTS:\s*['\"]?\*['\"]?\s*$", re.MULTILINE),
        )
        self.assertNotIn("postgres://atena:password@", content)

    def test_env_example_documents_compose_and_django_variables(self):
        env_example_path = Path(settings.BASE_DIR) / ".env.example"
        parsed = {}
        for raw_line in env_example_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            key, _, value = line.partition("=")
            parsed[key.strip()] = value.strip()

        required_keys = {
            "SECRET_KEY",
            "DEBUG",
            "ALLOWED_HOSTS",
            "DJANGO_SUPERUSER_EMAIL",
            "DJANGO_SUPERUSER_PASSWORD",
            "POSTGRES_DB",
            "POSTGRES_USER",
            "POSTGRES_PASSWORD",
            "DATABASE_URL",
            "CSRF_TRUSTED_ORIGINS",
            "SECURE_SSL_REDIRECT",
            "SESSION_COOKIE_SECURE",
            "CSRF_COOKIE_SECURE",
        }
        self.assertTrue(
            required_keys.issubset(parsed.keys()),
            f"Missing keys in .env.example: {sorted(required_keys - set(parsed.keys()))}",
        )
        self.assertNotEqual(parsed["ALLOWED_HOSTS"], "*")

    def test_gitignore_excludes_env_file(self):
        gitignore_path = Path(settings.BASE_DIR) / ".gitignore"
        entries = {
            line.strip()
            for line in gitignore_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        }
        self.assertIn(".env", entries)
