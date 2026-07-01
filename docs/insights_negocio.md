# Insights de Negócio - Painel de Retenção de Clientes

Este documento explica, em linguagem de negócio, o que o painel mostra e quais decisões podem ser tomadas a partir dele.

O painel foi criado para responder uma pergunta central:

> Quais clientes devem ser priorizados em ações de retenção?

Os dados analisados vêm da base real Online Retail da UCI. O snapshot final usado no painel avalia a carteira em `2011-09-10`.

## 1. Visão geral da carteira

No snapshot final, foram avaliados:

```text
3.370 clientes
```

Esses clientes foram classificados em três faixas de prioridade:

| Prioridade | Clientes | Receita histórica | Mediana de dias sem compra |
|---|---:|---:|---:|
| Alta | 629 | £249,788 | 199 dias |
| Média | 1,216 | £682,120 | 106,5 dias |
| Baixa | 1,525 | £4,523,497 | 30 dias |

## 2. O que significa cada prioridade

### Prioridade alta

Clientes com maior risco de não comprar novamente.

Esse grupo tem:

- `629 clientes`;
- cerca de `£249,8K` em receita histórica;
- mediana de `199 dias` sem compra.

Interpretação:

Esses clientes já demonstraram valor para a empresa, mas estão há muito tempo sem comprar. São candidatos naturais para campanhas de reativação, ofertas personalizadas ou contato comercial direto.

### Prioridade média

Clientes com sinais relevantes de inatividade, mas ainda não tão críticos quanto a prioridade alta.

Esse grupo tem:

- `1.216 clientes`;
- cerca de `£682,1K` em receita histórica;
- mediana de `106,5 dias` sem compra.

Interpretação:

Esse é um grupo importante para prevenção. A empresa pode agir antes que esses clientes se tornem casos mais difíceis de recuperar.

### Prioridade baixa

Clientes com menor risco no momento.

Esse grupo tem:

- `1.525 clientes`;
- cerca de `£4,52M` em receita histórica;
- mediana de `30 dias` sem compra.

Interpretação:

Esses clientes parecem mais ativos ou mais recentes. Eles não devem ser ignorados, mas provavelmente não precisam de campanhas agressivas de retenção. Uma régua normal de relacionamento tende a ser suficiente.

## 3. Principal insight do painel

O painel mostra que a estratégia de retenção não deve ser igual para todos os clientes.

Há três grupos com comportamentos diferentes:

- clientes muito inativos, que exigem reativação;
- clientes em alerta, que exigem prevenção;
- clientes saudáveis, que exigem manutenção de relacionamento.

Essa segmentação ajuda a evitar desperdício de esforço comercial e campanhas genéricas.

## 4. Oportunidade de campanha

O painel permite simular o tamanho da campanha usando os clientes mais prioritários.

Com o corte padrão de `20%` da carteira:

```text
674 clientes selecionados
£260,590 de receita histórica coberta
score médio de risco de 80,3%
mediana de 197 dias sem compra
```

Interpretação:

O top 20% é um bom ponto de partida para uma campanha inicial, porque concentra clientes com alto risco e mantém o público em um volume operacionalmente viável.

## 5. Ações recomendadas

O painel traduz o score de risco em ações comerciais.

| Ação recomendada | Clientes | Receita histórica | Mediana de dias sem compra |
|---|---:|---:|---:|
| Manter em régua de comunicação padrão | 1.496 | £4,148,793 | 22 dias |
| Reforçar relacionamento com mensagem segmentada | 1.245 | £1,056,825 | 113 dias |
| Priorizar contato consultivo ou oferta personalizada | 46 | £124,917 | 212 dias |
| Enviar campanha de reativação com incentivo | 583 | £124,871 | 197 dias |

## 6. Como interpretar as ações

### Manter em régua de comunicação padrão

Clientes com menor urgência de retenção.

São clientes mais recentes ou com menor risco. A recomendação é manter relacionamento normal, sem gastar incentivos fortes desnecessariamente.

### Reforçar relacionamento com mensagem segmentada

Clientes com sinais intermediários de afastamento.

Esse grupo ainda pode responder bem a comunicações segmentadas, recomendações de produtos, lembretes ou campanhas leves.

### Enviar campanha de reativação com incentivo

Clientes de maior risco e geralmente mais inativos.

Esse grupo pode precisar de uma razão mais forte para voltar a comprar, como desconto, frete especial, cupom ou campanha de retorno.

### Priorizar contato consultivo ou oferta personalizada

Clientes de alto valor histórico e alto risco.

Esse é um grupo pequeno, mas financeiramente relevante. Como são apenas `46 clientes`, faz sentido pensar em abordagem mais cuidadosa do que uma campanha genérica.

## 7. Mercado com maior exposição

O Reino Unido concentra a maior parte da base:

```text
3.035 clientes
£4,4M em receita histórica
571 clientes em prioridade alta
```

Interpretação:

Qualquer estratégia de retenção terá forte impacto no Reino Unido, porque esse mercado domina a carteira. Ao mesmo tempo, isso também cria concentração de risco.

Outros mercados com receita relevante:

| País | Clientes | Receita histórica |
|---|---:|---:|
| Irlanda | 3 | £185,177 |
| Países Baixos | 8 | £182,332 |
| Alemanha | 74 | £148,241 |
| França | 70 | £122,752 |
| Austrália | 9 | £113,168 |

## 8. Insight sobre mercados menores

Alguns países têm poucos clientes, mas alta receita histórica.

Exemplos:

- Irlanda;
- Países Baixos;
- Austrália;
- Alemanha;
- França.

Interpretação:

Olhar apenas quantidade de clientes pode esconder mercados pequenos, mas valiosos. Esses mercados podem merecer estratégias específicas, mesmo com baixo volume.

## 9. Clientes de alto valor em risco

O painel também ajuda a identificar clientes individuais que merecem prioridade.

Exemplo de cliente relevante:

```text
Cliente: 12346
País: Reino Unido
Receita histórica: £77,184
Dias sem compra: 234
Pedidos: 1
Prioridade: alta
```

Interpretação:

Esse tipo de cliente é importante porque tem histórico financeiro muito alto, mas está inativo há bastante tempo. Mesmo que seja um caso isolado, o impacto potencial justifica análise individual.

## 10. Decisões que o painel apoia

O painel pode apoiar decisões como:

- definir quais clientes entram na próxima campanha de retenção;
- ajustar o tamanho da campanha conforme capacidade operacional;
- separar campanhas de reativação, prevenção e relacionamento;
- priorizar clientes de maior valor histórico;
- identificar países ou mercados com maior exposição financeira;
- acompanhar a carteira por nível de risco.

## 11. Estratégia sugerida

Uma estratégia prática seria:

1. Acionar primeiro os clientes de prioridade alta.
2. Separar clientes de alto valor para contato personalizado.
3. Criar campanha de reativação com incentivo para clientes muito inativos.
4. Criar comunicação preventiva para clientes de prioridade média.
5. Manter clientes de prioridade baixa em régua de relacionamento padrão.

## 12. Limitações dos insights

Os insights devem ser interpretados com cuidado.

Limitações:

- a receita usada é histórica, não previsão de receita futura;
- o modelo indica risco, não causa da inatividade;
- a base não contém margem, custo de campanha ou canal de contato;
- uma ação real deveria ser validada com teste A/B;
- clientes com compra única muito alta podem distorcer a priorização se margem ou contexto não forem considerados.

## 13. Conclusão executiva

O painel mostra que existe uma oportunidade clara de retenção, mas a melhor ação depende do perfil do cliente.

A principal conclusão é:

> A empresa deve priorizar clientes de alto risco e alto valor, enquanto usa campanhas preventivas para clientes em risco médio e mantém relacionamento padrão com clientes saudáveis.

Essa abordagem permite concentrar esforço comercial onde há maior chance de proteger receita e reduzir perda de relacionamento.
