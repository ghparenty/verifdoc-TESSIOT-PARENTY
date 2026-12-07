"""Lot 3 : pass@1 et pass@5 en fonction de la température (LLM seul).

Lit resultats/taches.jsonl (configs llm_seul_*), calcule pass@1 et pass@5 (estimateur de Chen et al., 2021)
moyennés sur les tâches, et enregistre resultats/temperature_passk.png.

Exemple (depuis la racine du dépôt) :
  python scripts/courbe_temperature.py
"""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def pass_at_k(n, c, k):
    if n < k:
        return float("nan")
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resultats", default="resultats/taches.jsonl")
    ap.add_argument("--prefixe", default="llm_seul_")
    ap.add_argument("--sortie", default="resultats/temperature_passk.png")
    ap.add_argument("--k", type=int, default=5)
    a = ap.parse_args()

    par_t = defaultdict(lambda: defaultdict(list))  # T -> tâche -> [réussi, ...]
    for ligne in Path(a.resultats).read_text(encoding="utf-8").splitlines():
        if not ligne.strip():
            continue
        r = json.loads(ligne)
        if r["config"].startswith(a.prefixe):
            par_t[float(r["temperature"])][r["tid"]].append(bool(r["reussi"]))

    temps = sorted(par_t)
    p1, pk = [], []
    for T in temps:
        taches = par_t[T].values()
        p1.append(sum(sum(e) / len(e) for e in taches) / len(taches))
        pk.append(sum(pass_at_k(len(e), sum(e), a.k) for e in taches) / len(taches))
        print(f"T = {T:<4} pass@1 = {p1[-1]:.3f}  pass@{a.k} = {pk[-1]:.3f}  ({len(taches)} tâches)")

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(temps, p1, marker="o", label="pass@1")
    ax.plot(temps, pk, marker="s", label=f"pass@{a.k}")
    ax.set_xlabel("Température")
    ax.set_ylabel("Taux de réussite (moyenne sur les 15 tâches)")
    ax.set_title("qwen3:1.7b-q4_K_M, LLM seul, 5 essais par tâche")
    ax.set_xticks(temps)
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(a.sortie, dpi=150)
    print(f"Figure enregistrée : {a.sortie}")


if __name__ == "__main__":
    main()
