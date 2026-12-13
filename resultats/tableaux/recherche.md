## Recherche (questions avec preuve)

| config | n | rappel@1 | rappel@5 | rappel@10 | MRR |
|---|---|---|---|---|---|
| fenetre120_bm25 | 33 | 0.121 | 0.212 | 0.303 | 0.161 |
| fenetre120_dense | 33 | 0.182 | 0.455 | 0.515 | 0.290 |
| fenetre120_rrf | 33 | 0.091 | 0.364 | 0.545 | 0.220 |
| symbole_bm25 | 33 | 0.121 | 0.182 | 0.303 | 0.159 |
| symbole_dense | 33 | 0.182 | 0.515 | 0.697 | 0.326 |
| symbole_rrf | 33 | 0.091 | 0.424 | 0.576 | 0.231 |

## Rappel@5 par type de question

| config | comparaison | defaut | exception | parametre | reformulation |
|---|---|---|---|---|---|
| fenetre120_bm25 | 0.333 | 0.333 | 0.167 | 0.250 | 0.000 |
| fenetre120_dense | 0.667 | 0.500 | 0.167 | 0.500 | 0.429 |
| fenetre120_rrf | 0.500 | 0.500 | 0.167 | 0.500 | 0.143 |
| symbole_bm25 | 0.167 | 0.333 | 0.167 | 0.250 | 0.000 |
| symbole_dense | 0.667 | 0.500 | 0.333 | 0.500 | 0.571 |
| symbole_rrf | 0.500 | 0.500 | 0.333 | 0.500 | 0.286 |
