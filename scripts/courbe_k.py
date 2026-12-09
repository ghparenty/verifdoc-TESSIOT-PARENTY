"""Lot 4 : courbe de l'expérience sur k (nombre de passages fournis au modèle).

Lit data/questions.jsonl et resultats/generation.jsonl (avec le jugement humain reporté) et trace,
pour k = 1, 3, 5, 10 : exactitude humaine, refus justes, faux refus (axe de gauche) et latence médiane
(axe de droite). La configuration sans RAG est tracée en lignes horizontales pointillées, pour référence.
Sortie : resultats/generation_k.png
    python scripts/courbe_k.py
"""
import json
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent


def lire(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def mesures(lignes, qs):
    jugees = [r["exacte"] for r in lignes if r.get("exacte") is not None]
    inex = [r["refus"] for r in lignes if not qs[r["qid"]].get("preuves")]
    avec = [r["refus"] for r in lignes if qs[r["qid"]].get("preuves")]
    return {"exactitude": sum(jugees) / len(jugees), "refus justes": sum(inex) / len(inex),
            "faux refus": sum(avec) / len(avec), "latence": statistics.median(r["latence_s"] for r in lignes)}


def main():
    qs = {q["id"]: q for q in lire(RACINE / "data/questions.jsonl")}
    res = lire(RACINE / "resultats/generation.jsonl")
    ks = [1, 3, 5, 10]
    m = {k: mesures([r for r in res if r["config"] == f"rag_k{k}"], qs) for k in ks}
    ref = mesures([r for r in res if r["config"] == "sans_rag"], qs)

    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    couleurs = {"exactitude": "tab:blue", "refus justes": "tab:green", "faux refus": "tab:red"}
    noms = {"exactitude": "exactitude (jugée à la main, 20 réponses)",
            "refus justes": "refus justes (7 questions inexistant)",
            "faux refus": "faux refus (33 questions avec réponse)"}
    for cle, c in couleurs.items():
        ax.plot(ks, [m[k][cle] for k in ks], "o-", color=c, label=noms[cle])
        ax.axhline(ref[cle], color=c, ls=":", lw=1)
    ax.set_xlabel("k (nombre de passages fournis)")
    ax.set_ylabel("taux")
    ax.set_xticks(ks)
    ax.set_ylim(-0.02, 1.05)
    ax2 = ax.twinx()
    ax2.plot(ks, [m[k]["latence"] for k in ks], "s--", color="tab:gray", label="latence médiane (s)")
    ax2.axhline(ref["latence"], color="tab:gray", ls=":", lw=1)
    ax2.set_ylabel("latence médiane (s)")
    ax2.set_ylim(0, max(m[k]["latence"] for k in ks) * 1.15)
    l1, n1 = ax.get_legend_handles_labels()
    l2, n2 = ax2.get_legend_handles_labels()
    ax.legend(l1 + l2, n1 + n2, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False)
    ax.set_title("Génération RAG (qwen3:1.7b) selon k · pointillés : sans RAG")
    fig.tight_layout()
    sortie = RACINE / "resultats/generation_k.png"
    fig.savefig(sortie, dpi=130)
    for k in ks:
        print(f"k={k:<2} " + " · ".join(f"{c} {v:.3f}" for c, v in m[k].items()))
    print("sans RAG " + " · ".join(f"{c} {v:.3f}" for c, v in ref.items()))
    print(f"écrit : {sortie}")


if __name__ == "__main__":
    main()
