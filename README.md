# Análise Preditiva de Churn

Projeto de portfólio para identificar clientes de e-commerce com maior risco de não comprar novamente e priorizar ações de retenção.

## Problema

Em bases transacionais, churn nem sempre aparece como uma coluna pronta. Neste projeto, churn é definido como ausência de recompra após uma data de corte. As variáveis são criadas apenas com informações anteriores a essa data, e a validação usa a última janela temporal como teste.

## Base de Dados

Base principal: [Online Retail - UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/352/online+retail).

A base `Online Retail` é um conjunto de dados transacional de uma loja online varejista registrada no Reino Unido. A empresa vende principalmente presentes e produtos para diferentes ocasiões, e parte relevante dos clientes são atacadistas.

Ela contém todas as transações registradas entre `01/12/2010` e `09/12/2011`, com `541.909` linhas no arquivo original. Cada linha representa um item vendido em uma nota fiscal, não necessariamente um pedido inteiro.

Principais campos da base:

- `InvoiceNo`: identificador da nota fiscal;
- `StockCode`: código do produto;
- `Description`: descrição do produto;
- `Quantity`: quantidade comprada;
- `InvoiceDate`: data e hora da transação;
- `UnitPrice`: preço unitário em libra esterlina;
- `CustomerID`: identificador do cliente;
- `Country`: país do cliente.

Essa base é adequada para churn porque permite reconstruir o comportamento de compra de cada cliente ao longo do tempo. Como não existe uma coluna pronta indicando cancelamento ou churn, o projeto define churn como ausência de recompra após uma janela temporal.

O arquivo original não é versionado no Git.

Para baixar e preparar a base real:

```bash
poetry run download-data
```

Esse comando:

- baixa o ZIP original da UCI;
- extrai `Online Retail.xlsx` em `data/raw/`;
- remove cancelamentos, transações inválidas e clientes sem identificador;
- calcula a coluna `Revenue`;
- traduz países nos dados processados;
- salva a base limpa em `data/interim/transactions_clean.csv`.

Os arquivos de dados são gerados localmente e ignorados pelo Git.

## Solução

O pipeline implementa:

- limpeza de transações, cancelamentos, quantidades negativas e clientes sem identificador;
- criação de snapshots temporais para treino e validação;
- features RFM e variáveis comportamentais;
- baseline com regressão logística;
- modelo principal com Random Forest;
- avaliação com ROC-AUC, PR-AUC, precision, recall, F1, matriz de confusão e lift no top 10%, 20% e 30%;
- geração de lista priorizada de clientes com score de risco e ação sugerida;
- dashboard executivo em Dash/Plotly.

## Artefatos Gerados

Os artefatos abaixo não são versionados no Git, mas são recriados pelo pipeline:

- `data/raw/Online Retail.xlsx`
- `data/interim/transactions_clean.csv`
- `data/processed/customer_churn_features.csv`
- `data/processed/latest_customer_features.csv`
- `data/processed/customer_risk_scores.csv`
- `data/processed/clientes_priorizados.csv`
- `models/churn_model.joblib`
- `reports/metrics.json`
- `reports/feature_importance.csv`

## Modelo e Métricas

O modelo treinado é salvo em:

```text
models/churn_model.joblib
```

As métricas são salvas em:

```text
reports/metrics.json
```

A importância de variáveis é salva em:

```text
reports/feature_importance.csv
```

O dashboard não carrega o modelo diretamente. Ele lê os scores gerados em `data/processed/customer_risk_scores.csv`. Para atualizar o modelo e os scores, execute:

```bash
poetry run train-model
```

## Resultados e Insights de Negócio

A análise do painel mostra que a carteira não deve ser tratada de forma homogênea. Existem grupos com níveis diferentes de urgência, valor histórico e tipo de ação recomendada.

No snapshot final, foram avaliados `3.370 clientes`:

- `629 clientes` em prioridade alta, com cerca de `£249,8K` em receita histórica e mediana de `199 dias` sem compra;
- `1.216 clientes` em prioridade média, com cerca de `£682,1K` em receita histórica e mediana de `106,5 dias` sem compra;
- `1.525 clientes` em prioridade baixa, com cerca de `£4,52M` em receita histórica e mediana de `30 dias` sem compra.

O principal insight é que a retenção deve ser segmentada:

- clientes de prioridade alta devem ser tratados com campanhas de reativação ou contato personalizado;
- clientes de prioridade média são bons candidatos para ações preventivas;
- clientes de prioridade baixa podem permanecer em régua padrão de relacionamento.

Com o corte padrão de campanha em `20%` da carteira, o painel seleciona `674 clientes`, cobrindo aproximadamente `£260,6K` em receita histórica. Esse é um público inicial viável para uma ação comercial concentrada.

A documentação completa dos insights está em:

[docs/insights_negocio.md](docs/insights_negocio.md)

## Documentação Técnica

A explicação detalhada de todas as etapas, decisões técnicas, artefatos, métricas e limitações está em:

[docs/documentacao_tecnica.md](docs/documentacao_tecnica.md)

## Estrutura

```text
.
+-- app/
|   +-- dash_app.py
+-- data/
|   +-- raw/
|   +-- interim/
|   +-- processed/
+-- docs/
|   +-- documentacao_tecnica.md
|   +-- insights_negocio.md
+-- models/
+-- notebooks/
|   +-- 01_exploracao.ipynb
|   +-- 02_modelagem.ipynb
+-- reports/
|   +-- figures/
+-- src/
|   +-- data.py
|   +-- features.py
|   +-- train.py
|   +-- evaluate.py
|   +-- sample_data.py
+-- tests/
+-- Dockerfile
+-- docker-compose.yml
+-- pyproject.toml
+-- poetry.lock
```

## Como Rodar com Poetry

Instale as dependências:

```bash
poetry install
```

Baixe e prepare a base real:

```bash
poetry run download-data
```

Treine os modelos e gere os artefatos:

```bash
poetry run train-model
```

Abra o dashboard:

```bash
poetry run python app/dash_app.py
```

## Como Rodar com Docker

Construa a imagem:

```bash
docker compose build
```

Baixe a base real dentro do container:

```bash
docker compose run --rm churn-app poetry run download-data
```

Treine os modelos:

```bash
docker compose run --rm train
```

Suba o dashboard:

```bash
docker compose up churn-app
```

Depois acesse `http://localhost:8501`.

## Notebooks

Os notebooks estão em `notebooks/`:

- `01_exploracao.ipynb`: carga, diagnóstico, limpeza, EDA e definição temporal de churn.
- `02_modelagem.ipynb`: base analítica, split temporal, treino, avaliação, lift, importância de variáveis e geração de artefatos.

Eles cobrem o rigor técnico essencial para um projeto de portfólio. Possíveis evoluções estão documentadas em `docs/documentacao_tecnica.md`.

## Limitações

- A definição de churn é uma aproximação baseada em ausência de recompra.
- A base não contém todos os dados de relacionamento, marketing, margem ou atendimento.
- O modelo estima risco, mas não prova a causa da evasão.
- Uma campanha real exigiria teste A/B ou validação experimental.
- A estratégia final deveria considerar custo de contato, margem e capacidade operacional.
