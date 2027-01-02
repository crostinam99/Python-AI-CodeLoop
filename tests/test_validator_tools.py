"""Integration checks with genuine negative fixtures and real process exit codes.

No fixture code or vulnerable package is installed or executed by the security
scanners. The pip-audit check requires access to the configured advisory service.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "pyproject.toml"
FIXTURES = ROOT / "tests" / "fixtures"


class TestValidatorTools(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)

    def fixture(self, name: str) -> Path:
        # Keep the original negative files untouched. Run checks outside the
        # deliberately excluded tests/fixtures directory.
        return Path(shutil.copyfile(FIXTURES / name, self.work / name))

    def run_tool(
        self, module: str, *args: str, timeout: int = 60
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PYTEST_ADDOPTS"] = ""
        env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        return subprocess.run(
            [sys.executable, "-m", module, *args],
            cwd=self.work,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )

    def assert_rejection(self, completed: subprocess.CompletedProcess[str], marker: str) -> None:
        output = completed.stdout + completed.stderr
        self.assertEqual(completed.returncode, 1, output)
        self.assertIn(marker, output)

    def test_compileall_rejects_syntax_error(self) -> None:
        result = self.run_tool("compileall", "-q", str(self.fixture("bad_syntax.py")))
        self.assert_rejection(result, "SyntaxError")

    def test_ruff_rejects_lint_error(self) -> None:
        result = self.run_tool(
            "ruff", "check", "--config", str(CONFIG), str(self.fixture("bad_style.py"))
        )
        self.assert_rejection(result, "F821")
        self.assertIn("F401", result.stdout)

    def test_black_rejects_unformatted_file(self) -> None:
        result = self.run_tool(
            "black", "--check", "--config", str(CONFIG), str(self.fixture("bad_style.py"))
        )
        self.assert_rejection(result, "would reformat")

    def test_mypy_rejects_type_error(self) -> None:
        result = self.run_tool(
            "mypy", "--strict", "--config-file", str(CONFIG), str(self.fixture("bad_types.py"))
        )
        self.assert_rejection(result, "[arg-type]")

    def test_pytest_rejects_failed_assertion(self) -> None:
        config = self.work / "pytest.ini"
        config.write_text("[pytest]\n", encoding="utf-8")
        fixture = self.work / "test_intentional_failure.py"
        fixture.write_text(
            "def test_deliberate_failure():\n    assert 1 == 2\n",
            encoding="utf-8",
        )
        result = self.run_tool("pytest", "-c", str(config), "-q", str(fixture))
        self.assert_rejection(result, "1 failed")
        self.assertIn("test_deliberate_failure", result.stdout)

    def test_bandit_rejects_known_findings_with_project_config(self) -> None:
        fixture = self.fixture("b105_fixture.py")
        with fixture.open("a", encoding="utf-8") as stream:
            stream.write("\nassert True  # Intentional B101 fixture, never executed.\n")
        result = self.run_tool("bandit", "-c", str(CONFIG), "-r", str(fixture), "-f", "json")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertTrue(result.stdout.strip(), result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["errors"], [])
        findings = {finding["test_id"] for finding in report["results"]}
        self.assertTrue({"B105", "B101"}.issubset(findings), findings)

    def test_pip_audit_rejects_vulnerable_dependencies_without_installing(self) -> None:
        result = self.run_tool(
            "pip_audit",
            "-r",
            str(self.fixture("vulnerable_deps.txt")),
            "--format=json",
            "--no-deps",
            "--disable-pip",
            timeout=120,
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertTrue(result.stdout.strip(), result.stderr)
        report = json.loads(result.stdout)
        audited = {}
        for item in report["dependencies"]:
            self.assertNotIn("skip_reason", item, item)
            self.assertIsInstance(item["vulns"], list)
            self.assertNotIn(item["name"], audited, "Duplicate dependency in audit report")
            audited[item["name"]] = item
        expected = {"requests": "2.25.1", "urllib3": "1.26.5"}
        self.assertEqual(set(audited), set(expected))
        for name, version in expected.items():
            item = audited[name]
            self.assertEqual(item["version"], version)
            self.assertTrue(item["vulns"], f"No advisories returned for {name}=={version}")
            self.assertTrue(all(vulnerability.get("id") for vulnerability in item["vulns"]))


if __name__ == "__main__":
    unittest.main()
