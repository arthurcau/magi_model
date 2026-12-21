# MAGI — Verifica o binding Python.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
"""Run: python3 MAGI/native/tests/binding.py /absolute/path/to/libmagi.dylib"""
import math
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python'))
from magi import Magi, MagiError

m = Magi(sys.argv[1])
levels = [(10, 100000, 290, 50, 2, 1), (1000, 89000, 284, 45, 8, 3)]
result = m.reconstruct(levels, [0, 10, 100, 500, 1000])
assert len(result) == 5
assert result[1].primary.pressure_pa == 100000
assert math.isnan(result[0].w_up_mps)
try:
    m.reconstruct(levels, [0, 1001])
except MagiError as error:
    assert error.code == 3
else:
    raise AssertionError('Missing coverage error')
print('Python ABI checks passed')
