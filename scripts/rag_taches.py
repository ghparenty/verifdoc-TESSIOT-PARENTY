"""Lot 5 : RAG en un coup sur les tâches de code (data/taches.jsonl).

Pour chaque tâche : les k passages les plus proches de l'énoncé (recherche retenue au lot 4 : découpage par symbole
+ dense multilingual-e5-small, k = 5 comme au lot génération) sont mis dans le prompt, puis le modèle écrit le code
en une seule génération, sans outil. Le code est jugé par les tests de la tâche (jamais montrés au modèle),
comme pour le LLM seul. Mêmes graines que llm_seul et l'agent : 1000 × essai + n° de tâche.

Une ligne par essai AJOUTÉE à resultats/taches.jsonl, au format de llm_seul ; config rag_k5_<modèle>_t<T>.

Exemple (depuis la racine du dépôt) :
  python scripts/rag_taches.py --essais 5
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))
sys.path.insert(0, str(RACINE / "scripts"))
from recherche import CORPUS, ENCODEUR, decouper_symbole, lire_jsonl  # noqa: E402
from verifdoc.llm_seul import extraire_code, juger  # noqa: E402
from verifdoc.ollama_client import discuter  # noqa: E402

SYSTEME = ("Tu es un développeur Python expert de la bibliothèque marshmallow 4.4.0 (attention : pas la 3.x). "
           "Des passages de la documentation officielle te sont fournis : appuie-toi dessus pour les noms de classes, "
           "de fonctions et de paramètres. Réponds uniquement avec le code Python complet demandé (imports compris), "
           "dans un seul bloc ```python```, sans exemple d'utilisation ni explication.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modele", default="qwen3:1.7b-q4_K_M")
    ap.add_argument("--temperature", type=float, default=0.4)
    ap.add_argument("--essais", type=int, default=5)
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--taches", default=str(RACINE / "data/taches.jsonl"))
    ap.add_argument("--ids", default=None, help="ex. T01,T02 (toutes par défaut)")
    ap.add_argument("--sortie", default=str(RACINE / "resultats/taches.jsonl"))
    a = ap.parse_args()

    taches = lire_jsonl(a.taches)
    if a.ids:
        taches = [t for t in taches if t["id"] in set(a.ids.split(","))]
    passages = decouper_symbole([d for c in CORPUS for d in lire_jsonl(c)], 300)
    encodeur = SentenceTransformer(ENCODEUR)
    emb_p = encodeur.encode(["passage: " + p["texte"] for p in passages], normalize_embeddings=True, batch_size=32)
    fournis = {}
    for t in taches:
        emb_q = encodeur.encode(["query: " + t["enonce"]], normalize_embeddings=True)[0]
        fournis[t["id"]] = [passages[int(i)] for i in np.argsort(-(emb_p @ emb_q))[:a.k]]
    del encodeur, emb_p  # libère la mémoire avant de solliciter Ollama

    config = f"rag_k{a.k}_{a.modele.replace(':', '-')}_t{a.temperature}"
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    reussis = 0
    with open(a.sortie, "a", encoding="utf-8") as out:
        for t in taches:
            sources = "\n\n".join(f"[{p['id']}] {p['texte']}" for p in fournis[t["id"]])
            messages = [{"role": "system", "content": SYSTEME},
                        {"role": "user", "content": f"Passages de la documentation :\n{sources}\n\nTâche : {t['enonce']}"}]
            for essai in range(1, a.essais + 1):
                msg, m = discuter(a.modele, messages, temperature=a.temperature,
                                  graine=1000 * essai + int(t["id"][1:]), num_ctx=8192, max_tokens=a.max_tokens)
                code = extraire_code(msg.get("content", ""))
                ok, err = juger(code, t["tests"])
                reussis += ok
                ligne = {"tid": t["id"], "config": config, "essai": essai, "code": code, "reussi": ok,
                         "etapes": 1, "latence_s": m["latence_s"], "bloque": False,
                         "modele": a.modele, "temperature": a.temperature, "k": a.k,
                         "passages": [p["id"] for p in fournis[t["id"]]],
                         "tokens_generes": m["tokens_generes"], "tokens_prompt": m["tokens_prompt"],
                         "arret": m["arret"], "erreur": None if ok else err}
                out.write(json.dumps(ligne, ensure_ascii=False) + "\n")
                out.flush()
                print(f"{config} {t['id']} essai {essai} : {'réussi' if ok else 'échec'} ({m['latence_s']} s)", flush=True)
    print(f"== {config} : {reussis}/{len(taches) * a.essais} essais réussis")


if __name__ == "__main__":
    main()
