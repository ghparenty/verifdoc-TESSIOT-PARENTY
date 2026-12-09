"""Lot 4 (membre B) : génération RAG citée + refus, expérience sur le nombre de passages k.

Recherche : celle retenue le 8 décembre (découpage par symbole, dense multilingual-e5-small),
reprise de scripts/recherche.py. Génération : qwen3:1.7b-q4_K_M via Ollama, T = 0, graine fixe,
num_ctx 8192, 1024 tokens au plus.

Configurations : sans_rag (question seule), rag_k1, rag_k3, rag_k5, rag_k10.
Une ligne par (question, config) dans resultats/generation.jsonl, au format de evaluer.py :
  {qid, config, reponse, code, refus, passages_fournis: [{id}], exacte: null, latence_s, ...}
« refus » = la réponse commence par N'EXISTE PAS (imposé par la consigne).
« exacte » reste null : il est rempli par le jugement à la main (scripts/jugement.py).

Usage :
  python scripts/generation.py                      (les 40 questions × 5 configs)
  python scripts/generation.py --limite 2 --sortie /tmp/essai.jsonl   (essai rapide)
Évaluation :
  python evaluer.py generation data/questions.jsonl resultats/generation.jsonl --bib marshmallow
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))
sys.path.insert(0, str(RACINE / "scripts"))
from recherche import CORPUS, ENCODEUR, decouper_symbole, lire_jsonl  # noqa: E402
from verifdoc.ollama_client import discuter  # noqa: E402

MODELE = "qwen3:1.7b-q4_K_M"
GRAINE = 2026
MARQUE_REFUS = "N'EXISTE PAS"

SYSTEME_RAG = (
    "Tu es un assistant de documentation pour la bibliothèque Python marshmallow 4.4.0. "
    "Réponds en français à la question en t'appuyant UNIQUEMENT sur les passages de documentation fournis "
    "(ils peuvent être en anglais). Chaque passage commence par son identifiant entre crochets, par exemple "
    "[marshmallow.Schema.load#s0]. Commence ta réponse par « Réponse : », puis réponds en citant entre crochets "
    "l'identifiant exact de chaque passage utilisé. Si un passage parle de ce qui est demandé, même partiellement, "
    "réponds avec ce qu'il dit. Si un exemple de code aide, donne-le dans un seul bloc ```python```. "
    f"Exception : si AUCUN passage ne parle de la fonctionnalité demandée, commence plutôt par « {MARQUE_REFUS} » "
    "et explique en une phrase, sans rien inventer."
)
SYSTEME_SANS_RAG = (
    "Tu es un assistant de documentation pour la bibliothèque Python marshmallow 4.4.0. "
    "Commence ta réponse par « Réponse : », puis réponds en français à la question. "
    "Si un exemple de code aide, donne-le dans un seul bloc ```python```. "
    f"Exception : seulement si tu es sûr que la fonctionnalité demandée n'existe pas dans marshmallow 4.4.0, "
    f"commence plutôt par « {MARQUE_REFUS} » et explique en une phrase, sans rien inventer."
)


def extraire_code(texte):
    blocs = re.findall(r"```(?:python|py)?\s*\n(.*?)```", texte, flags=re.S)
    return max(blocs, key=len).strip() if blocs else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default=str(RACINE / "data/questions.jsonl"))
    ap.add_argument("--sortie", default=str(RACINE / "resultats/generation.jsonl"))
    ap.add_argument("--ks", type=int, nargs="+", default=[0, 1, 3, 5, 10], help="0 = sans RAG")
    ap.add_argument("--limite", type=int, default=None, help="n premières questions (essai)")
    ap.add_argument("--ids", nargs="+", default=None, help="seulement ces questions (essai)")
    ap.add_argument("--max-tokens", type=int, default=1024)
    a = ap.parse_args()

    questions = [q for q in lire_jsonl(a.questions) if a.ids is None or q["id"] in a.ids][:a.limite]
    passages = decouper_symbole([d for c in CORPUS for d in lire_jsonl(c)], 300)
    encodeur = SentenceTransformer(ENCODEUR)
    emb_p = encodeur.encode(["passage: " + p["texte"] for p in passages], normalize_embeddings=True, batch_size=32)
    kmax = max(a.ks)
    classement = {}
    for q in questions:
        emb_q = encodeur.encode(["query: " + q["question"]], normalize_embeddings=True)[0]
        classement[q["id"]] = [passages[int(i)] for i in np.argsort(-(emb_p @ emb_q))[:kmax]]
    del encodeur

    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(a.sortie, "w", encoding="utf-8") as f:
        for k in a.ks:
            config = "sans_rag" if k == 0 else f"rag_k{k}"
            for q in questions:
                fournis = classement[q["id"]][:k]
                if k == 0:
                    messages = [{"role": "system", "content": SYSTEME_SANS_RAG},
                                {"role": "user", "content": q["question"]}]
                else:
                    sources = "\n\n".join(f"[{p['id']}] {p['texte']}" for p in fournis)
                    messages = [{"role": "system", "content": SYSTEME_RAG},
                                {"role": "user", "content": f"Passages :\n{sources}\n\nQuestion : {q['question']}"}]
                msg, m = discuter(MODELE, messages, temperature=0.0, graine=GRAINE, num_ctx=8192,
                                  max_tokens=a.max_tokens)
                texte = re.sub(r"<think>.*?</think>", "", msg.get("content", ""), flags=re.S).strip()
                code = extraire_code(texte)
                reponse = re.sub(r"```(?:python|py)?\s*\n.*?```", "", texte, flags=re.S).strip()
                refus = texte.lstrip(" «\"*").upper().startswith(MARQUE_REFUS)
                f.write(json.dumps({
                    "qid": q["id"], "config": config, "k": k, "reponse": reponse, "code": code, "refus": refus,
                    "passages_fournis": [{"id": p["id"]} for p in fournis], "exacte": None,
                    "latence_s": m["latence_s"], "tokens_prompt": m["tokens_prompt"],
                    "tokens_generes": m["tokens_generes"], "arret": m["arret"], "modele": MODELE,
                }, ensure_ascii=False) + "\n")
                f.flush()
                n += 1
                print(f"{config} {q['id']} : {'REFUS' if refus else 'réponse'} · {m['latence_s']:.1f} s "
                      f"· {m['tokens_prompt']} tokens de prompt", flush=True)
    print(f"{n} lignes écrites dans {a.sortie}")


if __name__ == "__main__":
    t0 = time.perf_counter()
    main()
    print(f"durée totale : {time.perf_counter() - t0:.0f} s")
