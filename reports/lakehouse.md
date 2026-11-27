# Lakehouse: resumo da carga

- Arquivo de origem: `data/raw/bank-full.csv`
- Bronze: 45211 linhas
- Silver: 45211 linhas (0 duplicadas e 0 inválidas removidas)
- Gold: 45211 linhas × 17 colunas; adesão = 11.7%
- Esperado (UCI): 45.211 linhas e cerca de 11,7% de adesão

Versões Delta: `lakehouse/bronze/bank_marketing` = v1, `lakehouse/silver/contatos` = v1, `lakehouse/gold/contatos_campanha` = v1
