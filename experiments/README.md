<!-- MAGI — Orienta o uso de experimentos isolados do deploy. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->
# Experimentos

Aplicações exploratórias, notebooks e protótipos não distribuídos ficam aqui.
Execute a partir da raiz após instalar `pip install -e '.[legacy,test,notebook]'`:

```sh
python -m experiments.MAGI_App
python experiments/build_notebook.py
```

O aplicativo pode acessar serviços externos e gerar arquivos; não é um teste automatizado.
Novos experimentos devem importar a API `magi`, ter testes em `tests/experimental/`
e usar dados sintéticos ou fixtures locais. Para promover um algoritmo, mova sua
implementação para `Magi_source/`, exponha o contrato em `magi/` e acrescente testes
de regressão. Não copie o motor inteiro para este diretório.
