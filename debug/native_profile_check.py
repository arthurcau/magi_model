#!/usr/bin/env python3
# MAGI — Diagnóstico rápido de reconstrução vertical no núcleo nativo.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""Executa um perfil sintético na libmagi e imprime diagnóstico vertical."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from magi import Magi  # noqa: E402


def run_diagnostic(library_path, elevation_msl=450.0):
    """Reconstrói perfil sintético e retorna amostras para inspeção."""
    engine = Magi(str(library_path))
    config = engine.default_config()
    config.elevation_msl_m = elevation_msl
    levels = [
        (10.0, 100000.0, 293.15, 55.0, 3.0, 1.5),
        (500.0, 94300.0, 289.5, 50.0, 6.0, 2.5),
        (1500.0, 83500.0, 282.0, 42.0, 10.0, 4.0),
    ]
    grid = [0.0, 10.0, 100.0, 500.0, 1000.0, 1500.0]
    return engine.reconstruct(levels, grid, config)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", required=True, help="Caminho para libmagi.dylib / libmagi.so")
    parser.add_argument("--elevation", type=float, default=450.0, help="Elevação MSL (m)")
    args = parser.parse_args(argv)

    samples = run_diagnostic(args.library, args.elevation)
    print(f"{'z_agl(m)':>9} {'p(Pa)':>10} {'T(K)':>8} {'rho(kg/m3)':>12} {'u(m/s)':>8} {'v(m/s)':>8} {'eps_h':>12}")
    for sample in samples:
        p = sample.primary
        print(
            f"{p.z_agl_m:9.1f} {p.pressure_pa:10.1f} {p.temperature_k:8.2f} "
            f"{sample.density_kgm3:12.5f} {p.u_east_mps:8.2f} {p.v_north_mps:8.2f} "
            f"{sample.hypsometric_residual:12.3e}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
