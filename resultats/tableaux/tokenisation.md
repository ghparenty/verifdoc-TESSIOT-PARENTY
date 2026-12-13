## Tokenisation

| tokenizer | type de texte | tokens | tokens/mot | tokens/caractère |
|---|---|---|---|---|
| qwen3 | doc_anglais | 9599 | 1.56 | 0.225 |
| qwen3 | questions_fr | 1047 | 1.498 | 0.23 |
| qwen3 | code_python | 15446 | 2.618 | 0.268 |
| smollm2 | doc_anglais | 10659 | 1.732 | 0.249 |
| smollm2 | questions_fr | 1398 | 2.0 | 0.308 |
| smollm2 | code_python | 18210 | 3.086 | 0.315 |

## Coût d'un prompt RAG à 5 passages

| tokenizer | tokens (médiane) | tokens (pire cas) | fenêtre | part médiane | part pire cas |
|---|---|---|---|---|---|
| qwen3 | 665 | 2842 | 40960 | 0.0162 | 0.0694 |
| smollm2 | 807 | 3189 | 8192 | 0.0985 | 0.3893 |
