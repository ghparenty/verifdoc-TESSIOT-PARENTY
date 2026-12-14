# Fiche de contribution

Chaque membre remplit SA partie, seul, et la signe (nom + date). Elle doit être cohérente avec l'historique git.

## Membre A : Ewen TESSIOT--GUINVARC'H
- Lots dont j'étais responsable : corpus (nettoyage, sources, taille), tokenisation, empérature et pass@k, recherche (premier tableau, choix symboles+dense), agent à outils A et agent B avec relance, bac à sable
- Fichiers et fonctions que j'ai écrits (chemins) : scripts/preparer_corpus.py, taille_corpus.py, tokenisation.py, recherche.py, courbe_temperature.py, verifier_taches.py, attaques.py ; src/verifdoc/agent.py, outils.py, bac_a_sable.py, plus llm_seul.py et ollama_client.py en commun ; data/SOURCES.md
- Questions et tâches que j'ai rédigées (identifiants) / que j'ai vérifiées : écrit Q01 à Q20 et T01 à T08, vérifié Q21 à Q40 et T09 à T15.
- Une décision du journal que j'ai portée, et pourquoi : garder le bac à sable, qui laissait passer 2 attaques sur 10 sans défense, 0 sur 10 avec, et ne bloquait aucun des 27 codes légitimes
- Une chose que je referais autrement : tester plus tôt si le modèle appelle vraiment ses outils, puisque l'agent A n'en a fait aucun appel
- Part estimée du travail total : 50%

## Membre B : Grégoire PARENTY

- Lots dont j'étais responsable : mesure du modèle, LoRA, génération RAG avec le choix de k, attaques, comparaison des trois configuration avec le rejeu, reproductibilité et rapport
- Fichiers et fonctions que j'ai écrits (chemins) : scripts/perplexite.py, generer_lora.py, lora.py, generation.py, jugement.py, courbe_k.py, rag_taches.py, reproduire.py ; data/attaques.jsonl et data/attaques/ ; src/verifdoc/llm_seul.py et ollama_client.py en commun avec Ewen
- Questions et tâches que j'ai rédigées (identifiants) / que j'ai vérifiées : écrit questions Q21 à Q40 et T09 à T15, vérifié questions Q01 à Q20 et T01 à T08
- Une décision du journal que j'ai portée, et pourquoi : au choix Q4_K_M (7/12), k = 5 (9/12) ou le RAG en un coup comme solution principale (11/12). Le RAG est la plus forte, parce que c'est elle qui fixe la recommandation du rapport, avec un pass@1 de 0,053 et un pass@5 de 0,20, contre 0,027 et 0,067 pour les agents
- Une chose que je referais autrement : faire des tests sur plusieurs plateformes (pas juste sur mac)
- Part estimée de travail total : 50%

Signé : Ewen TESSIOT--GUINVARC'H 14/12/26, Grégoire PARENTY 14/12/26. Les deux membres approuvent la répartition ci-dessus.
