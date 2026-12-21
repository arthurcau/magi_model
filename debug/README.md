<!-- MAGI — Orienta utilitários de debug e diagnóstico na branch experimental. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->
# Debug e Diagnóstico (`experimental`)

Este diretório existe **apenas na branch `experimental`** (listado em `.deployignore`) e nunca é promovido para a branch `main` (deployed).

Use este espaço para:
- Scripts de inspeção do ambiente e da biblioteca compartilhada nativa (`libmagi.dylib` / `libmagi.so`).
- Ferramentas de diagnóstico físico/numérico e benchmarks locais.
- Reproduções isoladas de bugs e inspeção de caches/perfis.

## Scripts disponíveis

- **`debug/inspect_env.py`**: verifica ambiente Python, API pública `magi`, dependências opcionais e carregamento do núcleo C++17.
- **`debug/native_profile_check.py`**: executa uma reconstrução sintética no núcleo nativo e exibe parâmetros verticais e resíduos hidrostáticos para depuração.

```sh
python3 debug/inspect_env.py
python3 debug/inspect_env.py --library /tmp/libmagi.dylib
python3 debug/native_profile_check.py --library /tmp/libmagi.dylib
```
