# MAGI — Smoke tests da camada experimental e utilitários de desenvolvimento.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
from pathlib import Path
import importlib
import sys

ROOT = Path(__file__).resolve().parents[2]


def test_public_api_lazy_exports_available():
    import magi

    expected = {
        "Config",
        "Magi",
        "MagiError",
        "Level",
        "Sample",
        "Balthasar",
        "Melchior",
        "MagiSchema",
        "CasperPhysics",
        "CasperProcessor",
    }
    assert expected.issubset(set(magi.__all__))


def test_debug_inspect_env_offline():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    inspect_env = importlib.import_module("debug.inspect_env")
    info = inspect_env.inspect_environment()
    assert info["repo_root"] == str(ROOT)
    assert "Magi" in info["magi_exports"]
    assert isinstance(info["packages"], dict)


def test_deployignore_excludes_experimental_directories():
    deployignore = ROOT / ".deployignore"
    assert deployignore.exists()
    entries = {
        line.strip()
        for line in deployignore.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }
    for required in ("experiments/", "debug/", "tests/", "docs/archive/", "Magi_source/native/validation/"):
        assert required in entries


def test_promote_filter_rules():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    promote = importlib.import_module("tools.promote_to_main")
    patterns = [
        line.strip()
        for line in (ROOT / ".deployignore").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert promote.is_ignored("experiments/MAGI_App.py", patterns)
    assert promote.is_ignored("debug/inspect_env.py", patterns)
    assert promote.is_ignored("tests/legacy/test_integration.py", patterns)
    assert promote.is_ignored("tests/native/core.cpp", patterns)
    assert promote.is_ignored("tests/experimental/test_experimental_smoke.py", patterns)
    assert promote.is_ignored("Magi_source/native/validation/data/BRM00083779.txt", patterns)
    assert promote.is_ignored("docs/archive/capabilities.md", patterns)
    assert promote.is_ignored(".deployignore", patterns)
    assert promote.is_ignored("tools/promote_to_main.py", patterns)
    assert promote.is_ignored(".github/workflows/promote.yml", patterns)
    assert promote.is_ignored("EXPERIMENTAL_GUIDE.md", patterns)
    assert not promote.is_ignored("magi/__init__.py", patterns)
    assert not promote.is_ignored("Magi_source/native/CMakeLists.txt", patterns)
    assert not promote.is_ignored(".github/workflows/release.yml", patterns)
