<!-- MAGI — Documenta MIGRATION. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->

# Migração para o repositório independente

Em 21/12/2026, o conteúdo de `Flight_Dynamics_Antares/MAGI/` foi transferido para a raiz de `magi_model`. A implementação nova permanece em `Magi_source/native/`; os arquivos Python legados continuam na raiz e não passam automaticamente a utilizar a biblioteca nativa.

O histórico Git do destino e as configurações locais da IDE foram preservados. Não foi feito commit nem push. A origem não foi removida. Os comandos da documentação foram ajustados de `MAGI/Magi_source/native/` para `Magi_source/native/`.

## Estado transferido

O trabalho de correção e validação permanece em andamento. A migração não certifica conformidade física nem conclusão das pendências. A última configuração CMake tentou exigir Eigen 3.3 e rejeitou o Eigen 5.0.0 instalado; corrigir e testar a descoberta da dependência é o próximo passo de build. Os benchmarks independentes e a atualização do parecer de conformidade ainda precisam ser concluídos. Consultar CONFORMANCE.md e VERIFICATION.md, distinguindo resultados anteriores das alterações mais recentes.

## Separação entre API e motor

O motor agora reside em `Magi_source/`: protótipo em `legacy/`, extensões em
`extensions/` e núcleo C++ com integração Python em `native/`. O pacote público
`magi/` encaminha chamadas ao motor. A aplicação e os testes importam essa API.
Execute a CLI com `python3 -m magi.cli`; imports internos isolados por `sys.path`
não são mais suportados. Consulte `docs/ARCHITECTURE.md` na raiz do projeto.
