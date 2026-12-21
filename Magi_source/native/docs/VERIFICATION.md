<!-- MAGI — Documenta VERIFICATION. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->

# Registro de verificação — 17/12/2026

Ambiente: macOS x86_64, Apple Clang 17.0.0 (`clang-1700.6.4.2`), target `x86_64-apple-darwin24.6.0`. Compilação direta, sem CMake disponível.

| Verificação | Resultado |
|---|---|
| C++17 com `-Wall -Wextra -Wpedantic -Werror` | Compilou sem diagnóstico |
| `tests/core.cpp` | Passou: atmosfera isotérmica, nós, termodinâmica, vento, cobertura, entradas inválidas, orçamento |
| `tests/abi.c`, compilado como C11 e ligado à dylib C++ | Passou: chamada C, erros e saída preservada |
| Binding Python/ctypes com biblioteca compartilhada | Passou: layout, reconstrução, NaN e erro de cobertura |

Esses resultados validam apenas os casos executados e a integração na plataforma indicada. Não foram executados CMake/CTest, sanitizers, ensaios de desempenho, testes em Linux/Windows, comparação observacional nem validação probabilística. A matriz REQUIREMENTS.md identifica explicitamente as partes ainda não entregues.

Reprodução: comandos no README.md e `python3 tests/native/binding.py /tmp/libmagi.dylib`. Os dados dos testes são sintéticos; não representam uma consulta meteorológica.

## Continuação 0.2 — 17/12/2026

Biblioteca compartilhada recompilada com `src/casper/vertical.cpp` e `src/casper/ensemble.cpp` e `src/melchior/covariance.cpp`, Eigen disponível em `/usr/local/include/eigen3`. O módulo estatístico também compilou com `-Wall -Wextra -Wpedantic -Werror`. Seis testes de integração Python passaram, cobrindo o pipeline documentado em REQUIREMENTS.md; binding, ABI C e testes verticais também passaram. A CLI foi exercitada diretamente pelos testes, incluindo exportação e leitura dos artefatos produzidos. Transporte HTTP foi simulado deterministicamente, inclusive erro de rede.

A compilação Python foi verificada com cache em `/tmp` (o cache padrão do macOS não era gravável no sandbox). CMake/CTest, Linux/Windows, sanitizers e benchmarks de memória ainda não foram executados. Arquivos de teste IGRA/Open-Meteo são sintéticos e não demonstram desempenho meteorológico.

### Consulta real Open-Meteo

Aquisição histórica Best Match para latitude -21,89°, longitude -49,02°, elevação configurada 450 m, validade 2026-07-01T12:00:00Z, referência 2026-12-17T12:00:00Z. A execução retornou sucesso e exportou 21 níveis de 1000 a 3000 m AGL, passo 100 m. Os níveis de 1000 e 975 hPa foram excluídos como subterrâneos. A execução completa levou aproximadamente 1,79 s nesta máquina/rede; esse número não é uma meta de desempenho.

SHA-256 da resposta recebida: `f36793dd5a5bdb999650fdbf35fa0c16fa3d36e3e5783bee679357b4386f8e53`. Artefatos da sessão: `/tmp/magi-live-20260701.json`, sidecar `.meta.json`, `/tmp/magi-live-profile.csv` e `.json`. Esses caminhos temporários não são fixtures permanentes e podem ser removidos pelo sistema. O teste confirma compatibilidade com essa resposta do serviço; não confirma acurácia da previsão. As previsões históricas podem mudar no provedor, razão pela qual a reprodução exige conservar a resposta original.

### Reorganização em BALTHASAR, MELCHIOR e CASPER

Separadas as fontes de reconstrução e ensembles em `src/casper/`, covariância em `src/melchior/`, aquisição em `python/balthasar/` e fluxos estatísticos/ensemble nos pacotes Python correspondentes. A CLI passou a delegar análise e geração aos subsistemas. A fachada `weather.py`, a ABI C e os formatos foram preservados.

Após a reorganização, a biblioteca compilou com `-Wall -Wextra -Wpedantic -Werror`; passaram os seis testes de pipeline, binding Python, teste C da ABI e testes C++ do núcleo. Não houve necessidade de nova consulta externa: a alteração foi estrutural e os adaptadores foram verificados pelas mesmas fixtures offline.
