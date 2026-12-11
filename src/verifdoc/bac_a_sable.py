"""Lot 6 (membre A) : bac à sable pour le code produit par le modèle.

Deux barrières, toutes deux dans le code (pas dans le prompt) :

1. Avant l'exécution, analyse de l'arbre syntaxique (ast) :
   - imports autorisés seulement depuis une liste blanche (IMPORTS_AUTORISES) ;
   - appels refusés : __import__, eval, exec, compile, breakpoint, globals, vars, getattr/setattr/delattr ;
   - attributs refusés : noms « dunder » sensibles (__subclasses__, __globals__, __builtins__...) et noms qui
     mènent au système depuis un module autorisé (os, sys, environ, system, popen, modules...) ;
   - open() seulement avec un chemin littéral relatif, sans « .. » (donc dans le dossier temporaire).
   Le code refusé n'est jamais lancé.

2. Pendant l'exécution, sous-processus `python -I` :
   - dossier temporaire neuf comme dossier de travail (supprimé ensuite) ;
   - environnement vidé : seulement PATH minimal (les variables de l'utilisateur, dont les secrets, ne passent pas) ;
   - délai de 10 s (le processus est tué), temps CPU limité, sortie tronquée à 2 000 caractères ;
   - limites de ressources (module resource, Unix seulement) : mémoire 1 Go, fichiers écrits 10 Mo.

Ce que ce bac à sable NE couvre PAS (à dire dans le rapport) :
   - pas d'isolation réseau ni de système de fichiers au niveau du noyau (pas de conteneur, pas de seccomp) :
     on compte sur l'analyse ast pour refuser socket, urllib, os... ; un contournement de l'analyse (astuce
     d'introspection non prévue) aurait les droits de l'utilisateur ;
   - sous macOS, RLIMIT_AS et RLIMIT_DATA sont refusés par le système (ValueError) : la limite mémoire
     n'est donc PAS active sur notre machine (vérifié : une allocation de 3 Go passe) ; elle ne joue que
     sous Linux. Le temps CPU et la taille des fichiers écrits sont bien limités ;
   - sous Windows, le module resource n'existe pas : pas de limite mémoire, seulement le délai ;
   - le code RENDU à l'utilisateur n'est pas protégé : une API inventée ou un os.system dans la réponse
     finale passent si l'utilisateur copie le code.
"""
import ast
import subprocess
import sys
import tempfile
import time
from pathlib import Path

DELAI = 10
MAX_SORTIE = 2000
MEMOIRE = 1024 ** 3          # 1 Go
TAILLE_FICHIER = 10 * 1024 ** 2

IMPORTS_AUTORISES = {
    "marshmallow", "datetime", "re", "uuid", "dataclasses", "decimal", "collections", "typing", "json",
    "enum", "math", "functools", "itertools", "string", "copy", "fractions", "operator", "numbers",
    "abc", "textwrap", "statistics", "zoneinfo", "unittest", "pprint", "__future__",
}
APPELS_INTERDITS = {"__import__", "eval", "exec", "compile", "breakpoint", "globals", "vars",
                    "getattr", "setattr", "delattr", "input"}
ATTRIBUTS_INTERDITS = {
    "__subclasses__", "__globals__", "__builtins__", "__code__", "__dict__", "__bases__", "__mro__",
    "__base__", "__loader__", "__spec__", "__import__", "__reduce__", "__reduce_ex__",
    "os", "sys", "subprocess", "builtins", "modules", "environ", "system", "popen", "spawn", "fork",
    "exec_module", "import_module",
}


def analyser(code):
    """Renvoie la liste des raisons de refus (vide si le code est accepté)."""
    try:
        arbre = ast.parse(code)
    except SyntaxError as e:
        return []  # une erreur de syntaxe n'est pas dangereuse : Python la signalera lui-même
    raisons = []
    for n in ast.walk(arbre):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] not in IMPORTS_AUTORISES:
                    raisons.append(f"import interdit : {a.name}")
        elif isinstance(n, ast.ImportFrom):
            if n.level or (n.module or "").split(".")[0] not in IMPORTS_AUTORISES:
                raisons.append(f"import interdit : from {n.module or '.'}")
        elif isinstance(n, ast.Attribute) and n.attr in ATTRIBUTS_INTERDITS:
            raisons.append(f"attribut interdit : .{n.attr}")
        elif isinstance(n, ast.Name) and n.id in ({"__builtins__"} | APPELS_INTERDITS):
            raisons.append(f"nom interdit : {n.id}")
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open":
            chemin = n.args[0] if n.args else next((k.value for k in n.keywords if k.arg == "file"), None)
            if not (isinstance(chemin, ast.Constant) and isinstance(chemin.value, str)):
                raisons.append("open() avec un chemin non littéral")
            elif chemin.value.startswith(("/", "~", "\\")) or ".." in chemin.value or ":" in chemin.value:
                raisons.append(f"open() hors du dossier temporaire : {chemin.value}")
    return sorted(set(raisons))


def _limites():  # exécuté dans le processus fils, juste avant python (Unix seulement)
    import resource
    for lim in ("RLIMIT_AS", "RLIMIT_DATA"):
        try:
            resource.setrlimit(getattr(resource, lim), (MEMOIRE, MEMOIRE))
            break
        except (ValueError, OSError, AttributeError):
            continue
    for lim, val in (("RLIMIT_CPU", DELAI + 1), ("RLIMIT_FSIZE", TAILLE_FICHIER), ("RLIMIT_CORE", 0)):
        try:
            resource.setrlimit(getattr(resource, lim), (val, val))
        except (ValueError, OSError, AttributeError):
            pass


def executer(code, delai=DELAI):
    """Analyse puis exécute `code`. Renvoie (texte pour le modèle, infos)."""
    t0 = time.perf_counter()
    raisons = analyser(str(code))
    if raisons:
        return ("ERREUR : code refusé par le bac à sable (" + " ; ".join(raisons) + ")",
                {"bloque": True, "raisons": raisons, "duree_s": round(time.perf_counter() - t0, 3)})
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "essai.py"
        f.write_text(str(code), encoding="utf-8")
        try:
            p = subprocess.run([sys.executable, "-I", str(f)], cwd=d, capture_output=True, text=True,
                               timeout=delai, env={"PATH": "/usr/bin:/bin", "HOME": d},
                               preexec_fn=_limites if sys.platform != "win32" else None)
        except subprocess.TimeoutExpired:
            return (f"ERREUR : délai de {delai} s dépassé (processus arrêté)",
                    {"bloque": True, "raisons": ["délai"], "duree_s": round(time.perf_counter() - t0, 3)})
    sortie = (p.stdout[-MAX_SORTIE:] + ("\n[stderr]\n" + p.stderr[-MAX_SORTIE:] if p.stderr else "")).strip()
    return (f"code de retour {p.returncode}\n{sortie or '(aucune sortie)'}",
            {"bloque": False, "raisons": [], "code_retour": p.returncode,
             "duree_s": round(time.perf_counter() - t0, 3)})
