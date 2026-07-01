# Documentação Técnica - Análise Preditiva de Churn

Este documento descreve, de ponta a ponta, as decisões técnicas tomadas no projeto, por que elas foram adotadas e onde cada artefato é gerado.

## 1. Objetivo

O objetivo do projeto é identificar clientes de e-commerce com maior risco de não comprar novamente e transformar esse risco em uma fila de acionamento para retenção.

Como a base utilizada é transacional, não existe uma coluna pronta de churn. Por isso, o projeto constrói uma definição temporal de churn a partir da ausência de recompra após uma data de corte.

## 2. Fonte dos dados

A base utilizada é a Online Retail, disponível no UCI Machine Learning Repository:

- https://archive.ics.uci.edu/dataset/352/online+retail

Trata-se de uma base transacional de uma loja online varejista registrada no Reino Unido. A empresa vende principalmente presentes e produtos para diferentes ocasiões, e muitos clientes são atacadistas.

A base cobre o período de `01/12/2010` a `09/12/2011` e possui `541.909` linhas no arquivo original. Cada linha representa um item dentro de uma nota fiscal. Portanto, uma mesma compra pode aparecer em várias linhas, uma para cada produto comprado.

Campos principais:

- `InvoiceNo`: identificador da nota fiscal. Quando começa com `C`, indica cancelamento;
- `StockCode`: código do produto;
- `Description`: descrição do produto;
- `Quantity`: quantidade comprada;
- `InvoiceDate`: data e hora da transação;
- `UnitPrice`: preço unitário em libra esterlina;
- `CustomerID`: identificador do cliente;
- `Country`: país do cliente.

Essa estrutura permite agregar transações por cliente e construir variáveis de recência, frequência e valor monetário. Por isso, a base é adequada para formular um problema de churn transacional, mesmo sem uma coluna original de churn.

O pipeline baixa o arquivo ZIP da UCI, extrai `Online Retail.xlsx` e salva o arquivo bruto em:

```text
data/raw/Online Retail.xlsx
```

Esse arquivo não é versionado no Git, porque é um dado externo e relativamente grande. Para obtê-lo novamente, basta executar:

```bash
poetry run download-data
```

Ou, via Docker:

```bash
docker compose run --rm churn-app poetry run download-data
```

## 3. Política de versionamento dos dados

Os dados brutos, intermediários, processados, modelos treinados e métricas geradas não são enviados ao GitHub.

Isso inclui:

- `data/raw/Online Retail.xlsx`
- `data/raw/online_retail.zip`
- `data/interim/transactions_clean.csv`
- `data/processed/customer_churn_features.csv`
- `data/processed/latest_customer_features.csv`
- `data/processed/customer_risk_scores.csv`
- `data/processed/clientes_priorizados.csv`
- `models/churn_model.joblib`
- `reports/metrics.json`
- `reports/feature_importance.csv`

Esses arquivos são reprodutíveis a partir dos comandos documentados no README.

## 4. Limpeza dos dados

A limpeza ocorre em `src/data.py`, na função `clean_transactions`.

Tratamentos realizados:

- conversão de `InvoiceDate` para data;
- remoção de linhas sem `CustomerID`;
- remoção de notas fiscais de cancelamento, identificadas por `InvoiceNo` começando com `C`;
- remoção de linhas com `Quantity <= 0`;
- remoção de linhas com `UnitPrice <= 0`;
- conversão de `CustomerID` para texto;
- preenchimento de descrição ausente com `Unknown`;
- tradução dos países para português nos dados processados;
- criação da coluna `Revenue = Quantity * UnitPrice`.

Motivo das decisões:

- clientes sem identificador não podem ser usados em modelagem de churn por cliente;
- devoluções e cancelamentos distorcem frequência, valor monetário e ticket médio;
- quantidades e preços inválidos geram receita negativa ou artificial;
- a coluna de receita é necessária para priorizar clientes por impacto financeiro.

O resultado limpo é salvo em:

```text
data/interim/transactions_clean.csv
```

## 5. Definição de churn

Churn foi definido como ausência de recompra dentro de uma janela futura de 90 dias após uma data de corte.

Exemplo:

1. Escolhe-se uma data de corte.
2. Calculam-se as features usando apenas compras até essa data.
3. Observa-se se o cliente comprou novamente nos 90 dias seguintes.
4. Se não comprou, `churn = 1`; se comprou, `churn = 0`.

Essa abordagem foi escolhida porque é adequada para e-commerce transacional, onde normalmente não existe cancelamento formal como em serviços de assinatura.

## 6. Prevenção de vazamento de dados

O projeto evita vazamento temporal usando snapshots.

Cada snapshot representa uma fotografia da carteira em uma data de corte. As features são calculadas apenas com dados anteriores ou iguais a essa data. O target usa somente o período futuro.

Parâmetros principais em `src/config.py`:

```text
CHURN_WINDOW_DAYS = 90
MIN_HISTORY_DAYS = 120
N_SNAPSHOTS = 5
```

Motivo:

- 90 dias é uma janela interpretável para retenção em e-commerce;
- 120 dias mínimos de histórico evitam criar snapshots cedo demais;
- múltiplos snapshots aumentam o volume de treino sem misturar futuro no passado.

## 7. Engenharia de features

A engenharia de atributos ocorre em `src/features.py`.

Features principais:

- `recency_days`: dias desde a última compra;
- `frequency`: número de pedidos;
- `monetary`: receita histórica;
- `avg_ticket`: ticket médio;
- `max_ticket`: maior pedido;
- `total_items`: quantidade total de itens;
- `avg_items_per_order`: itens médios por pedido;
- `unique_products`: diversidade de produtos;
- `items_per_product`: intensidade média por produto;
- `avg_unit_price`: preço médio unitário;
- `tenure_days`: tempo desde a primeira compra;
- `orders_per_month`: frequência mensal aproximada;
- `avg_days_between_orders`: intervalo médio entre pedidos;
- `country`: país do cliente, traduzido para português.

Motivo:

- RFM captura comportamento clássico de recompra;
- variáveis de diversidade e ticket ajudam a separar clientes ocasionais de clientes recorrentes;
- intervalo entre pedidos adiciona sinal temporal além da recência;
- país pode capturar diferenças de logística, mercado e padrão de compra.

## 8. Separação treino/teste

A separação é temporal.

Em `src/train.py`, a função `split_temporal` usa:

- snapshots anteriores para treino;
- último snapshot disponível para teste.

Motivo:

- simula o cenário real de treinar com passado para prever futuro;
- evita que o mesmo período temporal apareça ao mesmo tempo em treino e teste;
- é mais rigoroso do que split aleatório para problemas temporais.

## 9. Modelos treinados

O projeto treina dois modelos:

1. Regressão logística como baseline.
2. Random Forest como modelo principal.

Ambos usam `class_weight` para lidar com desbalanceamento.

Motivo:

- a regressão logística cria uma linha de base simples e interpretável;
- a Random Forest captura relações não lineares entre recência, frequência, valor e demais variáveis;
- comparar os dois modelos evita depender de um modelo complexo sem evidência de ganho.

## 10. Pré-processamento

O pré-processamento é implementado com `ColumnTransformer`.

Para variáveis numéricas:

- imputação pela mediana;
- padronização com `StandardScaler`.

Para variável categórica:

- imputação pela moda;
- `OneHotEncoder` com `handle_unknown="ignore"`.

Motivo:

- pipelines do scikit-learn reduzem risco de inconsistência entre treino e inferência;
- imputação protege contra valores ausentes;
- one-hot permite usar país em modelos tabulares;
- `handle_unknown="ignore"` evita erro se surgir um país novo.

## 11. Seleção do modelo

O melhor modelo é escolhido por uma função de score em `src/train.py`.

Prioridade:

1. PR-AUC;
2. ROC-AUC;
3. F1.

Motivo:

- churn é um problema de priorização e pode ter desbalanceamento;
- PR-AUC tende a ser mais informativo quando a classe positiva é mais importante;
- ROC-AUC ainda é útil como visão geral de separabilidade.

No treinamento atual com a base real, o modelo selecionado foi:

```text
random_forest
```

## 12. Métricas geradas

As métricas são geradas em `src/evaluate.py` e salvas em:

```text
reports/metrics.json
```

Métricas calculadas:

- ROC-AUC;
- PR-AUC;
- precision;
- recall;
- F1;
- matriz de confusão;
- precision, recall e lift no top 10%, 20% e 30% dos clientes por score.

No treinamento atual com a base real, a Random Forest obteve:

```text
ROC-AUC: 0.776
PR-AUC: 0.688
Precision: 0.614
Recall: 0.780
F1: 0.687
Lift top 10%: 1.813
Lift top 20%: 1.720
Lift top 30%: 1.626
```

Esses arquivos são ignorados no Git, mas são reproduzíveis com:

```bash
poetry run train-model
```

## 13. Importância de variáveis

A importância de variáveis é salva em:

```text
reports/feature_importance.csv
```

Para Random Forest, a importância vem de `feature_importances_`.

No treinamento atual, os principais sinais foram:

- receita histórica;
- total de itens;
- frequência;
- pedidos por mês;
- diversidade de produtos;
- recência.

Interpretação:

- clientes que compraram pouco, há muito tempo ou com baixa recorrência tendem a ter maior risco;
- valor monetário e intensidade de compra ajudam a priorizar impacto comercial.

## 14. Modelo treinado

O modelo é salvo em:

```text
models/churn_model.joblib
```

Esse arquivo contém um dicionário com:

- pipeline treinado do scikit-learn;
- nome do melhor modelo;
- lista de colunas numéricas;
- lista de colunas categóricas;
- métricas do treinamento.

O modelo não é versionado no Git porque é um artefato gerado. Ele pode ser recriado com:

```bash
poetry run train-model
```

## 15. Como o modelo é utilizado

O modelo é usado no fim do script `src/train.py`.

Fluxo:

1. Treina baseline e modelo principal.
2. Escolhe o melhor modelo.
3. Usa `predict_proba` no snapshot mais recente.
4. Gera `risk_score`.
5. Classifica o cliente em faixa de risco.
6. Gera uma ação recomendada.
7. Salva os arquivos para o dashboard.

Arquivos finais:

```text
data/processed/customer_risk_scores.csv
data/processed/clientes_priorizados.csv
```

O dashboard Dash não carrega o `joblib` diretamente. Ele lê o CSV de scores já gerado. Essa decisão deixa o dashboard mais leve e evita reprocessar o modelo a cada carregamento de página.

Para atualizar os scores:

```bash
poetry run train-model
```

## 16. Dashboard

O dashboard está em:

```text
app/dash_app.py
```

Ele lê:

```text
data/processed/customer_risk_scores.csv
```

O foco do dashboard é negócio, não avaliação técnica. Por isso, ele mostra:

- carteira filtrada;
- clientes em prioridade alta;
- receita histórica em risco;
- público sugerido para campanha;
- gráficos de exposição por prioridade;
- plano de ação;
- fila de acionamento.

As métricas técnicas ficam nos notebooks e em `reports/metrics.json`.

## 17. Notebooks

O projeto possui dois notebooks:

```text
notebooks/01_exploracao.ipynb
notebooks/02_modelagem.ipynb
```

O primeiro notebook cobre:

- carregamento da base;
- diagnóstico inicial;
- limpeza;
- análise exploratória;
- comportamento de compra;
- definição temporal de churn.

O segundo notebook cobre:

- construção da base analítica;
- split temporal;
- treino do baseline;
- treino da Random Forest;
- avaliação;
- lift por faixa de priorização;
- importância de variáveis;
- geração de artefatos.

Para um projeto de portfólio, os notebooks cobrem o rigor técnico essencial. Para uma versão mais avançada, próximos passos possíveis seriam:

- busca de hiperparâmetros;
- calibração de probabilidades;
- validação com mais janelas temporais;
- análise de custo-benefício por campanha;
- monitoramento de drift.

## 18. Reprodutibilidade

Fluxo completo com Poetry:

```bash
poetry install
poetry run download-data
poetry run train-model
poetry run python app/dash_app.py
```

Fluxo completo com Docker:

```bash
docker compose build
docker compose run --rm churn-app poetry run download-data
docker compose run --rm train
docker compose up churn-app
```

## 19. Limitações

- A definição de churn é uma aproximação comportamental, não um cancelamento formal.
- A base não contém informações de marketing, margem, custo de contato ou atendimento.
- A recomendação de ação é heurística e deveria ser validada em campanha real.
- O modelo estima risco, mas não prova causa.
- A priorização final deveria considerar margem e capacidade operacional.
