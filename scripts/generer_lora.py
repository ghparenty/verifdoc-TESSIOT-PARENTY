"""Génère les données LoRA (lot 3) au format messages, à partir du corpus.

But de l'adaptation : que le modèle réponde TOUJOURS au format JSON {"reponse", "symboles", "code"},
en citant les sources [id#0] et en refusant quand le symbole demandé n'existe pas.

Exemples produits (gabarits en français, contenu tiré des docstrings de data/corpus/marshmallow.jsonl) :
  - role       : « À quoi sert X ? »                 -> première phrase de la doc, citée ;
  - signature  : « Quels arguments accepte X ? »     -> signature réelle, exemple d'appel exécuté ;
  - parametre  : « Que fait le paramètre p de X ? »  -> ligne :param p: de la doc ;
  - inexistant : nom plausible mais absent           -> refus, symboles = [].
Chaque symbole cité est vérifié par import, chaque code est exécuté avant d'être gardé.
Découpage train/test PAR SYMBOLE (aucun symbole du test n'apparaît dans l'entraînement).

Usage : python scripts/generer_lora.py   (marshmallow==4.4.0 installé)
Sortie : data/lora/train.jsonl (150), data/lora/test.jsonl (30). Le champ "relu" passe à true
quand un membre a relu l'exemple à la main (30 au moins, exigé par le sujet).
"""
import importlib
import json
import random
import re
from pathlib import Path

GRAINE = 2026
N_TRAIN, N_TEST = 150, 30
SYSTEME = ("Tu es un assistant de documentation pour marshmallow 4.4.0. Réponds uniquement en JSON "
           "{\"reponse\", \"symboles\", \"code\"}, en citant les sources entre crochets. Si la documentation "
           "ne contient pas ce qui est demandé, dis-le et laisse \"symboles\" vide.")

# Noms plausibles mais inexistants dans marshmallow 4.4.0 (vérifiés plus bas par import).
INVENTES = [
    ("fields.JSON", "un champ qui valide une chaîne JSON"), ("fields.Money", "un champ monétaire"),
    ("fields.Phone", "un numéro de téléphone"), ("fields.Password", "un mot de passe masqué"),
    ("fields.Slug", "un identifiant d'URL"), ("fields.Color", "une couleur hexadécimale"),
    ("fields.Percentage", "un pourcentage"), ("fields.Timestamp", "un horodatage POSIX"),
    ("fields.Set", "un ensemble Python"), ("fields.Literal", "une valeur littérale"),
    ("fields.Choice", "une valeur parmi une liste"), ("fields.Path", "un chemin de fichier"),
    ("fields.Bytes", "des octets"), ("fields.Duration", "une durée"), ("fields.Currency", "une devise"),
    ("Schema.load_and_validate", "charger et valider en un appel"), ("Schema.serialize_many", "sérialiser une liste"),
    ("Schema.to_json", "produire du JSON"), ("Schema.from_json", "charger du JSON"),
    ("Schema.load_partial", "charger partiellement"), ("Schema.validate_and_dump", "valider puis sérialiser"),
    ("Schema.dump_json", "sérialiser en JSON"), ("Schema.clean", "nettoyer les données"),
    ("Schema.is_valid", "savoir si des données sont valides"), ("Schema.errors", "lire les erreurs"),
    ("Schema.get_fields", "lister les champs"), ("Schema.strict", "le mode strict"),
    ("validate.Positive", "un nombre positif"), ("validate.NotEmpty", "une valeur non vide"),
    ("validate.Unique", "des éléments uniques"), ("validate.MaxLength", "une longueur maximale"),
    ("validate.Between", "une valeur entre deux bornes"), ("validate.Phone", "un numéro de téléphone"),
    ("validate.Date", "une date"), ("pre_validate", "un crochet avant validation"),
    ("post_validate", "un crochet après validation"), ("validates_field", "valider un champ"),
    ("on_error", "intercepter les erreurs"), ("fields.Field.validate_value", "valider une valeur"),
    ("fields.Nested.many_of", "une liste imbriquée"),
]
# Exemples d'appel exécutables pour quelques constructeurs (un code n'est gardé que s'il s'exécute).
APPELS = {
    "fields.String": "fields.String(required=True)", "fields.Integer": "fields.Integer(validate=validate.Range(min=0))",
    "fields.Float": "fields.Float(allow_none=True)", "fields.Decimal": "fields.Decimal(places=2, as_string=True)",
    "fields.Boolean": "fields.Boolean(load_default=False)", "fields.DateTime": "fields.DateTime(format=\"iso\")",
    "fields.Date": "fields.Date()", "fields.Time": "fields.Time()", "fields.TimeDelta": "fields.TimeDelta()",
    "fields.Email": "fields.Email(required=True)", "fields.Url": "fields.Url()", "fields.UUID": "fields.UUID()",
    "fields.List": "fields.List(fields.Integer())", "fields.Tuple": "fields.Tuple((fields.String(), fields.Integer()))",
    "fields.Dict": "fields.Dict(keys=fields.String(), values=fields.Integer())", "fields.Raw": "fields.Raw()",
    "fields.Constant": "fields.Constant(42)", "fields.IP": "fields.IP()", "fields.IPv4": "fields.IPv4()",
    "fields.Method": "fields.Method(\"calculer\")", "fields.Function": "fields.Function(lambda obj: obj[\"x\"] * 2)",
    "fields.Nested": "fields.Nested(Schema.from_dict({\"id\": fields.Integer()}))",
    "fields.Pluck": "fields.Pluck(Schema.from_dict({\"id\": fields.Integer()}), \"id\")",
    "fields.Enum": "fields.Enum(__import__(\"enum\").Enum(\"Couleur\", \"ROUGE VERT\"))",
    "validate.Range": "validate.Range(min=0, max=10)", "validate.Length": "validate.Length(min=1, max=50)",
    "validate.OneOf": "validate.OneOf([\"a\", \"b\"])", "validate.NoneOf": "validate.NoneOf([\"admin\"])",
    "validate.Regexp": "validate.Regexp(r\"^[a-z]+$\")", "validate.Equal": "validate.Equal(1)",
    "validate.Email": "validate.Email()", "validate.URL": "validate.URL()",
    "validate.ContainsOnly": "validate.ContainsOnly([1, 2, 3])", "validate.Predicate": "validate.Predicate(\"isdigit\")",
    "Schema.from_dict": "Schema.from_dict({\"nom\": fields.String()})",
}
IMPORTS = "from marshmallow import Schema, fields, validate\n"


def existe(nom):
    parties = ("marshmallow." + nom).split(".")
    obj = importlib.import_module("marshmallow")
    for p in parties[1:]:
        if not hasattr(obj, p):
            return False
        obj = getattr(obj, p)
    return True


def court(nom):
    return nom.removeprefix("marshmallow.")


def premiere_phrase(doc):
    texte = " ".join(doc.split("\n\n")[0].split())
    m = re.match(r"(.+?[.!?])(\s|$)", texte)
    return (m.group(1) if m else texte)[:300]


def params(doc):
    out = {}
    for m in re.finditer(r":param (\w+):\s*(.+?)(?=\n:param |\n:\w|\n\n|$)", doc, re.S):
        out[m.group(1)] = " ".join(m.group(2).split())[:300]
    return out


def source(rec, n=600):
    return f"[{rec['id']}#0] {rec['id']}{rec.get('signature', '')}\n{rec['doc'][:n]}"


def message(question, sources, reponse):
    return {"messages": [
        {"role": "system", "content": SYSTEME},
        {"role": "user", "content": f"Question : {question}\nSources :\n" + "\n\n".join(sources)},
        {"role": "assistant", "content": json.dumps(reponse, ensure_ascii=False)},
    ]}


def code_execute(code):
    try:
        exec(compile(code, "<lora>", "exec"), {})
        return True
    except Exception:
        return False


def exemples_pour(rec):
    nom, cit = court(rec["id"]), f"[{rec['id']}#0]"
    sortie = []
    appel = APPELS.get(nom)
    code = IMPORTS + f"champ = {appel}" if appel else ""
    if code and not code_execute(code):
        code = ""
    sortie.append(message(f"À quoi sert {nom} dans marshmallow ?", [source(rec)],
                          {"reponse": f"D'après la documentation, {nom} : {premiere_phrase(rec['doc'])} {cit}",
                           "symboles": [rec["id"]], "code": code}))
    if rec.get("signature") and rec["type"] in ("classe", "fonction", "methode"):
        sortie.append(message(f"Quels arguments accepte {nom} ?", [source(rec)],
                              {"reponse": f"La signature de {nom} est {nom}{rec['signature']} {cit}",
                               "symboles": [rec["id"]], "code": code}))
    for p, texte in list(params(rec["doc"]).items())[:3]:
        if p in ("kwargs", "args"):
            continue
        sortie.append(message(f"Que fait le paramètre {p} de {nom} ?", [source(rec, 1500)],
                              {"reponse": f"Le paramètre {p} de {nom} : {texte} {cit}",
                               "symboles": [rec["id"]], "code": ""}))
    return sortie


def exemple_inexistant(nom, role, voisin):
    return message(f"Comment utiliser {nom} pour {role} ?", [source(voisin, 400)],
                   {"reponse": f"{nom} n'existe pas dans marshmallow 4.4.0 : les sources fournies ne le mentionnent pas "
                               f"(seule {court(voisin['id'])} est documentée ici [{voisin['id']}#0]). Je ne peux pas inventer son usage.",
                    "symboles": [], "code": ""})


def main():
    rng = random.Random(GRAINE)
    corpus = [json.loads(l) for l in Path("data/corpus/marshmallow.jsonl").read_text(encoding="utf-8").splitlines()]
    corpus = [r for r in corpus if r["type"] != "module" and existe(court(r["id"]))]
    inventes = [(n, r) for n, r in INVENTES if not existe(n)]
    assert len(inventes) == len(INVENTES), [n for n, _ in INVENTES if existe(n)]

    rng.shuffle(corpus)
    rng.shuffle(inventes)
    # Test : symboles jamais vus à l'entraînement (≈ 20 %), et 6 noms inventés réservés.
    coupe = len(corpus) // 5
    test_syms, train_syms = corpus[:coupe], corpus[coupe:]
    inv_test, inv_train = inventes[:6], inventes[6:]

    def construire(symboles, inv, n):
        ex = [e for r in symboles for e in exemples_pour(r)]
        rng.shuffle(ex)
        refus = [exemple_inexistant(nom, role, rng.choice(symboles)) for nom, role in inv]
        nb_refus = min(len(refus), max(1, n // 5))
        return ex[: n - nb_refus] + refus[:nb_refus]

    train, test = construire(train_syms, inv_train, N_TRAIN), construire(test_syms, inv_test, N_TEST)
    assert len(train) == N_TRAIN and len(test) == N_TEST, (len(train), len(test))
    Path("data/lora").mkdir(parents=True, exist_ok=True)
    for nom, lot in (("train", train), ("test", test)):
        rng.shuffle(lot)
        with open(f"data/lora/{nom}.jsonl", "w", encoding="utf-8") as f:
            for i, e in enumerate(lot, 1):
                e = {"id": f"{nom}-{i:03d}", **e, "relu": False, "relu_par": ""}
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"train : {len(train)} exemples · test : {len(test)} exemples · "
          f"symboles test jamais vus à l'entraînement : {len(test_syms)}")


if __name__ == "__main__":
    main()
