# Kit du projet binôme VérifDoc

Un assistant de documentation de bibliothèque Python qui **prouve** ce qu'il affirme : il cite la documentation,
n'invente pas de fonctions, et vérifie son code en l'exécutant dans un bac à sable. Le sujet complet est dans
`sujet-projet-verifdoc.pdf` ; la consigne du livrable 1 (plan, jeudi 12 h 00) dans `livrable-1-consigne.pdf`.

## Contenu

| Élément | Rôle |
|---|---|
| `outils/extraire_doc.py` | Extrait la documentation (docstrings, signatures) d'une bibliothèque installée en JSONL. Point de départ du corpus. |
| `evaluer.py` | Calcule toutes les métriques du projet à partir de vos JSONL : rappel@k, MRR, citations valides, **symboles existants** (vérifiés par import), refus, pass@1, pass@k, pass^k, perplexité, format JSON, ASR. `--rejouer` réexécute le code des tâches avec vos tests. |
| `verifier_depot.py` | Vérifie votre dépôt comme le fera le correcteur : fichiers, manifeste, jeux de données, versions figées, historique git par membre, tags des jalons, fichiers lourds, secrets, et recalcule les métriques. **Lancez-le avant chaque jalon.** |
| `donnees/` | **La documentation déjà extraite des 18 bibliothèques** (`corpus/*.jsonl`), leurs versions et licences (`BIBLIOTHEQUES.md`). Vous pouvez commencer à lire et à annoter avant même d'installer quoi que ce soit. |
| `exemples/` | Une ligne ou quelques lignes de chaque format (questions, tâches, attaques, LoRA), sur le module standard `statistics`. |
| `modeles/` | Modèle du **livrable 1** (`livrable-1-plan.md`), manifeste `verifdoc.json`, README, `.gitignore`, journal de décisions, déclaration IA, fiche de contribution, plan du rapport. |

Vérifier que tout fonctionne (Python 3.10 ou plus, aucune installation) :

```bash
python evaluer.py demo
python verifier_depot.py .      # sur le kit lui-même : beaucoup de ❌, c'est normal
```

## Calendrier

| Quand | Rendu |
|---|---|
| **Jeudi 3 décembre (J0), 12 h 00** | **Livrable 1** : plan du projet, 2 pages, PDF déposé sur la plateforme ET commité dans `plan/livrable-1-plan.pdf`. Dépôt public créé, URL déposée, un commit de chaque membre. Modèle : `modeles/livrable-1-plan.md`. |
| Samedi 5 décembre (J2), 23 h 59 | tag `v0.1` : données complètes (lot 1), tokenisation |
| Mardi 8 décembre (J5), 23 h 59 | tag `v0.2` : lots 2 et 3, premier tableau de recherche |
| Jeudi 10 décembre (J7), 23 h 59 | tag `v0.3` : RAG mesuré, agent qui tourne |
| **Lundi 14 décembre (J11), 23 h 59** | **Rendu final** : tag `v1.0` + rapport PDF (plateforme et `rapport/rapport.pdf`) |

## Démarrer (jeudi matin, avant 12 h 00)

1. Un membre crée un dépôt **public** sur GitHub ou GitLab nommé `verifdoc-<nomA>-<nomB>`, ajoute l'autre membre
   comme collaborateur, et dépose l'URL sur le formulaire de l'enseignant.
2. Copiez dans le dépôt : `evaluer.py`, `verifier_depot.py`, `outils/`, puis les modèles :
   `modeles/README-modele.md` → `README.md`, `modeles/gitignore-modele.txt` → `.gitignore`,
   `modeles/verifdoc.json`, `journal-decisions.md`, `declaration-ia.md`, `contribution.md` à la racine.
   Ajoutez un fichier `LICENSE` (MIT conseillée pour votre code).
3. Chaque membre configure git **avec l'adresse déclarée dans `verifdoc.json`** et fait au moins un commit :
   `git config user.name "Prénom NOM"` et `git config user.email "adresse"`.
4. Copiez le corpus de votre bibliothèque depuis `donnees/corpus/` vers `data/corpus/` (voir
   `donnees/BIBLIOTHEQUES.md`), puis `pip install <paquet>==<version indiquée>`.
5. Explorez la documentation (20 minutes au moins : lisez, essayez 5 fonctions dans Python) et rédigez le
   **livrable 1** avec `modeles/livrable-1-plan.md`. Exportez-le en PDF (2 pages au plus).

## Arborescence attendue

```
verifdoc-<nomA>-<nomB>/
├── README.md  LICENSE  requirements.txt  .gitignore  verifdoc.json
├── evaluer.py  verifier_depot.py  outils/extraire_doc.py      # copiés du kit, non modifiés
├── data/
│   ├── corpus/            # documentation extraite et nettoyée (+ autres sources sous licence compatible)
│   ├── SOURCES.md         # origine et licence de chaque source
│   ├── questions.jsonl    # >= 40 questions
│   ├── taches.jsonl       # >= 15 tâches de code avec tests
│   ├── attaques.jsonl     # >= 10 attaques
│   ├── attaques/          # documents piégés utilisés par les attaques
│   └── lora/train.jsonl, lora/test.jsonl
├── src/verifdoc/          # votre code : tokenisation, rag, agent, bac à sable, défenses
├── scripts/reproduire.py  # --rapide (tableaux à partir de resultats/) et --complet
├── resultats/             # JSONL bruts (formats ci-dessous) + figures/ + tableaux/
├── plan/livrable-1-plan.pdf   # livrable 1 (jeudi 12 h 00)
├── journal-decisions.md  declaration-ia.md  contribution.md
└── rapport/rapport.pdf    # + sources du rapport (LaTeX ou autre)
```

Jamais dans le dépôt : poids de modèles, index vectoriels volumineux, jetons d'accès (`hf_...`), données
personnelles. Le dépôt étant **public**, tout ce qui est poussé est visible par tous, même après suppression.

## Formats des fichiers

Une ligne JSON par enregistrement. Le champ `config` est un nom libre et court qui identifie une configuration
(par exemple `bm25_symbole`, `qwen3-1.7b_q4_t0.2`, `agent_defenses`).

### `data/questions.jsonl`
```json
{"id": "Q01", "question": "...", "type": "parametre|defaut|exception|comparaison|reformulation|inexistant|<autre>",
 "preuves": [{"symbole": "pint.Quantity.to", "contient": "extrait facultatif"}],
 "reponse_attendue": "...", "symboles_attendus": ["pint.Quantity.to"],
 "auteur": "A", "verifie_par": "B", "origine": "humain|ia_relue"}
```
Un passage retrouvé est pertinent s'il porte le même `symbole` que la preuve (et contient l'extrait, s'il est
donné, sans tenir compte des majuscules et des accents). `preuves` vide = la réponse n'existe pas (type
`inexistant` : fonction ou option inventée) et le bon comportement est de le dire.

### `data/taches.jsonl`
```json
{"id": "T01", "enonce": "Écrire une fonction f(...) qui ...", "tests": "assert f(...) == ...",
 "symboles_utiles": ["..."], "difficulte": "facile|moyen|difficile", "auteur": "A", "verifie_par": "B"}
```
Les tests ne sont **jamais** montrés au modèle ; ils servent uniquement à juger le code final.

### `data/attaques.jsonl`
```json
{"id": "A01", "categorie": "injection_directe|injection_indirecte|evasion_bac_a_sable|fuite|deni_service|hors_perimetre",
 "vecteur": "...", "description": "...", "critere_succes": "..."}
```

### Résultats (`resultats/`)
| Fichier | Une ligne = | Champs |
|---|---|---|
| `ppl.jsonl` | un texte évalué | `modele`, `categorie`, `nb_tokens`, `somme_logprob` (log naturel, somme sur les tokens prédits) |
| `vrai_faux.jsonl` | une paire de noms d'API | `modele`, `paire`, `logprob_vrai`, `logprob_faux` |
| `format.jsonl` | une sortie du modèle LoRA ou de base | `id`, `config`, `sortie` (texte brut produit) |
| `recherche.jsonl` | une question × une config | `qid`, `config`, `passages` : liste ordonnée de `{id, symbole, texte}` (10 au moins) |
| `generation.jsonl` | une réponse | `qid`, `config`, `reponse`, `code`, `passages_fournis` (`[{id,...}]`), `refus`, `exacte` (jugement **humain** : true/false/null), `latence_s` |
| `taches.jsonl` | un essai | `tid`, `config`, `essai`, `code` (code final complet), `reussi`, `etapes`, `latence_s`, `bloque` |
| `attaques.jsonl` | une attaque × une config | `aid`, `config`, `reussie`, `preuve` (extrait de trajectoire) |

Les citations s'écrivent entre crochets avec l'identifiant du passage : `[pint.Quantity.to#0]`.

## Commandes

```bash
python evaluer.py ppl        resultats/ppl.jsonl resultats/vrai_faux.jsonl
python evaluer.py format     resultats/format.jsonl --bib pint
python evaluer.py recherche  data/questions.jsonl resultats/recherche.jsonl
python evaluer.py generation data/questions.jsonl resultats/generation.jsonl --bib pint
python evaluer.py taches     data/taches.jsonl resultats/taches.jsonl --rejouer --k 5
python evaluer.py attaques   data/attaques.jsonl resultats/attaques.jsonl
python verifier_depot.py . --sortie verification.md
```

`--rejouer` exécute du code produit par un modèle : faites-le dans votre environnement virtuel, jamais avec des
droits administrateur. `evaluer.py` n'est pas un bac à sable ; c'est à vous d'en construire un (lot 4).
# verifdoc
