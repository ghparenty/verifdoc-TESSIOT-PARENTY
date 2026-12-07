"""Appel minimal à l'API HTTP locale d'Ollama (sans dépendance externe)."""
import json
import time
import urllib.request

URL = "http://localhost:11434"


def _post(chemin, donnees, delai=600):
    req = urllib.request.Request(URL + chemin, data=json.dumps(donnees).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=delai) as r:
        return json.loads(r.read().decode("utf-8"))


def discuter(modele, messages, temperature=0.0, graine=None, num_ctx=8192, outils=None, max_tokens=None):
    """Renvoie (message, mesures). num_ctx est relevé car un prompt RAG à 5 passages peut dépasser
    la valeur par défaut d'Ollama (journal du 2026-12-05)."""
    options = {"temperature": temperature, "num_ctx": num_ctx}
    if graine is not None:
        options["seed"] = graine
    if max_tokens is not None:  # coupe une génération qui boucle (journal du 2026-12-07, température)
        options["num_predict"] = max_tokens
    corps = {"model": modele, "messages": messages, "stream": False, "options": options, "think": False}
    if outils:
        corps["tools"] = outils
    t0 = time.perf_counter()
    rep = _post("/api/chat", corps)
    latence = time.perf_counter() - t0
    n, d = rep.get("eval_count", 0), rep.get("eval_duration", 0)
    mesures = {"latence_s": round(latence, 3), "tokens_generes": n,
               "tokens_par_s": round(n / (d / 1e9), 2) if d else None,
               "tokens_prompt": rep.get("prompt_eval_count"), "arret": rep.get("done_reason")}
    return rep["message"], mesures


def memoire(modele):
    """Mémoire occupée par le modèle chargé (octets), d'après /api/ps."""
    req = urllib.request.Request(URL + "/api/ps")
    with urllib.request.urlopen(req, timeout=30) as r:
        for m in json.loads(r.read().decode("utf-8")).get("models", []):
            if m.get("name") == modele or m.get("model") == modele:
                return {"taille_octets": m.get("size"), "vram_octets": m.get("size_vram")}
    return None
