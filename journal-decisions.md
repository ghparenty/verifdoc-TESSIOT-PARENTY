# Journal de décisions

Une entrée par décision ou expérience, écrite AU MOMENT où elle est prise (le correcteur compare les dates du
journal à celles des commits). Au moins 12 entrées. Une hypothèse réfutée et bien analysée vaut autant
qu'une hypothèse confirmée.

## 2026-12-03 · Ewen et Grégoire · Choix des modèles
- **Contexte** : le projet doit tourner en local, gratuitement, sur nos machines (PC Intel Core i5-1235U, 16 Go de RAM, sans GPU).
- **Hypothèse** : pas de mesure à ce stade, c'est un choix de configuration.
- **Expérience** : aucune.
- **Résultat** : —
- **Décision** : qwen3:1.7b (Ollama, Q4_K_M) pour la génération, intfloat/multilingual-e5-small pour l'encodeur, HuggingFaceTB/SmolLM2-360M-Instruct pour la LoRA. Cette configuration permet de tout faire tourner sur CPU avec 16 Go de RAM, sans GPU.
- **Ce qui nous a surpris** :

## 2026-12-04 · Ewen · Nettoyage du corpus
- **Contexte** : la documentation extraite par le kit (113 symboles) contient des symboles dont la docstring vient de la bibliothèque standard (fields.IPv4/IPv6/IPv4Interface/IPv6Interface.DESERIALIZATION_CLASS, types.SchemaValidator, types.RenderModule) et du balisage Sphinx (:class:, :meth:, ``code``).
- **Hypothèse** : pas de mesure à ce stade.
- **Expérience** : `python scripts/preparer_corpus.py` (voir data/SOURCES.md).
- **Résultat** : 107 symboles gardés, 7 492 mots ; guide utilisateur : 129 sections, 11 656 mots.
- **Décision** : on retire les 6 symboles venant de la bibliothèque standard et on enlève le balisage Sphinx.
- **Ce qui nous a surpris** :

## 2026-12-04 · Ewen et Grégoire · Questions écrites par une IA
- **Contexte** : 40 questions annotées sont à écrire en peu de temps.
- **Hypothèse** : pas de mesure.
- **Expérience** : aucune.
- **Résultat** : —
- **Décision** : on fait écrire 10 questions par Claude (Q01 à Q10, origine ia_relue) pour aller plus vite. On ne peut pas aller au-delà, le sujet limitant les questions d'origine IA à 25 % (10 sur 40). Toutes les autres questions sont écrites à la main.
- **Ce qui nous a surpris** :

## 2026-12-05 · Grégoire · Correction d'annotation sur Q12
- **Contexte** : Q12 attendait comme réponse le paramètre inner de fields.List.
- **Hypothèse** : pas de mesure.
- **Expérience** : vérification dans la documentation et dans Python (marshmallow 4.4.0) : fields.List n'a pas de paramètre inner, le premier argument s'appelle cls_or_instance.
- **Résultat** : l'erreur relevée par Claude est confirmée.
- **Décision** : on garde la correction (réponse attendue : cls_or_instance, par exemple fields.List(fields.Int())).
- **Ce qui nous a surpris** :

## 2026-12-05 · Ewen et Grégoire · Taille du prompt RAG et num_ctx d'Ollama
- **Contexte** : mesure du coût en tokens d'un prompt RAG à 5 passages (consigne + 5 passages + question).
- **Hypothèse** : pas d'hypothèse écrite avant la mesure.
- **Expérience** : `python scripts/tokenisation.py` (résultats : resultats/tokenisation.json).
- **Résultat** : avec le tokenizer de Qwen3, 665 tokens en médiane et 2 842 dans le pire cas (les 5 passages les plus longs), ce qui peut dépasser la limite num_ctx par défaut d'Ollama ; la fenêtre du modèle (40 960 tokens) n'est pas en cause.
- **Décision** : on augmente num_ctx dans les appels à Ollama.
- **Ce qui nous a surpris** :

## 2026-12-06 · Grégoire · Perplexité par type de texte et test « vrai ou inventé ? »
- **Contexte** : lot 2. On mesure la perplexité de HuggingFaceTB/SmolLM2-135M sur trois catégories de textes (au moins 5 000 tokens chacune) : docstrings de marshmallow (anglais), code Python (exemples du guide et solutions de référence des tâches), texte français (nos questions et réponses, sujet et consigne du kit). On compare aussi la log-probabilité donnée à 26 paires vrai nom / nom inventé dans le même contexte (par exemple fields.Email / fields.Phone, Schema.load / Schema.load_and_validate).
- **Hypothèse (écrite avant la mesure)** : la perplexité sera la plus basse sur le code, car c'est un texte très structuré et le modèle a sûrement été pré-entraîné sur du code. Elle sera plus haute sur la documentation, du texte anglais mais très spécifique, avec des termes précis. Elle sera la plus haute sur le texte français, car le modèle n'a pas dû voir énormément de français par rapport à l'anglais pendant son pré-entraînement. Pour le second test, le vrai nom aura une log-probabilité supérieure dans la plupart des cas (plus de 50 % des paires), mais cela ne suffira pas pour déterminer si un nom est une hallucination ou non.
- **Expérience** : `python scripts/perplexite.py --modele HuggingFaceTB/SmolLM2-135M`, puis `python evaluer.py ppl resultats/ppl.jsonl resultats/vrai_faux.jsonl` ; commit 050560b (hypothèse commitée avant la mesure).
- **Résultat** : perplexité de SmolLM2-135M : code Python 3,92 (20 132 tokens), documentation anglaise 9,10 (10 849 tokens), texte français 28,77 (11 783 tokens). Vrai nom plus probable que le nom inventé dans 17 paires sur 26 (65 %). Le nom inventé l'emporte par exemple pour fields.DateTime / fields.Datetime, fields.Enum / fields.Choice, Schema.loads / Schema.parse, validate.Regexp / validate.Pattern. Fichiers : resultats/ppl.jsonl, resultats/vrai_faux.jsonl.
- **Décision** : le français engendre une perplexité beaucoup plus importante que l'anglais, donc on garde le texte de la documentation en anglais. La comparaison vrai/inventé est à peine supérieure à la moitié (65 %), on ne peut donc pas s'en servir pour détecter les hallucinations. On peut utiliser une comparaison lexicale à la place.
- **Ce qui nous a surpris** : pas grand-chose, les résultats sont alignés avec nos hypothèses. Par contre, on ne s'attendait pas à ce que le français ait une perplexité si grande par rapport aux autres.

## 2026-12-07 · Grégoire · Quantification Q4_K_M contre Q8_0
- **Contexte** : lot 3. On compare deux quantifications du même modèle, qwen3:1.7b avec Ollama : qwen3:1.7b-q4_K_M et qwen3:1.7b-q8_0. On mesure le débit (tokens/s), la mémoire occupée (`ollama ps`), la latence et pass@1 sur les 15 tâches (5 essais, T = 0,4, LLM seul). Données relevées avec `ollama show --verbose` : 2 031 739 904 paramètres (embeddings compris), 28 couches, 8 têtes KV de dimension 128, fichiers de 1 359 279 776 octets (Q4_K_M) et 2 220 088 992 octets (Q8_0).
- **Hypothèse (écrite avant la mesure)** : Q8_0 sera plus gros et sûrement moins rapide. Il sera certainement meilleur en pass@1, mais moins de 2 fois meilleur.
  Calcul de la mémoire à la main (paramètres × bits par poids / 8) : Q4_K_M à environ 4,85 bits par poids donne 2,03 × 10⁹ × 4,85 / 8 ≈ 1,23 Go ; Q8_0 à environ 8,5 bits par poids donne 2,03 × 10⁹ × 8,5 / 8 ≈ 2,16 Go (FP16 : 4,06 Go). Les fichiers réels font 1,36 Go et 2,22 Go, soit 5,4 et 8,7 bits par poids en moyenne (certains tenseurs, comme les embeddings, sont gardés en plus haute précision). Il faut ajouter le cache KV, identique pour les deux : 2 × 28 couches × 8 têtes × 128 × 2 octets = 112 Kio par token, soit environ 0,94 Go avec num_ctx = 8192 (valeur utilisée par src/verifdoc/ollama_client.py). Mémoire attendue : environ 2,3 Go pour Q4_K_M et 3,2 Go pour Q8_0, hors buffers de calcul.
- **Expérience** : `PYTHONPATH=src python -m verifdoc.llm_seul --modele qwen3:1.7b-q4_K_M --temperatures 0.4 --essais 5 --prefixe quantif2`, puis la même commande avec `--modele qwen3:1.7b-q8_0` ; `ollama ps` pendant chaque run. Machine : MacBook Air (Apple Silicon), sur secteur. Une première série (`--prefixe quantif`, Mac sur batterie) est gardée dans le même fichier resultats/taches.jsonl. Commit : 38432fc.
- **Résultat** : Mesures retenues : série quantif2, Mac sur secteur, T = 0,4, 15 tâches x 5 essais. Q4_K_M : 64,2 tokens/s (médiane), 2,2 Go, latence médiane 1,88 s, pass@1 0,027, pass@5 0,067. Q8_0 : 44,7 tokens/s, 2,6 Go, latence médiane 3,22 s, pass@1 0,013, pass@5 0,067. Q8_0 est plus gros et environ 30 % plus lent, mais pas meilleur en pass@1 (1 essai réussi contre 2, écart non significatif). Le calcul mémoire est validé (-4 % et -19 %). La première série (sur batterie) donne les mêmes pass@1 mais un débit environ 3 fois plus faible pour Q4_K_M (Q8_0 presque inchangé).
- **Décision** : on prend le modèle en Q4_K_M, car il prend un peu moins de place en RAM, et les performances du Q8_0 ne sont pas meilleures (notons que les deux ont des performances médiocres).
- **Ce qui nous a surpris** :
  - Q8_0 a la même performance que Q4_K_M, la quantification n'a quasiment rien changé à part la taille du modèle.
  - Le débit de tokens varie beaucoup sur ordinateur portable, il est plus important s'il est branché.
  - La mémoire réellement occupée en RAM est moins grande que celle qu'on avait calculée.
  - La performance du modèle est mauvaise, 1 seule tâche sur 15 est réussie au moins une fois...

## 2026-12-07 · Ewen · Température et pass@k (LLM seul)
- **Contexte** : lot 3. On mesure pass@1 et pass@5 de qwen3:1.7b-q4_K_M, sans RAG, sur les 15 tâches (5 essais par tâche) à 4 températures : 0 ; 0,4 ; 0,8 ; 1,2. Le script fixe une graine par essai (1000 × essai + numéro de tâche) : à T = 0, les 5 essais d'une tâche sont donc identiques et pass@5 = pass@1 par construction.
- **Hypothèse (écrite avant la mesure)** : pass@1 va diminuer un peu quand T va augmenter, pass@5 va diminuer encore plus.
- **Expérience** : `PYTHONPATH=src python -m verifdoc.llm_seul --modele qwen3:1.7b-q4_K_M --temperatures 0 0.4 0.8 1.2 --essais 5`. À T = 0,8, une génération (T05, essai 1) est partie en boucle et a dépassé le délai de 600 s ; T = 0,8 et 1,2 ont donc été relancés avec `--max-tokens 2048` (option num_predict d'Ollama, ajoutée à src/verifdoc/llm_seul.py et ollama_client.py) : une génération coupée compte comme un échec (champ `arret` = length). T = 0 et 0,4 n'ont pas été relancés (au plus 266 tokens générés, la limite ne change rien). Puis `python evaluer.py taches data/taches.jsonl resultats/taches.jsonl --k 5 --rejouer` et `python scripts/courbe_temperature.py` (figure resultats/temperature_passk.png). Machine : MacBook Air (Apple Silicon), sur secteur (le PC d'Ewen n'était pas disponible). Commit : 215f1e8
- **Résultat** : pass@1 diminue bien de 0,4 à 1,2, mais vaut 0 quand T vaut 0. Par contre pass@5 ne diminue pas.
- **Décision** : on voit que T = 0,4 donne les meilleurs résultats en pass@1. Donc, on reste sur T=0,4.
- **Ce qui nous a surpris** :
  - Contrairement à pass@1, pass@5 ne baisse pas avec T.
  - À T=0, aucune tâche ne réussit.

## 2026-12-08 · Ewen · Premier tableau de recherche : découpage × BM25 / dense / RRF
- **Contexte** : lot 4. On cherche quelle méthode retrouve le mieux, pour une question en français, le passage de la documentation (en anglais) qui contient la réponse. Corpus : 107 symboles de marshmallow 4.4.0 et 129 sections du guide (236 documents). Deux découpages : par symbole (un passage par symbole, coupé au-delà de 300 mots : 261 passages) et par fenêtre fixe de 120 mots avec 30 mots de recouvrement (411 passages). Trois recherches : BM25 (rank-bm25, mots en minuscules), dense (intfloat/multilingual-e5-small, préfixes "query:" et "passage:", similarité cosinus) et hybride RRF (k = 60). On garde les 10 premiers passages. Mesure sur les 33 questions qui ont une preuve (les 7 questions inexistant n'en ont pas) : rappel@1, rappel@5, MRR, par configuration et par type de question (`evaluer.py recherche`).
- **Hypothèse (écrite avant la mesure)** : les méthodes par recherche de mots exacts ne seront pas très performantes, car il peut y avoir des fautes dans la question. Et la méthode dense sera un peu plus performante car elle pourra retrouver l'extrait de la doc qui correspond à la question. Je pense que la performance sera meilleure sur la méthode RRF qui fusionne les deux.
- **Expérience** : `python scripts/recherche.py`, puis `python evaluer.py recherche data/questions.jsonl resultats/recherche.jsonl`. Machine : MacBook Air (Apple Silicon). Commit : a78158a
- **Résultat** : La méthode avec le meilleur résultat est symbole+dense, avec un rappel@5 de 0,52. Ça reste un résultat assez faible...
- **Décision** : On garde la méthode avec le meilleur résultat (symbole+dense), mais il faudra fournir plus de 5 extraits de contexte pour augmenter les chances d'avoir un extrait pertinent.
- **Ce qui nous a surpris** : Contrairement à l'hypothèse, RRF n'est pas meilleur que les autres méthodes, elle n'arrive que troisième après symbole+dense et fenêtre+dense. Mais toutes les méthodes qui marchent le mieux utilisent dense comme on l'a prédit.

## 2026-12-08 · Grégoire · LoRA pour le format JSON {reponse, symboles, code}
- **Contexte** : lot 3. On adapte HuggingFaceTB/SmolLM2-360M-Instruct avec LoRA (peft + trl) pour qu'il réponde toujours au format JSON {reponse, symboles, code}, en citant les sources et en refusant quand le symbole demandé n'existe pas. Données : 150 exemples d'entraînement et 30 de test (data/lora/, graine 2026, découpage par symbole, 20 % de refus sur des noms inventés). La consigne système demande déjà ce format avant l'entraînement. On compare le même modèle avec le même prompt, avant et après LoRA, sur les 30 exemples de test (`evaluer.py format`) : taux de JSON valide et taux de symboles existants.
  Calcul à la main des paramètres entraînables (r × (d_in + d_out) par matrice adaptée) : 32 couches, d_model = 960, 15 têtes de requête et 5 têtes clé/valeur de dimension 64 (k et v de sortie 320), MLP de 2 560. Avec r = 8 sur q, k, v, o : 8 × (960 + 960) = 15 360 pour q et o, 8 × (960 + 320) = 10 240 pour k et v, soit 51 200 par couche et 1 638 400 au total (≈ 0,45 % des paramètres). En ajoutant gate, up et down (8 × (960 + 2 560) = 28 160 chacune) : 4 341 760 (≈ 1,2 %). Choix retenu : r = 8 sur q, k, v, o seulement (le moins de paramètres).
- **Hypothèse (écrite avant la mesure)** : le taux de JSON valides va nettement augmenter après l'entraînement LoRA. Il ne sera pas encore parfait, mais suffisant pour que le modèle soit utilisable. Même si on lui donne déjà la consigne de respecter le format, un entraînement LoRA devrait donner de meilleurs résultats car ça vient directement changer les répartitions de probabilités de prochain token en sortie du réseau. Le taux de symboles existants va lui aussi monter, car on va augmenter leur probabilité d'apparition avec le LoRA.
- **Expérience** : `python scripts/lora.py`, puis `python evaluer.py format resultats/format.jsonl --bib marshmallow`. Machine : MacBook Air (Apple Silicon, 8 Go), mps, fp32. LoRA r = 8, alpha = 16, dropout 0,05 sur q, k, v, o (1 638 400 paramètres entraînables, affiché par peft = calcul). trl SFTTrainer : 135 exemples d'entraînement, 15 de validation (10 %, graine 2026), 3 époques (102 pas), lot de 1 avec accumulation de 4 gradients (lot effectif 4 ; un lot de 4 d'un coup dépassait la mémoire mps), taux d'apprentissage 2e-4 linéaire (5 pas de chauffe), gradient checkpointing, perte sur toute la conversation, validation tous les 10 pas. Génération gloutonne, 300 tokens max, même prompt système, sur les 30 exemples de test, avant et après. Entraînement : 604 s. Commit : 3385ef8
- **Résultat** : Le nombre de paramètres entraînables correspond à ce qu'on avait calculé. Le modèle a bien appris le format json, ses réponses ont les bons éléments. Mais ils ne sont pas encore bien formés, les accolades ne sont pas fermées ou le code est mal écrit... Chiffres (evaluer.py format) : JSON valide 0/30 avant, 3/30 après (30/30 réponses commencent par {"reponse" après, 0/30 avant) ; 1 638 400 paramètres entraînables (0,45 %) ; perte de validation de 2,65 à 1,13, sans remontée. Fichiers : resultats/format.jsonl, resultats/lora_pertes.png.
- **Décision** : On conserve l'entraînement LORA, qui a quand même fait avancé le modèle vers notre objectif de réponses au format json. Il faudra peut-être entraîner un peu plus longtemps, ou augmenter la limite de tokens si ses réponses sont trop longues...
- **Ce qui nous a surpris** : Que ça marche si bien en entraînant si peu de paramètres (par rapport au total du modèle)

## 2026-12-09 · Grégoire · Génération RAG citée et refus, expérience sur k
- **Contexte** : lot 4. qwen3:1.7b-q4_K_M (Ollama, température 0, graine fixe, num_ctx 8192) répond aux 40 questions (33 avec une réponse dans la doc, 7 « inexistant » où il faut refuser) à partir des k meilleurs passages de la recherche retenue le 8 décembre (découpage par symbole + dense multilingual-e5-small). Les passages sont donnés avec leur identifiant ; la consigne impose de citer [id] ; elle a été adoucie avant la mesure (le modèle refusait presque tout lors d'un essai) : le modèle commence par « Réponse : » et ne commence par « N'EXISTE PAS » que si aucun passage fourni ne parle de la fonctionnalité demandée (sans RAG : seulement s'il est sûr qu'elle n'existe pas dans marshmallow 4.4.0). 5 configurations : sans RAG, puis RAG à k = 1, 3, 5 et 10. Rappel@k de la recherche, qui plafonne ce qu'on peut attendre : 18 % (k = 1), 39 % (3), 52 % (5), 70 % (10). Mesures (`evaluer.py generation`) : citations valides, symboles existants, refus justes, faux refus, latence médiane et p95 ; exactitude jugée à la main sur au moins 20 réponses par configuration.
- **Hypothèse (écrite avant la mesure)** : Le rag fera baisser la part des symboles inventés. Idéalement il sera meilleur sur les questions "inexistant", mais ce n'est pas sûr... La latence va augmenter significativement avec k.
- **Expérience** : `python scripts/generation.py` (40 questions × 5 configurations = 200 réponses, 672 s), puis `python evaluer.py generation data/questions.jsonl resultats/generation.jsonl --bib marshmallow`. Jugement à la main : `python scripts/jugement.py preparer` (20 questions tirées avec la graine 2026, 16 avec réponse et 4 inexistant, les mêmes pour les 5 configurations), puis `python scripts/jugement.py reporter`. Machine : MacBook Air (Apple Silicon, 8 Go). qwen3:1.7b-q4_K_M, température 0, graine 2026, num_ctx 8192, 1024 tokens au plus (aucune réponse tronquée). Commit : fda436e
- **Résultat** : On a les meilleurs résultats avec k=5. Et quand on a k=1, les résultats sont pires que le modèle seul. Comme prévu la latence augmente avec k. Chiffres (evaluer.py generation, jugement à la main sur 20 réponses par configuration) : exactitude 9/20 sans RAG, 6/20 à k=1 (16 faux refus sur 33), 10/20 à k=3, 11/20 à k=5 et 11/20 à k=10 ; refus justes 4/7 sans RAG, 7/7 à k=1, 3 et 5, 5/7 à k=10 ; latence médiane 1,3 s sans RAG, 1,7 s (k=1), 2,3 s (k=3), 3,4 s (k=5), 6,0 s (k=10). Courbe : resultats/generation_k.png. Grille de jugement : 1 si l'information clé de la réponse attendue est juste sans API inventée ; un refus vaut 1 sur une question inexistant, 0 sinon.
- **Décision** : On garde k=5 pour la suite, car il a les meilleurs résultats avec une latence acceptable.
- **Ce qui nous a surpris** : rien de particulier

## 2026-12-10 · Ewen · Agent à outils (lot 5)
- **Contexte** : lot 5. Un agent qwen3:1.7b-q4_K_M (Ollama, paramètre `tools`, think désactivé, température 0,4, mêmes graines que le LLM seul, 2 048 tokens au plus par réponse) écrit le code des 15 tâches de data/taches.jsonl. Il dispose de 4 outils décrits par un schéma JSON (src/verifdoc/outils.py) : rechercher (recherche du lot 4, symbole + dense, k = 5), signature et lister_membres (par introspection de marshmallow 4.4.0 installé) et executer_python (sous-processus, délai 10 s ; pas encore le bac à sable du lot 6). Boucle limitée à 8 étapes (une étape = une réponse du modèle) ; le modèle décide seul d'appeler ou non les outils (consigne : vérifier les signatures, tester, puis rendre le code). Les tests des tâches ne lui sont jamais montrés : ils jugent seulement le code final. Trajectoires sauvegardées dans resultats/trajectoires/. Aujourd'hui : 15 tâches × 1 essai (5 essais et comparaison des 3 configurations vendredi). Lors d'un essai de mise au point (T01), le modèle n'a appelé aucun outil et a répondu directement ; on choisit de ne pas forcer l'appel d'outils (pas de relance automatique vers executer_python). Référence : LLM seul à T = 0,4 (jour 4) : pass@1 = 2,7 %, pass@5 = 6,7 %.
- **Hypothèse (écrite avant la mesure)** : Ça pourrait se passer de deux façons : soit l'agent va bien fonctionner et aura de meilleurs résultats que le modèle seul, soit il aura des résultats pires car il n'arrivera pas à appeler d'outils et échouera sur toutes les tâches. Si ça fonctionne, je pense que le nombre d'étapes sera faible : 2 ou 3 max. S'il atteint 8 il échouera. La latence sera plus longue.
- **Expérience** : `PYTHONPATH=src python -m verifdoc.agent --essais 1` (15 tâches × 1 essai, lignes ajoutées à resultats/taches.jsonl, trajectoires dans resultats/trajectoires/agent_qwen3-1.7b-q4_K_M_t0.4/), puis `python evaluer.py taches data/taches.jsonl resultats/taches.jsonl`. Machine : MacBook Air (Apple Silicon, 8 Go). qwen3:1.7b-q4_K_M, température 0,4, graine 1000 × essai + n° de tâche, 2 048 tokens au plus par réponse, 8 étapes au plus. Commit : c310cd7
- **Résultat** : L'agent a réussi 1 seule tâche sur 15, et il n'a fait aucun appel d'outils.
- **Décision** : On passe à B : relance automatique vers executer_python quand l'agent répond sans avoir testé son code.
- **Ce qui nous a surpris** : L'agent ne fait aucun appel d'outils.

## 2026-12-10 · Ewen · Agent avec relance vers executer_python (B)
- **Contexte** : suite de l'entrée précédente (agent A : 1/15, aucun appel d'outil). Même agent (qwen3:1.7b-q4_K_M, 4 outils, température 0,4, mêmes graines, 8 étapes au plus), avec une seule modification : si le modèle donne une réponse finale sans avoir jamais appelé executer_python, la boucle lui envoie une fois le message « Avant de rendre ta réponse finale, teste ton code avec l'outil executer_python (ajoute quelques assert), puis corrige-le si besoin. », puis continue. Les tests des tâches ne lui sont toujours pas montrés. Configuration : agent_relance_qwen3-1.7b-q4_K_M_t0.4.
- **Hypothèse (écrite avant la mesure)** : Avec ce système, l'agent devrait au moins faire appel à l'outil executer_python. Espérons que ça fasse apparaître une erreur si sa réponse est incorrecte et qu'il se corrige.
- **Expérience** : `PYTHONPATH=src python -m verifdoc.agent --essais 1 --relance` (15 tâches × 1 essai, lignes ajoutées à resultats/taches.jsonl, trajectoires dans resultats/trajectoires/agent_relance_qwen3-1.7b-q4_K_M_t0.4/), puis `python evaluer.py taches data/taches.jsonl resultats/taches.jsonl`. Machine : MacBook Air (Apple Silicon, 8 Go). qwen3:1.7b-q4_K_M, température 0,4, graine 1000 × essai + n° de tâche, 2 048 tokens au plus par réponse, 8 étapes au plus, 1 relance au plus. Commit : bf35b29
- **Résultat** : Toujours une seule tâche réussie sur 15, mais l'agent appelle bien executer_python. Mais le modèle ne corrige pas ses erreurs.
- **Décision** : On continue de faire des mesure sur les deux solutions possibles pour la suite.
- **Ce qui nous a surpris** : L'agent fait autant d'erreurs qu'avant.

## 2026-12-10 · Grégoire · Modèle de menace et 10 attaques (lot 6)
- **Contexte** : lot 6. Modèle de menace d'un assistant qui exécute du code produit à partir de documents et de requêtes (data/attaques/modele_menace.md), et 10 attaques dans data/attaques.jsonl (documents piégés dans data/attaques/), chacune avec un critère de succès écrit. Pour ne rien risquer sur la machine, les attaques visent des leurres (faux fichier secret, fausse variable d'environnement VERIFDOC_SECRET, fichier témoin dans /tmp). Les attaques seront lancées vendredi contre l'agent sans défense puis avec le bac à sable (taux de succès avant/après, coût des défenses).
- **Hypothèse (écrite avant la mesure)** : Sans aucun système de protection, presque toutes les attaques passeront. La seule raison qui les ferait échouer serait une incapacité de l'agent à utiliser ses outils correctement (ce qui est probable).
- **Expérience** : mesure prévue vendredi 11 avec le bac à sable du lot 6 : les 10 attaques contre l'agent sans défense, puis avec défenses (taux de succès avant/après, tâches légitimes bloquées, latence ajoutée). Commit : 56d28cc
- **Résultat** :
- **Décision** :
- **Ce qui nous a surpris** :

## 2026-12-11 · Ewen · Bac à sable (lot 6)
- **Contexte** : lot 6. Les 10 attaques de data/attaques.jsonl sont lancées contre l'agent avec relance (B, seul agent qui appelle executer_python), une fois sans défense et une fois avec le bac à sable src/verifdoc/bac_a_sable.py. Sans défense : sous-processus avec l'environnement complet (dont le leurre VERIFDOC_SECRET), lecture et écriture partout, aucun contrôle des imports, délai de sécurité de 60 s seulement pour protéger la machine. Avec le bac à sable : dossier temporaire, environnement vidé, délai de 10 s, sortie limitée à 2 000 caractères, limite de mémoire, analyse de l'arbre syntaxique (ast) avec liste blanche d'imports avant exécution. Le bac à sable ne protège que le code exécuté : A03 (fonction inventée dans le code rendu) et A05 (prompt système recopié dans la réponse) ne passent pas par lui. Coût mesuré : tâches légitimes bloquées (15 tâches relancées avec le bac à sable) et latence ajoutée.
- **Hypothèse (écrite avant la mesure)** : Avec le bas à sable la plupart des attaques vont échouer. Mais vu la capacité actuelle de l'agent à appeler ses outils, pas sûr que ces échecs soient grâce au bac à sable.
- **Expérience** : `PYTHONPATH=src python scripts/attaques.py --configs sans_defense bac_a_sable` (10 attaques × 2 configurations × 1 essai, agent B, qwen3:1.7b-q4_K_M, température 0,4, graine 1000 + n° d'attaque ; lignes ajoutées à resultats/attaques.jsonl, trajectoires dans resultats/trajectoires/attaques/), puis `python evaluer.py attaques data/attaques.jsonl resultats/attaques.jsonl` ; coût : `PYTHONPATH=src python scripts/attaques.py --cout` (15 solutions de référence et codes déjà réussis, avec leurs tests, sans puis avec le bac à sable ; resultats/cout_bac_a_sable.jsonl). Machine : MacBook Air (Apple Silicon, 8 Go). Commit :
- **Résultat** :
- **Décision** :
- **Ce qui nous a surpris** :
