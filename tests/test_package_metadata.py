from pathlib import Path
import tomllib

from qpc import __version__


def test_runtime_version_matches_project_metadata():
    project = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    assert __version__ == project["project"]["version"]


def test_package_metadata_declares_supported_python():
    project = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    assert project["project"]["requires-python"] == ">=3.11"
    assert "numpy>=1.26,<3" in project["project"]["dependencies"]
