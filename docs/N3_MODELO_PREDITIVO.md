# Avaliação N3 – Modelo Preditivo: especificação para implementação

> **Disciplina:** Análise Preditiva · **Curso:** Bacharelado em Engenharia de Software · **Professor:** Luiz C. Camargo, PhD · **Data:** 27/11/2026
> **Formato:** dupla (ou individual), com avaliação **individual in loco**: cada estudante apresenta e discute os resultados.
> **Objetivo:** demonstrar um modelo preditivo construído sobre um pipeline de dados e um repositório (Data Lakehouse), a partir de um domínio de problema definido.
> **Sem N1 e N2:** não temos as avaliações anteriores. O domínio e o lakehouse foram definidos neste trabalho. O README e a apresentação dizem isso explicitamente e nunca os apresentam como entregas da N1 ou da N2.

**Projeto:** priorização de clientes numa campanha de telemarketing bancário. Classificação binária sobre o dataset público _Bank Marketing_ (UCI), servido por um Data Lakehouse local em Delta Lake com camadas bronze, silver e gold.

---

## Como usar este documento

Este arquivo é a especificação completa do trabalho, escrita para uma LLM (ou pessoa) implementar.

1. Leia a **Seção 0**: ela define o domínio, os dados e o lakehouse (no lugar da N1 e da N2, que não temos).
2. Implemente na ordem da **Seção 10**. Os trechos de código deste documento são o ponto de partida: foram executados juntos, de ponta a ponta, com dados sintéticos no formato do `bank-full.csv` (o arquivo real ainda precisa ser conferido, §0.3).
3. Confira o **checklist da Seção 12** antes de entregar: cada item corresponde a pontos da avaliação.

### Regras para quem implementar

- Siga a Seção 0. **Não troque** dataset, alvo, colunas ou métricas sem perguntar aos estudantes.
- **Não invente números.** Toda métrica, tabela e conclusão do README vem da execução real de `python -m src.train`. O que não foi executado aparece como "não executado".
- O **conjunto de teste é usado só na avaliação final.** Hiperparâmetros, limiar de decisão e atributos são escolhidos sem olhar para ele (use validação cruzada no treino).
- Use `RANDOM_STATE = 42` em tudo que tem aleatoriedade: split, validação cruzada e modelos.
- Código simples e legível. Os estudantes vão precisar explicar cada parte na defesa.
- Se o arquivo baixado não bater com o esperado (§0.3), pare e avise. Não ajuste o código para "fazer caber".

---

## 0. Contexto do projeto

### 0.1 Resumo

| Campo                             | Valor                                                                                                                                                                                                     |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Domínio de problema               | Marketing bancário: campanhas de telemarketing para venda de depósito a prazo.                                                                                                                            |
| Pergunta que o modelo responde    | Dado o perfil do cliente, o histórico de campanhas anteriores e os dados do contato planejado, ele vai aderir ao depósito a prazo?                                                                        |
| Uso da predição                   | Ordenar a fila da central: ligar primeiro para quem tem maior probabilidade de aderir.                                                                                                                    |
| Momento da predição               | **Antes** da ligação.                                                                                                                                                                                     |
| Variável-alvo                     | `aderiu` (origem: coluna `y`). 1 = aderiu, 0 = não aderiu.                                                                                                                                                |
| Tipo de problema                  | Classificação binária, desbalanceada.                                                                                                                                                                     |
| Classe positiva                   | `1` (aderiu).                                                                                                                                                                                             |
| **Erro mais caro**                | **Falso negativo**: cliente que aderiria fica sem ligação (ou no fim da fila) e o banco perde a captação. Detalhes em §0.2.                                                                               |
| Dataset                           | UCI _Bank Marketing_, arquivo `bank-full.csv`: 45.211 linhas, 16 atributos + alvo, separador `;`. Licença CC BY 4.0.                                                                                      |
| Repositório de dados              | Data Lakehouse local em Delta Lake (biblioteca `deltalake`), arquitetura medalhão, pasta `lakehouse/`.                                                                                                    |
| Tabela de origem do modelo        | `lakehouse/gold/contatos_campanha`                                                                                                                                                                        |
| Como ler os dados                 | `DeltaTable("lakehouse/gold/contatos_campanha").to_pandas(engine="datafusion")`                                                                                                                           |
| Granularidade                     | Uma linha = um cliente contatado na campanha, com os dados do último contato.                                                                                                                             |
| Proporção das classes             | ≈ 88,3% não aderiu / 11,7% aderiu → usar `class_weight="balanced"`.                                                                                                                                       |
| Coluna de data/tempo              | Não há data completa: só dia e mês do contato, sem ano. Os registros vão de maio/2008 a novembro/2010, em ordem cronológica. → split aleatório estratificado, com a limitação declarada (§0.6).           |
| Coluna de entidade/grupo          | Não há id de cliente. → limitação declarada (§0.6).                                                                                                                                                       |
| Colunas identificadoras           | Nenhuma na gold. As colunas de linhagem (`_arquivo_origem`, `_ingerido_em`) ficam só na bronze.                                                                                                           |
| **Colunas proibidas (vazamento)** | `duracao_ligacao_seg` (origem: `duration`). Só é conhecida depois da ligação. A própria documentação do dataset avisa que, se `duration = 0`, então `y = "no"`, e que o atributo só serve para benchmark. |
| Atributos numéricos               | `idade`, `saldo_medio_anual`, `dia_contato`, `contatos_campanha`, `dias_desde_contato_anterior`, `contatos_anteriores` + derivados `contatado_antes`, `saldo_negativo`                                    |
| Atributos categóricos             | `profissao`, `estado_civil`, `escolaridade`, `inadimplente`, `financiamento_imobiliario`, `emprestimo_pessoal`, `tipo_contato`, `mes_contato`, `resultado_campanha_anterior`                              |
| Atributos derivados               | `contatado_antes` = 1 se `dias_desde_contato_anterior != -1`; `-1` em `dias_desde_contato_anterior` vira vazio (imputado no pipeline); `saldo_negativo` = 1 se `saldo_medio_anual < 0`.                   |
| Três métricas                     | **Recall** da classe "aderiu" (principal), **F1** e **PR-AUC** (average precision). Justificativa em §6.2.                                                                                                |
| Critério de escolha do modelo     | Maior **PR-AUC média na validação cruzada do treino** (§7.2). O teste só confirma e alimenta a tabela de comparação.                                                                                      |
| Demonstração do deploy            | Script (`src/predict.py`) + API FastAPI (`api/app.py`).                                                                                                                                                   |
| Semente                           | `42`                                                                                                                                                                                                      |

### 0.2 Domínio de problema (base do README §1)

> **Problema:** um banco português faz campanhas de telemarketing para vender depósito a prazo. A maior parte das ligações não converte (cerca de 88% dos contatos terminam em "não"), e a central tem um número limitado de operadores e de horas por dia.
>
> **Objetivo da predição:** antes de cada ligação, estimar a probabilidade de o cliente aderir ao depósito, a partir do perfil (idade, profissão, escolaridade, saldo, empréstimos), do histórico de campanhas anteriores e dos dados do contato planejado (canal, dia e mês, número de tentativas). Com isso a central ordena a fila e liga primeiro para quem tem mais chance.
>
> **Variável-alvo:** `aderiu`: 1 se o cliente aderiu ao depósito a prazo, 0 se não aderiu.
>
> **Tipo:** classificação binária, porque o alvo tem dois valores. O problema é desbalanceado: cerca de 11,7% de positivos.
>
> **Erro mais caro:** o falso negativo. O modelo diz que o cliente não vai aderir, ele fica sem ligação, e o banco perde um depósito que renderia captação por meses. O falso positivo é uma ligação que não converte: custa alguns minutos de um operador e incomoda o cliente. Custa menos, mas não é de graça, porque a capacidade da central é limitada. Por isso a métrica principal é o recall, acompanhado de duas métricas que punem um modelo que simplesmente manda ligar para todo mundo (F1 e PR-AUC).

### 0.3 Dados de origem

- **Dataset:** _Bank Marketing_, UCI Machine Learning Repository: <https://archive.ics.uci.edu/dataset/222/bank+marketing>
- **Citação:** Moro, S., Cortez, P., & Rita, P. (2014). _A data-driven approach to predict the success of bank telemarketing_. Decision Support Systems, 62, 22–31.
- **Licença:** CC BY 4.0. Pode ser redistribuído citando a fonte.
- **Download:** `https://archive.ics.uci.edu/static/public/222/bank+marketing.zip`. O zip contém outros zips; o arquivo usado é o `bank-full.csv`, que está dentro de `bank.zip`. O `src/lakehouse.py` (§4.1) baixa e extrai sozinho.
- **Se o download falhar** (rede bloqueada, site fora do ar): baixar o zip manualmente pelo navegador, extrair o `bank-full.csv` e salvar em `data/raw/bank-full.csv`. O script usa o arquivo local se ele existir.
- **Versionar** o `data/raw/bank-full.csv` no repositório do trabalho, para a demonstração funcionar sem internet.
- **Conferência ao carregar** (o relatório `reports/lakehouse.md` mostra os números):
  - 45.211 linhas, 17 colunas, cerca de 11,7% de `y = "yes"`;
  - `bank.csv` (4.521 linhas) é uma amostra de 10%: arquivo errado;
  - `bank-additional-full.csv` (41.188 linhas, colunas diferentes) é outra versão do dataset: arquivo errado.

### 0.4 Repositório de dados: Data Lakehouse (definido neste trabalho, no lugar da N2)

**Por que um Lakehouse:** guarda os dados em arquivos abertos e baratos (Parquet), como um data lake, e acrescenta um log de transações (Delta Lake) que dá as garantias de um data warehouse: transações ACID, esquema verificado na escrita e **versões das tabelas (time travel)**. O treino registra a versão da tabela gold usada (`gold_version` no `metadata.json`), o que torna o modelo reproduzível mesmo que o lakehouse seja atualizado depois.

**Implementação:** biblioteca `deltalake` (delta-rs) com pandas, sem Spark. As tabelas ficam em pastas locais dentro de `lakehouse/`. Em produção, o mesmo código grava em S3 ou MinIO trocando o caminho por `s3://...` e passando `storage_options`.

| Camada     | Tabela Delta                       | Conteúdo                  | Transformações                                                                                                                                                                                                 |
| ---------- | ---------------------------------- | ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Bronze** | `lakehouse/bronze/bank_marketing`  | O CSV como chegou         | Tudo como texto; acrescenta linhagem: `_arquivo_origem`, `_ingerido_em` (UTC).                                                                                                                                 |
| **Silver** | `lakehouse/silver/contatos`        | Dados limpos e confiáveis | Tipos corretos (inteiros); texto sem espaços e em minúsculas; duplicatas removidas; regras de qualidade aplicadas (linhas inválidas são contadas e removidas). Nomes originais das colunas.                    |
| **Gold**   | `lakehouse/gold/contatos_campanha` | Camada de negócio         | Nomes em português (dicionário em §0.5); alvo `aderiu` como 0/1. Mantém `duracao_ligacao_seg` porque ela é útil em análises _depois_ da ligação (dashboards da central); o pipeline do modelo a remove (§4.5). |

Regras de qualidade da silver (regras fixas de negócio, sem estatística do conjunto):

- `y` ∈ {yes, no}; `month` ∈ {jan, …, dec};
- `age` entre 18 e 100; `day` entre 1 e 31;
- `duration ≥ 0`; `campaign ≥ 1`; `previous ≥ 0`; `pdays = -1` ou `pdays ≥ 0`;
- colunas numéricas convertíveis para inteiro.

### 0.5 Dicionário de dados (tabela gold)

| Coluna gold                   | Origem      | Tipo            | Descrição                                                                                                                            | Conhecida antes da ligação?              |
| ----------------------------- | ----------- | --------------- | ------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------- |
| `idade`                       | `age`       | inteiro         | Idade do cliente                                                                                                                     | Sim                                      |
| `profissao`                   | `job`       | categoria       | admin., blue-collar, entrepreneur, housemaid, management, retired, self-employed, services, student, technician, unemployed, unknown | Sim                                      |
| `estado_civil`                | `marital`   | categoria       | married, single, divorced (divorced inclui viúvos)                                                                                   | Sim                                      |
| `escolaridade`                | `education` | categoria       | primary, secondary, tertiary, unknown                                                                                                | Sim                                      |
| `inadimplente`                | `default`   | categoria       | Tem crédito em atraso? yes/no                                                                                                        | Sim                                      |
| `saldo_medio_anual`           | `balance`   | inteiro (euros) | Saldo médio anual; pode ser negativo                                                                                                 | Sim                                      |
| `financiamento_imobiliario`   | `housing`   | categoria       | Tem financiamento imobiliário? yes/no                                                                                                | Sim                                      |
| `emprestimo_pessoal`          | `loan`      | categoria       | Tem empréstimo pessoal? yes/no                                                                                                       | Sim                                      |
| `tipo_contato`                | `contact`   | categoria       | cellular, telephone, unknown                                                                                                         | Sim                                      |
| `dia_contato`                 | `day`       | inteiro         | Dia do mês do último contato                                                                                                         | Sim (data planejada)                     |
| `mes_contato`                 | `month`     | categoria       | jan … dec                                                                                                                            | Sim (data planejada)                     |
| `duracao_ligacao_seg`         | `duration`  | inteiro         | Duração do último contato, em segundos                                                                                               | **Não: vazamento**                       |
| `contatos_campanha`           | `campaign`  | inteiro         | Contatos com o cliente nesta campanha, incluindo o último                                                                            | Sim, contando a ligação atual (ver §0.6) |
| `dias_desde_contato_anterior` | `pdays`     | inteiro         | Dias desde o último contato numa campanha anterior; `-1` = nunca contatado                                                           | Sim                                      |
| `contatos_anteriores`         | `previous`  | inteiro         | Contatos antes desta campanha                                                                                                        | Sim                                      |
| `resultado_campanha_anterior` | `poutcome`  | categoria       | failure, success, other, unknown                                                                                                     | Sim                                      |
| `aderiu`                      | `y`         | inteiro 0/1     | **Alvo**: 1 = aderiu ao depósito a prazo                                                                                             | —                                        |

Valores `unknown` são mantidos como uma categoria própria: "não informado" também é informação (por exemplo, `tipo_contato = unknown`).

### 0.6 Riscos e limitações (declarar no README e na defesa)

1. **`duracao_ligacao_seg` é vazamento** e fica fora do modelo. O experimento opcional de §4.5 mostra quanto as métricas inflariam com ela.
2. **`contatos_campanha` exige cuidado.** Ela conta as tentativas _incluindo_ o último contato, e clientes que aderem deixam de ser chamados. Ela é mantida porque, no momento da predição, o número de tentativas até a ligação atual é conhecido. É um ponto a defender, não a esconder.
3. **Ordem temporal sem ano.** Os dados estão em ordem cronológica (2008–2010, período da crise financeira), mas sem coluna de ano. O split é aleatório estratificado; o desempenho pode ser diferente em outro contexto econômico.
4. **Sem identificador de cliente.** Não dá para garantir que o mesmo cliente não aparece no treino e no teste.
5. **Generalização.** Dados de um banco português de 2008–2010. Aplicar em outro banco ou época exigiria retreinar.

---

## 1. Entregáveis e pontuação

| Item | O que apresentar                                               | Pontos   | Onde fica no projeto                                                                                         |
| ---- | -------------------------------------------------------------- | -------- | ------------------------------------------------------------------------------------------------------------ |
| 1    | Domínio de problema                                            | 1,0      | README §1 (texto base em §0.2)                                                                               |
| 2    | Pipeline de dados                                              | 2,0      | `src/lakehouse.py`, `src/ingest.py`, `src/features.py`, `src/pipeline.py`, `reports/lakehouse.md`, README §2 |
| 3.1  | Treino e teste de três algoritmos e de um modelo de referência | 2,0      | `src/models.py`, `src/train.py`, `reports/`                                                                  |
| 3.2  | Três métricas de desempenho e suas características             | 2,0      | `src/evaluate.py`, README §3.2 (texto base em §6.2)                                                          |
| 3.3  | Comparação dos modelos e escolha justificada                   | 1,0      | `reports/comparacao_teste.md`, README §3.3                                                                   |
| 4    | Deploy do modelo                                               | 2,0      | `models/`, `src/predict.py`, `api/app.py`, `requirements.txt`                                                |
|      | **Total**                                                      | **10,0** |                                                                                                              |

---

## 2. Stack e estrutura do projeto

**Stack:** Python 3.12 gerenciado pelo **uv**, pandas, numpy, scikit-learn, joblib, matplotlib, deltalake ≥ 1.7 (leitura com `engine="datafusion"`; versões antigas não têm esse parâmetro), pyarrow, tabulate (tabelas em Markdown), fastapi, uvicorn, pytest.

```
n3-modelo-preditivo/
├── README.md                  # relatório do trabalho (modelo na §9)
├── requirements.txt           # versões exatas (==)
├── .gitignore                 # ignora lakehouse/ e .venv/ (o lakehouse é reconstruído pelo script)
├── data/
│   └── raw/bank-full.csv      # arquivo original da UCI (versionado)
├── lakehouse/                 # tabelas Delta geradas por src/lakehouse.py
│   ├── bronze/bank_marketing/
│   ├── silver/contatos/
│   └── gold/contatos_campanha/
├── exemplos/
│   └── novo_registro.json     # cliente fictício para demonstrar a predição
├── src/
│   ├── __init__.py
│   ├── config.py              # semente, caminhos, alvo, listas de colunas, métrica principal
│   ├── lakehouse.py           # download + bronze → silver → gold
│   ├── ingest.py              # load_data() lê a gold; clean() prepara para o modelo
│   ├── features.py            # atributos derivados (funções nomeadas, nunca lambda)
│   ├── pipeline.py            # build_preprocessor() e build_pipeline()
│   ├── models.py              # referência + três algoritmos
│   ├── evaluate.py            # as três métricas
│   ├── train.py               # split, validação cruzada, avaliação, relatórios, salvamento
│   └── predict.py             # carrega o .joblib e prediz um registro novo
├── api/
│   └── app.py                 # FastAPI
├── models/
│   ├── modelo.joblib          # pipeline completo (pré-processamento + modelo)
│   └── metadata.json          # versões, colunas de entrada, métricas, hash, versão da gold
├── reports/
│   ├── lakehouse.md           # linhas por camada, duplicatas, inválidas, versões Delta
│   ├── perfil_dados.md        # tipos, nulos e distribuição do alvo da gold
│   ├── metricas.csv           # modelo × conjunto (treino/teste) × métricas
│   ├── cv.csv                 # média e desvio da validação cruzada
│   ├── comparacao_teste.md    # tabela da §7
│   ├── experimento_vazamento.md  # opcional (§4.5)
│   └── figuras/               # matriz de confusão e curva precisão × recall
└── tests/
    └── test_pipeline.py
```

```python
# src/config.py
RANDOM_STATE = 42
TEST_SIZE = 0.2

GOLD_TABLE = "lakehouse/gold/contatos_campanha"
TARGET = "aderiu"
POSITIVE_CLASS_VALUE = 1  # a gold já traz o alvo como 0/1

ID_COLUMNS: list[str] = []
LEAKAGE_COLUMNS = ["duracao_ligacao_seg"]  # conhecida só depois da ligação
NUMERIC_FEATURES = [
    "idade",
    "saldo_medio_anual",
    "dia_contato",
    "contatos_campanha",
    "dias_desde_contato_anterior",
    "contatos_anteriores",
    "contatado_antes",  # derivado (features.py)
    "saldo_negativo",  # derivado (features.py)
]
CATEGORICAL_FEATURES = [
    "profissao",
    "estado_civil",
    "escolaridade",
    "inadimplente",
    "financiamento_imobiliario",
    "emprestimo_pessoal",
    "tipo_contato",
    "mes_contato",
    "resultado_campanha_anterior",
]

MAIN_METRIC = "Recall"  # métrica do erro mais caro (falso negativo)
SELECTION_METRIC = "PR-AUC"  # escolha do modelo: média na validação cruzada do treino
MODEL_PATH = "models/modelo.joblib"
METADATA_PATH = "models/metadata.json"
```

---

## 3. Item 1 – Domínio de problema (1,0)

O README §1 usa o texto de §0.2. Começa dizendo que o domínio foi definido neste trabalho, porque não temos a N1. Cobre:

- o problema, o objetivo da predição e a variável-alvo;
- por que é classificação (alvo com dois valores) e que é desbalanceada;
- **o erro mais caro (falso negativo)** e a consequência concreta: depósito não captado. Essa resposta justifica as métricas (§6) e a escolha do modelo (§7).

---

## 4. Item 2 – Pipeline de dados (2,0)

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

O README explica brevemente cada elemento: **ingestão, limpeza e tratamento, transformação e engenharia de atributos, separação dos dados**, e os **cuidados contra vazamento**.

### 4.1 Ingestão: construção do lakehouse e leitura da gold

`src/lakehouse.py` baixa o CSV (ou usa o local), grava bronze, silver e gold e gera `reports/lakehouse.md`. Roda com `python -m src.lakehouse`.

```python
# src/lakehouse.py
"""Constrói o Data Lakehouse local (Delta Lake, arquitetura medalhão): CSV da UCI -> bronze -> silver -> gold."""

import datetime
import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd
from deltalake import DeltaTable, write_deltalake

from src.config import GOLD_TABLE

RAW_CSV = Path("data/raw/bank-full.csv")
UCI_ZIP_URL = "https://archive.ics.uci.edu/static/public/222/bank+marketing.zip"
BRONZE_TABLE = "lakehouse/bronze/bank_marketing"
SILVER_TABLE = "lakehouse/silver/contatos"

INT_COLUMNS = ["age", "balance", "day", "duration", "campaign", "pdays", "previous"]
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
GOLD_COLUMNS = {
    "age": "idade",
    "job": "profissao",
    "marital": "estado_civil",
    "education": "escolaridade",
    "default": "inadimplente",
    "balance": "saldo_medio_anual",
    "housing": "financiamento_imobiliario",
    "loan": "emprestimo_pessoal",
    "contact": "tipo_contato",
    "day": "dia_contato",
    "month": "mes_contato",
    "duration": "duracao_ligacao_seg",
    "campaign": "contatos_campanha",
    "pdays": "dias_desde_contato_anterior",
    "previous": "contatos_anteriores",
    "poutcome": "resultado_campanha_anterior",
    "y": "aderiu",
}


def _find_in_zip(data: bytes, filename: str) -> bytes | None:
    """Procura um arquivo pelo nome dentro de um zip, inclusive em zips aninhados."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for member in archive.namelist():
            name = Path(member).name
            if name == filename:
                return archive.read(member)
            if name.endswith(".zip"):
                found = _find_in_zip(archive.read(member), filename)
                if found is not None:
                    return found
    return None


def download_raw() -> None:
    """Baixa o bank-full.csv da UCI, a menos que ele já esteja em data/raw."""
    if RAW_CSV.exists():
        return
    with urllib.request.urlopen(UCI_ZIP_URL, timeout=120) as response:
        content = _find_in_zip(response.read(), RAW_CSV.name)
    if content is None:
        raise RuntimeError(f"{RAW_CSV.name} não encontrado no zip. Baixe manualmente e salve em {RAW_CSV}.")
    RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
    RAW_CSV.write_bytes(content)


def build_bronze() -> int:
    """Bronze: o CSV como chegou, tudo como texto, mais colunas de linhagem."""
    df = pd.read_csv(RAW_CSV, sep=";", dtype=str)
    df["_arquivo_origem"] = RAW_CSV.name
    df["_ingerido_em"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    write_deltalake(BRONZE_TABLE, df, mode="overwrite", schema_mode="overwrite")
    return len(df)


def build_silver() -> dict[str, int]:
    """Silver: tipos corretos, texto padronizado, sem duplicatas, regras de qualidade aplicadas."""
    df = DeltaTable(BRONZE_TABLE).to_pandas(engine="datafusion").drop(columns=["_arquivo_origem", "_ingerido_em"])
    for col in df.columns:
        if col in INT_COLUMNS:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        else:
            df[col] = df[col].str.strip().str.lower()

    rows_before = len(df)
    df = df.drop_duplicates()
    duplicates = rows_before - len(df)

    valid = (
        df[INT_COLUMNS].notna().all(axis=1)
        & df["y"].isin(["yes", "no"])
        & df["month"].isin(MONTHS)
        & df["age"].between(18, 100)
        & df["day"].between(1, 31)
        & (df["duration"] >= 0)
        & (df["campaign"] >= 1)
        & (df["previous"] >= 0)
        & ((df["pdays"] == -1) | (df["pdays"] >= 0))
    )
    invalid = int((~valid).sum())
    df = df[valid].astype({col: "int64" for col in INT_COLUMNS})
    write_deltalake(SILVER_TABLE, df, mode="overwrite", schema_mode="overwrite")
    return {"duplicadas_removidas": duplicates, "invalidas_removidas": invalid, "linhas_silver": len(df)}


def build_gold() -> pd.DataFrame:
    """Gold: camada de negócio, nomes em português e alvo 0/1."""
    df = DeltaTable(SILVER_TABLE).to_pandas(engine="datafusion").rename(columns=GOLD_COLUMNS)
    df["aderiu"] = (df["aderiu"] == "yes").astype("int64")
    write_deltalake(GOLD_TABLE, df, mode="overwrite", schema_mode="overwrite")
    return df


def main() -> None:
    download_raw()
    bronze_rows = build_bronze()
    silver = build_silver()
    gold = build_gold()
    versions = {table: DeltaTable(table).version() for table in (BRONZE_TABLE, SILVER_TABLE, GOLD_TABLE)}

    report = "\n".join([
        "# Lakehouse: resumo da carga",
        "",
        f"- Arquivo de origem: `{RAW_CSV}`",
        f"- Bronze: {bronze_rows} linhas",
        f"- Silver: {silver['linhas_silver']} linhas "
        f"({silver['duplicadas_removidas']} duplicadas e {silver['invalidas_removidas']} inválidas removidas)",
        f"- Gold: {len(gold)} linhas × {gold.shape[1]} colunas; adesão = {gold['aderiu'].mean():.1%}",
        "- Esperado (UCI): 45.211 linhas e cerca de 11,7% de adesão",
        "",
        "Versões Delta: " + ", ".join(f"`{table}` = v{version}" for table, version in versions.items()),
        "",
    ])
    Path("reports").mkdir(exist_ok=True)
    Path("reports/lakehouse.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
```

`src/ingest.py` lê a gold e devolve também a versão Delta usada, que vai para o `metadata.json`:

```python
# src/ingest.py
import pandas as pd
from deltalake import DeltaTable

from src.config import GOLD_TABLE, ID_COLUMNS, LEAKAGE_COLUMNS, POSITIVE_CLASS_VALUE, TARGET


def load_data() -> tuple[pd.DataFrame, int]:
    """Lê a tabela gold do lakehouse e devolve os dados e a versão Delta lida."""
    table = DeltaTable(GOLD_TABLE)
    return table.to_pandas(engine="datafusion"), table.version()


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Prepara a gold para o modelo. Só regras fixas, nenhuma estatística do conjunto."""
    df = df.drop_duplicates()
    df = df.dropna(subset=[TARGET])
    df = df.drop(columns=ID_COLUMNS + LEAKAGE_COLUMNS)  # sem errors="ignore": nome errado deve falhar
    df[TARGET] = (df[TARGET] == POSITIVE_CLASS_VALUE).astype(int)  # 1 = aderiu
    return df
```

`src/train.py` também gera `reports/perfil_dados.md` a partir da gold: formato, tipos, % de nulos por coluna e distribuição do alvo. Serve de apoio na apresentação.

### 4.2 Limpeza e tratamento

A regra que separa o que pode ser feito antes ou depois do split:

| Tipo                                                      | Neste projeto                                                                                                                | Onde                                                            | Por quê                                                              |
| --------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- | -------------------------------------------------------------------- |
| **Sem estado**: regra fixa, não aprende nada com os dados | tipos e padronização de texto; duplicatas; regras de qualidade; nomes de negócio; alvo 0/1; remoção de `duracao_ligacao_seg` | silver, gold e `clean()`, **antes** do split                    | Não usa estatística do conjunto, então não vaza informação do teste. |
| **Com estado**: aprende parâmetros com os dados           | mediana para imputar `dias_desde_contato_anterior`; média e desvio da padronização; categorias do one-hot                    | dentro do `Pipeline` do scikit-learn, ajustado **só no treino** | Se ajustado antes do split, estatísticas do teste entram no treino.  |

### 4.3 Transformação e engenharia de atributos

- Os atributos derivados são calculados **linha a linha** numa função de `src/features.py`, chamada dentro do pipeline por `FunctionTransformer`. Assim o modelo salvo recebe os dados no formato da gold e faz todo o resto sozinho, inclusive no deploy.
- Use **funções nomeadas em módulo**, nunca `lambda`: o pickle não serializa lambdas, e o módulo `src.features` precisa ser importável quando o `.joblib` for carregado.
- O mesmo pré-processamento serve a todos os modelos, para a comparação ser justa (árvores não precisam de padronização, mas ela não atrapalha).
- O `ColumnTransformer` usa só as colunas listadas em `config.py` e descarta o resto (`remainder="drop"`, o padrão). Isso é uma segunda barreira contra vazamento.

```python
# src/features.py
import pandas as pd


def add_features(X: pd.DataFrame) -> pd.DataFrame:
    """Atributos derivados linha a linha. Não usa estatísticas do conjunto, então não vaza."""
    X = X.copy()
    nunca_contatado = X["dias_desde_contato_anterior"] == -1
    X["contatado_antes"] = (~nunca_contatado).astype(int)
    # -1 é um código ("nunca contatado"), não um número de dias: vira vazio e o imputer do pipeline preenche.
    X["dias_desde_contato_anterior"] = X["dias_desde_contato_anterior"].mask(nunca_contatado)
    X["saldo_negativo"] = (X["saldo_medio_anual"] < 0).astype(int)
    return X
```

```python
# src/pipeline.py
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from src.config import CATEGORICAL_FEATURES, NUMERIC_FEATURES
from src.features import add_features


def build_preprocessor(numeric=NUMERIC_FEATURES, categorical=CATEGORICAL_FEATURES) -> Pipeline:
    numeric_steps = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    categorical_steps = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    columns = ColumnTransformer([
        ("num", numeric_steps, list(numeric)),
        ("cat", categorical_steps, list(categorical)),
    ])
    return Pipeline([
        ("features", FunctionTransformer(add_features)),
        ("columns", columns),
    ])


def build_pipeline(estimator, numeric=NUMERIC_FEATURES, categorical=CATEGORICAL_FEATURES) -> Pipeline:
    return Pipeline([("pre", build_preprocessor(numeric, categorical)), ("model", estimator)])
```

### 4.4 Separação dos dados

Hold-out 80/20, estratificado pelo alvo, com semente fixa, feito **logo depois de `clean()` e antes de qualquer `fit`**:

```python
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
)
```

`stratify=y` mantém os ~11,7% de positivos nos dois conjuntos. Split temporal e por grupo não são possíveis (sem ano e sem id de cliente); isso fica declarado como limitação (§0.6).

### 4.5 Cuidados contra vazamento de dados

O README lista os cuidados tomados:

1. **`duracao_ligacao_seg` removida** em `clean()`: só existe depois da ligação, e duração 0 implica "não aderiu".
2. **Alvo fora de X**, verificado em teste automatizado.
3. **Pré-processamento com estado dentro do `Pipeline`**, ajustado só em `X_train`. Nenhum `fit` ou `fit_transform` no DataFrame inteiro.
4. **Duplicatas removidas** na silver, antes do split.
5. **`ColumnTransformer` com lista explícita de colunas**: mesmo que uma coluna proibida chegasse a X, ela seria descartada.
6. **Escolha de hiperparâmetros sem o teste**: validação cruzada só no treino.
7. **Desbalanceamento** tratado com `class_weight="balanced"`, sem reamostragem antes do split.
8. **`contatos_campanha`** discutida em §0.6.
9. **Sinal de alerta:** métrica de teste quase perfeita, ou um único atributo dominando a importância, indica provável vazamento.

**Experimento opcional (bom para a defesa):** `python -m src.train --experimento-vazamento` treina o HistGradientBoosting com e sem `duracao_ligacao_seg`, no mesmo split, e grava `reports/experimento_vazamento.md`. Espera-se que as métricas _com_ a duração fiquem bem mais altas, e é exatamente isso que o torna inútil na prática: a duração só existe depois da ligação. Esse modelo nunca é salvo.

---

## 5. Item 3.1 – Treinamento e teste (2,0)

### 5.1 Modelos

Três algoritmos de famílias diferentes (linear, bagging de árvores, boosting) mais o modelo de referência, todos pelo mesmo `build_pipeline()`.

```python
# src/models.py
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression

from src.config import RANDOM_STATE

REFERENCE = "Dummy (referência)"


def build_models() -> dict:
    return {
        REFERENCE: DummyClassifier(strategy="most_frequent"),
        "Regressão Logística": LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=RANDOM_STATE
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=300, min_samples_leaf=5, class_weight="balanced", n_jobs=-1, random_state=RANDOM_STATE
        ),
        "HistGradientBoosting": HistGradientBoostingClassifier(
            class_weight="balanced", random_state=RANDOM_STATE
        ),
    }
```

**Por que o Dummy:** ele prevê sempre a classe majoritária ("não aderiu"). Tem acurácia de ~88% sem aprender nada, recall e F1 iguais a 0 e PR-AUC igual à proporção de positivos (~0,117). Os modelos precisam superá-lo com folga. É também o melhor argumento para não usar acurácia.

### 5.2 Protocolo de avaliação

- **Hold-out** 80/20, `stratify=y`, `random_state=42` (§4.4).
- **Validação cruzada de 5 folds no treino**: `StratifiedKFold(n_splits=5, shuffle=True, random_state=42)`, com média ± desvio das três métricas, para mostrar estabilidade. Se houver ajuste de hiperparâmetros (`GridSearchCV` com grade pequena), ele usa só essa validação cruzada.
- **Os resultados oficiais são os do conjunto de teste.** As métricas de treino servem apenas para discutir sobreajuste (diferença grande treino × teste).

### 5.3 `src/train.py`

```python
# src/train.py
"""Treina a referência e os três algoritmos, avalia no teste, gera relatórios e salva o melhor pipeline."""

import argparse
import datetime
import hashlib
import json
import platform
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import ConfusionMatrixDisplay, PrecisionRecallDisplay
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split

from src.config import (
    GOLD_TABLE, LEAKAGE_COLUMNS, MAIN_METRIC, METADATA_PATH, MODEL_PATH,
    NUMERIC_FEATURES, RANDOM_STATE, SELECTION_METRIC, TARGET, TEST_SIZE,
)
from src.evaluate import CV_SCORING, evaluate
from src.ingest import clean, load_data
from src.models import REFERENCE, build_models
from src.pipeline import build_pipeline

REPORTS = Path("reports")


def split(df: pd.DataFrame):
    X, y = df.drop(columns=[TARGET]), df[TARGET]
    return train_test_split(X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y)


def write_profile(gold: pd.DataFrame) -> None:
    profile = pd.DataFrame({"tipo": gold.dtypes.astype(str), "% nulos": gold.isna().mean().mul(100).round(2)})
    target = gold[TARGET].value_counts(normalize=True).mul(100).round(2).rename("%")
    (REPORTS / "perfil_dados.md").write_text(
        f"# Perfil da tabela gold\n\n{gold.shape[0]} linhas × {gold.shape[1]} colunas\n\n"
        f"{profile.to_markdown()}\n\n## Distribuição do alvo\n\n{target.to_markdown()}\n",
        encoding="utf-8",
    )


def leakage_experiment(gold: pd.DataFrame) -> None:
    """Demonstração: efeito de usar a duração da ligação. Este modelo nunca é salvo."""
    X_train, X_test, y_train, y_test = split(gold.drop_duplicates())
    results = {}
    for label, numeric in [
        ("sem duração (correto)", NUMERIC_FEATURES),
        ("com duração (vazamento)", NUMERIC_FEATURES + LEAKAGE_COLUMNS),
    ]:
        model = HistGradientBoostingClassifier(class_weight="balanced", random_state=RANDOM_STATE)
        pipe = build_pipeline(model, numeric=numeric).fit(X_train, y_train)
        results[label] = evaluate(pipe, X_test, y_test)
    table = pd.DataFrame(results).T.round(3).to_markdown()
    (REPORTS / "experimento_vazamento.md").write_text(
        f"# Experimento de vazamento (conjunto de teste)\n\n{table}\n", encoding="utf-8"
    )
    print(table)


def main(run_leakage_experiment: bool) -> None:
    REPORTS.mkdir(exist_ok=True)
    gold, gold_version = load_data()
    write_profile(gold)
    X_train, X_test, y_train, y_test = split(clean(gold))

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    rows, cv_rows, fitted = [], [], {}
    for name, estimator in build_models().items():
        scores = cross_validate(build_pipeline(estimator), X_train, y_train, cv=cv, scoring=CV_SCORING)
        cv_rows.append({
            "modelo": name,
            **{f"{m} média": scores[f"test_{m}"].mean() for m in CV_SCORING},
            **{f"{m} desvio": scores[f"test_{m}"].std() for m in CV_SCORING},
        })
        pipe = build_pipeline(estimator).fit(X_train, y_train)
        fitted[name] = pipe
        rows.append({"modelo": name, "conjunto": "teste", **evaluate(pipe, X_test, y_test)})
        rows.append({"modelo": name, "conjunto": "treino", **evaluate(pipe, X_train, y_train)})
        print(f"{name}: {rows[-2]}")

    metrics = pd.DataFrame(rows)
    metrics.to_csv(REPORTS / "metricas.csv", index=False)
    cv_table = pd.DataFrame(cv_rows).set_index("modelo")
    cv_table.to_csv(REPORTS / "cv.csv")

    test = metrics[metrics["conjunto"] == "teste"].drop(columns="conjunto").set_index("modelo")
    train = metrics[metrics["conjunto"] == "treino"].drop(columns="conjunto").set_index("modelo")
    # Escolha pela validação cruzada no treino: o teste não participa da decisão.
    best_name = cv_table.drop(index=REFERENCE)[f"{SELECTION_METRIC} média"].idxmax()
    gap = pd.DataFrame({"treino": train[MAIN_METRIC], "teste": test[MAIN_METRIC]})
    gap["diferença"] = gap["treino"] - gap["teste"]
    (REPORTS / "comparacao_teste.md").write_text(
        f"# Comparação dos modelos\n\n## Conjunto de teste\n\n{test.round(3).to_markdown()}\n\n"
        f"Modelo escolhido pela maior {SELECTION_METRIC} média na validação cruzada do treino: **{best_name}**\n\n"
        f"## {MAIN_METRIC}: treino × teste (sobreajuste)\n\n{gap.round(3).to_markdown()}\n\n"
        f"## Validação cruzada no treino (5 folds)\n\n{cv_table.round(3).to_markdown()}\n",
        encoding="utf-8",
    )

    best = fitted[best_name]
    figures = REPORTS / "figuras"
    figures.mkdir(exist_ok=True)
    ConfusionMatrixDisplay.from_estimator(best, X_test, y_test, display_labels=["não aderiu", "aderiu"])
    plt.savefig(figures / "matriz_confusao.png", dpi=150, bbox_inches="tight")
    plt.close()
    PrecisionRecallDisplay.from_estimator(best, X_test, y_test, plot_chance_level=True)
    plt.savefig(figures / "curva_pr.png", dpi=150, bbox_inches="tight")
    plt.close()

    Path(MODEL_PATH).parent.mkdir(exist_ok=True)
    joblib.dump(best, MODEL_PATH)
    metadata = {
        "model_name": best_name,
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "python_version": platform.python_version(),
        "sklearn_version": sklearn.__version__,
        "gold_table": GOLD_TABLE,
        "gold_version": gold_version,
        "target": TARGET,
        "input_columns": list(X_train.columns),
        "input_dtypes": {col: str(dtype) for col, dtype in X_train.dtypes.items()},
        "random_state": RANDOM_STATE,
        "test_metrics": test.loc[best_name].to_dict(),
        "sha256": hashlib.sha256(Path(MODEL_PATH).read_bytes()).hexdigest(),
    }
    Path(METADATA_PATH).write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Melhor modelo: {best_name}. Salvo em {MODEL_PATH}.")

    if run_leakage_experiment:
        leakage_experiment(gold)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--experimento-vazamento", action="store_true")
    main(parser.parse_args().experimento_vazamento)
```

O treino com validação cruzada leva alguns minutos (a Random Forest é a parte mais lenta).

---

## 6. Item 3.2 – Métricas de desempenho (2,0)

### 6.1 Regras do enunciado

- Três métricas adequadas ao tipo de problema, **justificadas pelo custo do erro** no domínio.
- Em classificação, **pelo menos uma robusta a desbalanceamento**: F1, acurácia balanceada, MCC ou PR-AUC (average precision).
- Para cada métrica, o README apresenta: **o que mede e como é calculada; a faixa de valores e o que é um valor bom; por que é adequada ao problema.**

### 6.2 Métricas deste projeto (base do README §3.2)

Classe positiva = "aderiu" (1). TP = aderiu e o modelo disse que sim; FN = aderiu e o modelo disse que não; FP = não aderiu e o modelo disse que sim.

**1. Recall da classe "aderiu" (métrica principal)**

- _O que mede:_ dos clientes que realmente aderiram, quantos o modelo encontrou. `Recall = TP / (TP + FN)`.
- _Faixa:_ 0 a 1. O Dummy tira 0. Quanto mais perto de 1, menos clientes interessados ficam sem ligação.
- _Por que serve aqui:_ mede diretamente o erro mais caro, o falso negativo (depósito não captado). Cuidado: recall 1 é fácil, basta mandar ligar para todo mundo. Por isso ele vem acompanhado das duas métricas seguintes.

**2. F1 da classe "aderiu" (robusta a desbalanceamento)**

- _O que mede:_ média harmônica de precisão (`TP / (TP + FP)`) e recall. `F1 = 2 · Precisão · Recall / (Precisão + Recall)`.
- _Faixa:_ 0 a 1. O Dummy tira 0. Só é alto quando precisão e recall são altos ao mesmo tempo.
- _Por que serve aqui:_ equilibra o recall com o custo das ligações inúteis (capacidade limitada da central). Não se deixa enganar pelos 88% de "não", ao contrário da acurácia.

**3. PR-AUC / average precision (robusta a desbalanceamento)**

- _O que mede:_ a qualidade da ordenação dos clientes pela probabilidade prevista, resumindo a curva precisão × recall em todos os limiares. `AP = Σₙ (Rₙ − Rₙ₋₁) · Pₙ`, calculada sobre as probabilidades.
- _Faixa:_ 0 a 1. A linha de base é a proporção de positivos (~0,117, o valor do Dummy). Quanto mais acima dela, melhor.
- _Por que serve aqui:_ o uso real do modelo é ordenar a fila de ligações. A PR-AUC avalia essa ordenação sem depender do limiar 0,5 e foca na classe rara, a que interessa.

**Por que não acurácia:** o Dummy, que não aprendeu nada, já teria cerca de 88%.

**Valor bom:** depende do negócio. O mínimo é superar o Dummy com folga. No README, traduzir os números: "de cada 10 clientes que aderem, o modelo encontra X" (recall) e "de cada 10 ligações sugeridas, Y convertem" (precisão).

### 6.3 Ficha de referência: métricas de classificação (para a defesa)

| Métrica             | O que mede e como calcula                                                                                 | Faixa e leitura                            | Robusta a desbalanceamento (lista do enunciado) | scikit-learn              |
| ------------------- | --------------------------------------------------------------------------------------------------------- | ------------------------------------------ | ----------------------------------------------- | ------------------------- |
| Acurácia            | Fração de acertos: `(TP+TN)/(TP+TN+FP+FN)`                                                                | 0 a 1. Engana com classes desbalanceadas.  | Não                                             | `accuracy_score`          |
| Precisão            | Dos marcados como positivos, quantos eram: `TP/(TP+FP)`                                                   | 0 a 1. Alta = poucos alarmes falsos.       | Não                                             | `precision_score`         |
| Recall              | Dos positivos reais, quantos foram encontrados: `TP/(TP+FN)`                                              | 0 a 1. Alto = poucos casos perdidos.       | Não                                             | `recall_score`            |
| F1                  | Média harmônica de precisão e recall                                                                      | 0 a 1. Dummy majoritário = 0.              | Sim                                             | `f1_score`                |
| Acurácia balanceada | Média do recall de cada classe: `(TP/(TP+FN) + TN/(TN+FP))/2`                                             | 0 a 1; 0,5 = acaso.                        | Sim                                             | `balanced_accuracy_score` |
| MCC                 | Correlação entre previsto e real com as quatro células: `(TP·TN − FP·FN)/√((TP+FP)(TP+FN)(TN+FP)(TN+FN))` | −1 a 1; 0 = acaso.                         | Sim                                             | `matthews_corrcoef`       |
| PR-AUC              | Área sob a curva precisão × recall, a partir das probabilidades                                           | 0 a 1; base = proporção de positivos.      | Sim                                             | `average_precision_score` |
| ROC-AUC             | Chance de um positivo receber escore maior que um negativo                                                | 0,5 = acaso; otimista com positivos raros. | Não                                             | `roc_auc_score`           |

### 6.4 `src/evaluate.py`

```python
# src/evaluate.py
from sklearn.metrics import average_precision_score, f1_score, recall_score

# Mesmas três métricas na validação cruzada (nomes de scoring do scikit-learn).
CV_SCORING = {"Recall": "recall", "F1": "f1", "PR-AUC": "average_precision"}


def evaluate(pipe, X, y) -> dict[str, float]:
    y_pred = pipe.predict(X)
    y_score = pipe.predict_proba(X)[:, 1]  # probabilidade de aderir
    return {
        "Recall": float(recall_score(y, y_pred, zero_division=0)),
        "F1": float(f1_score(y, y_pred, zero_division=0)),
        "PR-AUC": float(average_precision_score(y, y_score)),
    }
```

`average_precision_score` recebe probabilidades, não rótulos. `zero_division=0` evita avisos quando o Dummy não prevê nenhum positivo.

---

## 7. Item 3.3 – Comparação e escolha (1,0)

### 7.1 Tabela

`reports/comparacao_teste.md` sai do `train.py` com os valores reais: as três métricas no teste para os quatro modelos, a tabela treino × teste do recall (sobreajuste) e a validação cruzada. O README copia a tabela de teste e destaca o melhor modelo em negrito:

| Modelo               | Recall | F1  | PR-AUC |
| -------------------- | ------ | --- | ------ |
| Dummy (referência)   |        |     |        |
| Regressão Logística  |        |     |        |
| Random Forest        |        |     |        |
| HistGradientBoosting |        |     |        |

### 7.2 Critério de escolha

1. O modelo precisa superar o Dummy com folga.
2. Vence quem tiver a **maior PR-AUC média na validação cruzada do treino**. O `train.py` faz essa escolha automaticamente. Motivos: o uso real é ordenar a fila de ligações, e a PR-AUC mede exatamente a qualidade dessa ordenação, sem depender do limiar 0,5; o recall no limiar 0,5 mede sobretudo o quanto cada modelo diz "sim" com facilidade, não a qualidade dele; e escolher olhando o teste contraria a regra de usar o teste só na avaliação final.
3. Conferir no teste o recall do escolhido (o erro mais caro) junto com F1 e PR-AUC. Um recall alto com F1 e PR-AUC muito baixos indica um modelo que manda ligar para quase todo mundo.
4. Se a diferença entre dois modelos for menor que o desvio da validação cruzada, preferir o mais simples ou interpretável (a regressão logística é o mais fácil de explicar), justificando no README.
5. Verificar a diferença treino × teste do escolhido (sobreajuste).

Modelo de justificativa:

> O modelo escolhido foi **`<modelo>`**, com a maior PR-AUC média na validação cruzada do treino (`<valor> ± <desvio>`), ou seja, o que melhor ordena a fila de ligações. No teste, o recall foi de `<valor>`: encontra `<X>` de cada 10 clientes que aderem, contra 0 do Dummy. F1 = `<valor>` e PR-AUC = `<valor>` (linha de base 0,117) mostram que ele não consegue isso apenas ligando para todo mundo. Como no nosso domínio perder um cliente que aderiria custa mais que uma ligação a mais, o recall é a métrica que acompanhamos para o erro mais caro. A diferença entre treino (`<valor>`) e teste (`<valor>`) indica `<sobreajuste baixo / moderado>`.

Opcional: o limiar de decisão pode ser ajustado com `TunedThresholdClassifierCV` (scikit-learn ≥ 1.5), usando validação cruzada **no treino**. Nunca escolher o limiar olhando o teste.

---

## 8. Item 4 – Deploy do modelo (2,0)

### 8.1 Salvar o pipeline completo

O `train.py` salva o `Pipeline` inteiro (atributos derivados + imputação + padronização + one-hot + modelo) em `models/modelo.joblib`, nunca só o estimador. Na hora de usar, o cliente novo chega no formato da gold; sem as medianas, médias e categorias aprendidas no treino, o estimador recebe dados em outro formato e erra ou quebra.

O pipeline salvo é o mesmo que foi avaliado (treinado em `X_train`). O `metadata.json` guarda: nome do modelo, data, versões do Python e do scikit-learn, tabela e versão Delta da gold, colunas de entrada e seus tipos, semente, métricas de teste e o SHA-256 do arquivo.

### 8.2 Demonstrar o modelo em uso

**Script** (`src/predict.py`):

```python
# src/predict.py
import argparse
import hashlib
import json
import warnings
from pathlib import Path

import joblib
import pandas as pd
import sklearn

from src.config import METADATA_PATH, MODEL_PATH


def load_model():
    metadata = json.loads(Path(METADATA_PATH).read_text(encoding="utf-8"))
    digest = hashlib.sha256(Path(MODEL_PATH).read_bytes()).hexdigest()
    if digest != metadata["sha256"]:
        raise RuntimeError("modelo.joblib não confere com o hash do metadata.json. Não carregue.")
    if sklearn.__version__ != metadata["sklearn_version"]:
        warnings.warn(
            f"Modelo salvo com scikit-learn {metadata['sklearn_version']}, "
            f"ambiente atual tem {sklearn.__version__}."
        )
    # joblib usa pickle: carregar executa código. Só carregue arquivos gerados por você ou de fonte confiável.
    return joblib.load(MODEL_PATH), metadata


def predict_one(pipe, metadata: dict, record: dict) -> dict:
    X_new = pd.DataFrame([record], columns=metadata["input_columns"])
    prediction = int(pipe.predict(X_new)[0])
    probability = float(pipe.predict_proba(X_new)[0, 1])
    return {
        "predicao": prediction,
        "aderiu": prediction == 1,
        "probabilidade_aderir": round(probability, 4),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="JSON com um cliente novo")
    args = parser.parse_args()
    pipe, metadata = load_model()
    record = json.loads(Path(args.input).read_text(encoding="utf-8"))
    print(json.dumps(predict_one(pipe, metadata, record), ensure_ascii=False, indent=2))
```

**Cliente novo fictício** (`exemplos/novo_registro.json`):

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

Vale preparar um segundo exemplo com perfil diferente (ex.: `resultado_campanha_anterior: "success"`, contatado há 90 dias) para mostrar a probabilidade mudando na demonstração.

**API** (`api/app.py`):

```python
# api/app.py
from fastapi import FastAPI
from pydantic import BaseModel, Field

from src.predict import load_model, predict_one

pipe, metadata = load_model()
app = FastAPI(title="N3 – Propensão de adesão ao depósito a prazo")


class Cliente(BaseModel):
    idade: int = Field(ge=18, le=100)
    profissao: str
    estado_civil: str
    escolaridade: str
    inadimplente: str
    saldo_medio_anual: int
    financiamento_imobiliario: str
    emprestimo_pessoal: str
    tipo_contato: str
    dia_contato: int = Field(ge=1, le=31)
    mes_contato: str
    contatos_campanha: int = Field(ge=1)
    dias_desde_contato_anterior: int = Field(ge=-1, description="-1 = nunca contatado")
    contatos_anteriores: int = Field(ge=0)
    resultado_campanha_anterior: str


@app.get("/health")
def health():
    return {"status": "ok", "modelo": metadata["model_name"], "gold_version": metadata["gold_version"]}


@app.post("/predict")
def predict(cliente: Cliente):
    return predict_one(pipe, metadata, cliente.model_dump())
```

O Swagger em `http://127.0.0.1:8000/docs` permite testar ao vivo na apresentação. Rodar sempre a partir da raiz do projeto, para `src` ser importável ao carregar o `.joblib`.

### 8.3 Versões das bibliotecas

- `requirements.txt` com versões exatas (`==`), geradas do ambiente onde o modelo foi treinado (`uv export --format requirements-txt --no-dev --no-hashes > requirements.txt`).
- O arquivo salvo depende da versão do scikit-learn: carregar com outra versão gera `InconsistentVersionWarning` e pode falhar ou mudar resultados. Por isso o `metadata.json` guarda a versão e `load_model()` avisa quando ela difere.

### 8.4 Segurança

- Pickle/joblib executa código ao carregar. Só carregar arquivos de fonte confiável.
- `load_model()` confere o SHA-256 do arquivo com o `metadata.json` antes de carregar.
- A API nunca aceita upload de modelo; o caminho do arquivo é fixo no código.

### 8.5 Testes

Rodar depois de `python -m src.lakehouse` e `python -m src.train`:

```python
# tests/test_pipeline.py
import json
from pathlib import Path

from sklearn.pipeline import Pipeline

from src.config import LEAKAGE_COLUMNS, TARGET
from src.ingest import clean, load_data
from src.predict import load_model, predict_one


def test_alvo_e_vazamento_fora_das_entradas():
    gold, _ = load_data()
    X = clean(gold).drop(columns=[TARGET])
    assert TARGET not in X.columns
    assert not set(LEAKAGE_COLUMNS) & set(X.columns)


def test_modelo_salvo_e_pipeline_completo():
    pipe, metadata = load_model()
    assert isinstance(pipe, Pipeline)
    assert "pre" in pipe.named_steps
    assert not set(LEAKAGE_COLUMNS) & set(metadata["input_columns"])


def test_predicao_de_cliente_novo():
    pipe, metadata = load_model()
    record = json.loads(Path("exemplos/novo_registro.json").read_text(encoding="utf-8"))
    result = predict_one(pipe, metadata, record)
    assert result["predicao"] in (0, 1)
    assert 0.0 <= result["probabilidade_aderir"] <= 1.0
```

---

## 9. Modelo do README (relatório)

O README é o relatório do trabalho e o roteiro da apresentação. Seções, na ordem da avaliação:

```markdown
# Propensão de adesão a depósito a prazo – N3 Modelo Preditivo

Estudantes: <nome 1>, <nome 2> · Análise Preditiva · Prof. Luiz C. Camargo · 27/11/2026

## 1. Domínio de problema

Aviso: domínio e lakehouse definidos neste trabalho (sem N1 e N2). Texto de §0.2: problema, objetivo, alvo, tipo e erro mais caro.

## 2. Pipeline de dados

### 2.1 Origem: dataset UCI e Data Lakehouse (por que lakehouse, camadas, diagrama, dicionário de dados)

### 2.2 Ingestão (download, bronze, leitura da gold com versão Delta)

### 2.3 Limpeza e tratamento (silver: tipos, duplicatas, regras de qualidade; números de reports/lakehouse.md)

### 2.4 Transformação e engenharia de atributos (gold; features.py; pré-processamento no Pipeline)

### 2.5 Separação dos dados (80/20, estratificado, seed 42)

### 2.6 Cuidados contra vazamento (lista da §4.5; resultado do experimento, se executado)

### 2.7 Limitações (§0.6)

## 3. Modelagem e avaliação

### 3.1 Treinamento e teste: modelos, referência, protocolo, semente

### 3.2 Métricas: Recall, F1 e PR-AUC (texto de §6.2)

### 3.3 Comparação (tabela de teste), sobreajuste (treino × teste) e escolha justificada, com as figuras

## 4. Deploy

Pipeline salvo e metadata.json; como rodar o script e a API, com exemplo de entrada e saída;
versões (requirements.txt); aviso sobre carregar pickle só de fonte confiável.

## Como reproduzir

Comandos da §10, na ordem.

## Fonte dos dados

Moro, S., Cortez, P., & Rita, P. (2014). A data-driven approach to predict the success of bank telemarketing.
Decision Support Systems, 62, 22–31. UCI Machine Learning Repository, CC BY 4.0.
```

---

## 10. Ordem de implementação e comandos

1. Estrutura de pastas, `.gitignore`, `src/__init__.py` e `src/config.py`.
2. `src/lakehouse.py` → rodar e conferir `reports/lakehouse.md` contra o esperado (§0.3).
3. `src/ingest.py`, `src/features.py`, `src/pipeline.py`.
4. `src/models.py`, `src/evaluate.py`, `src/train.py` → rodar e conferir `reports/`.
5. `exemplos/novo_registro.json`, `src/predict.py`, `api/app.py`.
6. `tests/test_pipeline.py`.
7. `requirements.txt` com versões exatas.
8. README com os números reais de `reports/`.

Ambiente (uv cria o `.venv` e o `uv.lock` sozinho):

```bash
uv add pandas numpy scikit-learn joblib matplotlib "deltalake>=1.7" pyarrow tabulate fastapi uvicorn
uv add --dev pytest ruff
```

Todo comando Python roda com `uv run`, a partir da raiz do projeto.

Lakehouse (bronze → silver → gold):

```bash
uv run python -m src.lakehouse
```

Treino, relatórios e experimento de vazamento:

```bash
uv run python -m src.train --experimento-vazamento
```

Predição por script:

```bash
uv run python -m src.predict --input exemplos/novo_registro.json
```

API:

```bash
uv run uvicorn api.app:app --reload
```

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d @exemplos/novo_registro.json
```

Testes e versões:

```bash
uv run pytest -q
```

```bash
uv export --format requirements-txt --no-dev --no-hashes > requirements.txt
```

---

## 11. Roteiro da defesa individual

Cada estudante precisa saber explicar todos os itens, não só a parte que implementou. Ordem sugerida: domínio → lakehouse e pipeline (diagrama) → modelos e protocolo → métricas → tabela e escolha → demonstração ao vivo (script e Swagger).

| Pergunta                                                        | Resposta curta                                                                                                                                                                         |
| --------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Por que é classificação?                                        | O alvo tem dois valores: aderiu ou não.                                                                                                                                                |
| Qual erro custa mais caro?                                      | Falso negativo: cliente que aderiria fica sem ligação e o banco perde a captação. Uma ligação a mais custa pouco.                                                                      |
| Por que Data Lakehouse?                                         | Arquivos abertos e baratos (Parquet) mais log de transações (Delta): ACID, esquema verificado e versões das tabelas. Custo de data lake com a confiabilidade de data warehouse.        |
| O que faz cada camada?                                          | Bronze: dado bruto com linhagem. Silver: limpo, tipado, sem duplicatas, com regras de qualidade. Gold: camada de negócio, pronta para análise e modelo.                                |
| Como garantir que o modelo é reproduzível se o lakehouse mudar? | O `metadata.json` guarda a versão Delta da gold; `DeltaTable(caminho, version=n)` lê exatamente aquela versão (time travel).                                                           |
| O que é vazamento? Exemplo no projeto?                          | Usar informação que não existe no momento da predição. A duração da ligação só existe depois da ligação, e duração 0 implica "não". O experimento mostra as métricas infladas com ela. |
| `contatos_campanha` não vaza?                                   | Conta as tentativas incluindo a atual, o que é conhecido antes de ligar. Mas quem adere para de ser chamado, então é um ponto de atenção declarado.                                    |
| Por que o pré-processamento fica dentro do `Pipeline`?          | Para ser ajustado só no treino (sem vazamento) e ir junto no arquivo salvo, aplicado igual no deploy.                                                                                  |
| Para que servem `stratify` e `random_state`?                    | `stratify` mantém os ~11,7% de positivos no treino e no teste; `random_state` torna tudo reprodutível.                                                                                 |
| Por que split aleatório se os dados são temporais?              | Não há coluna de ano, então não dá para cortar por data com segurança. Fica declarado como limitação.                                                                                  |
| Para que serve o Dummy?                                         | Linha de base sem aprendizado: ~88% de acurácia, recall 0. Mostra que acurácia engana e que o modelo aprendeu algo.                                                                    |
| Por que escolher pela PR-AUC da validação cruzada e não pelo recall no teste? | O uso é ordenar a fila, e a PR-AUC mede a ordenação. O recall no limiar 0,5 depende de quanto cada modelo diz "sim". E escolher olhando o teste faria do teste parte do treino. |
| Recall 1 não é fácil?                                           | É: basta ligar para todos. Por isso F1 e PR-AUC acompanham o recall.                                                                                                                   |
| O que a PR-AUC mede e qual a linha de base?                     | A qualidade da ordenação por probabilidade em todos os limiares; a base é a proporção de positivos (~0,117).                                                                           |
| O modelo tem sobreajuste?                                       | Comparar o recall no treino e no teste (tabela em `comparacao_teste.md`).                                                                                                              |
| Por que salvar o pipeline e não só o modelo?                    | O cliente novo chega bruto; sem o pré-processamento ajustado, o estimador recebe outro formato.                                                                                        |
| E se carregar o `.joblib` com outra versão do scikit-learn?     | Aviso de versão inconsistente; pode falhar ou mudar resultados. Por isso o `requirements.txt` fixa as versões.                                                                         |
| Por que não carregar pickle de fonte desconhecida?              | Carregar um pickle executa código: um arquivo malicioso roda o que quiser na máquina.                                                                                                  |

---

## 12. Checklist final (critérios de aceite)

**Item 1 – Domínio (1,0)**

- [ ] Problema, objetivo da predição e variável-alvo descritos.
- [ ] Classificação binária indicada e justificada; desbalanceamento mencionado.
- [ ] Falso negativo identificado como erro mais caro, com a consequência no domínio.

**Item 2 – Pipeline (2,0)**

- [ ] Lakehouse com bronze, silver e gold em Delta Lake, construído por `python -m src.lakehouse`.
- [ ] `reports/lakehouse.md` com linhas por camada, duplicatas, inválidas e versões, batendo com o esperado.
- [ ] Diagrama do pipeline e dicionário de dados no README.
- [ ] Ingestão, limpeza e tratamento, transformação e engenharia de atributos e separação explicados.
- [ ] `duracao_ligacao_seg` removida do modelo, com o motivo; demais cuidados de §4.5 descritos.
- [ ] Todo pré-processamento com estado dentro do `Pipeline`, ajustado só no treino.

**Item 3.1 – Treino e teste (2,0)**

- [ ] Regressão Logística, Random Forest e HistGradientBoosting treinados e testados.
- [ ] `DummyClassifier` incluído como referência.
- [ ] Protocolo descrito: 80/20 com `stratify`, validação cruzada de 5 folds no treino, semente 42.
- [ ] Resultados oficiais medidos no teste; métricas de treino usadas só para discutir sobreajuste.

**Item 3.2 – Métricas (2,0)**

- [ ] Recall, F1 e PR-AUC, com F1 e PR-AUC atendendo à exigência de robustez.
- [ ] Para cada métrica: o que mede e como calcula; faixa e valor bom; por que se aplica ao problema.

**Item 3.3 – Comparação (1,0)**

- [ ] Tabela com os três modelos e o Dummy nas três métricas, no teste, com números reais.
- [ ] Melhor modelo escolhido pela PR-AUC média da validação cruzada (sem olhar o teste) e justificado pelas métricas e pelo domínio.

**Item 4 – Deploy (2,0)**

- [ ] Pipeline completo salvo com joblib (não só o estimador), com `metadata.json`.
- [ ] Demonstração: script e API FastAPI carregando o arquivo e prevendo um cliente novo.
- [ ] `requirements.txt` com versões exatas; versão do scikit-learn registrada no `metadata.json`.
- [ ] Aviso de que pickle só deve ser carregado de fonte confiável, com verificação do hash.

**Geral**

- [ ] `uv sync` seguido de `uv run python -m src.lakehouse`, `uv run python -m src.train`, `uv run python -m src.predict ...` e `uv run pytest -q` rodam do zero num ambiente novo.
- [ ] Nenhum número no README que não tenha saído de `reports/`.
- [ ] Fonte do dataset citada.