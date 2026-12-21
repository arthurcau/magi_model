<!-- MAGI — Documenta PIPELINE. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->

# Pipeline 0.2 — aquisição, estatística, ensembles e CLI

A separação física dos módulos e suas dependências está em [ARCHITECTURE.md](ARCHITECTURE.md).

## Organização e dependências

CASPER e o cálculo de covariância de MELCHIOR são C++17. A API adicional está em `include/magi/statistics.h`; usa os mesmos códigos de erro, buffers pertencentes ao chamador e linkage C da ABI 1. A aquisição BALTHASAR e a CLI são adaptadores Python 3.9+ com biblioteca padrão, chamando o núcleo por ctypes. Não há dependência de NumPy, pandas ou RocketPy. O novo código C++ requer Eigen3 >=3.3 para álgebra linear; CMake usa `find_package(Eigen3 ... NO_MODULE)`.

Essa distribuição mantém biblioteca nativa/API C e fornece a CLI via Python. Uma aplicação exclusivamente C/C++ pode usar reconstrução, covariância e ensembles diretamente; para aquisição, deve chamar o adaptador Python ou implementar seu próprio transporte usando os contratos abaixo. A aquisição não é apresentada como símbolo nativo C nesta versão.

## Aquisição Open-Meteo

`balthasar.acquire` solicita os 13 níveis de pressão entre 1000 e 250 hPa e os campos superficiais especificados no §5.2.1. Modelos: `best_match`, `ecmwf_ifs025`, `gfs_seamless`. A seleção forecast/historical-forecast usa diferença estritamente superior a 24 h entre referência e validade; a referência pode ser fixada pela CLI. HTTP tem timeout de 30 s, limite de 32 MiB e erro explícito. Não há fallback automático de rede para cache. `--input` solicita deliberadamente reprodução de arquivo local; `--download` exige criar arquivo novo.

Resposta bruta e sidecar `.meta.json` preservam URL, instante de aquisição, modelo solicitado e tipo de produto. SHA-256 dos bytes brutos é calculado durante leitura. Inicialização do modelo permanece `null` quando não fornecida: tempo de geração da resposta HTTP não é inicialização meteorológica. O endpoint histórico produz previsão histórica, não reanálise. Na falta do sidecar, a origem do arquivo é identificada, mas os metadados de aquisição não são inventados.

O leitor exige UTC, vetores temporais ordenados e comprimento compatível, unidades °C, %, m/s, graus e m. Valores incompletos removem o nível inteiro, com registro. Níveis abaixo do terreno são excluídos. Altura geopotencial vira geométrica por `Re*H/(Re-H)`, `Re=6371000 m`, antes de subtrair a elevação configurada. Interpolação temporal é linear entre horários adjacentes, com conversão prévia do vento para u/v; nenhuma extrapolação temporal é aceita.

Os dados de 2 m, 10 m e superfície são preservados com suas alturas nativas nos metadados, **sem formar artificialmente um nível conjunto**. A reconstrução utiliza os níveis completos de pressão. Portanto, uma consulta próxima ao solo pode falhar se o primeiro nível de pressão estiver mais de 50 m acima do início solicitado. Isso é falha de cobertura explícita, não uma previsão superficial fabricada. A extensão superficial admitida continua a ser a do §5.3.2. Fusão entre medidas de alturas distintas requer método adicional validado.

## IGRA local

Entrada: arquivo IGRA v2 de registros fixos descompactado. Campos são extraídos pelas posições documentadas no formato, não por separação de espaços. `-8888` e `-9999` são ausência/rejeição. Flags P/Z/T em branco, A ou B são aceitas e preservadas; outros flags excluem o nível. Umidade ausente pode ser reconstruída da depressão de ponto de orvalho válida, registrando a conversão. Vento calmo permite direção ausente; para vento não nulo ela é obrigatória.

A seleção utiliza horário sinótico nominal UTC do cabeçalho. O horário de lançamento bruto é preservado, mas não utilizado para alterar a validade. Cabeçalhos com hora 99 ou localização ausente não são candidatos. A idade é a diferença absoluta entre consulta e horário sinótico, portanto observações posteriores podem ser usadas em análise retrospectiva dentro do limite solicitado. Distância usa haversine esférica. Limites de idade e distância são obrigatórios na CLI IGRA, sem defaults universais.

Candidatos elegíveis são ordenados por idade e depois distância. Cada candidato deve também passar pela reconstrução/cobertura; a falha de um não bloqueia os seguintes. Apenas `--fallback arquivo.json` autoriza substituição por previsão Open-Meteo, registrada com motivos. Não há download automático de estações IGRA nesta etapa, conforme §5.2.2. O arquivo fonte e seu hash permitem recuperar níveis excluídos e flags originais.

## Estatística

A CLI `stats` recebe perfis `magi.profile.v1`. O primeiro fornece a grade comum. Perfis em grades diferentes são reconstruídos com extensão superficial desativada; os sem cobertura são excluídos. Perfis que já contêm camada superficial modelada também são excluídos. Somente vetores completos entram na estimativa, e são exigidas pelo menos duas amostras. Fontes e exclusões são registradas.

Ordem: todos os u, todos os v, todos os T, todos os q, dimensão D=4L. A média é amostral e a variância utiliza H-1. Componentes constantes permanecem com covariância zero. Componentes variáveis são padronizadas por seus desvios-padrão; estima-se `Cy=Y'Y/(H-1)` e aplica-se `(1-alpha)Cy + alpha I` no subespaço variável. A recuperação dimensional é `Cx=D Cy D`. `--shrinkage` fixa alpha em [0,1], default 0. **Não é um estimador automático Ledoit–Wolf**: o documento o oferece como alternativa, e esta versão expõe regularização explícita com parâmetro registrado.

Percentis de vento são calculados sobre as velocidades de cada amostra, com interpolação linear no índice `(H-1)p`, nunca combinando percentis de u e v. A população é rotulada como variabilidade histórica; o usuário deve selecionar fontes, intervalo e regime comparáveis. Arquivos de entrada preservados pelos hashes carregam localização, validade e seleção originais. Misturar populações sem análise de representatividade continua sendo erro metodológico do experimento, não algo que um teste numérico resolve.

`verify` aceita CSV de pares `predicted,observed` já alinhados pelo chamador em posição, tempo, altitude, variável e condição. Calcula viés, MAE, RMSE e P90 absoluto. `--circular` reduz o erro a [-180,180). Valores vazios/não finitos são excluídos e contados; direção calma deve ser ausente. O comando não realiza pareamento meteorológico automático e não atesta independência dos dados de validação.

## Ensembles

A entrada é covariância dimensional externa D×D, em row-major. Não é padronizada novamente. O solver simétrico Eigen verifica finitude e simetria com tolerância `1e-10*max(1,max_abs(C))`; autovalores abaixo de menos essa tolerância são rejeitados, pequenos negativos numéricos são zerados. Modos decrescentes são retidos até atingir a fração `--retain` da soma dos autovalores dimensionais. Portanto a retenção dimensional é dependente de unidades; usar 1 mantém todos os modos, default recomendado para este caminho. Não interpretar essa retenção como a da covariância padronizada.

A geração é gaussiana, com `std::mt19937_64` e Box–Muller explícito, dois uniformes por normal, 53 bits, intervalo aberto. Semente, algoritmo, parâmetros e hashes das entradas são registrados. Reprodutibilidade é numérica na mesma cadeia de ferramentas; sinais/autovetores degenerados e transcendentes podem diferir entre plataformas.

Cada amostra perturba somente u,v,T,q. A pressão no primeiro nível é fixada no perfil nominal; níveis seguintes usam integração hipsométrica com Tv médio dos extremos, constante g configurada. UR é rederivada de q,p,T; densidade, vento, cisalhamento e resíduos são recalculados pelo núcleo. Temperatura fora de 173,15..333,15 K, q fora de [0,1), UR>100% e estados não finitos são rejeitados, sem clipping. `--max-attempts` limita o custo; falha não retorna conjunto parcial. O ponteiro `attempts` é atualizado quando se esgota o limite; `output` permanece inalterado. Rejeição altera a distribuição efetiva e é contabilizada.

O conjunto é `synthetic_ensemble`, qualidade probabilística `NOT_ESTIMATED`, sem nota operacional. A versão não baixa ensembles nativos de centros produtores nem apresenta sintéticos como nativos.

## Formatos e execução

Formatos JSON: `magi.profile.v1`, `magi.statistics.v1`, `magi.ensemble.v1`, `magi.verification.v1`. Perfis incluem metadados, configuração e linhas numéricas. CSV usa nomes dos campos SI da API e ausência como célula vazia. JSON usa `null`. Ensembles são member-major. Covariâncias são arrays row-major. Arquivos existentes não são sobrescritos. Uma falha de escrita pode deixar um arquivo parcial: descartar artefatos de uma chamada encerrada com código não zero. A CLI retorna 0 em sucesso e 2 em erro de dados, aquisição ou argumentos processados.

Exemplos a partir da raiz (coordenadas/horários são parâmetros do experimento):

```sh
python3 native/python/magi_cli.py --library /tmp/libmagi.dylib query --source open-meteo --input resposta.json --latitude -21.89 --longitude -49.02 --elevation 450 --time 2026-07-01T12:00:00Z --z-min 500 --z-max 5000 --step 100 --output perfil
python3 native/python/magi_cli.py --library /tmp/libmagi.dylib stats perfil1.json perfil2.json perfil3.json --shrinkage 0.1 --output estatistica.json
python3 native/python/magi_cli.py --library /tmp/libmagi.dylib ensemble --profile perfil.json --statistics estatistica.json --members 100 --seed 42 --max-attempts 10000 --output conjunto.json
python3 native/python/magi_cli.py --library /tmp/libmagi.dylib verify --pairs pares.csv --output metricas.json
```

Para aquisição online, trocar `--input resposta.json` por `--download resposta.json`; nenhum serviço é chamado nos testes offline. Para IGRA usar `--source igra --input sondagens.txt --max-age-hours ... --max-distance-km ...` e, somente se desejado, `--fallback resposta.json`.

## Fontes técnicas consultadas

- Open-Meteo: https://open-meteo.com/en/docs (variáveis, níveis e unidades).
- Formato IGRA v2 preservado em https://github.com/f2re/igra_to_csv/blob/master/igra2-data-format.txt e posições comparadas com https://rdrr.io/github/kcf-jackson/cleanIGRA/src/R/IGRA_v2_parsers.R . A URL NOAA antiga retornou 404 nesta sessão.
- Especificação do projeto preservada em `specification.pdf`, §§5.2–5.5 e 5.7.
