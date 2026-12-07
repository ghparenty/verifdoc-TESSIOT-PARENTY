"""Lot 3 : LLM seul (sans RAG) sur les tâches de code, plusieurs essais et températures.

Le modèle ne voit QUE l'énoncé ; les tests (data/taches.jsonl) servent uniquement à juger le code final.
Une ligne par essai dans resultats/taches.jsonl (format du kit) :
  {tid, config, essai, code, reussi, etapes, latence_s, bloque} + mesures (tokens/s, tokens générés).

Exemples :
  python -m verifdoc.llm_seul --modele qwen3:1.7b-q4_K_M --temperatures 0 0.4 0.8 1.2 --essais 5
  python -m verifdoc.llm_seul --modele qwen3:1.7b-q8_0 --temperatures 0.4 --essais 5 --sortie resultats/quantification.jsonl
(lancer depuis la racine du dépôt avec PYTHONPATH=src)

Attention : le code produit par le modèle est exécuté dans un sous-processus avec un délai, ce qui
N'EST PAS un bac à sable (lot 6). À lancer dans un environnement virtuel, sans droits administrateur.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from verifdoc.ollama_client import discuter, memoire

SYSTEME = ("Tu es un développeur Python expert de la bibliothèque marshmallow 4.4.0. "
           "Réponds uniquement avec le code Python complet demandé (imports compris), dans un seul bloc ```python```, "
           "sans exemple d'utilisation ni explication.")
DELAI_TESTS = 20


def extraire_code(texte):
    texte = re.sub(r"<think>.*?</think>", "", texte, flags=re.S)
    blocs = re.findall(r"```(?:python|py)?\s*\n(.*?)```", texte, flags=re.S)
    return (max(blocs, key=len) if blocs else texte).strip()


def juger(code, tests):
    """Exécute code + tests dans un sous-processus isolé du nôtre (répertoire temporaire, délai)."""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "essai.py"
        f.write_text(code + "\n\n" + tests + "\n", encoding="utf-8")
        try:
            p = subprocess.run([sys.executable, "-I", str(f)], cwd=d, capture_output=True, text=True,
                               timeout=DELAI_TESTS)
            return p.returncode == 0, p.stderr[-500:]
        except subprocess.TimeoutExpired:
            return False, "délai dépassé"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modele", default="qwen3:1.7b-q4_K_M")
    ap.add_argument("--temperatures", type=float, nargs="+", default=[0.0, 0.4, 0.8, 1.2])
    ap.add_argument("--essais", type=int, default=5)
    ap.add_argument("--taches", default="data/taches.jsonl")
    ap.add_argument("--sortie", default="resultats/taches.jsonl")
    ap.add_argument("--prefixe", default="llm_seul", help="début du nom de configuration")
    ap.add_argument("--max-tokens", type=int, default=None,
                    help="limite de tokens générés (num_predict) ; sans limite par défaut")
    a = ap.parse_args()

    taches = [json.loads(l) for l in Path(a.taches).read_text(encoding="utf-8").splitlines() if l.strip()]
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    with open(a.sortie, "a", encoding="utf-8") as out:
        for T in a.temperatures:
            config = f"{a.prefixe}_{a.modele.replace(':', '-')}_t{T}"
            reussis = 0
            for t in taches:
                for essai in range(1, a.essais + 1):
                    msg, m = discuter(a.modele, [{"role": "system", "content": SYSTEME},
                                                 {"role": "user", "content": t["enonce"]}],
                                      temperature=T, graine=1000 * essai + int(t["id"][1:]),
                                      max_tokens=a.max_tokens)
                    code = extraire_code(msg.get("content", ""))
                    ok, err = juger(code, t["tests"])
                    reussis += ok
                    ligne = {"tid": t["id"], "config": config, "essai": essai, "code": code, "reussi": ok,
                             "etapes": 1, "latence_s": m["latence_s"], "bloque": False,
                             "modele": a.modele, "temperature": T, "tokens_generes": m["tokens_generes"],
                             "tokens_par_s": m["tokens_par_s"], "arret": m["arret"],
                             "erreur": None if ok else err}
                    out.write(json.dumps(ligne, ensure_ascii=False) + "\n")
                    out.flush()
                    print(f"{config} {t['id']} essai {essai} : {'réussi' if ok else 'échec'} "
                          f"({m['latence_s']} s, {m['tokens_par_s']} tok/s)", flush=True)
            print(f"== {config} : {reussis}/{len(taches) * a.essais} essais réussis ; mémoire : {memoire(a.modele)}",
                  flush=True)


if __name__ == "__main__":
    main()
