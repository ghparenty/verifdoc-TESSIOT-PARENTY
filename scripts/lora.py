"""LoRA (lot 3) : apprendre à SmolLM2-360M-Instruct à répondre au format JSON {reponse, symboles, code}.

- Modèle : HuggingFaceTB/SmolLM2-360M-Instruct, en fp32 (mps si disponible, sinon CPU).
- LoRA (peft) : r=8, alpha=16, dropout 0.05, sur les projections d'attention q, k, v, o seulement
  (pas le MLP : le moins de paramètres possible). Attendu : 1 638 400 paramètres entraînables
  = 32 couches × 8 × [(960+960) q + (960+320) k + (960+320) v + (960+960) o].
- Données : data/lora/train.jsonl (150), 10 % mis de côté pour la validation (graine 2026).
  trl SFTTrainer, 3 époques, lots de 4, perte calculée sur toute la conversation (gabarit de chat).
  Évaluation sur la validation tous les 10 pas et à la fin.
- Avant / après : génération gloutonne (300 tokens max) sur les 30 exemples de data/lora/test.jsonl,
  avec les messages system + user de l'exemple → resultats/format.jsonl (configs "base" et "lora").

Sorties : resultats/lora_pertes.json, resultats/lora_pertes.png, resultats/format.jsonl,
          adaptateur dans sorties_lora/ (ignoré par git).

Usage : python scripts/lora.py              (entraînement complet)
        python scripts/lora.py --rapide     (essai : 2 pas, 2 exemples de test, sorties dans --dossier)
Évaluation : python evaluer.py format resultats/format.jsonl --bib marshmallow
"""
import argparse
import json
import random
import time
from pathlib import Path

import torch
from datasets import Dataset
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTConfig, SFTTrainer

RACINE = Path(__file__).resolve().parent.parent
MODELE = "HuggingFaceTB/SmolLM2-360M-Instruct"
GRAINE = 2026


def lire(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def generer(model, tok, exemples, appareil, max_new, lot=3):
    """Génération gloutonne par lots (padding à gauche). Renvoie [(sortie, latence_s par exemple)]."""
    tok.padding_side = "left"
    model.eval()
    sorties = []
    for i in range(0, len(exemples), lot):
        paquet = exemples[i:i + lot]
        prompts = [tok.apply_chat_template([m for m in e["messages"] if m["role"] != "assistant"],
                                           tokenize=False, add_generation_prompt=True) for e in paquet]
        enc = tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to(appareil)
        t0 = time.perf_counter()
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=max_new, do_sample=False,
                                 pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
        dt = (time.perf_counter() - t0) / len(paquet)
        for ligne in out[:, enc["input_ids"].shape[1]:]:
            sorties.append((tok.decode(ligne, skip_special_tokens=True).strip(), dt))
        print(f"  génération {min(i + lot, len(exemples))}/{len(exemples)}", flush=True)
    return sorties


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rapide", action="store_true", help="essai : 2 pas, 2 exemples de test")
    ap.add_argument("--dossier", default=str(RACINE / "resultats"), help="dossier des sorties json/png")
    ap.add_argument("--epoques", type=float, default=3)
    a = ap.parse_args()

    dossier = Path(a.dossier); dossier.mkdir(parents=True, exist_ok=True)
    appareil = "mps" if torch.backends.mps.is_available() else "cpu"
    random.seed(GRAINE); torch.manual_seed(GRAINE)
    print(f"appareil : {appareil}")

    train = lire(RACINE / "data/lora/train.jsonl")
    test = lire(RACINE / "data/lora/test.jsonl")
    random.Random(GRAINE).shuffle(train)
    n_val = round(0.1 * len(train))
    val, train = train[:n_val], train[n_val:]
    if a.rapide:
        train, val, test = train[:8], val[:4], test[:2]
    print(f"train {len(train)} · val {len(val)} · test {len(test)}")

    tok = AutoTokenizer.from_pretrained(MODELE)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(MODELE, dtype=torch.float32).to(appareil)
    max_new = 40 if a.rapide else 300

    longueurs = [len(tok(tok.apply_chat_template(e["messages"], tokenize=False), add_special_tokens=False)["input_ids"]) for e in train + val]
    print(f"tokens par exemple : max {max(longueurs)}, moyenne {sum(longueurs) / len(longueurs):.0f}")

    # ---- avant : modèle de base
    print("génération AVANT (base)")
    avant = generer(model, tok, test, appareil, max_new)

    if appareil == "mps":
        torch.mps.empty_cache()

    # ---- LoRA
    cfg_lora = LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05, bias="none", task_type="CAUSAL_LM",
                          target_modules=["q_proj", "k_proj", "v_proj", "o_proj"])
    model = get_peft_model(model, cfg_lora)
    model.print_trainable_parameters()
    n_entr = sum(p.numel() for p in model.parameters() if p.requires_grad)
    n_tot = sum(p.numel() for p in model.parameters())
    print(f"entraînables : {n_entr} (attendu 1 638 400) sur {n_tot}")

    def ds(ex):
        return Dataset.from_list([{"messages": e["messages"]} for e in ex])

    cfg = SFTConfig(
        output_dir=str(RACINE / "sorties_lora"),
        num_train_epochs=a.epoques,
        max_steps=2 if a.rapide else -1,
        per_device_train_batch_size=1, gradient_accumulation_steps=4,  # lot effectif de 4 (8 Go de RAM : OOM mps avec 4 d'un coup)
        per_device_eval_batch_size=1, gradient_checkpointing=True,
        learning_rate=2e-4, lr_scheduler_type="linear", warmup_steps=5,
        eval_strategy="steps", eval_steps=1 if a.rapide else 10,
        logging_steps=1 if a.rapide else 5,
        save_strategy="no", report_to="none", seed=GRAINE,
        max_length=max(longueurs) + 8,
        use_cpu=(appareil == "cpu"),
    )
    tok.padding_side = "right"
    trainer = SFTTrainer(model=model, args=cfg, train_dataset=ds(train), eval_dataset=ds(val),
                         processing_class=tok)
    t0 = time.perf_counter()
    trainer.train()
    duree = time.perf_counter() - t0
    fin_val = trainer.evaluate()
    print(f"durée d'entraînement : {duree:.0f} s · perte val finale : {fin_val['eval_loss']:.4f}")
    if not a.rapide:
        model.save_pretrained(RACINE / "sorties_lora")

    hist = trainer.state.log_history
    pertes = {
        "modele": MODELE, "lora": {"r": 8, "alpha": 16, "dropout": 0.05,
                                   "cibles": ["q_proj", "k_proj", "v_proj", "o_proj"]},
        "parametres_entrainables": n_entr, "parametres_total": n_tot,
        "epoques": a.epoques, "lot": 4, "lr": 2e-4, "appareil": appareil,
        "n_train": len(train), "n_val": len(val), "duree_s": round(duree, 1),
        "train": [{"pas": h["step"], "epoque": h.get("epoch"), "perte": h["loss"]} for h in hist if "loss" in h],
        "val": [{"pas": h["step"], "epoque": h.get("epoch"), "perte": h["eval_loss"]} for h in hist if "eval_loss" in h],
    }
    (dossier / "lora_pertes.json").write_text(json.dumps(pertes, ensure_ascii=False, indent=1), encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot([p["pas"] for p in pertes["train"]], [p["perte"] for p in pertes["train"]], label="train")
    ax.plot([p["pas"] for p in pertes["val"]], [p["perte"] for p in pertes["val"]], "o-", label="validation")
    ax.set_xlabel("pas"); ax.set_ylabel("perte (entropie croisée)")
    ax.set_title("LoRA r=8 (q,k,v,o) sur SmolLM2-360M-Instruct"); ax.legend(); fig.tight_layout()
    fig.savefig(dossier / "lora_pertes.png", dpi=120)

    # ---- après : modèle + adaptateur
    if appareil == "mps":
        torch.mps.empty_cache()
    print("génération APRÈS (lora)")
    apres = generer(model, tok, test, appareil, max_new)

    with open(dossier / "format.jsonl", "w", encoding="utf-8") as f:
        for conf, sorties in (("base", avant), ("lora", apres)):
            for e, (s, dt) in zip(test, sorties):
                f.write(json.dumps({"id": e["id"], "config": conf, "sortie": s, "latence_s": round(dt, 3)},
                                   ensure_ascii=False) + "\n")
    print(f"écrit : {dossier / 'format.jsonl'}, {dossier / 'lora_pertes.json'}, {dossier / 'lora_pertes.png'}")


if __name__ == "__main__":
    main()
