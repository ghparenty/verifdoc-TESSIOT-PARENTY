"""Taille du corpus : symboles (ou passages), mots et tokens, par fichier de data/corpus/.

Usage : python scripts/taille_corpus.py [--tokenizer Qwen/Qwen3-1.7B] [--sortie resultats/taille_corpus.json]
Les tokens sont comptés avec le tokenizer Hugging Face indiqué (transformers requis) ;
sans transformers, seule la colonne tokens est laissée vide.
"""
import argparse
import json
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", type=Path, default=Path("data/corpus"))
    ap.add_argument("--tokenizer", default="Qwen/Qwen3-1.7B")
    ap.add_argument("--sortie", type=Path, default=Path("resultats/taille_corpus.json"))
    a = ap.parse_args()
    try:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(a.tokenizer)
    except Exception as e:  # pas de transformers ou pas de réseau
        print(f"(tokens non comptés : {e.__class__.__name__})")
        tok = None
    lignes = []
    for f in sorted(a.corpus.glob("*.jsonl")):
        recs = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
        textes = [f"{r['id']}{r.get('signature', '')}\n{r['doc']}" for r in recs]
        mots = sum(len(t.split()) for t in textes)
        tokens = sum(len(tok(t, add_special_tokens=False)["input_ids"]) for t in textes) if tok else None
        lignes.append({"fichier": f.name, "enregistrements": len(recs), "mots": mots, "tokens": tokens,
                       "tokenizer": a.tokenizer if tok else None})
    a.sortie.parent.mkdir(parents=True, exist_ok=True)
    a.sortie.write_text(json.dumps(lignes, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{'fichier':32} {'enreg.':>7} {'mots':>7} {'tokens':>7}")
    for l in lignes:
        print(f"{l['fichier']:32} {l['enregistrements']:>7} {l['mots']:>7} {str(l['tokens'] or '-'):>7}")


if __name__ == "__main__":
    main()
