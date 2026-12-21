<!-- MAGI — Documenta README. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->

# MAGI

Modelo atmosférico vertical organizado em BALTHASAR (aquisição), MELCHIOR
(climatologia e estatística) e CASPER (síntese e física).

## Comece aqui

- [Mapa da arquitetura e guia de manutenção](docs/ARCHITECTURE.md): implementações, responsabilidades, dependências e testes.
- [Implementação nativa](native/README.md): compilação C++17, API C e integração Python.
- [Pipeline nativo](native/docs/PIPELINE.md): comandos e exemplos.
- [Conformidade e limitações](native/docs/CONFORMANCE.md): estado da implementação parcial.

## Organização do repositório

| Local | Papel |
|---|---|
| `native/` | Implementação C++17 com API C, binding ctypes e pipeline Python |
| `MAGI_App.py`, `MAGI_App.ipynb` e módulos Python da raiz | Protótipo legado e sua orquestração |
| `magi/` | Extensões Python de ensembles, exportação RocketPy e visualização |
| `tests/` | Testes do código Python da raiz e de suas extensões |
| `native/tests/` | Testes do núcleo, ABI, binding e pipeline nativo |
| `figures/` | Artefatos gráficos gerados |
| `capabilities.md`, `contexto_atual_magi.md` | Documentação histórica do protótipo |

O protótipo não chama automaticamente a biblioteca nativa. As duas implementações
têm contratos e testes próprios; resultados equivalentes não devem ser presumidos.
