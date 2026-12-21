#!/usr/bin/env python3
# MAGI — Inspeciona ambiente Python, API pública e biblioteca nativa.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""Diagnóstico offline do ambiente MAGI para desenvolvimento e debug."""
import argparse
import importlib
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OPTIONAL_PACKAGES = (
    "numpy",
    "pandas",
    "scipy",
    "matplotlib",
    "sklearn",
    "requests",
    "xarray",
    "PIL",
    "netCDF4",
    "pytest",
    "nbformat",
)


def check_packages():
    """Retorna mapa de disponibilidade das dependências opcionais."""
    status = {}
    for pkg in OPTIONAL_PACKAGES:
        try:
            mod = importlib.import_module(pkg)
            status[pkg] = getattr(mod, "__version__", "installed")
        except ImportError:
            status[pkg] = None
    return status


def inspect_environment(library_path=None):
    """Coleta informações do runtime Python, API magi e núcleo nativo."""
    import magi

    info = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "repo_root": str(ROOT),
        "magi_exports": list(magi.__all__),
        "packages": check_packages(),
        "native_loaded": False,
        "native_error": None,
    }
    if library_path:
        try:
            engine = magi.Magi(str(library_path))
            cfg = engine.default_config()
            info["native_loaded"] = True
            info["native_default_elevation_msl_m"] = cfg.elevation_msl_m
        except Exception as exc:  # noqa: BLE001
            info["native_error"] = str(exc)
    return info


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", help="Caminho para libmagi.dylib / libmagi.so")
    args = parser.parse_args(argv)

    info = inspect_environment(args.library)
    print(f"Python: {info['python']} ({info['platform']})")
    print(f"Repo:   {info['repo_root']}")
    print(f"Exports ({len(info['magi_exports'])}): {', '.join(info['magi_exports'])}")
    print("Packages:")
    for pkg, ver in info["packages"].items():
        print(f"  - {pkg}: {ver or 'not installed'}")
    if args.library:
        if info["native_loaded"]:
            print(f"Native OK: {args.library} (elevation_msl_m={info['native_default_elevation_msl_m']})")
        else:
            print(f"Native FAIL: {info['native_error']}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
