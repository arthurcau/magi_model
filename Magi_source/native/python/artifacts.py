# MAGI — Calcula a identidade e os metadados dos artefatos.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""Shared artifact identity; no acquisition or atmospheric processing."""
import hashlib
from pathlib import Path

def identity(path):
    raw = Path(path).read_bytes()
    return raw, {'path': str(Path(path).resolve()), 'sha256': hashlib.sha256(raw).hexdigest()}

