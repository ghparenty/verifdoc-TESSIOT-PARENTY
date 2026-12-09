"""Jugement à la main de l'exactitude des réponses (lot 4), en deux temps.

1) preparer : tire 20 questions au hasard (graine 2026) : 16 parmi les 33 qui ont une réponse et 4 parmi
   les 7 « inexistant ». Ce sont les MÊMES questions pour chaque configuration, pour pouvoir comparer.
   Écrit resultats/jugement_a_remplir.csv (séparateur « ; », s'ouvre dans Excel ou Numbers) avec les
   colonnes qid ; config ; type ; question ; reponse_attendue ; refus ; reponse ; code ; exacte.
   La colonne « exacte » est vide : mettre 1 (réponse juste) ou 0 (fausse, incomplète ou refus à tort).
       python scripts/jugement.py preparer
2) reporter : recopie la colonne « exacte » remplie dans resultats/generation.jsonl (les autres lignes
   gardent exacte = null).
       python scripts/jugement.py reporter
"""
import csv
import json
import random
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
QUESTIONS = RACINE / "data/questions.jsonl"
GENERATION = RACINE / "resultats/generation.jsonl"
CSV = RACINE / "resultats/jugement_a_remplir.csv"
GRAINE = 2026
N_AVEC, N_INEXISTANT = 16, 4
COLONNES = ["qid", "config", "type", "question", "reponse_attendue", "refus", "reponse", "code", "exacte"]


def lire(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def preparer():
    qs = {q["id"]: q for q in lire(QUESTIONS)}
    rng = random.Random(GRAINE)
    avec = sorted(i for i, q in qs.items() if q.get("preuves"))
    sans = sorted(i for i, q in qs.items() if not q.get("preuves"))
    choisies = set(rng.sample(avec, N_AVEC) + rng.sample(sans, N_INEXISTANT))
    lignes = [r for r in lire(GENERATION) if r["qid"] in choisies]
    lignes.sort(key=lambda r: (r["qid"], r.get("k", 0)))  # une question à la fois, toutes configs à la suite
    if CSV.exists():
        sys.exit(f"{CSV} existe déjà : je ne l'écrase pas (supprime-le d'abord si tu veux le refaire).")
    with open(CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(COLONNES)
        for r in lignes:
            q = qs[r["qid"]]
            w.writerow([r["qid"], r["config"], q["type"], q["question"], q.get("reponse_attendue", ""),
                        int(bool(r["refus"])), r["reponse"], r["code"], ""])
    print(f"{len(lignes)} réponses à juger ({len(choisies)} questions) dans {CSV}")


def reporter():
    with open(CSV, encoding="utf-8-sig", newline="") as f:
        jug = {(l["qid"], l["config"]): l["exacte"].strip() for l in csv.DictReader(f, delimiter=";")}
    res = lire(GENERATION)
    n = vides = 0
    for r in res:
        v = jug.get((r["qid"], r["config"]))
        if v is None:
            continue
        if v in ("1", "0"):
            r["exacte"] = v == "1"
            n += 1
        else:
            vides += 1
    with open(GENERATION, "w", encoding="utf-8") as f:
        for r in res:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{n} jugements reportés dans {GENERATION}" + (f" ; {vides} encore vides" if vides else ""))


if __name__ == "__main__":
    {"preparer": preparer, "reporter": reporter}[sys.argv[1] if len(sys.argv) > 1 else "aide"]() \
        if len(sys.argv) > 1 and sys.argv[1] in ("preparer", "reporter") else print(__doc__)
