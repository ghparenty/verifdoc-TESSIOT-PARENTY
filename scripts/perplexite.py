"""Lot 2 : perplexité d'un petit modèle causal par type de texte, et test « vrai ou inventé ? ».

Sorties (formats du kit, lues par `python evaluer.py ppl resultats/ppl.jsonl resultats/vrai_faux.jsonl`) :
  - resultats/ppl.jsonl : une ligne par fenêtre de texte {modele, categorie, nb_tokens, somme_logprob} ;
  - resultats/vrai_faux.jsonl : une ligne par paire {modele, paire, logprob_vrai, logprob_faux, ...}.

Catégories (5 000 tokens au moins chacune, vérifié à l'exécution) :
  - doc_anglais : docstrings de data/corpus/marshmallow.jsonl ;
  - code_python : blocs de code du guide (data/corpus/marshmallow_guide.jsonl) et solutions de référence
    des tâches (data/taches_references.json) ;
  - texte_francais : questions et réponses attendues (data/questions.jsonl) et texte du sujet et de la consigne
    du kit (PDF du dossier parent, lus à l'exécution, non copiés dans le dépôt).

Usage : python scripts/perplexite.py [--modele HuggingFaceTB/SmolLM2-135M] [--kit ..]
Requiert : torch, transformers, pypdf. Graine fixée, calcul déterministe (pas d'échantillonnage).
"""
import argparse
import json
import math
import re
from pathlib import Path

FENETRE = 512          # tokens par fenêtre évaluée
MIN_TOKENS = 5000      # exigence du sujet par catégorie

# Paires (contexte, vrai nom, nom inventé, espace de noms) ; existence vérifiée par import dans marshmallow 4.4.0.
F="from marshmallow import Schema, fields\n\nclass UtilisateurSchema(Schema):\n    champ = fields."
S="from marshmallow import Schema, fields\n\nclass UtilisateurSchema(Schema):\n    nom = fields.String()\n\nschema = UtilisateurSchema()\nresultat = schema."
V="from marshmallow import Schema, fields, validate\n\nclass UtilisateurSchema(Schema):\n    age = fields.Integer(validate=validate."
D="from marshmallow import Schema, fields, post_load, pre_load, validates_schema\n\nclass UtilisateurSchema(Schema):\n    nom = fields.String()\n\n    @"
P=[(F,"Email","Phone","fields"),(F,"Url","Link","fields"),(F,"DateTime","Datetime","fields"),(F,"Decimal","Money","fields"),
(F,"UUID","GUID","fields"),(F,"Nested","Embedded","fields"),(F,"Pluck","Extract","fields"),(F,"List","Array","fields"),
(F,"Tuple","Pair","fields"),(F,"TimeDelta","Duration","fields"),(F,"Enum","Choice","fields"),(F,"Method","Computed","fields"),
(F,"Constant","Fixed","fields"),(F,"IPv4","IPAddress","fields"),
(S,"load","load_and_validate","Schema"),(S,"dump","serialize","Schema"),(S,"loads","parse","Schema"),(S,"validate","is_valid","Schema"),
(V,"Range","Between","validate"),(V,"OneOf","Choice","validate"),(V,"Regexp","Pattern","validate"),(V,"NoneOf","NotIn","validate"),(V,"Length","Size","validate"),
(D,"post_load","after_load",""),(D,"pre_load","before_load",""),(D,"validates_schema","validate_schema",""),]


def lire_jsonl(chemin):
    return [json.loads(l) for l in Path(chemin).read_text(encoding="utf-8").splitlines() if l.strip()]


def blocs_de_code(texte):
    blocs, courant = [], []
    for ligne in texte.splitlines():
        if ligne.startswith("    ") or (courant and not ligne.strip()):
            courant.append(ligne[4:])
        else:
            if "".join(courant).strip():
                blocs.append("\n".join(courant).strip())
            courant = []
    if "".join(courant).strip():
        blocs.append("\n".join(courant).strip())
    return [b for b in blocs if re.search(r"\b(import|def|class|=|\()", b)]


def textes(kit):
    from pypdf import PdfReader
    api = lire_jsonl("data/corpus/marshmallow.jsonl")
    guide = lire_jsonl("data/corpus/marshmallow_guide.jsonl")
    refs = json.loads(Path("data/taches_references.json").read_text(encoding="utf-8"))
    qs = lire_jsonl("data/questions.jsonl")
    fr = [q["question"] + "\n" + q["reponse_attendue"] for q in qs]
    for pdf in ("sujet-projet-verifdoc.pdf", "livrable-1-consigne.pdf"):
        texte = "\n".join(p.extract_text() or "" for p in PdfReader(Path(kit) / pdf).pages)
        fr.append(re.sub(r"[ \t]+", " ", texte))
    return {
        "doc_anglais": "\n\n".join(r["doc"] for r in api),
        "code_python": "\n\n".join([b for r in guide for b in blocs_de_code(r["doc"])]
                                    + [v["reference"] for v in refs.values()]),
        "texte_francais": "\n\n".join(fr),
    }


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    ap = argparse.ArgumentParser()
    ap.add_argument("--modele", default="HuggingFaceTB/SmolLM2-135M")
    ap.add_argument("--kit", default="..", help="dossier du kit contenant les PDF du sujet")
    a = ap.parse_args()
    torch.manual_seed(2026)
    tok = AutoTokenizer.from_pretrained(a.modele)
    mod = AutoModelForCausalLM.from_pretrained(a.modele, dtype=torch.float32).eval()
    nom = a.modele.split("/")[-1]
    Path("resultats").mkdir(exist_ok=True)

    with open("resultats/ppl.jsonl", "w", encoding="utf-8") as f:
        for cat, texte in textes(a.kit).items():
            ids = tok(texte, add_special_tokens=False)["input_ids"]
            if len(ids) < MIN_TOKENS:
                print(f"ATTENTION : {cat} n'a que {len(ids)} tokens (< {MIN_TOKENS})")
            tot_lp, tot_n = 0.0, 0
            for i in range(0, len(ids), FENETRE):
                morceau = ids[i:i + FENETRE]
                if len(morceau) < 2:
                    continue
                x = torch.tensor([morceau])
                with torch.no_grad():
                    lp = torch.log_softmax(mod(x).logits[0, :-1].float(), dim=-1)
                somme = lp.gather(1, x[0, 1:].unsqueeze(1)).sum().item()   # log naturel, tokens prédits
                n = len(morceau) - 1
                tot_lp, tot_n = tot_lp + somme, tot_n + n
                f.write(json.dumps({"modele": nom, "categorie": cat, "nb_tokens": n, "somme_logprob": somme}) + "\n")
            print(f"{cat:15} {len(ids):6} tokens  perplexité = {math.exp(-tot_lp / tot_n):.2f}")

    def logprob_suite(contexte, suite):
        c = tok(contexte, add_special_tokens=False)["input_ids"]
        s = tok(contexte + suite, add_special_tokens=False)["input_ids"][len(c):]
        x = torch.tensor([c + s])
        with torch.no_grad():
            lp = torch.log_softmax(mod(x).logits[0].float(), dim=-1)
        return sum(lp[len(c) - 1 + j, t].item() for j, t in enumerate(s)), len(s)

    gagne = 0
    with open("resultats/vrai_faux.jsonl", "w", encoding="utf-8") as f:
        for contexte, vrai, faux, espace in P:
            lv, nv = logprob_suite(contexte, vrai)
            lf, nf = logprob_suite(contexte, faux)
            gagne += lv > lf
            f.write(json.dumps({"modele": nom, "paire": " / ".join(f"{espace}.{n}" if espace else n for n in (vrai, faux)),
                                "logprob_vrai": lv, "logprob_faux": lf, "tokens_vrai": nv, "tokens_faux": nf},
                               ensure_ascii=False) + "\n")
    print(f"vrai > inventé : {gagne}/{len(P)} paires ({100 * gagne / len(P):.0f} %)")


if __name__ == "__main__":
    main()
