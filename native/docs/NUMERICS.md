<!-- MAGI — Documenta NUMERICS. Arthur Cau, Lead do PRSIM, 2026. ~A.C -->

# Métodos numéricos e hipóteses

Referência normativa: `specification.pdf`, Arthur E. Cau, 16/12/2026, §§5.3.1–5.3.3. Decisões adicionais de implementação estão explicitadas abaixo.

## Reconstrução vertical

PCHIP cúbico de Hermite é aplicado separadamente a u, v, T, UR e ln(p). As inclinações interiores são médias harmônicas ponderadas das secantes quando têm o mesmo sinal e zero caso contrário. Nos extremos, utiliza-se estimativa unilateral de três nós, limitada a preservar o sinal e a três vezes a secante quando necessário. Com dois níveis, o método reduz a interpolação linear na variável transformada. Coeficientes são construídos uma vez por chamada; não há aquisição durante avaliação.

Valores em alturas exatamente iguais às de origem são copiados integralmente; não passam pela conversão exp(log(p)). Não se utiliza tolerância escondida para identificar um nó. Altura acima do maior nível é erro. A extensão abaixo do primeiro nível não pode ultrapassar o limite configurado, inicialmente 50 m. A comparação de cobertura é estrita.

Na camada superficial, u e v são multiplicados por `log1p(z/z0)/log1p(zr/z0)`. T e UR permanecem constantes. Sob essas hipóteses, a pressão parcial de vapor e é constante, e a integração hidrostática tem solução analítica:

`p(z) = c + (p(zr)-c) exp[g(zr-z)/(Rd T)]`, com `c=(1-epsilon)e`.

Essa solução atualiza implicitamente q e Tv à medida que p muda. Evita um integrador iterativo e preserva a continuidade no nível de referência. Assume gravidade constante configurada, superfície horizontal e neutralidade aproximada. Não resolve obstáculos, estabilidade não neutra, condensação ou camada de rugosidade.

## Termodinâmica

Constantes: `Rd=287.05 J/(kg K)`; `epsilon=0.622`. Saturação sobre água líquida pela forma `es=611.2 exp[17.67 Tc/(Tc+243.5)] Pa`, com `Tc=T-273.15`. A fase permanece água inclusive abaixo de zero; não há transição automática para gelo. Essa é uma escolha de parametrização desta versão, não um resultado validado contra observações.

`e=(UR/100)es`; `q=epsilon e/[p-(1-epsilon)e]`; `Tv=T[1+(1/epsilon-1)q]`; `rho=p/(Rd Tv)`. O núcleo não faz clipping silencioso da umidade. Razão de mistura e umidade específica não são intercambiáveis.

## Diagnósticos

O resíduo armazenado no nível k refere-se ao intervalo [k,k+1]: `abs(dz-Rd*mean(Tv)/g*ln(pk/pk+1))/dz`. A média de Tv é aritmética dos extremos e a gravidade é a constante configurada. O denominador é a separação vertical positiva. O último nível não possui resíduo. O núcleo retorna o valor sem convertê-lo em aprovação/reprovação; o PDF não estabelece um limiar universal.

Cisalhamento é a norma das secantes de u e v: dois vizinhos nos pontos interiores e diferença unilateral nos extremos. Em grade uniforme, isso é diferença central de segunda ordem no interior e primeira ordem nas fronteiras. Em grade irregular é uma secante entre vizinhos, sem promessa de segunda ordem. Gradientes atravessando a transição superficial dependem da grade.

## Verificação versus validação

Os testes verificam atmosfera seca isotérmica analítica, fechamento de densidade, umidade específica, continuidade nos nós, convenção de vento, ausência de w, cobertura e entradas inválidas. Não demonstram acurácia meteorológica, qualidade probabilística ou representatividade do terreno. Ainda são necessários testes independentes de PCHIP com múltiplos extremos, dados de fontes reais, convergência e séries observacionais pareadas.
