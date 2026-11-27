# Comparação dos modelos

## Conjunto de teste

| modelo               |   Recall |    F1 |   PR-AUC |
|:---------------------|---------:|------:|---------:|
| Dummy (referência)   |    0     | 0     |    0.117 |
| Regressão Logística  |    0.635 | 0.379 |    0.404 |
| Random Forest        |    0.606 | 0.471 |    0.462 |
| HistGradientBoosting |    0.637 | 0.467 |    0.475 |

Modelo escolhido pela maior PR-AUC média na validação cruzada do treino: **HistGradientBoosting**

## Recall: treino × teste (sobreajuste)

| modelo               |   treino |   teste |   diferença |
|:---------------------|---------:|--------:|------------:|
| Dummy (referência)   |    0     |   0     |       0     |
| Regressão Logística  |    0.631 |   0.635 |      -0.004 |
| Random Forest        |    0.871 |   0.606 |       0.266 |
| HistGradientBoosting |    0.692 |   0.637 |       0.055 |

## Validação cruzada no treino (5 folds)

| modelo               |   Recall média |   F1 média |   PR-AUC média |   Recall desvio |   F1 desvio |   PR-AUC desvio |
|:---------------------|---------------:|-----------:|---------------:|----------------:|------------:|----------------:|
| Dummy (referência)   |          0     |      0     |          0.117 |           0     |       0     |           0     |
| Regressão Logística  |          0.624 |      0.373 |          0.402 |           0.021 |       0.007 |           0.018 |
| Random Forest        |          0.586 |      0.457 |          0.442 |           0.019 |       0.012 |           0.019 |
| HistGradientBoosting |          0.617 |      0.448 |          0.442 |           0.015 |       0.008 |           0.019 |
