<!-- MAGI — Apresenta o projeto e seus pontos de entrada. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->
# MAGI

Modelo atmosférico vertical com BALTHASAR (aquisição), MELCHIOR (climatologia e
estatística) e CASPER (síntese e física).

## Branches do repositório

- **`main` (deployed)**: versão estável, testada e validada. Contém apenas o motor (`Magi_source/`), a API pública (`magi/`), as suítes de regressão/nativas (`tests/legacy/`, `tests/native/`), documentação técnica e workflows de CI/Release.
- **`experimental`**: branch de desenvolvimento e testes. Contém tudo da `main` mais `experiments/`, `debug/`, `tests/experimental/`, `docs/archive/` e ferramentas de promoção para deploy.

## Estrutura principal

- **`Magi_source/`**: motor completo, com implementações Python e núcleo C++17.
- **`magi/`**: API pública Python que encaminha chamadas ao motor.
- **`tests/legacy/` e `tests/native/`**: suítes de regressão Python e testes C++17 / ABI C / binding.
- **`experiments/` e `debug/`** *(apenas em `experimental`)*: aplicações exploratórias, protótipos e scripts de diagnóstico.

Comece pelo [guia de arquitetura e instalação](docs/ARCHITECTURE.md) e veja
[desenvolvimento, promoção e deploy](docs/DEVELOPMENT.md). Consulte também o
[núcleo nativo](Magi_source/native/README.md) e seus
[exemplos de CLI](Magi_source/native/docs/PIPELINE.md).

```python
from magi import Magi
model = Magi('/caminho/para/libmagi.dylib')
```

O protótipo e o núcleo nativo têm contratos distintos. A separação entre API e motor
permite evoluir implementações preservando os contratos usados pelas aplicações.
A implementação nativa permanece parcial; veja a
[conformidade](Magi_source/native/docs/CONFORMANCE.md).
