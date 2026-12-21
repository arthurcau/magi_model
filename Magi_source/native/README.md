<!-- MAGI — Documenta README. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->

# MAGI nativo — C++17 / API C

Versão 0.3.0 (CMake): núcleo C++17 com API C e pipeline Python para aquisição e CLI. Inclui reconstrução, covariância padronizada, ensembles hidrostáticos, leitores Open-Meteo/IGRA, exportação CSV/JSON e verificação por pares. O Python legado em `Magi_source/legacy/` não foi alterado para chamar esta biblioteca.

Consulte [pipeline e exemplos CLI](docs/PIPELINE.md). Campo 4D, descoberta/download automático IGRA, GRIB, fusão e calibração probabilística permanecem extensões; os ensembles atuais são cenários sintéticos sem probabilidades calibradas.

A implementação está organizada em **BALTHASAR, MELCHIOR e CASPER**. Veja [responsabilidades, diretórios e fluxo](docs/ARCHITECTURE.md).

A conformidade ainda é parcial: consulte a [revisão de lacunas e evidências](docs/CONFORMANCE.md).

## Referência e documentação

- [Documento fornecido](docs/specification.pdf), Arthur E. Cau, 16/12/2026. SHA-256: `9c0d4496d92324d580c698dc4297a29cd1fa8f4b3243dea1cc61404af9a80a51`.
- [API, unidades, memória, erros e integração Python](docs/API.md).
- [Métodos, equações, hipóteses e limitações](docs/NUMERICS.md).
- [Rastreabilidade e trabalho pendente](docs/REQUIREMENTS.md).

A linguagem foi confirmada pelo autor: C++17 com API C, conforme §§5 e 5.7. O código antigo não é a especificação do comportamento novo.

## Compilação

Requer compilador C++17 e biblioteca padrão. A biblioteca requer Eigen3 >=3.3 (headers). Testes C requerem compilador C11. O binding requer Python 3 e ctypes da biblioteca padrão.

Com CMake >=3.16, a partir da raiz do repositório:

```sh
cmake -S native -B /tmp/magi-build -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/magi-build
ctest --test-dir /tmp/magi-build --output-on-failure
```

Alternativa testada com Apple Clang, sem CMake:

```sh
clang++ -std=c++17 -Wall -Wextra -Wpedantic -Werror -I Magi_source/native/include Magi_source/native/src/casper/vertical.cpp tests/native/core.cpp -o /tmp/magi-core-test
/tmp/magi-core-test
clang++ -std=c++17 -dynamiclib -I Magi_source/native/include -I /usr/local/include/eigen3 Magi_source/native/src/casper/vertical.cpp Magi_source/native/src/casper/ensemble.cpp Magi_source/native/src/melchior/covariance.cpp -o /tmp/libmagi.dylib
clang -std=c11 -I Magi_source/native/include -c tests/native/abi.c -o /tmp/magi-abi.o
clang++ /tmp/magi-abi.o /tmp/libmagi.dylib -o /tmp/magi-abi-test
/tmp/magi-abi-test
```

No Linux, a biblioteca compartilhada requer `-shared -fPIC` e extensão `.so`; esse caminho não foi verificado nesta máquina. A configuração CMake foi escrita, mas CMake não estava instalado no ambiente de verificação.

## Integração Python mínima

```python
from magi import Magi
magi = Magi('/tmp/libmagi.dylib')
config = magi.default_config()
config.elevation_msl_m = 450.0  # exemplo sintético; fornecer elevação real
levels = [(10, 100000, 290, 50, 2, 1), (1000, 89000, 284, 45, 8, 3)]
profile = magi.reconstruct(levels, [0, 10, 100, 500, 1000], config)
print(profile[2].density_kgm3)
```

O exemplo é sintético e não contém previsão meteorológica. Em produção, o integrador deve manter a proveniência ao lado do resultado. O contrato completo e as restrições estão em `docs/API.md`.

Testes do pipeline: `python3 tests/native/pipeline.py /tmp/libmagi.dylib`. Eigen deve estar em um prefixo descoberto pelo CMake; na compilação direta, ajustar o include ao ambiente.
