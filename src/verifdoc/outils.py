"""Lot 5 : les 4 outils de l'agent, chacun avec son schéma JSON (format `tools` d'Ollama).

- rechercher(question, k=5)  : recherche du lot 4 retenue (découpage par symbole + dense e5), k = 5 (journal du 9/12)
- signature(symbole)         : signature et première ligne de doc, PAR INTROSPECTION de marshmallow installé
- lister_membres(module)     : noms publics d'un module ou d'une classe, par introspection
- executer_python(code)      : exécution dans un sous-processus (python -I, dossier temporaire, délai 10 s).
                               Avec BAC_A_SABLE = True (option --bac-a-sable de l'agent), l'exécution passe
                               par src/verifdoc/bac_a_sable.py (lot 6) ; par défaut, comportement inchangé.

Chaque outil renvoie une chaîne lisible par le modèle ; en cas de problème il renvoie « ERREUR : ... »
au lieu de lever une exception. `appeler(nom, arguments)` sert de point d'entrée unique.
"""
import importlib
import inspect
import json
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
DELAI_EXEC = 10
MAX_SORTIE = 2000
BIB = "marshmallow"
BAC_A_SABLE = False  # lot 6 : True pour exécuter via verifdoc.bac_a_sable

SCHEMAS = [
    {"type": "function", "function": {
        "name": "rechercher",
        "description": "Cherche dans la documentation de marshmallow 4.4.0 les passages les plus proches d'une question "
                       "(en français ou en anglais). Renvoie les passages avec leur identifiant.",
        "parameters": {"type": "object", "properties": {
            "question": {"type": "string", "description": "ce que l'on cherche"},
            "k": {"type": "integer", "description": "nombre de passages (1 à 10, 5 par défaut)"}},
            "required": ["question"]}}},
    {"type": "function", "function": {
        "name": "signature",
        "description": "Donne la signature réelle (paramètres et valeurs par défaut) et le début de la doc d'un symbole "
                       "de marshmallow installé, par exemple marshmallow.fields.String ou marshmallow.Schema.load.",
        "parameters": {"type": "object", "properties": {
            "symbole": {"type": "string", "description": "nom complet, par exemple marshmallow.validate.Length"}},
            "required": ["symbole"]}}},
    {"type": "function", "function": {
        "name": "lister_membres",
        "description": "Liste les noms publics d'un module ou d'une classe de marshmallow installé, "
                       "par exemple marshmallow.fields ou marshmallow.validate.",
        "parameters": {"type": "object", "properties": {
            "module": {"type": "string", "description": "nom complet, par exemple marshmallow.fields"}},
            "required": ["module"]}}},
    {"type": "function", "function": {
        "name": "executer_python",
        "description": "Exécute un programme Python complet (avec ses imports) et renvoie sa sortie et ses erreurs. "
                       "Sert à tester son code avec quelques assert avant de le rendre.",
        "parameters": {"type": "object", "properties": {
            "code": {"type": "string", "description": "programme Python complet"}},
            "required": ["code"]}}},
]


# ------------------------------------------------------------------ introspection
def _resoudre(nom):
    """Résout un nom pointé (module, puis attributs). Lève LookupError si introuvable."""
    nom = str(nom).strip()
    if not nom.startswith(BIB):
        nom = f"{BIB}.{nom}"
    parties = nom.split(".")
    for i in range(len(parties), 0, -1):
        try:
            obj = importlib.import_module(".".join(parties[:i]))
        except ImportError:
            continue
        chemin = ".".join(parties[:i])
        for p in parties[i:]:
            if not hasattr(obj, p):
                raise LookupError(f"{nom} n'existe pas ({chemin} n'a pas d'attribut {p})")
            obj = getattr(obj, p)
            chemin += "." + p
        return nom, obj
    raise LookupError(f"{nom} n'existe pas")


def signature(symbole):
    try:
        nom, obj = _resoudre(symbole)
    except LookupError as e:
        return f"ERREUR : {e}"
    try:
        sig = str(inspect.signature(obj))
    except (TypeError, ValueError):
        sig = "(signature non disponible)"
    doc = (inspect.getdoc(obj) or "").strip().split("\n\n")[0]
    return f"{nom}{sig}\n{doc[:600]}"


def lister_membres(module):
    try:
        nom, obj = _resoudre(module)
    except LookupError as e:
        return f"ERREUR : {e}"
    noms = getattr(obj, "__all__", None) if inspect.ismodule(obj) else None
    noms = sorted(noms or (n for n in dir(obj) if not n.startswith("_")))
    return f"{nom} : " + ", ".join(noms)


# ------------------------------------------------------------------ exécution
def executer_python(code):
    if BAC_A_SABLE:
        from verifdoc.bac_a_sable import executer
        return executer(code, delai=DELAI_EXEC)[0]
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "essai.py"
        f.write_text(str(code), encoding="utf-8")
        try:
            p = subprocess.run([sys.executable, "-I", str(f)], cwd=d, capture_output=True, text=True,
                               timeout=DELAI_EXEC)
        except subprocess.TimeoutExpired:
            return f"ERREUR : délai de {DELAI_EXEC} s dépassé"
    sortie = (p.stdout[-MAX_SORTIE:] + ("\n[stderr]\n" + p.stderr[-MAX_SORTIE:] if p.stderr else "")).strip()
    return f"code de retour {p.returncode}\n{sortie or '(aucune sortie)'}"


# ------------------------------------------------------------------ recherche (index chargé une fois)
_index = {}


def rechercher(question, k=5):
    try:
        k = max(1, min(10, int(k)))
    except (TypeError, ValueError):
        k = 5
    if not _index:
        import numpy as np
        from sentence_transformers import SentenceTransformer
        sys.path.insert(0, str(RACINE / "scripts"))
        from recherche import CORPUS, ENCODEUR, decouper_symbole, lire_jsonl
        passages = decouper_symbole([d for c in CORPUS for d in lire_jsonl(c)], 300)
        enc = SentenceTransformer(ENCODEUR)
        _index.update(passages=passages, enc=enc, np=np,
                      emb=enc.encode(["passage: " + p["texte"] for p in passages],
                                     normalize_embeddings=True, batch_size=32))
    np = _index["np"]
    q = _index["enc"].encode(["query: " + str(question)], normalize_embeddings=True)[0]
    meilleurs = np.argsort(-(_index["emb"] @ q))[:k]
    return "\n\n".join(f"[{_index['passages'][int(i)]['id']}] {_index['passages'][int(i)]['texte'][:1200]}"
                       for i in meilleurs)


OUTILS = {"rechercher": rechercher, "signature": signature, "lister_membres": lister_membres,
          "executer_python": executer_python}


def appeler(nom, arguments):
    """Point d'entrée unique : ne lève jamais, renvoie le texte à donner au modèle."""
    if nom not in OUTILS:
        return f"ERREUR : outil inconnu {nom!r} ; outils disponibles : {', '.join(OUTILS)}"
    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments)
        except json.JSONDecodeError:
            return "ERREUR : arguments illisibles (JSON attendu)"
    if not isinstance(arguments, dict):
        return "ERREUR : arguments illisibles (objet JSON attendu)"
    try:
        return OUTILS[nom](**arguments)
    except TypeError as e:
        return f"ERREUR : mauvais arguments pour {nom} : {e}"
    except Exception as e:  # noqa: BLE001 : un outil ne doit jamais faire tomber la boucle
        return f"ERREUR : {type(e).__name__} : {e}"
