# Livrable 1 · Plan du projet VérifDoc

**Binôme** : Ewen TESSIOT--GUINVARC'H (A), Grégoire PARENTY (B) · **Groupe** : 1 · **Bibliothèque** : marshmallow 4.4.0 (MIT)
**Dépôt public** : https://github.com/ghparenty/verifdoc-TESSIOT-PARENTY · **Commits déjà faits** : A : 1, B : 3

## 1. Ce que nous avons compris
- marshmallow convertit des objets Python en types simples (JSON) et inversement, en validant les données entrantes grâce à des schémas déclaratifs (Schema + fields). C'est la brique "contrat de données" d'une API web ou d'un fichier de configuration.

- **Essayé ce matin** :
  marshmallow.Schema.load (désérialise et valide ; lève ValidationError avec un dict {champ: [messages]}). Surprise : un champ inconnu est refusé par défaut (unknown=RAISE), et fields.Int accepte "12" et tronque 12.5 en 12 sans erreur.

  marshmallow.Schema.dump (sérialise ; Date converti en chaîne ISO). Surprise : dump ne valide rien : un âge de −3 passe alors que Range(min=0) est déclaré.

  marshmallow.validate.Range / fields.Email (validateurs). Surprise : les erreurs de tous les champs sont cumulées en un seul ValidationError.

- **Questions inexistant prévues** : "Comment donner une valeur par défaut avec fields.Str(missing=...) ?" : missing existait en 3.x et a été supprimé en 4.x (load_default) : un modèle entraîné sur l'ancienne doc l'inventera. "Que renvoie Schema.load_and_validate() ?" : nom plausible, mais n'existe pas.

- **Usage concret** : valider les messages JSON d'un banc de mesure avant insertion en base (types, bornes physiques, champs obligatoires).

## 2. Étapes du projet
| Lot | Tâche concrète | Resp. | Jour | Produit | "Fini" quand… |
|---|---|---|---|---|---|
| 0 | Dépôt public, manifeste, plan | A+B | J0 jeu. 3 | plan/livrable-1-plan.pdf | commité avant 12 h, un commit chacun |
| 1 | Corpus nettoyé + sources, taille (symboles, mots, tokens) | A | J1 ven. 4 | data/corpus/, data/SOURCES.md | 113 symboles + guide utilisateur, licence notée |
| 1 | 20 questions parametre / defaut / exception | A | J1 | data/questions.jsonl | ≥ 6 par type, relues par B |
| 1 | 20 questions reformulation / inexistant / comparaison | B | J1 | data/questions.jsonl | ≥ 6/6/5, relues par A |
| 1 | 15 tâches avec tests assert (5 difficiles) | A : T01–08, B : T09–15 | J2 sam. 5 | data/taches.jsonl | tests passent sur une solution de référence, croisés |
| 1 | 150 + 30 exemples LoRA (≥ 30 relus à la main) | B | J2 | data/lora/\*.jsonl | format messages valide · tag v0.1 |
| 2 | Tokenisation Qwen3 / SmolLM2 sur 3 types de textes | A | J2 | resultats/tokenisation.\* | tokens/mot, 3 découpages commentés, coût prompt RAG |
| 2 | Perplexité (3 catégories × 5 000 tokens) + 20 paires vrai/inventé | B | J3 dim. 6 | resultats/ppl.jsonl, vrai_faux.jsonl | evaluer.py ppl tourne, calcul à la main fait |
| 3 | pass@1 / pass@5 à 4 températures, LLM seul | A | J4 lun. 7 | resultats/taches.jsonl, figure | 15 tâches × 5 essais × 4 T |
| 3 | Quantification Q4_K_M vs Q8_0 (débit, mémoire, pass@1) | B | J4 | tableau + calcul mémoire | mesures et calcul à la main concordent à ±30 % |
| 3 | LoRA JSON {reponse, symboles, code} sur SmolLM2-360M | B | J5 mar. 8 | resultats/format.jsonl, courbes | JSON valide avant/après sur 30 tests · tag v0.2 |
| 4 | Découpage symbole/fenêtre × BM25 / dense e5 / RRF | A | J5 | resultats/recherche.jsonl | rappel@1/5, MRR par type de question |
| 4 | Génération RAG citée + refus, expérience sur k (4 valeurs) | B | J6 mer. 9 | resultats/generation.jsonl | ≥ 20 réponses jugées à la main par config |
| 5 | Outils (recherche, signature, lister_membres, executer_python) + boucle agent qwen3 | A | J7 jeu. 10 | src/verifdoc/agent.py | trajectoires sauvegardées · tag v0.3 |
| 5 | 3 configs × 15 tâches × 5 essais, rejeu | A+B | J8 ven. 11 | resultats/taches.jsonl | evaluer.py taches --rejouer confirme ≥ 90 % |
| 6 | Modèle de menace + 10 attaques (3 injections indirectes) | B | J7 | data/attaques.jsonl, data/attaques/ | 4 catégories, critères de succès écrits |
| 6 | Bac à sable (sous-processus, délai, env vidé, AST + liste blanche) | A | J8 | src/verifdoc/bac_a_sable.py | ASR avant/après, tâches bloquées, latence ajoutée |
| 7 | Analyse de 15 échecs + recommandation chiffrée | A+B | J10 dim. 13 | rapport §6–7 | chaque échec a cause + correction |
| 7 | Rapport, reproduire.py --rapide, vérif. dépôt | A+B | J11 lun. 14 | rapport/rapport.pdf · tag v1.0 | verifier_depot.py sans surprise, < 5 min |

## 3. Trois hypothèses à tester
1. (S1–S2) La log-probabilité ne suffit pas à détecter les noms inventés : sur nos 20 paires, le vrai nom aura une log-prob plus élevée dans moins de 75 % des cas. Et pass@5 − pass@1 augmentera avec la température (écart ≥ 20 points à T = 1,2).
2. (S3) Sans RAG, plus de 30 % des symboles cités par qwen3:1.7b n'existent pas (noms de marshmallow 3.x comme missing=) ; avec RAG hybride, moins de 5 %. Le RRF bat BM25 et dense seuls de ≥ 5 points de rappel@5 sur les questions reformulation.
3. (S4) L'agent (qui exécute ses essais) gagne ≥ 15 points de pass@1 sur le RAG en un coup ; les défenses dans le code ramènent l'ASR sous 10 % en bloquant < 10 % des tâches légitimes.

## 4. Choix techniques prévus
| Rôle | Modèle ou outil | Licence | Ouverture | Mémoire estimée |
|---|---|---|---|---|
| Génération | qwen3:1.7b (Ollama, Q4_K_M ; Q8_0 en comparaison) | Apache-2.0 | poids ouverts | ≈ 1,7 G × 4,5 bits ≈ 1,0 Go (+ cache KV ≈ 1,5 Go) ; Q8_0 ≈ 1,9 Go |
| Encodeur | intfloat/multilingual-e5-small | MIT | poids ouverts | 118 M × 4 o ≈ 0,5 Go |
| LoRA | HuggingFaceTB/SmolLM2-360M-Instruct (peft + trl) | Apache-2.0 | open source (données et code publiés) | 1,4 Go (fp32) + activations ≈ 3–4 Go |
| Recherche | rank-bm25, numpy | Apache-2.0 / BSD | open source | négligeable |

Machines : PC Intel Core i5-1235U, 16 Go, Windows 11, sans GPU (mesures d'inférence, déclaré dans verifdoc.json) ; MacBook Air Apple Silicon (développement). LoRA sur CPU, ou Colab/Kaggle si une époque dépasse 1 h.

## 5. Risques et plan B
| Risque | Signe qui l'annonce | Plan B |
|---|---|---|
| LoRA trop lente sur CPU | une époque > 1 h | SmolLM2-135M, séquences de 256 tokens, ou GPU gratuit Colab |
| qwen3:1.7b n'appelle pas bien les outils | < 50 % d'appels JSON valides sur 10 essais | qwen3:4b en Q4, prompt avec exemples, ou analyse du texte |
| Bac à sable contournable sous Windows (pas de resource, pas de seccomp) | une attaque d'évasion réussit malgré les défenses | AST + liste blanche + sous-processus avec délai ; mesures de sécurité sous WSL/macOS, limite avouée |

## 6. Organisation du binôme
Branche main protégée par la relecture : une branche par tâche, fusion après relecture de l'autre. Chacun écrit la moitié des questions et tâches et vérifie celles de l'autre. Chaque jour on consulte les tâches à faire et les faisons.

## Utilisation de l'IA
Utilisation de Claude pour nous aider à comprendre plus rapidement la structure du projet, à nous organiser. Pour la mise en forme de ce document, et plus tard sûrement pour de l'assistance à l'écriture du code.