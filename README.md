# Propensão de adesão a depósito a prazo – N3 Modelo Preditivo

Estudante(s): `João Pedro Medeiros Izidoro` · Análise Preditiva · Bacharelado em Engenharia de Software · Prof. Luiz C. Camargo, PhD · 27/11/2026

> **Sem N1 e N2.** Não fizemos as avaliações N1 e N2. O domínio de problema (seção 1) e o Data Lakehouse (seção 2.1) foram definidos neste próprio trabalho, como parte da N3.

Todos os números deste relatório foram copiados dos arquivos gerados pela execução real do projeto: `reports/` e `models/metadata.json`. As tabelas mantêm o ponto decimal desses arquivos. O que não foi executado aparece como "não executado".

---

## 1. Domínio de problema

**Problema.** Um banco português faz campanhas de telemarketing para vender depósito a prazo. A maior parte das ligações não converte: 88,3% dos contatos da base terminaram em "não" (`reports/perfil_dados.md`). A central tem um número limitado de operadores e de horas por dia.

**Objetivo da predição.** Antes de cada ligação, estimar a probabilidade de o cliente aderir ao depósito, a partir do perfil (idade, profissão, escolaridade, saldo, empréstimos), do histórico de campanhas anteriores e dos dados do contato planejado (canal, dia e mês, número de tentativas). Com isso a central ordena a fila e liga primeiro para quem tem mais chance.

**Variável-alvo.** `aderiu`: 1 se o cliente aderiu ao depósito a prazo, 0 se não aderiu.

**Tipo de problema.** Classificação binária, porque o alvo tem dois valores. O problema é desbalanceado: 11,7% de positivos.

**Erro mais caro: o falso negativo.** O modelo diz que o cliente não vai aderir, ele fica sem ligação (ou no fim da fila), e o banco perde um depósito que renderia captação por meses. O falso positivo é uma ligação que não converte: custa alguns minutos de um operador e incomoda o cliente. Custa menos, mas não é de graça, porque a capacidade da central é limitada. Por isso a métrica principal é o recall, acompanhado de duas métricas que punem um modelo que simplesmente manda ligar para todo mundo (F1 e PR-AUC).

---

## 2. Pipeline de dados

```mermaid
flowchart LR
  U[UCI<br/>bank-full.csv] -->|download_raw| R[data/raw]
  subgraph LH[Data Lakehouse · Delta Lake]
    B[Bronze<br/>bank_marketing<br/>texto + linhagem] --> S[Silver<br/>contatos<br/>tipado, sem duplicatas,<br/>regras de qualidade]
    S --> G[Gold<br/>contatos_campanha<br/>nomes de negócio, alvo 0/1]
  end
  R -->|build_bronze| B
  G -->|ingest.load_data| I[DataFrame]
  I -->|ingest.clean<br/>remove duracao_ligacao_seg| C[Dados do modelo]
  C -->|train_test_split<br/>estratificado, seed 42| TR[Treino 80%]
  C --> TE[Teste 20%]
  TR -->|fit| P[Pipeline scikit-learn<br/>atributos + imputação +<br/>padronização + one-hot + modelo]
  TE -->|apenas predict| M[Métricas de teste]
  P --> M
  P -->|joblib.dump| J[models/modelo.joblib]
  J -->|joblib.load| D[predict.py / FastAPI]
```

### 2.1 Origem: dataset UCI e Data Lakehouse

**Dataset.** _Bank Marketing_, UCI Machine Learning Repository, arquivo `bank-full.csv`: 45.211 linhas, 16 atributos + alvo, separador `;`, licença CC BY 4.0. O arquivo está versionado em `data/raw/bank-full.csv`, para a demonstração funcionar sem internet.

**Por que um Data Lakehouse.** Ele guarda os dados em arquivos abertos e baratos (Parquet), como um data lake, e acrescenta um log de transações (Delta Lake) que dá as garantias de um data warehouse: transações ACID, esquema verificado na escrita e **versões das tabelas (time travel)**. O treino registra a versão da tabela gold usada (`gold_version` no `models/metadata.json`), o que torna o modelo reproduzível mesmo que o lakehouse seja atualizado depois.

**Implementação.** Biblioteca `deltalake` (delta-rs) com pandas, sem Spark. As tabelas ficam em pastas locais dentro de `lakehouse/` (fora do Git: o script reconstrói tudo). Em produção, o mesmo código gravaria em S3 ou MinIO trocando o caminho por `s3://...`.

| Camada     | Tabela Delta                       | Conteúdo                  | Transformações                                                                                                                                         |
| ---------- | ---------------------------------- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Bronze** | `lakehouse/bronze/bank_marketing`  | O CSV como chegou         | Tudo como texto; acrescenta linhagem: `_arquivo_origem` e `_ingerido_em` (UTC).                                                                        |
| **Silver** | `lakehouse/silver/contatos`        | Dados limpos e confiáveis | Tipos corretos (inteiros); texto sem espaços e em minúsculas; duplicatas removidas; regras de qualidade aplicadas. Nomes originais das colunas.        |
| **Gold**   | `lakehouse/gold/contatos_campanha` | Camada de negócio         | Nomes em português; alvo `aderiu` como 0/1. Mantém `duracao_ligacao_seg`, útil para análises _depois_ da ligação; o pipeline do modelo a remove (2.6). |

**Regras de qualidade da silver** (regras fixas de negócio, sem estatística do conjunto):

- `y` ∈ {yes, no}; `month` ∈ {jan, …, dec};
- `age` entre 18 e 100; `day` entre 1 e 31;
- `duration ≥ 0`; `campaign ≥ 1`; `previous ≥ 0`; `pdays = -1` ou `pdays ≥ 0`;
- colunas numéricas convertíveis para inteiro.

**Dicionário de dados (tabela gold)**

| Coluna gold                   | Origem      | Tipo            | Descrição                                                                                                                            | Conhecida antes da ligação?        |
| ----------------------------- | ----------- | --------------- | ------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------- |
| `idade`                       | `age`       | inteiro         | Idade do cliente                                                                                                                     | Sim                                |
| `profissao`                   | `job`       | categoria       | admin., blue-collar, entrepreneur, housemaid, management, retired, self-employed, services, student, technician, unemployed, unknown | Sim                                |
| `estado_civil`                | `marital`   | categoria       | married, single, divorced (divorced inclui viúvos)                                                                                   | Sim                                |
| `escolaridade`                | `education` | categoria       | primary, secondary, tertiary, unknown                                                                                                | Sim                                |
| `inadimplente`                | `default`   | categoria       | Tem crédito em atraso? yes/no                                                                                                        | Sim                                |
| `saldo_medio_anual`           | `balance`   | inteiro (euros) | Saldo médio anual; pode ser negativo                                                                                                 | Sim                                |
| `financiamento_imobiliario`   | `housing`   | categoria       | Tem financiamento imobiliário? yes/no                                                                                                | Sim                                |
| `emprestimo_pessoal`          | `loan`      | categoria       | Tem empréstimo pessoal? yes/no                                                                                                       | Sim                                |
| `tipo_contato`                | `contact`   | categoria       | cellular, telephone, unknown                                                                                                         | Sim                                |
| `dia_contato`                 | `day`       | inteiro         | Dia do mês do último contato                                                                                                         | Sim (data planejada)               |
| `mes_contato`                 | `month`     | categoria       | jan … dec                                                                                                                            | Sim (data planejada)               |
| `duracao_ligacao_seg`         | `duration`  | inteiro         | Duração do último contato, em segundos                                                                                               | **Não: vazamento**                 |
| `contatos_campanha`           | `campaign`  | inteiro         | Contatos com o cliente nesta campanha, incluindo o último                                                                            | Sim, contando a ligação atual (2.7) |
| `dias_desde_contato_anterior` | `pdays`     | inteiro         | Dias desde o último contato numa campanha anterior; `-1` = nunca contatado                                                           | Sim                                |
| `contatos_anteriores`         | `previous`  | inteiro         | Contatos antes desta campanha                                                                                                        | Sim                                |
| `resultado_campanha_anterior` | `poutcome`  | categoria       | failure, success, other, unknown                                                                                                     | Sim                                |
| `aderiu`                      | `y`         | inteiro 0/1     | **Alvo**: 1 = aderiu ao depósito a prazo                                                                                             | —                                  |

Valores `unknown` são mantidos como uma categoria própria: "não informado" também é informação.

### 2.2 Ingestão

- **`src/lakehouse.py`** (`uv run python -m src.lakehouse`): usa `data/raw/bank-full.csv` se ele existir; senão baixa o zip da UCI e procura o CSV dentro dos zips aninhados. Depois grava bronze → silver → gold e gera `reports/lakehouse.md`.
- **`src/ingest.py`**: `load_data()` lê a gold com `DeltaTable("lakehouse/gold/contatos_campanha").to_pandas(engine="datafusion")` e devolve também a versão Delta lida, que o treino grava no `metadata.json` (`"gold_version": 1`). Logo depois de ler, ordena as linhas por todas as colunas (motivo em 2.5).

Resultado da carga (`reports/lakehouse.md`):

```text
- Arquivo de origem: `data/raw/bank-full.csv`
- Bronze: 45211 linhas
- Silver: 45211 linhas (0 duplicadas e 0 inválidas removidas)
- Gold: 45211 linhas × 17 colunas; adesão = 11.7%
- Esperado (UCI): 45.211 linhas e cerca de 11,7% de adesão

Versões Delta: `lakehouse/bronze/bank_marketing` = v1, `lakehouse/silver/contatos` = v1, `lakehouse/gold/contatos_campanha` = v1
```

O arquivo confere com o esperado: 45.211 linhas, 17 colunas e 11,7% de adesão. As tabelas estão na versão 1 porque a carga foi executada duas vezes: cada gravação com `mode="overwrite"` cria uma versão nova, e a anterior continua disponível no log do Delta.

### 2.3 Limpeza e tratamento

**Na silver:** conversão das colunas numéricas para inteiro, texto sem espaços e em minúsculas, remoção de duplicatas e aplicação das regras de qualidade (2.1). Nesta base, nenhuma linha foi removida (0 duplicadas e 0 inválidas): o arquivo da UCI já vem limpo. As regras continuam no código como garantia, e o relatório registra quantas linhas saíram em cada carga.

**No `clean()` (`src/ingest.py`):** remove duplicatas e linhas sem alvo, remove `duracao_ligacao_seg` e garante o alvo como 0/1. São só regras fixas, sem nenhuma estatística do conjunto. O perfil da gold (`reports/perfil_dados.md`) mostra 0% de nulos em todas as 17 colunas.

A regra que separa o que pode ser feito antes ou depois do split:

| Tipo                                                      | Neste projeto                                                                                                               | Onde                                                        | Por quê                                                              |
| --------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- | -------------------------------------------------------------------- |
| **Sem estado**: regra fixa, não aprende nada com os dados | tipos e padronização de texto; duplicatas; regras de qualidade; nomes de negócio; alvo 0/1; remoção de `duracao_ligacao_seg` | silver, gold e `clean()`, **antes** do split                | Não usa estatística do conjunto, então não vaza informação do teste. |
| **Com estado**: aprende parâmetros com os dados           | mediana para imputar `dias_desde_contato_anterior`; média e desvio da padronização; categorias do one-hot                    | dentro do `Pipeline` do scikit-learn, ajustado **só no treino** | Se ajustado antes do split, estatísticas do teste entram no treino.  |

### 2.4 Transformação e engenharia de atributos

- **Gold:** nomes de negócio em português e alvo 0/1 (2.1).
- **Atributos derivados (`src/features.py`, função `add_features`)**, calculados linha a linha:
  - `contatado_antes` = 1 se `dias_desde_contato_anterior != -1`;
  - `-1` em `dias_desde_contato_anterior` vira vazio, porque é um código ("nunca contatado") e não um número de dias. O vazio é preenchido pela mediana dentro do pipeline;
  - `saldo_negativo` = 1 se `saldo_medio_anual < 0`.
- **Pré-processamento (`src/pipeline.py`)**, tudo dentro de um `Pipeline` do scikit-learn:
  1. `FunctionTransformer(add_features)`: os atributos derivados;
  2. numéricas: `SimpleImputer(strategy="median")` e `StandardScaler`;
  3. categóricas: `SimpleImputer(strategy="most_frequent")` e `OneHotEncoder(handle_unknown="ignore")`;
  4. `ColumnTransformer` só com as colunas listadas em `src/config.py`; o resto é descartado.
- `add_features` é uma função nomeada em módulo, nunca `lambda`: o pickle não serializa lambdas, e o modelo salvo precisa importá-la ao ser carregado.
- O mesmo pré-processamento serve a todos os modelos, para a comparação ser justa.

### 2.5 Separação dos dados

Hold-out 80/20 com `train_test_split(..., test_size=0.2, random_state=42, stratify=y)`, feito logo depois de `clean()` e antes de qualquer `fit`. O `stratify=y` mantém a mesma proporção de positivos nos dois conjuntos: a PR-AUC do Dummy, que é igual à proporção de positivos, deu 0.117 no treino e no teste (`reports/metricas.csv`).

**Ordem das linhas.** A leitura do Delta com a engine DataFusion não garante a ordem das linhas: em leituras repetidas da mesma tabela gold, a ordem variou. Como o `train_test_split` sorteia _posições_, outra ordem significaria outro conjunto de teste a cada execução, mesmo com a semente 42. Por isso `load_data()` ordena as linhas por todas as colunas logo depois de ler. Conferência: duas execuções seguidas de `python -m src.train` geraram relatórios idênticos.

Split temporal e split por grupo não são possíveis: não há coluna de ano nem identificador de cliente (2.7).

### 2.6 Cuidados contra vazamento

1. **`duracao_ligacao_seg` removida** em `clean()`: só existe depois da ligação, e duração 0 implica "não aderiu".
2. **Alvo fora de X**, verificado em teste automatizado (`tests/test_pipeline.py`).
3. **Pré-processamento com estado dentro do `Pipeline`**, ajustado só em `X_train`. Nenhum `fit` ou `fit_transform` no DataFrame inteiro.
4. **Duplicatas removidas** na silver, antes do split (nesta base, 0).
5. **`ColumnTransformer` com lista explícita de colunas**: mesmo que uma coluna proibida chegasse a X, ela seria descartada.
6. **Teste fora das decisões:** os hiperparâmetros são fixos em `src/models.py` (ajuste de hiperparâmetros: não executado) e o modelo é escolhido pela validação cruzada no treino.
7. **Desbalanceamento** tratado com `class_weight="balanced"`, sem reamostragem antes do split.
8. **`contatos_campanha`** discutida nas limitações (2.7).
9. **Sinal de alerta:** nenhuma métrica de teste ficou perto de 1 (a maior PR-AUC foi 0.467). A importância dos atributos não foi calculada (não executado).

**Experimento de vazamento** (`uv run python -m src.train --experimento-vazamento`): o HistGradientBoosting treinado no mesmo split, sem e com `duracao_ligacao_seg`. Esse modelo nunca é salvo.

`reports/experimento_vazamento.md`:

|                         |   Recall |    F1 |   PR-AUC |
|:------------------------|---------:|------:|---------:|
| sem duração (correto)   |    0.627 | 0.458 |    0.467 |
| com duração (vazamento) |    0.884 | 0.595 |    0.65  |

Com a duração, o recall sobe de 0,627 para 0,884 e a PR-AUC de 0,467 para 0,650. O modelo parece muito melhor, mas é inútil na prática: a duração só é conhecida depois da ligação, e o objetivo é decidir _antes_ de ligar.

### 2.7 Limitações

1. **`duracao_ligacao_seg` é vazamento** e fica fora do modelo. O experimento de 2.6 mostra quanto as métricas inflariam com ela.
2. **`contatos_campanha` exige cuidado.** Ela conta as tentativas _incluindo_ o último contato, e clientes que aderem deixam de ser chamados. Foi mantida porque, no momento da predição, o número de tentativas até a ligação atual é conhecido. É um ponto a defender, não a esconder.
3. **Ordem temporal sem ano.** Os dados estão em ordem cronológica (maio/2008 a novembro/2010, período da crise financeira), mas sem coluna de ano. O split é aleatório estratificado; o desempenho pode ser diferente em outro contexto econômico.
4. **Sem identificador de cliente.** Não dá para garantir que o mesmo cliente não aparece no treino e no teste.
5. **Generalização.** Dados de um banco português de 2008–2010. Aplicar em outro banco ou época exigiria retreinar.

---

## 3. Modelagem e avaliação

### 3.1 Treinamento e teste

Três algoritmos de famílias diferentes e um modelo de referência, todos pelo mesmo `build_pipeline()` (`src/models.py`):

| Modelo                 | Família              | Configuração                                                     |
| ---------------------- | -------------------- | ---------------------------------------------------------------- |
| `DummyClassifier`      | referência           | `strategy="most_frequent"`: prevê sempre "não aderiu"            |
| Regressão Logística    | linear               | `max_iter=1000`, `class_weight="balanced"`                       |
| Random Forest          | bagging de árvores   | `n_estimators=300`, `min_samples_leaf=5`, `class_weight="balanced"` |
| HistGradientBoosting   | boosting de árvores  | `class_weight="balanced"`                                        |

**Por que o Dummy:** ele não aprende nada. Como prevê sempre a classe majoritária, acertaria 88,3% das vezes (a proporção de "não aderiu", `reports/perfil_dados.md`), com recall e F1 iguais a 0. É a linha de base que os modelos precisam superar com folga, e o melhor argumento para não usar acurácia.

**Protocolo:**

- hold-out 80/20, estratificado, `random_state=42` (2.5);
- validação cruzada de 5 folds **no treino** (`StratifiedKFold(n_splits=5, shuffle=True, random_state=42)`), com média ± desvio das três métricas, para mostrar estabilidade e escolher o modelo;
- **os resultados oficiais são os do conjunto de teste**; as métricas de treino servem só para discutir sobreajuste;
- semente `42` em tudo que tem aleatoriedade (split, validação cruzada e modelos);
- ajuste de hiperparâmetros (`GridSearchCV`): não executado. Ajuste do limiar de decisão: não executado (limiar padrão 0,5).

### 3.2 Métricas

Classe positiva = "aderiu" (1). TP = aderiu e o modelo disse que sim; FN = aderiu e o modelo disse que não; FP = não aderiu e o modelo disse que sim. As três métricas estão em `src/evaluate.py`.

**1. Recall da classe "aderiu" (métrica principal)**

- _O que mede:_ dos clientes que realmente aderiram, quantos o modelo encontrou. `Recall = TP / (TP + FN)`.
- _Faixa:_ 0 a 1. O Dummy tira 0. Quanto mais perto de 1, menos clientes interessados ficam sem ligação.
- _Por que serve aqui:_ mede diretamente o erro mais caro, o falso negativo (depósito não captado). Cuidado: recall 1 é fácil, basta mandar ligar para todo mundo. Por isso ele vem acompanhado das duas métricas seguintes.

**2. F1 da classe "aderiu" (robusta a desbalanceamento)**

- _O que mede:_ média harmônica de precisão (`TP / (TP + FP)`) e recall. `F1 = 2 · Precisão · Recall / (Precisão + Recall)`.
- _Faixa:_ 0 a 1. O Dummy tira 0. Só é alto quando precisão e recall são altos ao mesmo tempo.
- _Por que serve aqui:_ equilibra o recall com o custo das ligações inúteis (capacidade limitada da central). Não se deixa enganar pelos 88,3% de "não", ao contrário da acurácia.

**3. PR-AUC / average precision (robusta a desbalanceamento)**

- _O que mede:_ a qualidade da ordenação dos clientes pela probabilidade prevista, resumindo a curva precisão × recall em todos os limiares. `AP = Σₙ (Rₙ − Rₙ₋₁) · Pₙ`, calculada sobre as probabilidades.
- _Faixa:_ 0 a 1. A linha de base é a proporção de positivos (0,117, o valor do Dummy). Quanto mais acima dela, melhor.
- _Por que serve aqui:_ o uso real do modelo é ordenar a fila de ligações. A PR-AUC avalia essa ordenação sem depender do limiar 0,5 e foca na classe rara, a que interessa.

**Por que não acurácia:** o Dummy, que não aprendeu nada, já teria 88,3%.

**Valor bom:** depende do negócio. O mínimo é superar o Dummy com folga, o que os três modelos fazem (3.3).

### 3.3 Comparação e escolha do modelo

**Conjunto de teste** (`reports/comparacao_teste.md`):

| modelo                   |   Recall |        F1 |    PR-AUC |
|:-------------------------|---------:|----------:|----------:|
| Dummy (referência)       |    0     |     0     |     0.117 |
| Regressão Logística      |    0.637 |     0.384 |     0.414 |
| Random Forest            |    0.595 |     0.464 |     0.462 |
| **HistGradientBoosting** | **0.627** | **0.458** | **0.467** |

**Recall: treino × teste (sobreajuste)** (`reports/comparacao_teste.md`):

| modelo               |   treino |   teste |   diferença |
|:---------------------|---------:|--------:|------------:|
| Dummy (referência)   |    0     |   0     |       0     |
| Regressão Logística  |    0.621 |   0.637 |      -0.016 |
| Random Forest        |    0.877 |   0.595 |       0.282 |
| HistGradientBoosting |    0.697 |   0.627 |       0.071 |

A Random Forest mostra sobreajuste forte: no treino, recall de 0.877, F1 de 0.650 e PR-AUC de 0.715, contra 0.595, 0.464 e 0.462 no teste (`reports/metricas.csv`). A Regressão Logística praticamente não muda entre treino e teste.

**Validação cruzada no treino, 5 folds** (`reports/cv.csv`, média ± desvio, arredondado):

| modelo               | PR-AUC          | Recall          | F1              |
| -------------------- | --------------- | --------------- | --------------- |
| Dummy (referência)   | 0.117 ± 0.000   | 0.000 ± 0.000   | 0.000 ± 0.000   |
| Regressão Logística  | 0.400 ± 0.008   | 0.617 ± 0.008   | 0.372 ± 0.005   |
| Random Forest        | 0.440 ± 0.013   | 0.583 ± 0.007   | 0.460 ± 0.006   |
| HistGradientBoosting | 0.447 ± 0.006   | 0.624 ± 0.011   | 0.452 ± 0.009   |

**Escolha: HistGradientBoosting.** O raciocínio, na ordem:

1. **Critério.** Vence a maior PR-AUC média na validação cruzada do treino, porque o uso real é ordenar a fila de ligações e a PR-AUC mede essa ordenação sem depender do limiar 0,5. O `train.py` aplica a regra automaticamente e o teste não participa da decisão. O maior valor é o do HistGradientBoosting (0.447), e os três modelos superam o Dummy (0.117) com folga.
2. **Quase empate.** HistGradientBoosting (0.4467 ± 0.0056) e Random Forest (0.4405 ± 0.0135) ficaram separados por 0,0062. A diferença é maior que o desvio do HistGradientBoosting, mas menor que o da Random Forest. Pelo lado conservador, tratamos como empate, e o critério manda justificar a escolha quando a diferença é menor que o desvio. A Regressão Logística (0.400 ± 0.008) está claramente abaixo, fora do empate.
3. **Desempate.** Entre os dois, vale a métrica do erro mais caro, ainda na validação cruzada: recall médio de 0.624 do HistGradientBoosting contra 0.583 da Random Forest. A diferença (0,041) é maior que o desvio de cada um (0.011 e 0.007). Pelas duas leituras (vitória direta pela PR-AUC, ou empate desfeito pelo recall), o escolhido é o mesmo.
4. **Confirmação no teste** (depois da escolha, não como critério). O HistGradientBoosting tem a maior PR-AUC no teste (0.467, contra 0.462 da Random Forest, 0.414 da Regressão Logística e linha de base 0.117) e sobreajuste baixo: recall de 0.697 no treino contra 0.627 no teste, diferença de 0.071; a Random Forest tem diferença de 0.282. O teste também mostra dois pontos que não mudam a escolha:
   - a Regressão Logística tem recall de teste um pouco maior (0.637 contra 0.627), mas F1 (0.384) e PR-AUC (0.414) bem menores: ela encontra mais positivos porque diz "sim" com mais facilidade;
   - a Random Forest tem F1 de teste um pouco maior (0.464 contra 0.458), mas com o sobreajuste forte visto acima.

**O que o modelo escolhido faz, em números** (matriz de confusão do teste, `reports/figuras/matriz_confusao.png`): 663 clientes que aderiram foram encontrados e 395 ficaram de fora; 1.174 ligações sugeridas não converteriam e 6.811 clientes que não aderiram foram corretamente deixados para depois.

- Recall = 663 / (663 + 395) = 0,627: **de cada 10 clientes que aderem, o modelo encontra cerca de 6**, contra 0 do Dummy.
- Precisão = 663 / (663 + 1.174) = 0,361: **de cada 10 ligações sugeridas, 3 a 4 convertem**, contra cerca de 1 em 10 ligando ao acaso (11,7%).
- F1 = 0.458 e PR-AUC = 0.467 mostram que ele não consegue o recall apenas mandando ligar para todo mundo.

Como no nosso domínio perder um cliente que aderiria custa mais que uma ligação a mais, o recall é a métrica que acompanhamos para o erro mais caro.

![Matriz de confusão do HistGradientBoosting no teste](reports/figuras/matriz_confusao.png)

![Curva precisão × recall do HistGradientBoosting no teste](reports/figuras/curva_pr.png)

A curva precisão × recall mostra a troca disponível para a central: aceitando precisão menor, o recall sobe. Escolher outro limiar com validação cruzada no treino seria o próximo passo (não executado).

---

## 4. Deploy

**Pipeline completo salvo.** `src/train.py` salva em `models/modelo.joblib` o `Pipeline` inteiro (atributos derivados + imputação + padronização + one-hot + modelo), nunca só o estimador. O cliente novo chega no formato da gold e o pipeline faz todo o resto sozinho. O pipeline salvo é o mesmo que foi avaliado (treinado em `X_train`).

**`models/metadata.json`** guarda: modelo `HistGradientBoosting`; data de criação; Python `3.12.13`; scikit-learn `1.9.1`; tabela `lakehouse/gold/contatos_campanha` na versão Delta `1`; as 15 colunas de entrada e seus tipos (sem `duracao_ligacao_seg`); semente `42`; métricas de teste; e o SHA-256 do arquivo do modelo.

**Script** (`src/predict.py`), com o cliente fictício `exemplos/novo_registro.json`:

```bash
uv run python -m src.predict --input exemplos/novo_registro.json
```

Entrada:

```json
{
  "idade": 35,
  "profissao": "management",
  "estado_civil": "married",
  "escolaridade": "tertiary",
  "inadimplente": "no",
  "saldo_medio_anual": 1500,
  "financiamento_imobiliario": "yes",
  "emprestimo_pessoal": "no",
  "tipo_contato": "cellular",
  "dia_contato": 15,
  "mes_contato": "may",
  "contatos_campanha": 1,
  "dias_desde_contato_anterior": -1,
  "contatos_anteriores": 0,
  "resultado_campanha_anterior": "unknown"
}
```

Saída:

```json
{
  "predicao": 1,
  "aderiu": true,
  "probabilidade_aderir": 0.5075
}
```

**API** (`api/app.py`, FastAPI), sempre a partir da raiz do projeto:

```bash
uv run uvicorn api.app:app --reload
```

- `GET /health` → `{"status":"ok","modelo":"HistGradientBoosting","gold_version":1}`
- `POST /predict` → recebe um cliente no formato acima e devolve a mesma resposta do script.
- Swagger para testar ao vivo: <http://127.0.0.1:8000/docs>.
- A entrada é validada com as mesmas faixas das regras da silver: por exemplo, `idade` fora de 18–100 é recusada com erro 422 antes de chegar ao modelo.

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d @exemplos/novo_registro.json
```

**Versões.** `requirements.txt` tem as versões exatas (`==`) de todos os pacotes, geradas do `uv.lock` com `uv export`; inclui `scikit-learn==1.9.1`, a mesma versão registrada no `metadata.json`. O arquivo salvo depende da versão do scikit-learn: carregar com outra versão pode falhar ou mudar resultados, por isso `load_model()` avisa quando ela difere.

**Segurança.**

- Joblib usa pickle, e **carregar um pickle executa código**: só carregue arquivos gerados por você ou de fonte confiável.
- `load_model()` confere o SHA-256 do `modelo.joblib` com o `metadata.json` **antes** de carregar, e se recusa a carregar se não conferir.
- A API nunca aceita upload de modelo; o caminho do arquivo é fixo no código.

**Testes** (`uv run pytest -q`, depois do lakehouse e do treino): três testes em `tests/test_pipeline.py`, todos passando:

- alvo e `duracao_ligacao_seg` fora das entradas do modelo;
- o arquivo salvo é um `Pipeline` completo, e as colunas de entrada do `metadata.json` não incluem a coluna de vazamento;
- o exemplo `exemplos/novo_registro.json` gera uma previsão 0 ou 1 e uma probabilidade entre 0 e 1.

---

## Como reproduzir

Da raiz do projeto, com o [uv](https://docs.astral.sh/uv/) instalado:

```bash
uv sync
```

```bash
uv run python -m src.lakehouse
```

```bash
uv run python -m src.train --experimento-vazamento
```

```bash
uv run python -m src.predict --input exemplos/novo_registro.json
```

```bash
uv run uvicorn api.app:app --reload
```

```bash
uv run pytest -q
```

Sem uv: `pip install -r requirements.txt` e os mesmos comandos sem o prefixo `uv run`.

Observações:

- O `bank-full.csv` já está em `data/raw/`, então não é preciso internet.
- Cada execução do lakehouse cria uma nova versão das tabelas Delta. Os números deste relatório vêm da execução com a gold na versão 1 (a carga foi feita duas vezes). Num clone novo, a primeira carga gera a versão 0: o número muda em `reports/lakehouse.md`, no `metadata.json` e no `/health`, mas os dados são os mesmos.
- O treino é reproduzível: duas execuções seguidas geraram relatórios idênticos (2.5), e num clone limpo do repositório as métricas, as figuras e o arquivo do modelo saíram idênticos aos versionados.
- O treino leva alguns minutos; a Random Forest é a parte mais lenta.

---

## Fonte dos dados

Moro, S., Cortez, P., & Rita, P. (2014). _A data-driven approach to predict the success of bank telemarketing_. Decision Support Systems, 62, 22–31.

_Bank Marketing_, UCI Machine Learning Repository: <https://archive.ics.uci.edu/dataset/222/bank+marketing>. Licença CC BY 4.0.
