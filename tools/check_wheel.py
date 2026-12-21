# MAGI — Verifica isolamento e importação do artefato Python de distribuição.
# Arthur Cau, Lead do PRSIM, 2026. ~A.C
import pathlib
import subprocess
import sys
import tempfile
import zipfile


def main():
    wheels = list(pathlib.Path('dist').glob('*.whl'))
    if len(wheels) != 1:
        raise SystemExit('Esperado exatamente um wheel em dist/. Use um checkout limpo.')
    with zipfile.ZipFile(wheels[0]) as wheel:
        names = wheel.namelist()
        for name in names:
            if '.dist-info/' in name:
                continue
            parts = pathlib.PurePosixPath(name).parts
            if parts[0] not in ('magi', 'Magi_source') or any(
                part in ('tests', 'experiments', 'figures', 'docs', 'validation', '__pycache__')
                for part in parts
            ) or not name.endswith('.py'):
                raise SystemExit(f'Arquivo inesperado no wheel: {name}')
        # Importar fora do checkout impede que os fontes escondam arquivos ausentes. ~A.C
        with tempfile.TemporaryDirectory() as directory:
            wheel.extractall(directory)
            code = ('import sys; sys.path.insert(0, sys.argv[1]); '
                    'from magi import Magi, MagiError, Level, Config, Sample; '
                    'from magi.cli import main; '
                    'main(["--help"])')
            subprocess.run([sys.executable, '-I', '-c', code, directory],
                           cwd=directory, check=True)
    print('Conteúdo e imports do wheel verificados.')


if __name__ == '__main__':
    main()
