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

# Análise de Combustíveis — Forno Nobre

## 1. Apresentação do projeto

O projeto **Análise de Combustíveis** consiste em uma aplicação analítica desenvolvida em Python e Dash, com o objetivo de auxiliar a gestão da Forno Nobre no acompanhamento dos preços dos combustíveis e no planejamento dos gastos com abastecimento.

A empresa realiza o controle de despesas com combustível por meio de comprovantes apresentados pelos motoristas e planilhas de gastos. Entretanto, não possui um acompanhamento específico da variação dos preços dos combustíveis no mercado.

Diante dessa necessidade, foi desenvolvida uma ferramenta que reúne visualizações, estimativas de preços, simulações de cenários, registros de abastecimento e geração de relatórios.

A aplicação permite acompanhar o comportamento dos preços, consultar estimativas produzidas por um modelo de aprendizado de máquina e analisar diferentes possibilidades de gastos.

## 2. Objetivos da aplicação

A ferramenta foi desenvolvida para:

- Acompanhar a variação dos preços dos combustíveis ao longo do tempo.
- Comparar preços observados com estimativas do modelo.
- Consultar estimativas de gastos considerando determinada quantidade de litros.
- Simular possíveis alterações nos preços dos combustíveis.
- Registrar abastecimentos e organizar informações por data.
- Gerar relatórios em PDF para acompanhamento das despesas.

A aplicação funciona como ferramenta de apoio à análise e ao planejamento, não substituindo a avaliação do responsável pela tomada de decisão.

## 3. Dados utilizados

A principal fonte de dados utilizada foi a base pública da Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP), contendo registros de preços de revenda de combustíveis no período de janeiro de 2024 a junho de 2026.

Como não foi possível obter o histórico interno de abastecimentos e despesas da Forno Nobre, foram utilizados dados públicos para representar o comportamento dos preços no mercado.

É importante destacar que os preços apresentados pela aplicação representam referências de mercado e não necessariamente os valores efetivamente pagos pela empresa.

Além disso, a aplicação disponibiliza funcionalidades para o registro manual de abastecimentos, permitindo organizar novas informações operacionais.

## 4. Como utilizar a aplicação

A aplicação possui um menu lateral que permite acessar suas diferentes funcionalidades. Cada página apresenta informações e recursos específicos, de acordo com a necessidade do usuário.

### 4.1. Análise Geral

A página **Análise Geral** apresenta uma visão abrangente do comportamento dos preços dos combustíveis.

Para utilizar essa página:

1. Acesse a opção **Análise Geral** no menu lateral.
2. Utilize os filtros disponíveis para selecionar o período, o ano, o mês, o estado e os combustíveis desejados.
3. Observe os indicadores apresentados na parte superior da página.
4. Consulte os gráficos para comparar os preços observados e as estimativas do modelo.
5. Analise o ranking de municípios para identificar diferenças entre os preços registrados nas localidades.

Essa página permite acompanhar o comportamento geral do mercado e identificar quais combustíveis e localidades apresentam maiores valores médios.

### 4.2. Previsão

A página **Previsão** permite consultar estimativas de preços produzidas pelo modelo de aprendizado de máquina e calcular gastos considerando uma quantidade planejada de combustível.

Para utilizar essa funcionalidade:

1. Acesse a opção **Previsão** no menu lateral.
2. Selecione o período de análise.
3. Escolha o combustível e a localização desejada, utilizando os filtros de estado e município.
4. Informe a quantidade de litros planejada para o abastecimento.
5. Consulte os indicadores e gráficos apresentados.

A página apresenta informações como preço médio observado, preço médio estimado, gasto estimado e variação média prevista.

Também é possível comparar os resultados por combustível e município, permitindo observar diferentes possibilidades de abastecimento.

Os valores apresentados são estimativas e devem ser interpretados como referências para o planejamento, não como garantia dos preços futuros.

### 4.3. Calendário de Abastecimentos

A funcionalidade **Calendário** permite registrar e acompanhar os abastecimentos realizados.

Para registrar um abastecimento:

1. Acesse a opção **Calendário**, dentro da seção de análises.
2. Selecione a data desejada no calendário.
3. Acesse a área de gerenciamento dos abastecimentos daquele dia.
4. Preencha os campos solicitados:
   - Data do abastecimento;
   - Combustível utilizado;
   - Responsável pelo abastecimento;
   - Quantidade de litros;
   - Valor gasto.
5. Confirme o registro para adicionar as informações.

É possível inserir mais de um abastecimento na mesma data, permitindo organizar diferentes registros.

Os abastecimentos cadastrados também podem ser consultados posteriormente. Caso seja necessário corrigir alguma informação, o registro deverá ser excluído e cadastrado novamente, pois a funcionalidade permite a exclusão, mas não a edição direta dos registros.

### 4.4. Geração de relatórios em PDF

A aplicação permite gerar relatórios em PDF a partir dos registros de abastecimento cadastrados.

Para gerar um relatório:

1. Acesse a funcionalidade de relatórios disponível na área de gerenciamento dos abastecimentos.
2. Escolha o período que deseja analisar.
3. Solicite a geração do documento.
4. Consulte o arquivo PDF gerado.

Os relatórios reúnem informações como:

- Total gasto no período;
- Volume total abastecido;
- Custo médio por litro;
- Comparação com o período equivalente do mês anterior;
- Consumo e despesas por tipo de combustível;
- Detalhamento dos abastecimentos registrados.

Essa funcionalidade facilita o acompanhamento das despesas e a organização das informações financeiras relacionadas ao abastecimento.

### 4.5. Simulação de Cenários

A página **Simulação** permite avaliar como possíveis alterações nos preços dos combustíveis poderiam afetar os gastos com abastecimento.

Para utilizar a ferramenta:

1. Acesse a opção **Simulação** no menu lateral, dentro da seção de análises.
2. Escolha o horizonte de dias que deseja considerar.
3. Selecione o estado e os combustíveis que serão analisados.
4. Informe a quantidade de litros planejada.
5. Utilize o controle de percentual para definir o reajuste que deseja simular.
6. Observe os resultados apresentados na tela.

A aplicação também disponibiliza cenários rápidos de comparação:

- **Cenário-base:** sem alteração nos preços (0%).
- **Cenário de aumento:** reajuste positivo de 10%.
- **Cenário de redução:** reajuste negativo de 10%.

Os resultados apresentam o custo projetado, a evolução semanal dos preços por combustível e estimativas de gastos por município.

A simulação permite comparar diferentes hipóteses e compreender como mudanças nos preços podem influenciar o planejamento financeiro.

É importante destacar que os percentuais representam cenários hipotéticos, não previsões de que os reajustes realmente acontecerão.

### 4.6. Metodologia e Limitações

A página **Metodologia e Limitações** apresenta informações sobre as fontes de dados, os indicadores utilizados, o funcionamento do modelo e as principais limitações da aplicação.

É recomendável consultar essa seção para compreender a origem dos resultados e interpretar corretamente as informações apresentadas.

## 5. Entendendo os indicadores

Para facilitar a interpretação dos resultados, os principais indicadores utilizados na aplicação são:

| Indicador | Significado |
|---|---|
| Preço médio observado | Média dos preços de venda registrados na base selecionada. |
| Preço estimado | Valor calculado pelo modelo de aprendizado de máquina a partir das características e do período analisado. |
| Gasto estimado | Resultado da multiplicação do preço estimado pela quantidade de litros informada. |
| Custo projetado | Valor calculado a partir dos parâmetros definidos em uma simulação de cenário. |

Os resultados variam conforme os filtros e parâmetros selecionados pelo usuário.

## 6. Textos e interpretações dinâmicas

Além dos indicadores e gráficos, a aplicação apresenta textos que se modificam conforme as seleções realizadas pelo usuário.

Esses textos têm três objetivos principais:

- **Descrever:** apresentar o recorte de dados selecionado, indicando os filtros utilizados.
- **Destacar:** identificar informações relevantes, como combustíveis com maiores preços médios ou variações observadas.
- **Orientar:** apresentar interpretações e possibilidades de atenção com base nos resultados encontrados.

Dessa forma, o usuário consegue compreender melhor as informações apresentadas sem depender exclusivamente da interpretação dos gráficos.

As interpretações devem ser consideradas dentro das limitações dos dados disponíveis e não representam recomendações automáticas de compra ou abastecimento.

## 7. Modelo de aprendizado de máquina

A aplicação utiliza um modelo de regressão baseado no algoritmo **Decision Tree Regressor**, empregado para estimar os preços dos combustíveis.

O desenvolvimento do modelo considerou uma separação temporal dos dados, respeitando a ordem cronológica dos registros e evitando a utilização de informações futuras no treinamento.

O desempenho do modelo foi avaliado por meio das métricas:

| Métrica | Resultado |
|---|---:|
| MAE | 0,5507 |
| RMSE | 0,6993 |

O modelo apresentou desempenho superior aos modelos de referência avaliados durante o desenvolvimento.

Entretanto, as estimativas possuem limitações e podem apresentar diferenças em relação aos preços efetivamente observados. Por isso, devem ser utilizadas como apoio à análise, e não como valores garantidos.

## 8. Limitações da aplicação

Algumas limitações devem ser consideradas durante a utilização:

- Os dados públicos da ANP não representam necessariamente os preços efetivamente pagos pela Forno Nobre.
- A aplicação não possui acesso ao histórico completo de abastecimentos da empresa.
- As previsões podem apresentar diferenças em relação aos preços reais.
- As simulações representam hipóteses definidas pelo usuário, não previsões de reajustes.
- As comparações entre municípios representam alternativas de localização, não a soma de abastecimentos realizados.
- Os registros inseridos manualmente dependem do preenchimento correto das informações.

Assim, a aplicação deve ser utilizada como instrumento complementar de acompanhamento e planejamento.

## 9. Tecnologias utilizadas

O desenvolvimento da aplicação envolveu as seguintes tecnologias:

| Tecnologia | Utilização |
|---|---|
| Python | Linguagem principal do projeto. |
| Pandas | Manipulação e tratamento dos dados. |
| NumPy | Operações e cálculos numéricos. |
| Scikit-learn | Desenvolvimento e avaliação do modelo de aprendizado de máquina. |
| Dash | Construção da aplicação interativa. |
| Plotly | Desenvolvimento dos gráficos e visualizações. |
| SQLite | Armazenamento e consulta de dados, conforme a estrutura da aplicação. |
| PyArrow | Manipulação de arquivos Parquet. |
| Joblib | Persistência de objetos do modelo. |
| Gradio | Integração utilizada na disponibilização da aplicação. |

## 10. Como executar a aplicação localmente

Para executar o projeto em um computador, é necessário ter o Python instalado.

### Passo 1 — Clonar o repositório

```bash
git clone https://github.com/M-Eduarda-Souza/analise-de-combustiveis.git
```

### Passo 2 — Acessar a pasta do projeto

```bash
cd analise-de-combustiveis
```

### Passo 3 — Criar um ambiente virtual

```bash
python -m venv .venv
```

### Passo 4 — Ativar o ambiente virtual

No Windows:

```bash
.venv\Scripts\activate
```

No Linux ou macOS:

```bash
source .venv/bin/activate
```

### Passo 5 — Instalar as dependências

```bash
pip install -r requirements.txt
```

### Passo 6 — Executar a aplicação Dash

```bash
python app/app.py
```

Após iniciar a aplicação, acesse o endereço local:

```text
http://127.0.0.1:8050
```

**Observação:** a execução depende da disponibilidade dos arquivos de dados e artefatos necessários, conforme a organização do repositório.

## 11. Estrutura do projeto

O repositório está organizado para separar os componentes da aplicação, os dados utilizados e os artefatos relacionados ao modelo.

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

## 12. Integrantes

- Maria Eduarda Costa Pereira de Souza
- Letícia Sousa Moreira

## 13. Considerações finais

A aplicação Análise de Combustíveis representa a evolução do projeto desenvolvido para a Forno Nobre, passando de um protótipo de visualização de dados para uma ferramenta interativa que reúne acompanhamento de preços, estimativas, simulações e controle de abastecimentos.

A proposta é facilitar o acesso às informações e contribuir para um planejamento financeiro mais organizado, oferecendo recursos que auxiliam na análise dos preços e no acompanhamento das despesas relacionadas aos combustíveis.
