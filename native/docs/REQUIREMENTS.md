<!-- MAGI — Documenta REQUIREMENTS. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->

# Rastreabilidade — versão 0.2

**Ressalva de auditoria:** as marcações abaixo indicam presença de funcionalidades, não conformidade integral. Há lacunas adicionais no escopo corrente documentadas em [CONFORMANCE.md](CONFORMANCE.md), que prevalece sobre qualquer leitura de aceite completo desta matriz.

Fonte: `specification.pdf`, tabelas 4.1–4.5 e §§5.2–5.7. “Implementado” refere-se ao escopo abaixo, não a validação meteorológica nem à conclusão das extensões 4D.

| ID | Estado e evidência |
|---|---|
| RF-01 | Implementado: aquisição HTTP Open-Meteo, respostas locais e leitor IGRA local; testes de transporte simulado, unidades, tempo e seleção |
| RF-02 | Implementado para coluna: posição, UTC, elevação e grade CLI configuráveis; domínio 4D evolutivo |
| RF-03 | Implementado nos adaptadores: SI, UTC, vento ENU, geopotencial→geométrica→AGL |
| RF-04 | Implementado: ABI documentada, JSON/CSV e ausência explícita |
| RF-05 | Implementado: biblioteca/API C, CLI Python, CSV e JSON com metadados |
| RF-06 | Implementado para sintéticos: classe e hipóteses explícitas; ingestão de ensembles nativos não implementada, jamais simulada |
| RF-07 | Implementado: cobertura, rejeição de candidatos e fallback IGRA→previsão somente explícito |
| RF-08 | Evolutivo: campo espaço-temporal não implementado |
| RF-09 | Evolutivo: ERA5/GRIB não implementados |
| RF-10 | Evolutivo: fusão observacional não implementada |
| RN-01 | Implementado: contratos SI, referência vertical e UTC |
| RN-02 | Implementado: validação nativa e rejeição física dos membros |
| RN-03 | Implementado: fechamento e resíduos; interpretação meteorológica depende de validação externa |
| RN-04 | Implementado: PCHIP, cobertura e políticas descritas em NUMERICS.md/PIPELINE.md |
| RN-05 | Parcial: tempos nativos registrados; resolução horizontal desconhecida fica null, não recebe espaçamento da grade |
| RN-06 | Implementado: variabilidade histórica distinta de erro de previsão, hipótese gaussiana e parâmetros registrados |
| RN-07 | Implementado: ausência não é zero, superfície preservada em alturas próprias |
| RC-01 | Implementado: biblioteca local C++17 e pipeline Python sem serviço computacional obrigatório |
| RC-02 | Implementado para coluna/estatística: estimativas conservadoras e limites; RSS não é limitado rigidamente |
| RC-03 | Implementado: erros HTTP explícitos, modo stored_response/local_file, aquisição preservada |
| RC-04 | Implementado: Eigen, compilação, ABI, CLI e reprodução documentados |
| RC-05 | Parcial: duração de consulta registrada; benchmark de RSS e grandes domínios permanece pendente |
| RQ-01 | Implementado no pipeline: versão, configuração, fonte e hash das entradas |
| RQ-02 | Implementado: classe de origem e método vertical separados, flags IGRA e exclusões |
| RQ-03 | Implementado: semente, RNG, distribuição, retenção, tentativas e rejeições |
| RQ-04 | Implementado: respostas brutas preservadas na aquisição, SHA-256 de entradas; arquivos locais permanecem responsabilidade do operador |
| RQ-05 | Implementado: probabilistic_quality=NOT_ESTIMATED, limitações documentadas |

## Diferenças e limites explicitamente adotados

- Aquisição e CLI em Python; física, covariância e ensembles no C++17/API C. Não há aquisição HTTP nativa exposta em C.
- Regularização configurável por contração para identidade, sem estimador automático Ledoit–Wolf. O PDF descreve Ledoit–Wolf como alternativa.
- Caminho de ensemble usa covariância dimensional externa, opção prevista no §5.5; retenção dimensional não é retenção em coordenadas padronizadas.
- Produtos superficiais de alturas diferentes não são fundidos sem um modelo específico. Consultas podem falhar perto do solo por cobertura insuficiente.
- Métricas recebem pares já alinhados; pareamento observacional automático, independência dos dados e calibração permanecem responsabilidade de uma campanha de validação.
- IGRA usa horário sinótico nominal e limites explícitos de idade/distância; descoberta e download automático ficam para etapa posterior do documento.

## Evidências

`tests/core.cpp`: física e cobertura. `tests/abi.c`: ABI C e atomicidade da saída. `tests/binding.py`: integração Python. `tests/pipeline.py`: HTTP simulado, normalização temporal, vento circular, rejeição de unidades, seleção IGRA por cobertura, estatística com componentes constantes, PSD, repetição por semente, CLI ponta a ponta e métricas circulares. `VERIFICATION.md` registra o ambiente e limitações. Verificação numérica não demonstra acurácia meteorológica; continuam necessários dados observacionais independentes, testes de representatividade e ensaios maiores.
