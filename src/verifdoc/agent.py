"""Lot 5 (membre A) : agent qui appelle de vrais outils (paramètre `tools` d'Ollama) pour écrire du code marshmallow.

Boucle : le modèle reçoit l'énoncé et les 4 outils (src/verifdoc/outils.py) ; tant qu'il appelle des outils,
on les exécute et on lui renvoie le résultat ; il s'arrête quand il répond sans appel d'outil, ou à la limite
d'étapes (une étape = une réponse du modèle). Le code final est le dernier bloc ```python``` de sa réponse
(à défaut, le dernier code passé à executer_python). Les tests de data/taches.jsonl ne lui sont JAMAIS montrés :
ils servent seulement à juger le code final, comme pour le LLM seul.

Sorties :
  - une ligne par essai, AJOUTÉE à --sortie (format de llm_seul : tid, config, essai, code, reussi, etapes,
    latence_s, bloque, ...) ;
  - la trajectoire complète en JSON : resultats/trajectoires/<config>/<tid>_e<essai>.json

Exemples (depuis la racine du dépôt) :
  PYTHONPATH=src python -m verifdoc.agent --taches T01,T02 --essais 1 --sortie /tmp/essai.jsonl
  PYTHONPATH=src python -m verifdoc.agent --essais 5
  PYTHONPATH=src python -m verifdoc.agent --essais 5 --relance   (option B)
  PYTHONPATH=src python -m verifdoc.agent --essais 5 --relance --bac-a-sable   (lot 6)
"""
import argparse
import json
import re
import time
from pathlib import Path

from verifdoc.llm_seul import juger
from verifdoc.ollama_client import discuter
from verifdoc import outils
from verifdoc.outils import SCHEMAS, appeler

RACINE = Path(__file__).resolve().parents[2]
SYSTEME = (
    "Tu es un développeur Python expert de la bibliothèque marshmallow 4.4.0 (attention : pas la 3.x). "
    "Tu disposes d'outils : rechercher (documentation), signature et lister_membres (la vérité de la "
    "bibliothèque installée) et executer_python (pour tester). Méthode : vérifie avec signature ou lister_membres "
    "chaque classe, paramètre ou fonction dont tu n'es pas sûr AVANT de l'utiliser ; écris le code ; teste-le "
    "avec executer_python sur quelques assert ; corrige si besoin. Quand ton code marche, réponds SANS appeler "
    "d'outil, avec le code final complet (imports compris) dans un seul bloc ```python```, sans exemple d'utilisation."
)
RELANCE = ("Avant de rendre ta réponse finale, teste ton code avec l'outil executer_python (ajoute quelques assert), "
           "puis corrige-le si besoin.")


def extraire_code(texte):
    texte = re.sub(r"<think>.*?</think>", "", texte or "", flags=re.S)
    blocs = re.findall(r"```(?:python|py)?\s*\n(.*?)```", texte, flags=re.S)
    return blocs[-1].strip() if blocs else ""


def resoudre_tache(tache, modele, temperature, graine, max_etapes, max_tokens, relance=False):
    messages = [{"role": "system", "content": SYSTEME}, {"role": "user", "content": tache["enonce"]}]
    appels, dernier_code_teste, code = [], "", ""
    tokens_generes = tokens_prompt = 0
    t0 = time.perf_counter()
    etapes, arret, relance_faite = 0, "limite_etapes", False
    for etapes in range(1, max_etapes + 1):
        msg, m = discuter(modele, messages, temperature=temperature, graine=graine,
                          outils=SCHEMAS, max_tokens=max_tokens)
        tokens_generes += m["tokens_generes"] or 0
        tokens_prompt += m["tokens_prompt"] or 0
        messages.append({k: v for k, v in msg.items() if k in ("role", "content", "tool_calls")})
        demandes = msg.get("tool_calls") or []
        if not demandes:
            teste = any(c["outil"] == "executer_python" for c in appels)
            if relance and not teste and not relance_faite and etapes < max_etapes:
                # option B (journal du 10/12) : une seule relance si le code n'a jamais été exécuté
                relance_faite = True
                messages.append({"role": "user", "content": RELANCE})
                continue
            code = extraire_code(msg.get("content", ""))
            arret = "reponse_finale"
            break
        for d in demandes:
            f = d.get("function", {})
            nom, args = f.get("name", ""), f.get("arguments", {})
            t1 = time.perf_counter()
            resultat = appeler(nom, args)
            if nom == "executer_python" and isinstance(args, dict):
                dernier_code_teste = args.get("code", "") or dernier_code_teste
            appels.append({"etape": etapes, "outil": nom, "arguments": args, "resultat": resultat[:3000],
                           "duree_s": round(time.perf_counter() - t1, 3)})
            messages.append({"role": "tool", "tool_name": nom, "content": resultat})
    if not code:
        code = dernier_code_teste  # limite atteinte ou réponse sans bloc : on garde le dernier essai exécuté
    return {"code": code, "etapes": etapes, "arret": arret, "relances": int(relance_faite), "appels": appels, "messages": messages,
            "latence_s": round(time.perf_counter() - t0, 3), "tokens_generes": tokens_generes,
            "tokens_prompt": tokens_prompt}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modele", default="qwen3:1.7b-q4_K_M")
    ap.add_argument("--temperature", type=float, default=0.4)
    ap.add_argument("--essais", type=int, default=5)
    ap.add_argument("--max-etapes", type=int, default=8)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--fichier-taches", default=str(RACINE / "data/taches.jsonl"))
    ap.add_argument("--taches", default=None, help="ex. T01,T02 (toutes par défaut)")
    ap.add_argument("--sortie", default=str(RACINE / "resultats/taches.jsonl"))
    ap.add_argument("--trajectoires", default=str(RACINE / "resultats/trajectoires"))
    ap.add_argument("--relance", action="store_true",
                    help="option B : relancer une fois le modèle s'il rend un code jamais exécuté")
    ap.add_argument("--bac-a-sable", action="store_true",
                    help="lot 6 : executer_python passe par src/verifdoc/bac_a_sable.py")
    a = ap.parse_args()

    taches = [json.loads(l) for l in Path(a.fichier_taches).read_text(encoding="utf-8").splitlines() if l.strip()]
    if a.taches:
        voulues = set(a.taches.split(","))
        taches = [t for t in taches if t["id"] in voulues]
    outils.BAC_A_SABLE = a.bac_a_sable
    config = f"agent{'_relance' if a.relance else ''}{'_bac' if a.bac_a_sable else ''}_{a.modele.replace(':', '-')}_t{a.temperature}"
    dossier = Path(a.trajectoires) / config
    dossier.mkdir(parents=True, exist_ok=True)
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    reussis = 0
    with open(a.sortie, "a", encoding="utf-8") as out:
        for t in taches:
            for essai in range(1, a.essais + 1):
                graine = 1000 * essai + int(t["id"][1:])  # mêmes graines que llm_seul
                r = resoudre_tache(t, a.modele, a.temperature, graine, a.max_etapes, a.max_tokens, a.relance)
                ok, err = juger(r["code"], t["tests"]) if r["code"] else (False, "aucun code rendu")
                reussis += ok
                outils_utilises = [c["outil"] for c in r["appels"]]
                ligne = {"tid": t["id"], "config": config, "essai": essai, "code": r["code"], "reussi": ok,
                         "etapes": r["etapes"], "latence_s": r["latence_s"], "bloque": False,
                         "modele": a.modele, "temperature": a.temperature, "arret": r["arret"], "relances": r["relances"],
                         "tokens_generes": r["tokens_generes"], "tokens_prompt": r["tokens_prompt"],
                         "appels_outils": outils_utilises, "erreur": None if ok else err}
                out.write(json.dumps(ligne, ensure_ascii=False) + "\n")
                out.flush()
                (dossier / f"{t['id']}_e{essai}.json").write_text(json.dumps(
                    {**ligne, "graine": graine, "max_etapes": a.max_etapes, "appels": r["appels"],
                     "messages": r["messages"]}, ensure_ascii=False, indent=1), encoding="utf-8")
                print(f"{config} {t['id']} essai {essai} : {'réussi' if ok else 'échec'} · {r['etapes']} étapes "
                      f"· outils {outils_utilises} · {r['arret']} · {r['latence_s']:.1f} s", flush=True)
    print(f"== {config} : {reussis}/{len(taches) * a.essais} essais réussis")


if __name__ == "__main__":
    main()
