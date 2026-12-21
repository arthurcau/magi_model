<!-- MAGI — Define desenvolvimento, validação, promoção e deploy. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->
# Desenvolvimento, Promoção e Deploy

O repositório utiliza duas branches principais com papéis bem definidos:

- **`experimental`**: desenvolvimento contínuo, features experimentais, suítes de testes (`tests/`), protótipos (`experiments/`), utilitários de diagnóstico (`debug/`), dados de validação e documentos históricos (`docs/archive/`).
- **`main` (deployed)**: versão limpa, já testada e validada na `experimental`. Contém apenas os arquivos de produção, documentação e automação de build/Release, filtrados a partir de `.deployignore` (sem `tests/`, `experiments/`, `debug/` ou rascunhos).

| Diretório / Arquivo | Onde existe | Entra no deploy (`main` / Release)? |
|---|---|---|
| `Magi_source/` (exceto `native/validation/`) | `main` e `experimental` | Sim (Python no wheel; C++17 compilado em Release) |
| `magi/` | `main` e `experimental` | Sim |
| `tools/check_wheel.py` | `main` e `experimental` | Sim (ferramenta de CI, fora do `.whl`) |
| `docs/` (exceto `docs/archive/`) | `main` e `experimental` | Sim |
| `tests/` (`legacy/`, `native/`, `experimental/`) | Apenas `experimental` | Não (validam antes da promoção) |
| `experiments/` | Apenas `experimental` | Não |
| `debug/` | Apenas `experimental` | Não |
| `docs/archive/` | Apenas `experimental` | Não |
| `Magi_source/native/validation/` | Apenas `experimental` | Não |
| `build/`, `dist/` | Ignorados pelo Git | Apenas os artefatos publicados na Release |

## Rotina local (na branch `experimental`)

```sh
python3 -m pip install -e '.[legacy,test,notebook]'
python3 -m pytest
cmake -S Magi_source/native -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native
ctest --test-dir build/native --output-on-failure
```

Sem `cmake` instalado localmente (macOS com Apple Clang + Eigen3):

```sh
clang++ -std=c++17 -Wall -Wextra -Wpedantic -Werror -I Magi_source/native/include Magi_source/native/src/casper/vertical.cpp tests/native/core.cpp -o /tmp/magi-core-test && /tmp/magi-core-test
clang++ -std=c++17 -dynamiclib -I Magi_source/native/include -I /usr/local/include/eigen3 Magi_source/native/src/casper/vertical.cpp Magi_source/native/src/casper/ensemble.cpp Magi_source/native/src/melchior/covariance.cpp -o /tmp/libmagi.dylib
python3 tests/native/binding.py /tmp/libmagi.dylib
python3 tests/native/pipeline.py /tmp/libmagi.dylib
```

Scripts de debug disponíveis em `experimental`:

```sh
python3 debug/inspect_env.py --library /tmp/libmagi.dylib
python3 debug/native_profile_check.py --library /tmp/libmagi.dylib
```

## Como fazer deploy saindo da `experimental`

### Opção 1: Pelo GitHub Actions (recomendado)

1. Garanta que os checks de `.github/workflows/validate.yml` passaram na branch `experimental`.
2. *(Configuração única no repositório)*: em **Settings → Actions → General → Workflow permissions**, habilite **Allow GitHub Actions to create and approve pull requests**.
3. No GitHub, acesse **Actions → Promote Experimental to Main → Run workflow** (escolhendo a branch `experimental`).
4. O workflow executa toda a suíte na `experimental`, filtra os arquivos listados em `.deployignore`, valida o build já filtrado e abre um Pull Request (`promote/to-main` → `main`).
5. Ao aprovar e fazer merge do PR na `main`, o workflow `.github/workflows/release.yml` valida o build no Linux e no macOS e publica automaticamente a **GitHub Release** com:
   - Wheel Python (`.whl`) e sdist (`.tar.gz`)
   - Pacotes nativos C++17 (`magi-native-linux-x86_64.tar.gz` e `magi-native-macos.tar.gz`)
   - Arquivo `SHA256SUMS.txt`

### Opção 2: Pelo terminal local

Use `tools/promote_to_main.py` estando na branch `experimental`:

```sh
# Pré-visualizar exatamente o que mudaria na main sem alterar nada:
python3 tools/promote_to_main.py --dry-run

# Gerar branch limpa `promote/to-main` e enviar para abrir PR no GitHub:
python3 tools/promote_to_main.py --mode pr --push
gh pr create --base main --head promote/to-main --fill

# Ou atualizar a branch main diretamente (o workflow Release MAGI publica a Release automaticamente):
python3 tools/promote_to_main.py --mode main --push

# Opcionalmente, criando uma tag explícita de versão:
python3 tools/promote_to_main.py --mode main --tag v0.3.1 --push
```

> Ao incrementar uma versão para release, atualize também `version` em `pyproject.toml`, `project(magi VERSION ...)` em `Magi_source/native/CMakeLists.txt` e a checagem `magi_version()` em `Magi_source/native/python/magi.py`.
>
> Nunca faça `git merge experimental` diretamente na `main`, pois isso traria `tests/`, `experiments/` e `debug/` para a branch de deploy. Sempre use o workflow **Promote Experimental to Main** ou `tools/promote_to_main.py`.
