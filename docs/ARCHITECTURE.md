<!-- MAGI — Descreve a separação entre API e motor. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->
# Arquitetura do MAGI

## API pública: `magi/`

Aplicações importam `magi`. Esse pacote contém apenas interfaces de encaminhamento;
algoritmos, aquisição e cálculos ficam no motor. Os caminhos públicos das extensões
foram preservados, inclusive `magi.casper.ensemble` e `magi.casper.export`.
O carregamento de classes pela raiz é sob demanda: usar o binding nativo não exige
instalar as dependências científicas do protótipo.

```python
from magi import Magi                 # binding ctypes do núcleo nativo
from magi import CasperProcessor      # processador Python legado
from magi.balthasar import Balthasar
from magi.casper.ensemble import EnsembleGenerator
```

## Motor: `Magi_source/`

| Diretório | Responsabilidade |
|---|---|
| `legacy/` | Aquisição, climatologia, física, estado, pontuação, exportação e painéis do protótipo |
| `extensions/` | Implementações Python de ensembles, exportação RocketPy e visualização |
| `native/src/` | Núcleo C++17: CASPER, covariância MELCHIOR e suporte interno |
| `native/include/` | Contratos públicos C/C++ |
| `native/python/` | Binding ctypes, aquisição BALTHASAR, estatística MELCHIOR, ensembles CASPER e CLI |
| `tests/native/` | Testes de física, ABI, binding e pipeline |
| `native/docs/` | Contratos, numérica, conformidade e requisitos nativos |

A direção das dependências é `aplicação → magi → Magi_source`. O motor usa imports
relativos entre seus módulos e não depende da fachada pública. Alterar a implementação
não exige alterar consumidores enquanto nomes, argumentos e resultados públicos
continuarem compatíveis. A API não converte automaticamente os contratos do protótipo
nos contratos nativos: ambos permanecem disponíveis e distintos.

```mermaid
flowchart LR
  App[Aplicação Python] --> API[magi: API pública]
  API --> Legacy[Magi_source: legacy e extensions]
  API --> Native[Magi_source: integração nativa Python]
  Native --> CPP[Biblioteca compartilhada C++]
```

`experiments/MAGI_App.py` *(presente na branch `experimental`)* permanece como aplicação consumidora, fora do motor. Os testes Python
em `tests/` usam a API pública. Imports antigos como `from casper import ...` devem
ser substituídos por `from magi.casper import ...`. Não adicione os diretórios internos
do motor ao `PYTHONPATH`.

## Instalação e execução

Na raiz do repositório:

```sh
python3 -m pip install -e '.[legacy,test,notebook]'
python3 -m magi.cli --help
python3 -m pytest tests
cmake -S Magi_source/native -B /tmp/magi-build -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/magi-build
ctest --test-dir /tmp/magi-build --output-on-failure
```

Para usar somente o binding nativo, `pip install -e .` basta para a camada Python.
A biblioteca C++ precisa ser compilada separadamente e seu caminho fornecido a
`Magi(caminho)` ou à opção `--library` da CLI. A instalação Python inclui o motor
Python; não compila automaticamente o C++.

Consulte o [README nativo](../Magi_source/native/README.md), a
[arquitetura dos subsistemas](../Magi_source/native/docs/ARCHITECTURE.md) e as
[limitações de conformidade](../Magi_source/native/docs/CONFORMANCE.md).
Documentos históricos na raiz preservam referências à estrutura anterior.

A organização de experimentos, suítes e artefatos está em
[Desenvolvimento e distribuição](DEVELOPMENT.md). Os testes nativos ficam em
`tests/native/` na raiz, fora do motor distribuído.
