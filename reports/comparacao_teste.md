# Comparação dos modelos

## Conjunto de teste

| modelo               |   Recall |    F1 |   PR-AUC |
|:---------------------|---------:|------:|---------:|
| Dummy (referência)   |    0     | 0     |    0.117 |
| Regressão Logística  |    0.637 | 0.384 |    0.414 |
| Random Forest        |    0.595 | 0.464 |    0.462 |
| HistGradientBoosting |    0.627 | 0.458 |    0.467 |

Modelo escolhido pela maior PR-AUC média na validação cruzada do treino: **HistGradientBoosting**

## Recall: treino × teste (sobreajuste)

| modelo               |   treino |   teste |   diferença |
|:---------------------|---------:|--------:|------------:|
| Dummy (referência)   |    0     |   0     |       0     |
| Regressão Logística  |    0.621 |   0.637 |      -0.016 |
| Random Forest        |    0.877 |   0.595 |       0.282 |
| HistGradientBoosting |    0.697 |   0.627 |       0.071 |

## Validação cruzada no treino (5 folds)

| modelo               |   Recall média |   F1 média |   PR-AUC média |   Recall desvio |   F1 desvio |   PR-AUC desvio |
|:---------------------|---------------:|-----------:|---------------:|----------------:|------------:|----------------:|
| Dummy (referência)   |          0     |      0     |          0.117 |           0     |       0     |           0     |
| Regressão Logística  |          0.617 |      0.372 |          0.4   |           0.008 |       0.005 |           0.008 |
| Random Forest        |          0.583 |      0.46  |          0.44  |           0.007 |       0.006 |           0.013 |
| HistGradientBoosting |          0.624 |      0.452 |          0.447 |           0.011 |       0.009 |           0.006 |
