from pathlib import Path
import json
import tomllib
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PackagingTests(unittest.TestCase):
    def test_project_metadata_declares_src_package_and_cli_script(self) -> None:
        pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))

        self.assertEqual(pyproject["project"]["name"], "tdd-dsl")
        self.assertEqual(pyproject["tool"]["setuptools"]["packages"]["find"]["where"], ["src"])
        self.assertEqual(pyproject["project"]["scripts"]["tdd-dsl"], "tdd_dsl.cli:main")

    def test_npm_package_metadata_matches_python_version_and_exposes_bin(self) -> None:
        pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        npm_pkg = json.loads((ROOT / "npm" / "package.json").read_text(encoding="utf-8"))

        self.assertEqual(npm_pkg["name"], "@rosavera/tdd-dsl")
        self.assertEqual(npm_pkg["version"], pyproject["project"]["version"])
        self.assertEqual(npm_pkg["bin"]["tdd-dsl"], "./bin/tdd-dsl.js")
        self.assertTrue((ROOT / "npm" / "bin" / "tdd-dsl.js").is_file())
        self.assertTrue((ROOT / "npm" / "lib" / "platform.js").is_file())
        self.assertTrue((ROOT / "npm" / "lib" / "install.js").is_file())
        self.assertTrue((ROOT / "scripts" / "build_binary.py").is_file())
        self.assertTrue((ROOT / "tdd-dsl.spec").is_file())
        self.assertTrue((ROOT / ".github" / "workflows" / "release-binaries.yml").is_file())


if __name__ == "__main__":
    unittest.main()
