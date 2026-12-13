## Génération (bibliothèque : marshmallow)

| config | n | citations valides | symboles existants | nb symboles | refus justes | faux refus | exactitude (humaine) | latence méd. (s) | p95 (s) |
|---|---|---|---|---|---|---|---|---|---|
| rag_k1 | 40 | 0.812 | 1.000 | 19 | 1.000 | 0.485 | 0.300 (20 jugées) | 1.655 | 3.931 |
| rag_k10 | 40 | 0.814 | 0.969 | 32 | 0.714 | 0.000 | 0.550 (20 jugées) | 6.031 | 10.848 |
| rag_k3 | 40 | 0.962 | 1.000 | 23 | 1.000 | 0.121 | 0.500 (20 jugées) | 2.321 | 4.917 |
| rag_k5 | 40 | 0.962 | 0.952 | 21 | 1.000 | 0.091 | 0.550 (20 jugées) | 3.354 | 7.187 |
| sans_rag | 40 | n.d. | 1.000 | 4 | 0.571 | 0.152 | 0.450 (20 jugées) | 1.259 | 3.584 |

## Symboles inventés (API qui n'existe pas)

| config | qid | symbole |
|---|---|---|
| rag_k10 | Q02 | marshmallow.fields.Decimal.as_string |
| rag_k5 | Q02 | marshmallow.fields.Decimal.as_string |
