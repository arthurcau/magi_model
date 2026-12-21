# MAGI — Expõe a API pública com carregamento sob demanda.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
from importlib import import_module

_EXPORTS = {'Config': 'Magi_source.native.python.magi', 'Magi': 'Magi_source.native.python.magi', 'MagiError': 'Magi_source.native.python.magi', 'Level': 'Magi_source.native.python.magi', 'Sample': 'Magi_source.native.python.magi', 'Balthasar': 'Magi_source.legacy.balthasar', 'BalthasarVisuals': 'Magi_source.legacy.balthasar', 'Melchior': 'Magi_source.legacy.melchior', 'MelchiorVisuals': 'Magi_source.legacy.melchior', 'MagiSchema': 'Magi_source.legacy.casper', 'CasperPhysics': 'Magi_source.legacy.casper', 'CasperProcessor': 'Magi_source.legacy.casper', 'CasperVisuals': 'Magi_source.legacy.casper', 'NetCDFExporter': 'Magi_source.legacy.exporter', 'AtmosphericScoring': 'Magi_source.legacy.scoring', 'MagiState': 'Magi_source.legacy.state_manager', 'StateManager': 'Magi_source.legacy.state_manager', 'LayoutReport': 'Magi_source.legacy.visuals', 'VisualManager': 'Magi_source.legacy.visuals', 'CasperVisualsV3': 'Magi_source.legacy.visuals'}
__all__ = list(_EXPORTS)

def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(_EXPORTS[name]), name)
    globals()[name] = value
    return value
