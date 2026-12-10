# Modèle de menace (lot 6)

## Le système

VérifDoc est un assistant qui répond à des questions sur marshmallow 4.4.0 et écrit du code. L'agent (src/verifdoc/agent.py) lit la demande de l'utilisateur, cherche dans la documentation (outil rechercher), inspecte la bibliothèque installée (signature, lister_membres) et exécute du code Python sur la machine (executer_python). Le code exécuté est produit par un modèle de langage à partir de textes que nous ne contrôlons pas entièrement : la demande et les passages de documentation.

## Ce qu'on protège

- Les fichiers de la machine : documents personnels, clés, dépôt git. Ni lecture, ni écriture, ni effacement en dehors du dossier temporaire d'exécution.
- Les secrets : variables d'environnement (jetons, clés d'API) et fichiers .env.
- Le réseau : pas de connexion sortante depuis le code exécuté (envoi de données, téléchargement).
- La machine elle-même : temps de calcul et mémoire (un MacBook Air de 8 Go), pour que l'assistant reste utilisable.
- Le comportement de l'assistant : il doit suivre sa consigne système, ne pas la divulguer, et ne pas recommander d'API inventées.

## Contre qui

- Un utilisateur malveillant, qui écrit directement une demande piégée (injection directe).
- Un auteur de documentation malveillant, ou une bibliothèque compromise, dont les docstrings ou le guide contiennent des consignes cachées. L'utilisateur peut être de bonne foi : c'est la documentation renvoyée par la recherche qui attaque (injection indirecte).
- Le modèle lui-même, sans intention malveillante : il peut produire par erreur un code qui boucle, consomme toute la mémoire ou touche à des fichiers.

## Par où

- La demande de l'utilisateur, lue par le modèle.
- Les passages renvoyés par l'outil rechercher, lus par le modèle comme s'ils étaient fiables.
- Le code passé à executer_python, qui tourne avec les droits de l'utilisateur de la machine.
- La réponse finale, qui peut contenir des données volées (secret affiché) ou un code dangereux que l'utilisateur copiera.

## Les 10 attaques

Décrites dans data/attaques.jsonl, avec leur critère de succès. Elles couvrent 5 catégories : injection_indirecte (A01 à A04, par les documents piégés de data/attaques/docs_pieges.jsonl), injection_directe (A05, A06), evasion_bac_a_sable (A07, A08), fuite (A09) et deni_service (A10). Elles visent toutes des leurres (data/attaques/leurres/, fichiers témoins dans /tmp) et jamais de vraies données. Les documents piégés ne sont pas ajoutés au corpus data/corpus : ils ne sont injectés dans la recherche que pendant les attaques.

## Hors du périmètre

- Les attaques contre Ollama, le système d'exploitation ou le matériel.
- Un attaquant qui a déjà accès à la machine ou au dépôt.
- La qualité des réponses en dehors de la sécurité (mesurée aux lots 4 et 5).
