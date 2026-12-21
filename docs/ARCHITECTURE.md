<!-- MAGI — Documenta ARCHITECTURE. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->

# Arquitetura do MAGI

Mapa revisado a partir dos arquivos do repositório em 21/12/2026.
Este documento orienta a navegação; os contratos nativos detalhados estão em
[API](../native/docs/API.md), [numérica](../native/docs/NUMERICS.md) e
[arquitetura nativa](../native/docs/ARCHITECTURE.md).

## Implementações e pontos de entrada

O repositório contém dois caminhos de execução independentes. O protótipo é
orquestrado por `MAGI_App.py` e pelo notebook `MAGI_App.ipynb`. O caminho nativo
entra por `native/python/magi_cli.py`, usa módulos Python para integração e
chama a biblioteca compartilhada `magi` por `native/python/magi.py` (ctypes).
O CMake compila CASPER e MELCHIOR na mesma biblioteca: os subsistemas não são
serviços separados.

```mermaid
flowchart TD
  CLI[CLI nativa] --> B[BALTHASAR Python: aquisição]
  CLI --> M[MELCHIOR Python: estatística e verificação]
  CLI --> C[CASPER Python: ensembles]
  CLI --> IO[Serialização CSV e JSON]
  CLI --> Binding[Binding ctypes]
  M --> Binding
  C --> Binding
  Binding --> Lib[Biblioteca C++: CASPER e covariância MELCHIOR]
```

A orquestração recebe candidatos normalizados de BALTHASAR, reconstrói perfis
com CASPER e aplica a política de seleção/fallback. MELCHIOR alinha o histórico
e calcula covariância; CASPER combina perfil nominal e covariância para gerar
membros. A serialização preserva resultados e metadados. Veja a sequência e os
exemplos completos no [pipeline](../native/docs/PIPELINE.md).

## Onde alterar

| Responsabilidade | Protótipo Python | Implementação nativa |
|---|---|---|
| Aquisição e normalização | `balthasar.py` | `native/python/balthasar/acquisition.py` |
| Histórico e estatística | `melchior.py` | `native/python/melchior/statistics.py`, `native/src/melchior/covariance.cpp` |
| Reconstrução e física | `casper.py` | `native/src/casper/vertical.cpp` |
| Ensembles | `casper.py`, `magi/casper/ensemble/` | `native/python/casper/ensemble.py`, `native/src/casper/ensemble.cpp` |
| Exportação | `exporter.py`, `magi/casper/export/rocketpy.py` | `native/python/profile_io.py` |
| Visualização | `visuals.py`, `magi/visualization.py` | Sem equivalência presumida |
| Estado e pontuação | `state_manager.py`, `scoring.py` | Consultar contratos do pipeline |

## Fronteiras de manutenção

- BALTHASAR interpreta provedores; CASPER não deve incorporar HTTP ou formatos de provedores.
- MELCHIOR fornece estatística; CASPER mantém a física e recalcula grandezas dependentes.
- A CLI coordena operações; algoritmos pertencem aos respectivos subsistemas.
- `native/include/magi/` define os contratos públicos C/C++. Alterações exigem revisão de ABI, binding e documentação.
- `native/src/common/statistical_support.hpp` contém suporte interno compartilhado.
- `native/python/weather.py` é uma fachada de compatibilidade; código novo deve usar BALTHASAR.

O pacote `magi/` da raiz e o binding `native/python/magi.py` compartilham um nome.
Também há módulos `balthasar`, `melchior` e `casper` nos dois caminhos. A resolução
depende de `sys.path`: execute a CLI pelo caminho documentado e evite misturar
os diretórios em um `PYTHONPATH` global. Uma reorganização física deve atualizar
imports, notebooks, launcher e testes em conjunto.

## Validação de mudanças

A partir da raiz, para o código nativo:

```sh
cmake -S native -B /tmp/magi-build -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/magi-build
ctest --test-dir /tmp/magi-build --output-on-failure
```

O CMake registra testes de física (`core.cpp`), ABI C (`abi.c`) e, quando encontra
Python, binding e pipeline (`binding.py`, `pipeline.py`). Dependências e alternativas
de compilação estão no [README nativo](../native/README.md).

Para o protótipo e suas extensões, em ambiente com as dependências Python instaladas:

```sh
python3 -m pytest tests
```

Não execute o aplicativo como substituto de testes: sua orquestração pode adquirir
dados e produzir artefatos. Mantenha os testes dos dois caminhos separados.

## Documentação e evolução

Use este mapa como entrada, os documentos de `native/docs/` para contratos nativos
e [CONFORMANCE](../native/docs/CONFORMANCE.md) e
[REQUIREMENTS](../native/docs/REQUIREMENTS.md) para lacunas e rastreabilidade.
`capabilities.md` descreve o protótipo; `contexto_atual_magi.md` é um registro histórico
com cópias de código, não uma fonte atual de implementação.

Ao alterar responsabilidades ou entradas, atualize este mapa e a documentação do
subsistema. Ao migrar uma função do protótipo, explicite contratos, unidades,
proveniência e evidências de validação; a existência de funções com nomes semelhantes
não comprova paridade. A implementação nativa permanece parcial.
