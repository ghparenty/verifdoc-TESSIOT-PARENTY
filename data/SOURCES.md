# Sources du corpus

Bibliothèque : marshmallow 4.4.0 (https://github.com/marshmallow-code/marshmallow), licence MIT
(fichier LICENSE des sources, vérifiée sur PyPI le 2026-12-04). La licence MIT autorise la copie et la
redistribution de la documentation à condition de conserver la mention de copyright :
« Copyright Steven Loria and contributors ».

| Fichier | Origine | Licence | Préparation | Taille |
|---|---|---|---|---|
| `corpus/marshmallow.jsonl` | Docstrings et signatures des symboles publics, extraites par le kit (`outils/extraire_doc.py`, 2026-12-02), fichier `donnees/corpus/marshmallow.jsonl` | MIT | `scripts/preparer_corpus.py` : rôles et références Sphinx retirés, 6 symboles retirés car leur docstring vient de la bibliothèque standard (`fields.IPv4/IPv6/IPv4Interface/IPv6Interface.DESERIALIZATION_CLASS`, `types.SchemaValidator`, `types.RenderModule`) | 107 symboles |
| `corpus/marshmallow_guide.jsonl` | Guide utilisateur : `docs/*.rst` de l'archive source `marshmallow-4.4.0.tar.gz` (PyPI) : quickstart, nesting, custom_fields, upgrading, why, install, extending/*, examples/* | MIT | `scripts/preparer_corpus.py` : un passage par section, balisage RST retiré | 129 sections |

Non repris : pages administratives (auteurs, dons, utilisateurs, licence), pages d'API générées
automatiquement (redondantes avec les docstrings), journal des modifications complet (la page
`upgrading` couvre déjà les changements entre 2.x, 3.x et 4.x).

## Taille (calculée le 2026-12-04 avec `python scripts/taille_corpus.py`)

| Fichier | Enregistrements | Mots | Tokens Qwen3 | Tokens SmolLM2 |
|---|---|---|---|---|
| `marshmallow.jsonl` | 107 symboles | 7 492 | 13 398 | 15 504 |
| `marshmallow_guide.jsonl` | 129 sections | 11 656 | 24 988 | 27 868 |
| Total | 236 | 19 148 | 38 386 | 43 372 |

Détail : `resultats/taille_corpus.json` (Qwen/Qwen3-1.7B) et `resultats/taille_corpus_smollm2.json`
(HuggingFaceTB/SmolLM2-360M-Instruct).
