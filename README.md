---
title: Análise de Combustíveis
emoji: ⛽
colorFrom: blue
colorTo: green
sdk: gradio
app_file: app.py
app_port: 7860
pinned: false
---

---
title: Análise de Combustíveis
emoji: ⛽
colorFrom: blue
colorTo: green
sdk: gradio
app_file: app.py
app_port: 7860
pinned: false
---

# Análise de Preços de Combustíveis

Projeto desenvolvido para as disciplinas de **Visualização de Dados** e **Aprendizagem de Máquina Supervisionada**, do curso de Ciências de Dados para Negócios da Universidade Federal da Paraíba (UFPB).

A solução foi desenvolvida a partir de uma demanda apresentada pela empresa **Forno Nobre**, com o propósito de apoiar o acompanhamento dos preços de combustíveis, a análise de cenários e o planejamento de abastecimentos.

## 1. Contextualização do projeto

A Forno Nobre atua na produção e distribuição de alimentos e realiza o acompanhamento das despesas de abastecimento por meio de comprovantes fornecidos pelos motoristas e registros em planilhas. Entretanto, foi identificada a necessidade de um acompanhamento mais específico da variação dos preços dos combustíveis.

Inicialmente, foi desenvolvido um protótipo analítico no Power BI. Posteriormente, na Etapa 3 da disciplina de Visualização de Dados, o projeto evoluiu para uma aplicação web interativa desenvolvida em Python, utilizando o framework Dash.

Essa evolução permitiu organizar as funcionalidades em páginas independentes e incorporar recursos de previsão de preços, simulação de cenários, registro de abastecimentos e geração de relatórios em PDF.

A principal fonte de dados utilizada foi a Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP), considerando registros públicos de preços de revenda entre janeiro de 2024 e junho de 2026.

Como a equipe não recebeu a base histórica interna de abastecimentos da empresa, os dados públicos foram utilizados como referência para as análises de mercado. A aplicação permite a inserção manual de registros internos, mas esses registros não representam o histórico real de abastecimentos da filial utilizado no desenvolvimento do estudo.

## 2. Objetivos e decisão apoiada

O objetivo geral é desenvolver uma solução analítica que permita acompanhar o comportamento dos preços dos combustíveis e estimar valores de referência para auxiliar o planejamento de abastecimentos.

Entre os objetivos específicos estão:

- Reunir indicadores e visualizações de preços por combustível, período e localidade.
- Comparar valores observados com estimativas geradas pelo modelo preditivo.
- Apoiar a avaliação de cenários alternativos de reajuste e volume planejado.
- Disponibilizar um calendário para registro e gerenciamento de abastecimentos.
- Gerar relatórios em PDF com informações consolidadas conforme o período selecionado.

A aplicação busca apoiar decisões relacionadas ao acompanhamento dos preços, à comparação entre localidades, à avaliação de possíveis alterações nos custos e ao controle interno dos abastecimentos.

As informações disponibilizadas são referências para análise e planejamento, não substituindo a avaliação do responsável pela tomada de decisão.

## 3. Base de dados

A principal fonte de dados é a base pública de levantamento de preços de revenda da ANP, com registros compreendidos entre janeiro de 2024 e junho de 2026.

Os dados permitem analisar o comportamento dos preços de diferentes combustíveis em diversas regiões, estados e municípios brasileiros.

**Fonte:** [ANP – Levantamento de Preços de Combustíveis](https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/levantamento-de-precos-de-combustiveis).

As orientações para localizar os arquivos utilizados no projeto também estão disponíveis em:

`dados_usados/onde_encontrar.txt`

### 3.1 Limitações da fonte

Os dados públicos da ANP não representam necessariamente os valores efetivamente pagos pela Forno Nobre.

A equipe não recebeu os registros históricos internos da filial. Dessa forma, informações como consumo real dos veículos, rotas utilizadas e despesas históricas de abastecimento não foram incorporadas à base analítica.

O calendário da aplicação permite que a empresa registre seus próprios abastecimentos futuramente, possibilitando a formação de um histórico interno.

## 4. Auditoria e preparação dos dados

Antes do desenvolvimento do modelo, foi realizada uma auditoria para avaliar a qualidade e a consistência da base.

A base inicial apresentava 2.134.685 registros. Após os procedimentos de auditoria e tratamento, foram mantidos 2.125.555 registros, totalizando 9.130 remoções.

As remoções foram distribuídas da seguinte forma:

- 9.129 registros duplicados;
- 1 registro com inconsistência relacionada à data ou ao preço.

Também foram identificadas variáveis com elevada quantidade de valores ausentes, como Valor de Compra e Complemento.

Após a auditoria, foram organizadas as variáveis necessárias para as etapas de análise e modelagem.

## 5. Modelo de Machine Learning

O projeto integra um modelo de **Árvore de Decisão para Regressão (DecisionTreeRegressor)**, desenvolvido com Scikit-learn.

O objetivo do modelo é estimar o preço de venda dos combustíveis a partir das características disponíveis nos registros.

### 5.1 Variável-alvo

A variável utilizada como alvo da regressão é:

- `valor_de_venda`: preço de venda do combustível.

### 5.2 Variáveis de entrada

Foram utilizadas as seguintes variáveis:

- `regiao_sigla`: região;
- `estado_sigla`: estado;
- `produto`: produto comercializado;
- `bandeira`: bandeira do posto;
- `tipo_bandeira`: classificação da bandeira;
- `ano_coleta`: ano da coleta;
- `mes_coleta`: mês da coleta.

### 5.3 Preparação e configuração

Para o processamento das variáveis, foram utilizados Pipeline e ColumnTransformer, incluindo:

- Tratamento de valores ausentes;
- Padronização das variáveis numéricas;
- Transformação das variáveis categóricas.

A Árvore de Decisão foi configurada com profundidade máxima igual a 10 e `random_state=42`.

### 5.4 Divisão temporal dos dados

Foi realizada uma divisão temporal para separar os conjuntos de treinamento, validação e teste, respeitando a ordem cronológica dos registros.

| Conjunto | Período |
|---|---|
| Treinamento | 01/01/2024 a 01/10/2025 |
| Validação | 02/10/2025 a 16/02/2026 |
| Teste | 17/02/2026 a 30/06/2026 |

A divisão considerou aproximadamente 70% dos dados para treinamento, 15% para validação e 15% para teste.

Também foi utilizada validação cruzada temporal com cinco divisões, por meio do `TimeSeriesSplit`.

### 5.5 Comparação com baselines

Para avaliar o desempenho do modelo, foram utilizadas duas abordagens de referência:

- **Baseline trivial:** utiliza a média dos preços do conjunto de treinamento como previsão.
- **Baseline operacional:** utiliza a mediana histórica dos preços agrupada por estado e produto.

O baseline operacional foi proposto pela equipe como referência comparativa, não representando um método previamente utilizado pela empresa.

### 5.6 Resultados do modelo

As métricas utilizadas para avaliação foram o Erro Absoluto Médio (MAE) e a Raiz do Erro Quadrático Médio (RMSE).

Resultados obtidos no conjunto de teste:

| Modelo | MAE | RMSE |
|---|---:|---:|
| Baseline trivial | 1,1393 | 1,2593 |
| Baseline operacional | 0,7124 | 0,8582 |
| Árvore de Decisão | 0,5507 | 0,6993 |

A Árvore de Decisão apresentou os menores erros entre as três abordagens avaliadas.

Em comparação com o baseline operacional, houve redução de aproximadamente 22,7% no MAE. Em relação ao baseline trivial, a redução foi de aproximadamente 51,7%.

Na validação cruzada temporal, foi obtido MAE médio de 0,2866, com desvio-padrão de 0,0638.

Entretanto, o erro no conjunto de teste foi superior ao observado durante a validação cruzada, indicando dificuldades do modelo para estimar preços em determinados períodos.

### 5.7 Análise dos erros e limitações

A análise dos resíduos apresentou os seguintes resultados:

| Indicador | Resultado |
|---|---:|
| Média dos resíduos | 0,4502 |
| Mediana dos resíduos | 0,4099 |
| Desvio-padrão | 0,5351 |
| Maior erro absoluto | 3,7099 |

Foi identificada uma tendência de subestimação dos preços em parte dos registros do conjunto de teste.

Um dos maiores erros ocorreu em um registro cujo preço real era de R$ 9,99, enquanto o modelo estimou aproximadamente R$ 6,28.

Apesar de superar os baselines, o modelo apresenta limitações e suas estimativas devem ser interpretadas como referências complementares.

Além disso, o modelo não considera diretamente informações específicas da filial, como consumo dos veículos, rotas e despesas reais de abastecimento. Também não realiza uma previsão específica dos preços para a semana seguinte.

## 6. Aplicação web e funcionalidades

A aplicação foi desenvolvida em Python, utilizando o framework Dash para a construção da interface interativa.

Sua estrutura foi organizada em páginas funcionais acessadas por uma barra lateral de navegação.

### 6.1 Análise Geral

<Descrição da página>

Apresenta uma visão consolidada do comportamento dos preços dos combustíveis, permitindo analisar indicadores e comparar resultados conforme os filtros selecionados.

Principais funcionalidades:

- Indicadores de preços médios;
- Comparação de preços por combustível;
- Comparação entre preço observado e estimativa;
- Ranking de municípios com menores preços médios;
- Painel textual dinâmico com destaques dos resultados.

Filtros disponíveis: mês/ano, estado, período do mês e combustíveis.

### 6.2 Previsão

Permite consultar estimativas de preços geradas pelo modelo e comparar os valores previstos com os observados.

Principais funcionalidades:

- Indicador de preço médio observado;
- Indicador de preço médio previsto;
- Projeção de gasto;
- Variação média prevista;
- Comparação entre valores observados e estimados;
- Consulta de alternativas por município e combustível.

O usuário pode informar a quantidade de litros planejada para visualizar uma projeção de gasto baseada nos preços previstos médios das localidades selecionadas.

Filtros disponíveis: período, mês/ano, combustível, estado, município e quantidade de litros planejada.

Os municípios apresentados representam alternativas de abastecimento e não devem ser interpretados como parcelas que precisam ser somadas entre si.

### 6.3 Calendário de abastecimentos

A área Análises disponibiliza um calendário para registro e gerenciamento dos abastecimentos.

O usuário seleciona uma data no calendário e acessa uma tela de gerenciamento, na qual pode cadastrar novos abastecimentos e consultar os registros já existentes.

Informações registradas:

- Data do abastecimento;
- Tipo de combustível;
- Responsável;
- Valor pago;
- Quantidade de litros.

É possível cadastrar múltiplos abastecimentos ao longo do tempo e excluir registros existentes.

Atualmente, a funcionalidade permite exclusão, mas não edição dos registros. Caso seja identificada alguma informação incorreta, é necessário excluir o registro e cadastrá-lo novamente.

### 6.4 Geração de relatórios em PDF

A aplicação permite gerar relatórios sob demanda a partir dos abastecimentos cadastrados.

O gestor pode selecionar um período diário, semanal ou mensal e solicitar a geração do documento.

Os relatórios apresentam:

- Total gasto;
- Volume total abastecido;
- Custo médio por litro;
- Comparação com período equivalente do mês anterior;
- Consumo e custo por tipo de combustível;
- Detalhamento dos abastecimentos, incluindo combustível, responsável, data, custo e quantidade de litros.

Os relatórios não são gerados automaticamente a cada cadastro. O usuário pode solicitar a consolidação sempre que necessário.

### 6.5 Simulação de cenários

A página Simulação permite avaliar o impacto de possíveis reajustes nos preços dos combustíveis sobre os custos projetados.

O usuário pode definir:

- Horizonte em dias;
- Estado;
- Combustíveis;
- Quantidade de litros;
- Percentual de reajuste.

A interface também disponibiliza cenários rápidos:

| Cenário | Reajuste | Interpretação |
|---|---:|---|
| Base | 0% | Mantém os preços de referência. |
| Alternativo 1 | +10% | Simula aumento nos preços. |
| Alternativo 2 | -10% | Simula redução nos preços. |

Entre os resultados apresentados estão o custo projetado, a evolução semanal dos preços por combustível e a estimativa de custo por município.

A simulação representa uma análise de sensibilidade. Os percentuais são hipóteses definidas pelo usuário, não previsões de que os reajustes necessariamente ocorrerão.

### 6.6 Metodologia e Limitações

A aplicação também disponibiliza uma página destinada à apresentação das fontes utilizadas, definições dos indicadores, metodologia e limitações das análises e estimativas.

Essa área auxilia na interpretação dos resultados e na compreensão das restrições dos dados e do modelo.

## 7. Indicadores e interpretação dos resultados

A aplicação apresenta indicadores que auxiliam a análise dos preços e a avaliação dos cenários.

| Indicador | Definição |
|---|---|
| Preço médio observado | Média dos valores de venda no conjunto de dados correspondente aos filtros selecionados. |
| Preço previsto | Estimativa gerada pelo modelo para as características e a data selecionadas. |
| Gasto estimado | Combinação entre o preço estimado e a quantidade de litros informada. |
| Custo projetado | Valor calculado após a aplicação do percentual de reajuste e dos parâmetros da simulação. |

A interpretação dos indicadores depende dos filtros selecionados, da cobertura da base pública e das características do modelo.

Os valores previstos e simulados não representam garantias de preços futuros ou valores efetivamente pagos pela empresa.

## 8. Narrativa visual e experiência de uso

A organização visual da aplicação busca facilitar a navegação e a compreensão dos resultados.

As informações são distribuídas entre indicadores numéricos, gráficos comparativos, tabelas e textos dinâmicos.

Os indicadores apresentam uma síntese dos resultados, enquanto os gráficos permitem observar diferenças entre combustíveis, períodos e localidades. As tabelas complementam a análise com informações específicas.

A aplicação também utiliza textos dinâmicos que se modificam conforme os filtros selecionados, destacando informações relevantes, como o combustível com maior preço médio e o comportamento dos preços no recorte analisado.

### 8.1 Comportamento dos filtros

Os filtros são independentes por página. Ao navegar para outra rota, as seleções anteriores não são preservadas, sendo necessário definir novamente o recorte desejado.

Dentro de uma mesma página, é possível selecionar múltiplos valores, como diferentes combustíveis, estados e municípios. Os filtros são aplicados simultaneamente, mantendo a discriminação dos resultados por categoria.

## 9. Teste de aceitação e melhorias

Foi realizada uma avaliação qualitativa com um usuário externo à Forno Nobre, com experiência no uso de dashboards e familiaridade limitada com a aplicação.

O objetivo foi verificar a clareza da navegação, a compreensão dos gráficos e a facilidade de interação com filtros e campos.

Durante a avaliação, foram identificadas dificuldades relacionadas a:

- Organização das abas;
- Dependência entre as áreas de previsão e simulação;
- Apresentação das datas;
- Legibilidade de alguns gráficos;
- Digitação em campos numéricos;
- Outros problemas de funcionamento.

A equipe realizou ajustes na navegação, separou melhor as funcionalidades, reformulou visualizações e corrigiu problemas nos campos de entrada.

Após as alterações, o participante realizou uma nova avaliação e informou que as dificuldades apontadas haviam sido resolvidas.

O teste representa uma avaliação qualitativa da interface, não equivalendo à validação direta pelo gestor da Forno Nobre.

## 10. Estrutura do repositório

A organização geral dos principais diretórios e arquivos utilizados no projeto é apresentada a seguir:

```text
analise-de-combustiveis/
│
├── app.py
├── README.md
├── requirements.txt
│
├── app/
│   ├── app.py
│   ├── core/
│   │   └── database.py
│   └── pages/
│       └── [páginas da aplicação]
│
├── dados/
│   └── processado/
│       ├── anp_dashboard.db
│       └── anp_versao_final_consolidado.parquet
│
├── dados_usados/
│   └── onde_encontrar.txt
│
└── artefatos_modelo/
    ├── previsoes_teste_2026.csv
    ├── importancia_variaveis.csv
    └── selecao_por_nivel_2026.csv
```

A estrutura acima destaca os principais componentes identificados no código. Outros arquivos e diretórios auxiliares podem estar presentes no repositório.

O arquivo `app.py`, localizado na raiz, realiza a inicialização do ambiente Gradio e encaminha as requisições para a aplicação Dash.

O arquivo `app/app.py` contém a configuração principal da aplicação, enquanto `app/core/database.py` é responsável pela inicialização e organização do banco de dados utilizado pelas funcionalidades do sistema.

Os arquivos de dados processados e artefatos do modelo são utilizados como fontes para alimentar as visualizações e estimativas.

## 11. Instalação e execução

### 11.1 Requisitos

Para executar a aplicação localmente, é necessário possuir:

- Python instalado;
- Git;
- Dependências do projeto;
- Arquivos de dados processados necessários para inicialização da aplicação.

### 11.2 Clonagem do repositório

No terminal, execute:

```bash
git clone https://github.com/M-Eduarda-Souza/analise-de-combustiveis.git
```

Entre na pasta do projeto:

```bash
cd analise-de-combustiveis
```

### 11.3 Instalação das dependências

Crie e ative um ambiente virtual:

```bash
python -m venv .venv
```

No Windows:

```bash
.venv\Scripts\activate
```

No Linux ou macOS:

```bash
source .venv/bin/activate
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

### 11.4 Disponibilização dos dados

Antes de iniciar a aplicação, verifique se os arquivos necessários estão disponíveis nos diretórios esperados pelo código.

Entre os principais arquivos utilizados estão:

- `dados/processado/anp_versao_final_consolidado.parquet`;
- `artefatos_modelo/previsoes_teste_2026.csv`.

As orientações para localizar os dados originais estão em `dados_usados/onde_encontrar.txt`.

O banco SQLite `anp_dashboard.db` é inicializado pelo próprio sistema, utilizando os arquivos de dados disponíveis.

### 11.5 Inicialização da aplicação Dash

Com as dependências e os arquivos de dados disponíveis, execute na raiz do projeto:

```bash
python app/app.py
```

A aplicação será disponibilizada localmente na porta 8050.

Acesse pelo navegador:

```text
http://127.0.0.1:8050
```

**Observação:** a inicialização local da aplicação Dash é diferente da inicialização pelo arquivo `app.py` da raiz, utilizado como ponto de entrada do ambiente de publicação com Gradio.

## 12. Tecnologias utilizadas

As principais ferramentas e bibliotecas utilizadas no desenvolvimento foram:

| Tecnologia | Aplicação no projeto |
|---|---|
| Python | Linguagem principal. |
| Pandas | Manipulação e tratamento dos dados. |
| NumPy | Operações numéricas. |
| Scikit-learn | Desenvolvimento e avaliação do modelo de Machine Learning. |
| Dash | Desenvolvimento da aplicação web interativa. |
| Plotly | Construção de gráficos e visualizações. |
| SQLite | Armazenamento dos registros e informações da aplicação. |
| PyArrow | Leitura e manipulação de arquivos Parquet. |
| Joblib | Suporte à manipulação de artefatos de modelos. |
| FPDF2 | Geração de relatórios em PDF. |
| Gradio | Interface de inicialização e publicação da aplicação. |
| FastAPI / Uvicorn / HTTPX | Suporte à integração e ao encaminhamento das requisições no ambiente de publicação. |

## 13. Contribuições dos integrantes

O projeto foi desenvolvido em equipe, envolvendo atividades de análise de dados, modelagem preditiva, desenvolvimento da aplicação, construção de visualizações, testes e documentação.

**Integrantes e respectivas contribuições:**

| Integrante | Contribuição |
|---|---|
| [Nome do integrante 1] | [Descrever atividades realizadas.] |
| [Nome do integrante 2] | [Descrever atividades realizadas.] |
| [Nome do integrante 3] | [Descrever atividades realizadas.] |
| [Nome do integrante 4] | [Descrever atividades realizadas.] |

As contribuições devem representar as atividades efetivamente realizadas por cada integrante, considerando também o histórico de desenvolvimento e os registros de commits do repositório.

## 14. Considerações finais

O projeto representa uma evolução de um protótipo analítico para uma aplicação web interativa, reunindo recursos de visualização de dados, modelagem preditiva, simulação de cenários e controle interno de abastecimentos.

A solução permite acompanhar o comportamento dos preços de combustíveis a partir de dados públicos da ANP, consultar estimativas geradas por um modelo de regressão e avaliar hipóteses de alteração nos custos.

Além disso, o calendário e a geração de relatórios oferecem uma estrutura para o registro futuro dos abastecimentos da empresa.

Apesar dos resultados positivos na comparação com os baselines, o modelo apresenta limitações relacionadas à capacidade de generalização e à ausência de informações históricas específicas da Forno Nobre.

Dessa forma, a aplicação deve ser compreendida como uma ferramenta de apoio à análise e ao planejamento, cuja utilidade poderá ser ampliada com a incorporação consistente dos dados internos da empresa.

## 15. Referências

- AGÊNCIA NACIONAL DO PETRÓLEO, GÁS NATURAL E BIOCOMBUSTÍVEIS (ANP). Levantamento de preços de combustíveis. Disponível em: https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/levantamento-de-precos-de-combustiveis.
- DOCUMENTAÇÃO OFICIAL DO PYTHON. https://docs.python.org/3/
- DOCUMENTAÇÃO OFICIAL DO DASH. https://dash.plotly.com/
- DOCUMENTAÇÃO OFICIAL DO SCIKIT-LEARN. https://scikit-learn.org/stable/
- DOCUMENTAÇÃO OFICIAL DO PLOTLY. https://plotly.com/python/

