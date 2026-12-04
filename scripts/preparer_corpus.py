"""Prépare le corpus de VérifDoc pour marshmallow 4.4.0.

1. Nettoie la documentation d'API extraite par le kit (donnees/corpus/marshmallow.jsonl) :
   - rôles Sphinx (:class:`~marshmallow.fields.Field` -> marshmallow.fields.Field) ;
   - références `texte <cible>` -> texte ;
   - suppression des symboles dont la docstring n'est pas celle de marshmallow
     (héritée de ipaddress ou de typing.Protocol).
2. Découpe le guide utilisateur (docs/*.rst des sources de marshmallow, licence MIT)
   en un passage par section, dans data/corpus/marshmallow_guide.jsonl.

Usage :
    pip download --no-binary :all: --no-deps marshmallow==4.4.0 -d /tmp/sd
    tar xzf /tmp/sd/marshmallow-4.4.0.tar.gz -C /tmp/sd
    python scripts/preparer_corpus.py --api ../donnees/corpus/marshmallow.jsonl \
        --docs /tmp/sd/marshmallow-4.4.0/docs --sortie data/corpus
"""
import argparse
import json
import re
from pathlib import Path

VERSION = "4.4.0"

# Pages du guide gardées (les pages purement administratives sont écartées :
# authors, donate, kudos, whos_using, license, changelog complet, pages d'API auto).
PAGES_GUIDE = [
    "quickstart.rst", "nesting.rst", "custom_fields.rst", "upgrading.rst", "why.rst", "install.rst",
    "extending/custom_error_handling.rst", "extending/custom_error_messages.rst",
    "extending/custom_options.rst", "extending/overriding_attribute_access.rst",
    "extending/pre_and_post_processing.rst", "extending/schema_validation.rst",
    "extending/using_original_input_data.rst",
    "examples/inflection.rst", "examples/quotes_api.rst", "examples/validating_package_json.rst",
]

# Docstrings qui ne viennent pas de marshmallow (héritées de la bibliothèque standard).
DOC_ETRANGERE = ("Represent and manipulate single IPv", "Base class for protocol classes.")


def nettoyer_rst(texte: str) -> str:
    # :role:`Texte <cible>` -> Texte ; :role:`~a.b.C` -> a.b.C ; :role:`a.b` -> a.b
    texte = re.sub(r":[\w:]+:`([^`<]+?)\s*<[^>]+>`", r"\1", texte)
    texte = re.sub(r":[\w:]+:`~?([^`]+)`", r"\1", texte)
    # `Texte <cible>` -> Texte ; `cible` -> cible ; ``code`` -> code
    texte = re.sub(r"(?<!`)`([^`<]+?)\s*<[^>]+>`_?", r"\1", texte)
    texte = re.sub(r"``([^`]+)``", r"\1", texte)
    texte = re.sub(r"(?<!`)`([^`]+)`(?!`)", r"\1", texte)
    # directives Sphinx sans contenu utile
    texte = re.sub(r"^\s*\.\. (code-block|code|testcode|doctest)::.*$", "", texte, flags=re.M)
    texte = re.sub(r"^\s*\.\. (seealso|note|warning|important|tip)::\s*", r"\1 : ", texte, flags=re.M)
    texte = re.sub(r"^\s*\.\. (versionadded|versionchanged|deprecated)::\s*(.*)$", r"\1 \2 :", texte, flags=re.M)
    texte = re.sub(r"^\s*\.\. admonition::\s*(.*)$", r"\1 :", texte, flags=re.M)
    texte = re.sub(r"^\s*\.\. (_[\w-]+:|module::.*|currentmodule::.*|autoclass::.*|toctree::.*)$", "", texte, flags=re.M)
    texte = re.sub(r"\n{3,}", "\n\n", texte)
    return texte.strip()


def nettoyer_api(chemin_api: Path) -> list[dict]:
    sortie = []
    for ligne in chemin_api.read_text(encoding="utf-8").splitlines():
        rec = json.loads(ligne)
        if rec["doc"].startswith(DOC_ETRANGERE):
            continue
        rec["doc"] = nettoyer_rst(rec["doc"])
        rec["version"] = VERSION
        rec["source"] = "docstring"
        sortie.append(rec)
    return sortie


def decouper_guide(dossier_docs: Path) -> list[dict]:
    sortie = []
    soulignement = re.compile(r"^([=\-~^\"'+*#])\1{2,}\s*$")
    for page in PAGES_GUIDE:
        lignes = (dossier_docs / page).read_text(encoding="utf-8").splitlines()
        nom_page = page.removesuffix(".rst").replace("/", ".")
        sections, titre, courant = [], nom_page, []
        i = 0
        while i < len(lignes):
            # un titre RST = une ligne de texte suivie d'un soulignement de même longueur ou plus
            if i + 1 < len(lignes) and lignes[i].strip() and soulignement.match(lignes[i + 1]) \
                    and len(lignes[i + 1].strip()) >= len(lignes[i].strip()):
                if "".join(courant).strip():
                    sections.append((titre, courant))
                titre, courant = lignes[i].strip(), []
                i += 2
                continue
            courant.append(lignes[i])
            i += 1
        if "".join(courant).strip():
            sections.append((titre, courant))
        for n, (titre, corps) in enumerate(sections):
            doc = nettoyer_rst("\n".join(corps))
            if len(doc.split()) < 5:
                continue
            sortie.append({
                "id": f"guide.{nom_page}#{n}",
                "type": "guide",
                "module": "marshmallow",
                "signature": "",
                "titre": nettoyer_rst(titre),
                "doc": doc,
                "version": VERSION,
                "source": f"docs/{page}",
            })
    return sortie


def ecrire(recs: list[dict], chemin: Path) -> None:
    with chemin.open("w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--api", type=Path, required=True)
    ap.add_argument("--docs", type=Path, required=True)
    ap.add_argument("--sortie", type=Path, default=Path("data/corpus"))
    a = ap.parse_args()
    a.sortie.mkdir(parents=True, exist_ok=True)
    api, guide = nettoyer_api(a.api), decouper_guide(a.docs)
    ecrire(api, a.sortie / "marshmallow.jsonl")
    ecrire(guide, a.sortie / "marshmallow_guide.jsonl")
    print(f"API : {len(api)} symboles · guide : {len(guide)} sections")


if __name__ == "__main__":
    main()
