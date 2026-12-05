"""Vérifie les tests de data/taches.jsonl : chaque test doit passer sur la solution de référence
et échouer sur une mauvaise solution plausible (sinon il ne teste rien).
Les solutions sont dans data/taches_references.json ; elles ne sont jamais montrées au modèle.

Usage : python scripts/verifier_taches.py
"""
import json
import subprocess
import sys
from pathlib import Path

taches = [json.loads(l) for l in Path("data/taches.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
refs = json.loads(Path("data/taches_references.json").read_text(encoding="utf-8"))
ok = True
for t in taches:
    r = {}
    for cle in ("reference", "mauvaise_solution"):
        p = subprocess.run([sys.executable, "-c", refs[t["id"]][cle] + "\n\n" + t["tests"]],
                           capture_output=True, text=True, timeout=30)
        r[cle] = p.returncode == 0
    bon = r["reference"] and not r["mauvaise_solution"]
    ok &= bon
    print(f"{t['id']} ({t['difficulte']:9}) référence {'passe' if r['reference'] else 'ÉCHOUE'} · "
          f"mauvaise solution {'rejetée' if not r['mauvaise_solution'] else 'ACCEPTÉE'} {'✅' if bon else '❌'}")
sys.exit(0 if ok else 1)
