"""Lot 2 : comparaison de deux tokenizers ouverts sur trois types de textes.

Textes (tous tirés du dépôt, rien d'inventé) :
  - doc_anglais : docstrings de data/corpus/marshmallow.jsonl ;
  - questions_fr : champ "question" de data/questions.jsonl ;
  - code_python : blocs de code du guide (data/corpus/marshmallow_guide.jsonl), repérés par leur indentation.

Sorties :
  - resultats/tokenisation.json : tokens par mot et par caractère, par tokenizer et par type de texte ;
  - resultats/tokenisation_decoupages.md : découpage de quelques chaînes typiques (à commenter dans le rapport) ;
  - coût en tokens d'un prompt RAG à 5 passages comparé à la fenêtre de contexte.

Usage : python scripts/tokenisation.py
Requiert : transformers (le tokenizer seul, pas besoin de PyTorch).
"""
import json
import re
import statistics
from pathlib import Path

TOKENIZERS = {
    "qwen3": "Qwen/Qwen3-1.7B",
    "smollm2": "HuggingFaceTB/SmolLM2-360M-Instruct",
}
# Fenêtre de contexte annoncée par les fiches des modèles (à vérifier dans config.json, lu plus bas).
# Attention : Ollama utilise par défaut un num_ctx plus petit que la fenêtre du modèle.
CHAINES = [
    "marshmallow.fields.Nested",
    "validates_schema",
    "load_default=None",
    "fields.DateTime(format=\"iso\")",
    "unknown=EXCLUDE",
    "désérialisation",
    "Quelle exception est levée ?",
    "ValidationError",
]
CONSIGNE_RAG = (
    "Tu es un assistant de documentation pour la bibliothèque Python marshmallow. "
    "Réponds en français uniquement à partir des sources numérotées ci-dessous. "
    "Cite chaque affirmation avec l'identifiant de la source entre crochets, par exemple [marshmallow.Schema.load#0]. "
    "Si la documentation ne contient pas la réponse, réponds : « Cette fonction ou option n'existe pas dans la documentation. »"
)


def lire_jsonl(chemin):
    return [json.loads(l) for l in Path(chemin).read_text(encoding="utf-8").splitlines() if l.strip()]


def blocs_de_code(texte):
    """Lignes indentées d'au moins 4 espaces, regroupées en blocs (format des exemples du guide)."""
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


def textes_par_type():
    api = lire_jsonl("data/corpus/marshmallow.jsonl")
    guide = lire_jsonl("data/corpus/marshmallow_guide.jsonl")
    questions = lire_jsonl("data/questions.jsonl")
    return {
        "doc_anglais": [r["doc"] for r in api],
        "questions_fr": [q["question"] for q in questions],
        "code_python": [b for r in guide for b in blocs_de_code(r["doc"])],
    }


def passage(r):
    return f"[{r['id']}#0] {r['id']}{r.get('signature', '')}\n{r['doc']}"


def main():
    from transformers import AutoConfig, AutoTokenizer

    textes = textes_par_type()
    api = lire_jsonl("data/corpus/marshmallow.jsonl")
    questions = lire_jsonl("data/questions.jsonl")
    resultats, decoupages = {"textes": {}, "tokenizers": {}}, ["# Découpages comparés\n"]
    for t, liste in textes.items():
        resultats["textes"][t] = {"nb_textes": len(liste), "mots": sum(len(x.split()) for x in liste),
                                  "caracteres": sum(len(x) for x in liste)}

    for nom, ident in TOKENIZERS.items():
        tok = AutoTokenizer.from_pretrained(ident)
        n = lambda s: len(tok(s, add_special_tokens=False)["input_ids"])
        try:
            fenetre = AutoConfig.from_pretrained(ident).max_position_embeddings
        except Exception:
            fenetre = None
        par_type = {}
        for t, liste in textes.items():
            nb = sum(n(x) for x in liste)
            par_type[t] = {"tokens": nb,
                           "tokens_par_mot": round(nb / resultats["textes"][t]["mots"], 3),
                           "tokens_par_caractere": round(nb / resultats["textes"][t]["caracteres"], 3)}

        # Prompt RAG : consigne + 5 passages (symboles) + question.
        # Taille typique = médiane des passages ; pire cas = les 5 plus longs.
        tailles = sorted(n(passage(r)) for r in api)
        consigne, question_med = n(CONSIGNE_RAG), statistics.median(n(q["question"]) for q in questions)
        median5 = consigne + 5 * statistics.median(tailles) + question_med
        pire5 = consigne + sum(tailles[-5:]) + question_med
        rag = {"consigne": consigne, "passage_median": statistics.median(tailles), "passage_max": tailles[-1],
               "prompt_5_passages_median": round(median5), "prompt_5_passages_pire_cas": round(pire5),
               "fenetre_contexte": fenetre,
               "part_fenetre_median": round(median5 / fenetre, 4) if fenetre else None,
               "part_fenetre_pire_cas": round(pire5 / fenetre, 4) if fenetre else None,
               "part_num_ctx_ollama_2048_pire_cas": round(pire5 / 2048, 3)}
        resultats["tokenizers"][nom] = {"identifiant": ident, "vocabulaire": len(tok), "par_type": par_type, "rag": rag}

        decoupages.append(f"\n## {nom} ({ident})\n")
        for s in CHAINES:
            pieces = tok.convert_ids_to_tokens(tok(s, add_special_tokens=False)["input_ids"])
            lisible = [tok.convert_tokens_to_string([p]) for p in pieces]
            decoupages.append(f"- `{s}` ({len(pieces)} tokens) : " + " | ".join(f"`{p}`" for p in lisible))

    Path("resultats").mkdir(exist_ok=True)
    Path("resultats/tokenisation.json").write_text(json.dumps(resultats, ensure_ascii=False, indent=2), encoding="utf-8")
    Path("resultats/tokenisation_decoupages.md").write_text("\n".join(decoupages) + "\n", encoding="utf-8")

    print(f"{'type':14}" + "".join(f"{nom + ' tok/mot':>16}{nom + ' tok/car':>16}" for nom in TOKENIZERS))
    for t in textes:
        print(f"{t:14}" + "".join(
            f"{resultats['tokenizers'][nom]['par_type'][t]['tokens_par_mot']:>16}"
            f"{resultats['tokenizers'][nom]['par_type'][t]['tokens_par_caractere']:>16}" for nom in TOKENIZERS))
    for nom in TOKENIZERS:
        print(nom, "RAG :", resultats["tokenizers"][nom]["rag"])


if __name__ == "__main__":
    main()
