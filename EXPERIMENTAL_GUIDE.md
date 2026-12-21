<!-- MAGI — Guia completo de trabalho na branch experimental e promoção para deploy na main. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->
# Guia da Branch `experimental` (Desenvolvimento, Testes, Debug e Deploy)

Este documento existe **exclusivamente na branch `experimental`** (listado em `.deployignore`) e serve como referência prática do fluxo de desenvolvimento, testes, depuração e deploy do projeto **MAGI**.

---

## 1. Filosofia das duas branches

| Branch | Papel | Conteúdo |
|---|---|---|
| **`main`** *(deployed)* | Versão estável, validada e pronta para entrega | Apenas código de produção ([`Magi_source/`](Magi_source/), [`magi/`](magi/)), documentação técnica ([`docs/`](docs/), [`README.md`](README.md)), empacotamento ([`pyproject.toml`](pyproject.toml), [`MANIFEST.in`](MANIFEST.in), [`tools/check_wheel.py`](tools/check_wheel.py)) e workflows de validação/release. **Sem `tests/`, `experiments/`, `debug/` ou rascunhos.** |
| **`experimental`** | Desenvolvimento contínuo, testes, debug e protótipos | Tudo da `main` **+** suítes de testes ([`tests/`](tests/)), protótipos ([`experiments/`](experiments/)), utilitários de diagnóstico ([`debug/`](debug/)), arquivo histórico ([`docs/archive/`](docs/archive/)), dados de referência ([`Magi_source/native/validation/`](Magi_source/native/validation/)) e ferramentas de promoção ([`tools/promote_to_main.py`](tools/promote_to_main.py), [`.deployignore`](.deployignore)). |

```mermaid
flowchart LR
  Exp[Branch experimental<br/>código + tests + debug + experiments] -->|CI Validate MAGI passa| Filter[Filtro .deployignore<br/>remove tests, debug, experiments, archive]
  Filter -->|GitHub Actions PR ou promote_to_main.py| Main[Branch main<br/>somente código deployed]
  Main -->|Release MAGI workflow| Rel[GitHub Release<br/>wheel + sdist + Linux/macOS native + SHA256SUMS]
```

> **Regra de ouro:** **nunca** execute `git merge experimental` diretamente na `main`, pois isso misturaria `tests/`, `experiments/` e `debug/` na branch de deploy. A promoção deve passar sempre pelo filtro [`.deployignore`](.deployignore).

---

## 2. Mapa de diretórios na `experimental`

### Código que vai para a `main` (deploy)
- **`magi/`**: API pública Python com carregamento sob demanda (`from magi import Magi`, `CasperProcessor`, `Balthasar`, `Melchior`, etc.).
- **`Magi_source/legacy/`**: implementação Python legada (BALTHASAR, MELCHIOR, CASPER, estado, pontuação, exportador NetCDF, painéis).
- **`Magi_source/extensions/`**: extensões Python (ensembles EOF/sintéticos, exportação RocketPy, visualização).
- **`Magi_source/native/`** *(exceto `validation/`)*: núcleo C++17, ABI C (`include/magi/`), binding `ctypes` (`python/magi.py`), CLI (`python/magi_cli.py`) e `CMakeLists.txt`.
- **`docs/`** *(exceto `docs/archive/`)*: arquitetura ([`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)) e guia de desenvolvimento/deploy ([`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md)).
- **`tools/check_wheel.py`**: valida o `.whl` em diretório temporário isolado.

### Diretórios exclusivos da `experimental` (bloqueados por `.deployignore`)
- **`tests/`**:
  - `tests/legacy/`: suíte `pytest` de regressão Python e exportação RocketPy/NetCDF.
  - `tests/native/`: testes C++17 (`core.cpp`), ABI C11 (`abi.c`), binding Python (`binding.py`) e pipeline nativo (`pipeline.py`).
  - `tests/experimental/`: testes rápidos/smoke e testes de novas features ainda experimentais ([`test_experimental_smoke.py`](tests/experimental/test_experimental_smoke.py)).
- **`experiments/`**: aplicação exploratória [`MAGI_App.py`](experiments/MAGI_App.py), gerador de notebook [`build_notebook.py`](experiments/build_notebook.py) e futuros protótipos.
- **`debug/`**: scripts de diagnóstico offline ([`inspect_env.py`](debug/inspect_env.py), [`native_profile_check.py`](debug/native_profile_check.py)) e espaço para reproduções locais de bugs.
- **`docs/archive/`**: documentos históricos do protótipo ([`capabilities.md`](docs/archive/capabilities.md), [`contexto_atual_magi.md`](docs/archive/contexto_atual_magi.md)).
- **`Magi_source/native/validation/`**: dados e documentação de formato IGRA para validação local.
- **`tools/promote_to_main.py`**, **`.deployignore`**, **`.github/workflows/promote.yml`**, **`EXPERIMENTAL_GUIDE.md`**: infraestrutura exclusiva de promoção.

---

## 3. Fluxo diário de desenvolvimento, testes e debug

### 3.1. Rodando testes localmente
Com ambiente completo (`numpy`, `pandas`, `scipy`, `pytest`, `cmake`, `Eigen3`):

```sh
python3 -m pip install -e '.[legacy,test,notebook]'
python3 -m pytest
cmake -S Magi_source/native -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native
ctest --test-dir build/native --output-on-failure
```

Sem `cmake` ou sem dependências científicas pesadas (apenas Xcode Command Line Tools + Eigen3 + Python padrão):

```sh
clang++ -std=c++17 -Wall -Wextra -Wpedantic -Werror \
  -I Magi_source/native/include \
  Magi_source/native/src/casper/vertical.cpp tests/native/core.cpp \
  -o /tmp/magi-core-test && /tmp/magi-core-test

clang++ -std=c++17 -dynamiclib \
  -I Magi_source/native/include -I /usr/local/include/eigen3 \
  Magi_source/native/src/casper/vertical.cpp \
  Magi_source/native/src/casper/ensemble.cpp \
  Magi_source/native/src/melchior/covariance.cpp \
  -o /tmp/libmagi.dylib

python3 tests/native/binding.py /tmp/libmagi.dylib
python3 tests/native/pipeline.py /tmp/libmagi.dylib
```

### 3.2. Usando os scripts de debug
```sh
# Verificar API pública, pacotes Python instalados e carregamento da biblioteca nativa
python3 debug/inspect_env.py --library /tmp/libmagi.dylib

# Rodar uma reconstrução sintética e inspecionar pressão, densidade, vento e resíduo hipsométrico
python3 debug/native_profile_check.py --library /tmp/libmagi.dylib --elevation 450
```

### 3.3. Adicionando novas features experimentais
1. Prototipe em `experiments/` ou desenvolva atrás de novos módulos sem quebrar contratos públicos de `magi/`.
2. Adicione testes offline em `tests/experimental/test_*.py` (o `pytest` coleta `tests/legacy/` e `tests/experimental/` automaticamente).
3. Quando a feature estiver validada e pronta para ir para a `main`:
   - Mova a implementação para `Magi_source/` e exponha o contrato em `magi/`.
   - Mova os testes de regressão definitivos para `tests/legacy/` ou `tests/native/`.
   - Faça commit e `git push origin experimental` para validar no workflow `Validate MAGI` (Ubuntu + macOS).

---

## 4. Como fazer o deploy saindo da `experimental`

### Pré-checklist antes de promover
1. `git status` limpo na branch `experimental` e último push aprovado no workflow **Validate MAGI**.
2. Se for uma nova versão (ex.: `0.3.1`), atualize a versão de forma consistente em:
   - `pyproject.toml` (`version = "0.3.1"`)
   - `Magi_source/native/CMakeLists.txt` (`project(magi VERSION 0.3.1 ...)`)
   - `Magi_source/native/python/magi.py` (checagem `magi_version()`)
3. Rode uma pré-visualização local do filtro de deploy:
   ```sh
   python3 tools/promote_to_main.py --dry-run
   ```

### Opção A — Promoção direta pelo terminal (rápida)
```sh
# Atualiza a branch local main com a árvore filtrada de experimental e envia para origin/main
python3 tools/promote_to_main.py --mode main --push
```
- O script lê `.deployignore`, monta uma árvore Git limpa sem tocar no seu working directory, cria um commit linear sobre `main` e faz `git push origin main`.
- Assim que `main` recebe o push, o workflow `.github/workflows/release.yml` executa o build Python + nativo (Linux e macOS) e publica automaticamente a **GitHub Release** (`v<versão>` se ainda não existir, ou atualiza `deployed-latest` caso a versão em `pyproject.toml` já tenha uma release).

### Opção B — Promoção via Pull Request (revisão formal)
Pelo terminal local:
```sh
python3 tools/promote_to_main.py --mode pr --push
gh pr create --base main --head promote/to-main --fill
```
Ou diretamente pela interface web do GitHub:
1. Acesse **Actions → Promote Experimental to Main → Run workflow** (branch `experimental`).
2. *(Pré-requisito único no repositório)*: habilite **Settings → Actions → General → Workflow permissions → Allow GitHub Actions to create and approve pull requests** para o bot poder abrir o PR automaticamente.
3. Revise e faça merge do PR para `main`; o workflow **Release MAGI** publicará os artefatos automaticamente.

---

## 5. Artefatos gerados na Release da `main`

Cada publicação bem-sucedida de `.github/workflows/release.yml` anexa na GitHub Release:
- `magi_model-<versão>-py3-none-any.whl` (pacote Python puro `magi` + `Magi_source` Python)
- `magi_model-<versão>.tar.gz` (código-fonte Python + fontes C++17 para recompilação)
- `magi-native-linux-x86_64.tar.gz` (biblioteca compartilhada `.so`, headers e `magi-cli`)
- `magi-native-macos.tar.gz` (biblioteca compartilhada `.dylib`, headers e `magi-cli`)
- `SHA256SUMS.txt` (checksums SHA-256 de todos os arquivos)
