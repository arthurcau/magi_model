# MAGI — Mantém a fachada de compatibilidade da aquisição meteorológica.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""Compatibility facade; implementation belongs to BALTHASAR."""
from .balthasar.acquisition import (UTC, PRESSURES, RADIUS, utc, finite, uv, geometric,
    identity, acquire, open_meteo, distance, igra, dt)
