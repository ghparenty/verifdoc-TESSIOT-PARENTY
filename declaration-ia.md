# Déclaration d'usage de l'IA

Une déclaration complète n'est jamais pénalisée. Une déclaration absente ou inexacte l'est.

| Outil (nom, version) | Pour quoi faire | Fichiers ou parties concernés | Ce que nous avons vérifié, corrigé ou rejeté |
|---|---|---|---|
| Claude (Anthropic), Opus 5.5 | Prise en main du sujet et de la structure du kit ; premier brouillon du livrable 1 (tableau des tâches, hypothèses, choix techniques, risques) ; correction de verifdoc.json (version, emails) | plan/livrable-1-plan.md ; verifdoc.json | répartition des tâches et hypothèses relues et ajustées par le binôme |
| Claude (Anthropic), Opus 5.5 | Mise en forme du livrable 1 et conversion Markdown vers PDF | plan/livrable-1-plan.md, plan/livrable-1-plan.pdf | contenu relu et modifié à la main (sections 1, 6 et usage de l'IA) |
| Claude (Anthropic), Opus 5.5 | Lot 1 : nettoyage du corpus, découpage du guide utilisateur, scripts de préparation et de comptage | scripts/preparer_corpus.py, scripts/taille_corpus.py, data/corpus/, data/SOURCES.md | comptage exécuté sur notre machine ; échantillon de passages à relire par le binôme |
| Claude (Anthropic), Opus 5.5 | Rédaction de 10 questions (Q01 à Q10) et mise en forme JSON des questions Q11 à Q20 écrites par nous | data/questions.jsonl | réponses vérifiées en exécutant marshmallow 4.4.0 ; Q01 à Q10 marquées ia_relue |
| Claude (Anthropic), Opus 5.5 | Mise en forme JSON des questions Q21 à Q40 écrites par nous, ajout des preuves (symbole + extrait) | data/questions.jsonl | énoncés et réponses de notre main ; preuves vérifiées dans le corpus, symboles vérifiés par import |
| Claude (Anthropic), Opus 5.5 | Lot 2 : script de comparaison des tokenizers Qwen3 / SmolLM2 et du coût d'un prompt RAG | scripts/tokenisation.py, resultats/tokenisation*.* | script exécuté sur notre machine ; découpages et chiffres à interpréter par nous dans le rapport |
| Claude (Anthropic), Opus 5.5 | Mise en forme JSON des 15 tâches (énoncés et tests écrits par nous), solutions de référence et mauvaises solutions, script de vérification des tests | data/taches.jsonl, data/taches_references.json, scripts/verifier_taches.py | tests de notre main ; chaque test passe sur la référence et échoue sur la mauvaise solution |
| Claude (Anthropic), Opus 5.5 | Lot 3 : génération des 150 + 30 exemples LoRA à partir du corpus | scripts/generer_lora.py, data/lora/*.jsonl | 30 exemples relus à la main par B (champ relu) ; symboles vérifiés par import, codes exécutés |
| Claude (Anthropic), Opus 5.5 | Lot 2 : script de perplexité par catégorie et du test vrai/inventé, choix des 26 paires (noms vérifiés par import) | scripts/perplexite.py, resultats/ppl.jsonl, resultats/vrai_faux.jsonl | hypothèses, décision et analyse écrites par nous (journal du 6 décembre) ; script exécuté sur notre machine |
| Claude (Anthropic), Opus 5.5 | Lot 3 : script LLM seul (appel Ollama, extraction du code, exécution des tests), lancement des runs de quantification Q4_K_M / Q8_0, calcul mémoire à partir de `ollama show --verbose`, analyse des erreurs | src/verifdoc/llm_seul.py, src/verifdoc/ollama_client.py, resultats/taches.jsonl (séries quantif et quantif2), journal du 7 décembre (Contexte, Expérience) | hypothèse, décision et analyse écrites par nous (journal du 7 décembre) ; runs exécutés sur notre machine ; erreurs SyntaxError vérifiées une à une (toutes dues au code du modèle) |
| Claude (Anthropic), Opus 5.5 | Lot 3 (température) : lancement des runs à 4 températures, ajout de la limite --max-tokens après une génération en boucle, script de la figure pass@k selon T | src/verifdoc/llm_seul.py, src/verifdoc/ollama_client.py, scripts/courbe_temperature.py, resultats/temperature_passk.png | hypothèse écrite par nous avant la mesure (journal du 7 décembre) ; tests rejoués avec evaluer.py --rejouer (0 désaccord) |
| Claude (Anthropic), Opus 5.5 | Lot 3 (LoRA) : script d'entraînement LoRA (r = 8 sur q, k, v, o), génération avant/après et courbes de perte, écrit et lancé par Claude, y compris la correction du manque de mémoire GPU (lots de 1, accumulation de 4 gradients, gradient checkpointing) | scripts/lora.py, resultats/format.jsonl, resultats/lora_pertes.json, resultats/lora_pertes.png | hypothèse, choix des paramètres (calcul des paramètres entraînables) et analyse du journal écrits par Grégoire (journal du 8 décembre) ; entraînement exécuté sur notre machine |
| Claude (Anthropic), Opus 5.5 | Lot 4 (génération RAG, expérience sur k) : script de génération (recherche symbole + dense, appel qwen3, détection du refus), génération sans RAG et avec k = 1, 3, 5, 10, écrit et lancé par Claude ; script de préparation du fichier de jugement et de report du jugement ; script de la courbe selon k | scripts/generation.py, scripts/jugement.py, scripts/courbe_k.py, resultats/generation.jsonl, resultats/generation_k.png | hypothèse écrite avant la mesure, choix d'adoucir la consigne de refus avant la mesure, jugement d'exactitude des 100 réponses (resultats/jugement_a_remplir.csv) et analyse du journal faits par Grégoire (journal du 9 décembre) ; mesure exécutée sur notre machine |
| Claude (Anthropic), Opus 5.5 | Lot 5 (agent) : écriture des 4 outils avec leurs schémas JSON et de la boucle agent, ajout de l'option de relance vers executer_python (B), lancement des mesures A et B | src/verifdoc/outils.py, src/verifdoc/agent.py, resultats/taches.jsonl (configs agent_* et agent_relance_*), resultats/trajectoires/ | hypothèses, choix entre A et B, résultat, décision et surprise écrits par nous (journal du 10 décembre) ; mesures exécutées sur notre machine |
| Claude (Anthropic), Opus 5.5 | Assistance prévue à l'écriture du code (lots 2 à 6), à compléter au fil du projet | src/verifdoc/ | à préciser pour chaque fichier concerné |

## Questions et tâches proposées par une IA
Nombre de questions `origine: ia_relue` : 10 / 40 (Q01 à Q10) (25 % au maximum). Comment elles ont été relues : à la main, en allant vérifier rapidement la documentation en ligne.

## Rédaction du rapport
Quelles parties ont été reformulées par une IA ? (les analyses, hypothèses et recommandations doivent venir de vous)

## Un exemple où l'IA s'est trompée
Décrivez précisément un cas où une IA vous a proposé quelque chose de faux (API inventée, chiffre faux, mauvais
raisonnement) et comment vous l'avez détecté. C'est exactement le problème que votre projet mesure.

Pour l'instant elle ne s'est trompée sur rien... elle a même fait des corrections sur ce que nous avons fait.
