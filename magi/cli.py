# MAGI — Expõe a CLI do motor nativo.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
from Magi_source.native.python.magi_cli import main
from . import MagiError

def run():
    try:
        return main()
    except (ValueError, KeyError, OSError, MagiError) as error:
        print("MAGI: " + str(error))
        return 2

if __name__ == "__main__":
    raise SystemExit(run())
