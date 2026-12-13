## Perplexité par modèle et catégorie de texte (log naturel)

| modèle | catégorie | tokens | NLL moy. (nats/token) | perplexité |
|---|---|---|---|---|
| SmolLM2-135M | code_python | 20132 | 1.366 | 3.919 |
| SmolLM2-135M | doc_anglais | 10849 | 2.209 | 9.103 |
| SmolLM2-135M | texte_francais | 11783 | 3.359 | 28.773 |

## Le modèle préfère-t-il le vrai nom d'API au nom inventé ?

| modèle | paires | taux vrai > inventé |
|---|---|---|
| SmolLM2-135M | 26 | 0.654 |
