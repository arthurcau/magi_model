<!-- MAGI — Define o local dos testes experimentais. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->
# Testes experimentais (`experimental`)

Este diretório existe **apenas na branch `experimental`** (listado em `.deployignore`) e concentra testes de features experimentais, ferramentas de desenvolvimento e scripts em `debug/` e `experiments/`.

Regras:
- Os testes devem executar offline, usando dados sintéticos ou fixtures locais.
- A suíte de produção permanece em `tests/legacy/` e `tests/native/`.
- Quando uma feature experimental for estabilizada para deploy, mova sua implementação para `Magi_source/` / `magi/` e seus testes de regressão para `tests/legacy/` ou `tests/native/` antes da promoção para `main`.
