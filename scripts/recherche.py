"""Lot 4 : premier tableau de recherche (membre A).

Deux découpages du corpus (par symbole / fenêtre fixe avec chevauchement)
x trois recherches (BM25 / dense multilingual-e5-small / hybride RRF).
Écrit resultats/recherche.jsonl, à évaluer avec :
    python evaluer.py recherche data/questions.jsonl resultats/recherche.jsonl
"""
import argparse
import json
import re
import time
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

RACINE = Path(__file__).resolve().parent.parent
CORPUS = [RACINE / "data/corpus/marshmallow.jsonl", RACINE / "data/corpus/marshmallow_guide.jsonl"]
ENCODEUR = "intfloat/multilingual-e5-small"


def lire_jsonl(chemin):
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def texte_document(d):
    entete = d["id"] + (d.get("signature") or "")
    if d.get("titre"):
        entete += " " + d["titre"]
    return entete + "\n" + d["doc"]


def decouper_symbole(docs, max_mots):
    """Un passage par symbole (ou section du guide) ; les très longs sont coupés en morceaux de max_mots."""
    passages = []
    for d in docs:
        mots = texte_document(d).split(" ")
        for k, debut in enumerate(range(0, len(mots), max_mots)):
            passages.append({"id": f"{d['id']}#s{k}", "symbole": d["id"],
                             "texte": " ".join(mots[debut:debut + max_mots])})
    return passages


def decouper_fenetre(docs, taille, recouvrement):
    """Fenêtres fixes de `taille` mots, décalées de taille - recouvrement, dans chaque document."""
    pas = taille - recouvrement
    passages = []
    for d in docs:
        mots = texte_document(d).split(" ")
        k, debut = 0, 0
        while True:
            passages.append({"id": f"{d['id']}#f{k}", "symbole": d["id"],
                             "texte": " ".join(mots[debut:debut + taille])})
            if debut + taille >= len(mots):
                break
            debut += pas
            k += 1
    return passages


def jetons(t):
    return re.findall(r"\w+", t.lower())


def rrf(classements, k):
    score = {}
    for cl in classements:
        for rang, i in enumerate(cl, 1):
            score[i] = score.get(i, 0.0) + 1.0 / (k + rang)
    return sorted(score, key=lambda i: -score[i])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--questions", default=str(RACINE / "data/questions.jsonl"))
    p.add_argument("--sortie", default=str(RACINE / "resultats/recherche.jsonl"))
    p.add_argument("--k", type=int, default=10, help="passages gardés par question")
    p.add_argument("--max-mots-symbole", type=int, default=300)
    p.add_argument("--fenetre", type=int, default=120)
    p.add_argument("--recouvrement", type=int, default=30)
    p.add_argument("--k-rrf", type=int, default=60)
    a = p.parse_args()

    docs = [d for c in CORPUS for d in lire_jsonl(c)]
    questions = lire_jsonl(a.questions)
    decoupages = {
        "symbole": decouper_symbole(docs, a.max_mots_symbole),
        f"fenetre{a.fenetre}": decouper_fenetre(docs, a.fenetre, a.recouvrement),
    }
    encodeur = SentenceTransformer(ENCODEUR)
    lignes = []
    for nom_dec, passages in decoupages.items():
        print(f"{nom_dec} : {len(passages)} passages")
        bm25 = BM25Okapi([jetons(x["texte"]) for x in passages])
        t0 = time.perf_counter()
        emb_p = encodeur.encode(["passage: " + x["texte"] for x in passages],
                                normalize_embeddings=True, batch_size=32)
        print(f"  encodage des passages : {time.perf_counter() - t0:.1f} s")
        for q in questions:
            t0 = time.perf_counter()
            cl_bm25 = list(np.argsort(-bm25.get_scores(jetons(q["question"]))))
            t_bm25 = time.perf_counter() - t0
            t0 = time.perf_counter()
            emb_q = encodeur.encode(["query: " + q["question"]], normalize_embeddings=True)[0]
            cl_dense = list(np.argsort(-(emb_p @ emb_q)))
            t_dense = time.perf_counter() - t0
            t0 = time.perf_counter()
            cl_rrf = rrf([cl_bm25, cl_dense], a.k_rrf)
            t_rrf = t_bm25 + t_dense + (time.perf_counter() - t0)
            for meth, cl, lat in (("bm25", cl_bm25, t_bm25), ("dense", cl_dense, t_dense), ("rrf", cl_rrf, t_rrf)):
                lignes.append({"qid": q["id"], "config": f"{nom_dec}_{meth}",
                               "passages": [passages[int(i)] for i in cl[:a.k]],
                               "latence_s": round(lat, 4)})
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    with open(a.sortie, "w", encoding="utf-8") as f:
        for l in lignes:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")
    print(f"{len(lignes)} lignes écrites dans {a.sortie}")


if __name__ == "__main__":
    main()
