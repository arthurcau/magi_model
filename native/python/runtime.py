# MAGI — Fornece suporte de execução ao pipeline nativo.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""Reproduction identity of the actual loaded library and runtime."""
import hashlib
import platform
import sys
from pathlib import Path

def build_identity(m):
    path=Path(m.lib._name)
    return dict(magi_version=m.lib.magi_version().decode(),library_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                python=sys.version,platform=platform.platform(),machine=platform.machine())
