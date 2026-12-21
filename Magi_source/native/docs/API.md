<!-- MAGI — Documenta API. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->

# Contrato de integração — MAGI 0.2.0 / ABI 1

Estado: núcleo vertical sem calibração meteorológica. Este arquivo descreve a ABI vertical 1, preservada. As funções adicionais de estatística e ensemble e o transporte de proveniência estão documentados em PIPELINE.md.

## Linguagem, representação e compatibilidade

O núcleo usa C++17; `include/magi/magi.h` é compilável em C11 e C++. A interface C usa linkage C, `double`, `size_t` e `int32_t`. Não utiliza classes, exceções, STL, strings ou alocadores na fronteira. O layout é o layout nativo do compilador: não aplicar packing. Compilador, arquitetura e biblioteca devem compartilhar ABI. As estruturas não são um formato de arquivo nem um protocolo de rede. Em Python, utilizar o binding `python/magi.py`, com `ctypes.Structure` e alinhamento padrão.

`magi_version()` retorna uma string estática UTF-8 que não deve ser liberada. A versão desta distribuição é `0.2.0`. `MAGI_ABI_VERSION` é 1. Alterações incompatíveis de estruturas ou assinaturas exigirão uma nova ABI; a evolução não autoriza mudar silenciosamente a ordem dos campos. O binding verifica a versão exata nesta fase experimental.

## Propriedade e ciclo de vida

`magi_reconstruct(config, levels, level_count, grid, grid_count, output, error, error_capacity)` é síncrona. Todos os buffers pertencem ao chamador, permanecem válidos até o retorno e não podem se sobrepor. `output` deve conter espaço para `grid_count` elementos. Nenhum ponteiro é retido. Não existe função de liberação porque a API não transfere alocações ao chamador. A função C++ `magi::reconstruct` retorna um `std::vector` proprietário.

O núcleo primeiro calcula em armazenamento temporário e só copia a saída após sucesso completo. Em erro, `output` permanece inalterado; não consumir seus valores como resultado da chamada que falhou. `error` recebe uma mensagem terminada em NUL, truncada conforme a capacidade. Pode ser NULL somente quando `error_capacity == 0`. No sucesso, a mensagem é vazia. Buffers inválidos ou capacidades falsas não podem ser detectados pela biblioteca e violam o contrato do chamador.

Não há estado global mutável, rede, arquivos ou gerador aleatório neste módulo. Chamadas concorrentes com buffers independentes são permitidas. Exceções não atravessam a API C. A API C++ lança `magi::Error`; falhas de alocação também podem lançar `std::bad_alloc`.

## Entradas

Cada `magi_level` contém, nesta ordem: altura AGL em m, pressão em Pa, temperatura em K, umidade relativa em %, vento para leste em m/s e vento para norte em m/s. São necessários pelo menos dois níveis completos. Não enviar hPa, Celsius, velocidade/direção ou alturas geopotenciais como se fossem essas variáveis.

O núcleo ordena uma cópia dos níveis por altura; alturas duplicadas e pressão não estritamente decrescente são erros. Níveis subterrâneos, valores ausentes ou não finitos são rejeitados. Cabe ao adaptador identificar e registrar níveis removidos antes da chamada. A grade solicitada deve ter pelo menos dois valores finitos, não negativos e estritamente crescentes. O núcleo aceita espaçamento irregular; um gerador de malha uniforme poderá ser construído sobre essa interface.

A temperatura suportada nesta versão é 173,15 a 333,15 K; pressão deve ser positiva, UR entre 0 e 100%, pressão parcial de vapor estritamente menor que pressão total. Esse domínio computacional não certifica acurácia da parametrização de saturação em toda a faixa.

`magi_config` contém elevação MSL [m], rugosidade [m], extensão superficial máxima [m], gravidade constante [m/s²] e orçamento de workspace [bytes]. Os defaults são 0, 0,03, 50, 9,80665 e 256 MiB. Elevação zero é somente default de construção: o integrador deve fornecer a elevação real. Rugosidade e gravidade devem ser finitas e positivas; extensão superficial finita e não negativa. O chamador deve registrar cenário do terreno e valores utilizados.

`magi_workspace_bytes(n,m)` estima conservadoramente os buffers internos mais 4096 bytes de margem; retorna `SIZE_MAX` em dimensões inválidas/overflow. Não mede RSS, overhead do runtime, buffers do chamador ou saída da interface C++. O limite é verificado antes da alocação principal; não representa um limite rígido de memória do processo.

## Saídas e ausência

`magi_sample.primary` preserva a convenção de entrada. Altitude MSL = elevação + AGL. Umidade específica [kg/kg], densidade [kg/m³], velocidade [m/s], direção meteorológica de origem [graus em 0..360), velocidade vertical [m/s], cisalhamento [s⁻¹] e resíduo hipsométrico [adimensional] completam a saída.

A direção é NaN quando a velocidade horizontal é exatamente zero. `w_up_mps` é sempre NaN nesta versão: a entrada não inclui vento vertical. O último resíduo hipsométrico é NaN porque não existe intervalo superior. NaN não significa zero nem erro estimado nulo. Exportadores JSON devem representar NaN como `null`, nunca como extensão JSON não padronizada.

`vertical_method`: 0 = nó de origem; 1 = PCHIP; 2 = camada superficial modelada. Isso identifica o tratamento vertical, não a classe meteorológica da fonte. Um nó de previsão continua previsão. Fonte, produto, latitude, longitude, inicialização, validade, aquisição, hash do arquivo, resolução nativa e fallback devem ser mantidos pelo adaptador externo; a API vertical não transporta esses metadados; o pipeline 0.2 os mantém no artefato JSON.

## Erros

| Código | Significado |
|---|---|
| 0 | Sucesso integral |
| 1 | Ponteiro/configuração/grade inválidos |
| 2 | Estado físico inválido, duplicidade, inversão de pressão ou overflow numérico |
| 3 | Cobertura vertical insuficiente |
| 4 | Orçamento excedido, dimensões excessivas ou falha de alocação |
| 5 | Falha interna inesperada |

Mensagens são diagnósticas e não devem ser usadas como identificadores estáveis. Não existe fallback implícito. O chamador decide qualquer nova tentativa e registra a mudança de fonte/configuração.
