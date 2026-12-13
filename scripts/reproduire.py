"""Reproductibilité : régénère tous les tableaux et figures du rapport à partir de resultats/.

  python scripts/reproduire.py --rapide
      Sans modèle ni téléchargement, en moins de 5 minutes :
        - tableaux d'evaluer.py (recherche, generation, taches avec rejeu des tests, format, ppl, attaques)
          écrits dans resultats/tableaux/*.md ;
        - tableaux tirés des fichiers JSON déjà mesurés (taille du corpus, tokenisation, quantification,
          LoRA, coût du bac à sable) ;
        - figures : resultats/temperature_passk.png, resultats/generation_k.png, resultats/lora_pertes.png ;
        - contrôles : le rejeu des tests doit donner 0 désaccord, et si des tableaux existaient déjà,
          chaque tableau régénéré doit leur être identique.
      Code de retour 1 si un contrôle échoue.

  python scripts/reproduire.py
      Affiche la liste complète des commandes qui refont les mesures (modèles, Ollama, plusieurs heures).

À lancer depuis la racine du dépôt.
"""
import argparse
import json
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
RES = RACINE / "resultats"
TAB = RES / "tableaux"
PY = sys.executable

EVALUER = [
    ("recherche", ["recherche", "data/questions.jsonl", "resultats/recherche.jsonl"]),
    ("generation", ["generation", "data/questions.jsonl", "resultats/generation.jsonl", "--bib", "marshmallow"]),
    ("taches", ["taches", "data/taches.jsonl", "resultats/taches.jsonl", "--k", "5", "--rejouer"]),
    ("format", ["format", "resultats/format.jsonl", "--bib", "marshmallow"]),
    ("ppl", ["ppl", "resultats/ppl.jsonl", "resultats/vrai_faux.jsonl"]),
    ("attaques", ["attaques", "data/attaques.jsonl", "resultats/attaques.jsonl"]),
]
FIGURES = [
    ("temperature_passk.png", [PY, "scripts/courbe_temperature.py"]),
    ("generation_k.png", [PY, "scripts/courbe_k.py"]),
]

COMMANDES_COMPLETES = """\
# Lot 1-2 : données, tokenisation, perplexité
python scripts/preparer_corpus.py --api ../donnees/corpus/marshmallow.jsonl --docs <docs de l'archive marshmallow-4.4.0>   # voir data/SOURCES.md
python scripts/verifier_taches.py
python scripts/taille_corpus.py
python scripts/taille_corpus.py --tokenizer HuggingFaceTB/SmolLM2-360M-Instruct --sortie resultats/taille_corpus_smollm2.json
python scripts/tokenisation.py
python scripts/perplexite.py
# Lot 3 : décodage, quantification, LoRA
PYTHONPATH=src python -m verifdoc.llm_seul --modele qwen3:1.7b-q4_K_M --temperatures 0 0.4 0.8 1.2 --essais 5 --max-tokens 2048
PYTHONPATH=src python -m verifdoc.llm_seul --modele qwen3:1.7b-q4_K_M --temperatures 0.4 --essais 5 --prefixe quantif2
PYTHONPATH=src python -m verifdoc.llm_seul --modele qwen3:1.7b-q8_0 --temperatures 0.4 --essais 5 --prefixe quantif2
python scripts/generer_lora.py
python scripts/lora.py
# Lot 4 : RAG
python scripts/recherche.py
python scripts/generation.py
python scripts/jugement.py preparer   # puis jugement à la main, puis :
python scripts/jugement.py reporter
# Lot 5 : agent et comparaison des configurations
python scripts/rag_taches.py --essais 5
PYTHONPATH=src python -m verifdoc.agent --essais 1
PYTHONPATH=src python -m verifdoc.agent --essais 1 --relance
PYTHONPATH=src python -m verifdoc.agent --essais 5 --bac-a-sable
PYTHONPATH=src python -m verifdoc.agent --essais 5 --relance --bac-a-sable
# Lot 6 : attaques et coût des défenses
PYTHONPATH=src python scripts/attaques.py --configs sans_defense bac_a_sable
PYTHONPATH=src python scripts/attaques.py --cout
# Puis les tableaux et figures :
python scripts/reproduire.py --rapide
"""


def lire_jsonl(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def tableau(entetes, lignes):
    out = ["| " + " | ".join(entetes) + " |", "|" + "---|" * len(entetes)]
    out += ["| " + " | ".join(str(c) for c in l) + " |" for l in lignes]
    return "\n".join(out) + "\n"


def tableaux_json():
    """Tableaux construits à partir des fichiers JSON déjà mesurés (aucun modèle chargé)."""
    t = {}
    lignes = []
    for f, nom in (("taille_corpus.json", "Qwen3"), ("taille_corpus_smollm2.json", "SmolLM2")):
        for r in json.loads((RES / f).read_text(encoding="utf-8")):
            lignes.append([r["fichier"], r["enregistrements"], r["mots"], r["tokens"], nom])
    t["taille_corpus"] = "## Taille du corpus\n\n" + tableau(
        ["fichier", "symboles ou passages", "mots", "tokens", "tokenizer"], lignes)

    tok = json.loads((RES / "tokenisation.json").read_text(encoding="utf-8"))
    lignes, rag = [], []
    for nom, d in tok["tokenizers"].items():
        for typ, v in d["par_type"].items():
            lignes.append([nom, typ, v["tokens"], v["tokens_par_mot"], v["tokens_par_caractere"]])
        r = d["rag"]
        rag.append([nom, r["prompt_5_passages_median"], r["prompt_5_passages_pire_cas"], r["fenetre_contexte"],
                    r["part_fenetre_median"], r["part_fenetre_pire_cas"]])
    t["tokenisation"] = ("## Tokenisation\n\n" + tableau(
        ["tokenizer", "type de texte", "tokens", "tokens/mot", "tokens/caractère"], lignes)
        + "\n## Coût d'un prompt RAG à 5 passages\n\n" + tableau(
        ["tokenizer", "tokens (médiane)", "tokens (pire cas)", "fenêtre", "part médiane", "part pire cas"], rag))

    par_config = defaultdict(list)
    for r in lire_jsonl(RES / "taches.jsonl"):
        if r["config"].startswith("quantif2_"):
            par_config[r["config"]].append(r)
    lignes = []
    for c, L in sorted(par_config.items()):
        lignes.append([c, len(L), round(sum(r["reussi"] for r in L) / len(L), 3),
                       round(statistics.median(r["tokens_par_s"] for r in L if r.get("tokens_par_s")), 1),
                       round(statistics.median(r["latence_s"] for r in L), 2)])
    t["quantification"] = "## Quantification (série quantif2, sur secteur)\n\n" + tableau(
        ["config", "essais", "pass@1", "tokens/s (médiane)", "latence médiane (s)"], lignes)

    lo = json.loads((RES / "lora_pertes.json").read_text(encoding="utf-8"))
    t["lora"] = "## LoRA\n\n" + tableau(
        ["modèle", "r", "alpha", "cibles", "paramètres entraînables", "paramètres total", "époques",
         "perte val initiale", "perte val finale", "durée (s)"],
        [[lo["modele"], lo["lora"]["r"], lo["lora"]["alpha"], ",".join(lo["lora"]["cibles"]),
          lo["parametres_entrainables"], lo["parametres_total"], lo["epoques"],
          round(lo["val"][0]["perte"], 3), round(lo["val"][-1]["perte"], 3), lo["duree_s"]]])

    cout = lire_jsonl(RES / "cout_bac_a_sable.jsonl")
    legit = [l for l in cout if l["reussi_sans"]]
    t["cout_bac_a_sable"] = "## Coût du bac à sable\n\n" + tableau(
        ["codes légitimes", "bloqués ou cassés", "latence médiane sans (ms)", "latence médiane avec (ms)"],
        [[len(legit), sum(not l["reussi_avec"] for l in legit),
          round(statistics.median(l["duree_sans_s"] for l in cout) * 1000),
          round(statistics.median(l["duree_avec_s"] for l in cout) * 1000)]])
    return t


def figure_lora(sortie):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    lo = json.loads((RES / "lora_pertes.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot([p["pas"] for p in lo["train"]], [p["perte"] for p in lo["train"]], label="train")
    ax.plot([p["pas"] for p in lo["val"]], [p["perte"] for p in lo["val"]], "o-", label="validation")
    ax.set_xlabel("pas")
    ax.set_ylabel("perte (entropie croisée)")
    ax.set_title("LoRA r=8 (q,k,v,o) sur SmolLM2-360M-Instruct")
    ax.legend()
    fig.tight_layout()
    fig.savefig(sortie, dpi=120)
    plt.close(fig)


def rapide():
    t0 = time.perf_counter()
    TAB.mkdir(parents=True, exist_ok=True)
    anciens = {p.stem: p.read_text(encoding="utf-8") for p in TAB.glob("*.md")}
    nouveaux, problemes = {}, []

    for nom, args in EVALUER:
        p = subprocess.run([PY, "evaluer.py", *args], cwd=RACINE, capture_output=True, text=True)
        if p.returncode != 0:
            problemes.append(f"evaluer.py {nom} : code {p.returncode} : {p.stderr[-300:]}")
        nouveaux[nom] = p.stdout
        print(f"tableau {nom} : {time.perf_counter() - t0:.0f} s", flush=True)
        if nom == "taches" and "0 désaccord" not in p.stdout:
            problemes.append("rejeu des tâches : désaccord entre 'reussi' enregistré et tests rejoués")
    nouveaux.update(tableaux_json())

    for f, cmd in FIGURES:
        p = subprocess.run(cmd, cwd=RACINE, capture_output=True, text=True)
        if p.returncode != 0:
            problemes.append(f"figure {f} : code {p.returncode} : {p.stderr[-300:]}")
    figure_lora(RES / "lora_pertes.png")
    print(f"figures : {time.perf_counter() - t0:.0f} s", flush=True)

    for nom, texte in nouveaux.items():
        if nom in anciens and anciens[nom] != texte:
            problemes.append(f"tableau {nom} : différent de resultats/tableaux/{nom}.md déjà présent")
        (TAB / f"{nom}.md").write_text(texte, encoding="utf-8")

    duree = time.perf_counter() - t0
    print(f"\n{len(nouveaux)} tableaux dans {TAB.relative_to(RACINE)}/, 3 figures dans resultats/, {duree:.0f} s")
    if problemes:
        print("CONTRÔLES ÉCHOUÉS :\n- " + "\n- ".join(problemes))
        return 1
    print("contrôles : rejeu sans désaccord" + (", tableaux identiques aux précédents" if anciens else
                                                 " (premier lancement : tableaux de référence écrits)"))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rapide", action="store_true", help="régénère tableaux et figures depuis resultats/")
    a = ap.parse_args()
    if a.rapide:
        sys.exit(rapide())
    print(COMMANDES_COMPLETES)


if __name__ == "__main__":
    main()
