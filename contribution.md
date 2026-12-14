# Fiche de contribution

Chaque membre remplit SA partie, seul, et la signe (nom + date). Elle doit être cohérente avec l'historique git.

## Membre A : Prénom NOM
- Lots dont j'étais responsable : 
- Fichiers et fonctions que j'ai écrits (chemins) :
- Questions et tâches que j'ai rédigées (identifiants) / que j'ai vérifiées :
- Une décision du journal que j'ai portée, et pourquoi :
- Une chose que je referais autrement :
- Part estimée du travail total : .. %

## Membre B : Grégoire PARENTY

- Lots dont j'étais responsable : mesure du modèle, LoRA, génération RAG avec le choix de k, attaques, comparaison des trois configuration avec le rejeu, reproductibilité et rapport
- Fichiers et fonctions que j'ai écrits (chemins) : scripts/perplexite.py, generer_lora.py, lora.py, generation.py, jugement.py, courbe_k.py, rag_taches.py, reproduire.py ; data/attaques.jsonl et data/attaques/ ; src/verifdoc/llm_seul.py et ollama_client.py en commun avec Ewen
- Questions et tâches que j'ai rédigées (identifiants) / que j'ai vérifiées : écrit questions Q21 à Q40 et T09 à T15, vérifié questions Q01 à Q20 et T01 à T08
- Une décision du journal que j'ai portée, et pourquoi : au choix Q4_K_M (7/12), k = 5 (9/12) ou le RAG en un coup comme solution principale (11/12). Le RAG est la plus forte, parce que c'est elle qui fixe la recommandation du rapport, avec un pass@1 de 0,053 et un pass@5 de 0,20, contre 0,027 et 0,067 pour les agents
- Une chose que je referais autrement : faire des tests sur plusieurs plateformes (pas juste sur mac)
- Part estimée de travail total : 50%

Signé : A (date), Grégoire PARENTY 14/12/26. Les deux membres approuvent la répartition ci-dessus.
