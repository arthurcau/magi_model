<!-- MAGI — Documenta CONFORMANCE. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->

# Revisão de conformidade com o documento

## Parecer

A versão 0.2 implementa parte substancial do núcleo vertical e um pipeline funcional, mas **não cumpre integralmente todos os objetivos, métodos e critérios de aceitação do PDF**. Existência de código, aprovação de testes pontuais e conformidade integral são estados distintos. A matriz REQUIREMENTS.md descreve capacidades; suas marcações não equivalem a aceite integral dos requisitos.

Esta revisão foi feita por inspeção do PDF extraído, fontes, testes e documentação. Não houve nova execução de testes nesta revisão; as execuções anteriores permanecem registradas em VERIFICATION.md.

## Capacidades presentes

- Separação BALTHASAR/MELCHIOR/CASPER, com interfaces compartilhadas.
- Núcleo C++17 e ABI C; aquisição e CLI em Python.
- Open-Meteo e IGRA local, normalização, interpolação temporal e rejeição de cobertura insuficiente.
- PCHIP em u/v/T/UR/ln(p), camada superficial regularizada, q/Tv/densidade, cisalhamento e diagnóstico hipsométrico.
- Covariância padronizada, tratamento de componentes constantes, percentis de velocidade e métricas de pares fornecidos.
- Ensembles gaussianos com semente, pressão reconstruída, rejeição e limite de tentativas; qualidade probabilística NOT_ESTIMATED.
- Exportação, hashes e documentação de contratos.

## Lacunas do escopo corrente

| Referência | Constatação no código | Consequência |
|---|---|---|
| §5.2.1 | `python/balthasar/acquisition.py`: limiar usa literalmente 86400 segundos | O parâmetro operacional de seleção de endpoint não é configurável, como solicitado |
| §4.6.2, §5.6 | `src/casper/ensemble.cpp`: todos os membros são acumulados em um vetor; a camada Python também materializa toda a saída | Não há geração incremental com consumo/liberação por membro nem reutilização pública da fatoração entre chamadas |
| §5.7, RQ-02 | Origem/idade/distância ficam principalmente no metadado de coluna; somente método vertical está em cada amostra | Proveniência por nível/variável não está integralmente representada |
| §5.2.2, RQ-02 | IGRA ordena `rows`, mas mantém `level_flags` na ordem original e sem identificador de nível | A associação flag↔nível pode ser perdida para entradas fora de ordem |
| RQ-01/RQ-03 | Saídas de estatística e ensemble não registram diretamente a versão do MAGI nem versão Eigen/build; hashes apontam para outros artefatos | Reprodução depende de informações externas, com rastreabilidade incompleta |
| §5.2.1/§5.3.2 | Dados de superfície são adquiridos, mas não entram na reconstrução de níveis completos | Consultas próximas do solo podem falhar mesmo havendo informações superficiais; falta tratamento validado das alturas distintas |
| §5.4 | Verificação exige CSV já pareado; seleção de população histórica e compatibilidade espaço-temporal dependem do usuário | Não há fluxo completo de validação observacional automática |
| §4.8 | Testes cobrem poucos perfis sintéticos e uma consulta Open-Meteo; IGRA real não foi validado nesta sessão | Evidência insuficiente para aceitar integralmente leitores, PCHIP em casos gerais e comportamento estatístico |
| RC-05 | Tempo de uma consulta registrado, sem benchmark sistemático de RSS/escala | Metas e consumo real de recursos ainda não verificados |
| §2.1.1 | A API não recebe w e sempre o retorna ausente | Não preserva vento vertical quando uma futura fonte o disponibilizar |

Também falta conferir sistematicamente identidade geográfica de arquivos Open-Meteo locais contra a consulta, robustez de entradas malformadas e comportamento de instalação/distribuição da CLI. O CMake instala biblioteca e headers; não instala os módulos Python.

## Escolhas alternativas, sem equivalência automática

- Contração com alpha configurável não é Ledoit–Wolf automático. O PDF o apresenta como alternativa; a escolha implementada deve permanecer explícita.
- Fatoração de covariância dimensional externa é uma opção prevista no §5.5; não equivale à decomposição padronizada e sua retenção de variância depende das unidades.
- Aquisição/CLI Python e núcleo C++ representam uma arquitetura híbrida documentada. Não constituem entrega de todo o sistema como biblioteca nativa independente de Python.

## Extensões previstas que não existem ainda

Campo 4D e consulta horizontal/temporal de campos, ERA5/GRIB e outras fontes, descoberta/download automático IGRA, fusão observacional e calibração probabilística. O documento classifica várias dessas capacidades como evolutivas; sua ausência não deve ser confundida com defeito de uma etapa vertical, mas impede afirmar que todos os objetivos do projeto foram alcançados.

## Estado da documentação

Existem ARCHITECTURE.md, API.md, NUMERICS.md, PIPELINE.md, REQUIREMENTS.md e VERIFICATION.md. Cobrem arquitetura, unidades, equações, memória, erros, formatos e execução. Ainda não formam uma documentação final auditada: faltam esquemas JSON formais com validação completa, contratos de todos os campos de proveniência, evidências por critério de aceitação e revisão das declarações de conformidade. Em particular, não chamar a documentação de impecável ou a implementação de plenamente conforme enquanto essas lacunas permanecerem.
