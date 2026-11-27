Avaliação N3 – Modelo Preditivo

Disciplina

Análise Preditiva

Curso

Bacharelado em Engenharia de Software

Professor

Luiz C. Camargo, PhD

Data

27/11/2026

Estudantes:

1. Joao Pedro Medeiros Izidoro

Formato

• Pode ser desenvolvido em dupla, com avaliação individual in loco, envolvendo

apresentação e discussão dos resultados. Isto não isenta o desenvolvimento da atividade
individualmente de apresentar.

Objetivo

Demonstrar um modelo preditivo (classificação ou regressão) construído sobre o pipeline de
dados e o repositório definidos nas avaliações anteriores, incluindo o domínio de problema da N1.
Retome o domínio de problema proposto e o repositório de dados escolhido (por exemplo, a
maioria escolheu Data Lakehouse).

Quadro de pontuação

Item O que apresentar

1

2

3.1

3.2

3.3

4

Domínio de problema

Pipeline de dados

Treinamento e teste de três algoritmos e de um modelo de referência

Três métricas de desempenho e suas características

Comparação dos modelos e escolha justificada

Deploy do modelo

Total

Pontos

1,0

2,0

2,0

2,0

1,0

2,0

10,0

O que apresentar em cada item

1. Domínio de problema (1,0)

• Reapresente o domínio proposto na N1: o problema, o objetivo da predição e a variável-alvo.
Indique se o problema é de classificação ou de regressão e qual erro do modelo custa mais
•
caro no domínio.

2. Pipeline de dados (2,0)

• Apresente o pipeline a partir do repositório (origem dos dados) que sustenta o modelo.
• Explique brevemente cada elemento: ingestão, limpeza e tratamento, transformação e

engenharia de atributos, separação dos dados.

• Aponte os cuidados tomados para evitar vazamento de dados (atributos que só existem
depois do resultado, pré-processamento ajustado antes da separação treino/teste).

Página de

1

2

3. Modelagem e avaliação (5,0)
   3.1 Treinamento e teste (2,0)

• Treine e teste ao menos três técnicas (algoritmos) diferentes.
•

Inclua um modelo de referência simples (DummyClassifier ou DummyRegressor do scikit-
learn) para mostrar se os modelos aprenderam algo além do óbvio.

• Descreva o protocolo de avaliação: divisão treino/teste (com stratify, em classificação) ou

validação cruzada, e a semente usada (random_state).

• Os resultados devem ser medidos no conjunto de teste. Métricas de treino servem apenas

para discutir sobreajuste (overfitting).

3.2 Métricas de desempenho (2,0)

• Use três métricas adequadas ao tipo de problema, justificadas pelo custo do erro no domínio

escolhido.

• Em classificação, ao menos uma deve ser robusta a desbalanceamento: F1, acurácia

balanceada, MCC ou PR-AUC (average precision).

• Em regressão, MSE e RMSE contam como uma única métrica, já que o RMSE é a raiz do

MSE.

• Para cada métrica, apresente:

– o que ela mede e como é calculada;
– a faixa de valores e o que é um valor bom;
– por que ela é adequada ao seu problema.

3.3 Comparação e escolha (1,0)

• Apresente uma tabela comparando os modelos e o modelo de referência nas três métricas,

no conjunto de teste.

• Escolha o melhor modelo e justifique a escolha com base nas métricas e no domínio.

4. Deploy do modelo (2,0)

• Salve o pipeline completo (pré-processamento + modelo), e não apenas o estimador. Pickle

e Joblib são opções em Python.

• Demonstre o modelo em uso: carregue o arquivo salvo e faça uma predição com um dado
novo, por meio de um script, de uma API simples (FastAPI ou Flask) ou de uma interface
(Streamlit).
Informe as versões das bibliotecas usadas (por exemplo, em um requirements.txt): um
arquivo salvo depende da versão do scikit-learn.

•

• Lembre que arquivos pickle só devem ser carregados se vierem de uma fonte confiável.

Bom trabalho!

Página de

2

2
