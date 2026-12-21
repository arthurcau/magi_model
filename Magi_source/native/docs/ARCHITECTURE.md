<!-- MAGI — Documenta ARCHITECTURE. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->

# Organização nos três subsistemas do MAGI

Referência: documento do projeto, §5.1 e figura 5.1. A organização abaixo refere-se à implementação nova em `Magi_source/native`; os arquivos Python antigos em `Magi_source/legacy/` são legado.

| Subsistema | Responsabilidade | Implementação |
|---|---|---|
| BALTHASAR | Aquisição Open-Meteo e leitura IGRA, normalização de unidades/UTC/coordenadas, elegibilidade de fontes e proveniência | `python/balthasar/acquisition.py` |
| MELCHIOR | Alinhamento histórico, estatística, percentis, covariância e verificação contra pares observacionais | `src/melchior/covariance.cpp`, `python/melchior/statistics.py` |
| CASPER | Reconstrução vertical, fechamento termodinâmico, diagnósticos físicos e ensembles sintéticos | `src/casper/vertical.cpp`, `src/casper/ensemble.cpp`, `python/casper/ensemble.py` |

## Fluxo e fronteiras

1. A CLI recebe a consulta e chama BALTHASAR para obter candidatos normalizados com metadados.
2. CASPER reconstrói cada candidato na grade solicitada; a orquestração seleciona o primeiro que satisfaça cobertura e validação física e registra fallback explícito.
3. MELCHIOR usa perfis históricos, recorrendo à reconstrução CASPER quando precisa alinhá-los, e entrega covariância dimensional com a população e os parâmetros estatísticos documentados.
4. CASPER recebe perfil nominal e covariância para gerar os ensembles, verificando cada membro e recalculando as grandezas dependentes.
5. A camada de serialização exporta resultados e metadados; MELCHIOR calcula as métricas de verificação dos pares fornecidos.

A CLI não implementa mais estatística ou geração de membros: despacha essas operações aos subsistemas. A política de consulta entre aquisição e reconstrução permanece na orquestração. BALTHASAR não gera ensembles; MELCHIOR não altera a física dos membros; CASPER não faz HTTP nem interpreta arquivos de provedores.

## Infraestrutura compartilhada

- `include/magi/`: contratos públicos C/C++, mantidos compatíveis. `statistics.h` reúne declarações de covariância (MELCHIOR) e ensemble (CASPER) por compatibilidade; isso não implica uma implementação conjunta.
- `python/magi.py`: binding ctypes para a biblioteca nativa, compartilhado por CASPER e MELCHIOR.
- `python/profile_io.py`: formatos CSV/JSON e leitura de perfis.
- `python/artifacts.py`: identidade SHA-256 dos artefatos.
- `src/common/statistical_support.hpp`: verificações de orçamento, tradução de exceções e tipos de álgebra linear internos, sem algoritmo meteorológico.
- `python/weather.py`: fachada de compatibilidade que reexporta BALTHASAR para consumidores existentes. Código novo deve importar `balthasar`.

Os três subsistemas são separações de responsabilidade, não três processos ou servidores. CASPER e a covariância MELCHIOR são compilados na mesma biblioteca `magi`, com fontes separadas no CMake. BALTHASAR permanece Python, conforme a arquitetura de integração documentada em PIPELINE.md. As assinaturas da API C, a CLI e os formatos de arquivo não foram alterados por essa reorganização.

## Estrutura

```text
Magi_source/native/
  src/
    casper/vertical.cpp
    casper/ensemble.cpp
    melchior/covariance.cpp
    common/statistical_support.hpp
  python/
    balthasar/acquisition.py
    melchior/statistics.py
    casper/ensemble.py
    magi.py
    magi_cli.py
    artifacts.py
    profile_io.py
    weather.py                 # compatibilidade
```

A verificação da reorganização usa os testes existentes de física, ABI C, binding Python e pipeline completo. Os mesmos comandos de consulta, estatística, verificação e ensembles continuam sendo o contrato de integração externo.
