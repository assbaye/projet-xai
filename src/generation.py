"""Bloc 7 – Génération des explications démocratisées par un LLM.

Pour un LLM donné, produit une explication par combinaison :
    instance (15 d'évaluation, ou les 3 de réglage)
  x type d'explication XAI (shap_lime, anchors, dice)
  x niveau de prompt (N1, N2, N3 pour chacun des 3 profils)
soit 15 x 3 x 5 = 225 appels pour une campagne complète.

Tous les appels passent par `src.llm_client.call_llm` (cache disque, retries sur 429, journal
logs/llm_calls.jsonl). Une réponse déjà en cache n'est pas rappelée : relancer la commande après une
interruption (quota, coupure réseau) reprend là où elle s'était arrêtée.

Sortie : outputs/generations/<fournisseur>__<modele>.jsonl, une ligne par explication, réécrit à
chaque exécution avec toutes les explications disponibles pour ce modèle.

Exemples :
    python -m src.generation --provider gemini --model gemini-2.5-flash --dry-run
    python -m src.generation --provider gemini --model gemini-2.5-flash --jeu reglage --types anchors
    python -m src.generation --provider mistral --model mistral-small-latest --pause 2
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.data_dictionary import CLASSES                     # noqa: E402
from src.prompts import DOSSIER as PROMPTS, PROFILS, construire  # noqa: E402
from src.xai_serialize import charger, decrire_instance, decrire_prediction, serialiser  # noqa: E402

INST = ROOT / "outputs" / "instances"
XAI = ROOT / "outputs" / "xai"
SORTIE = ROOT / "outputs" / "generations"

# type d'explication -> méthodes XAI transmises au LLM
TYPES = {"shap_lime": ("shap", "lime"), "anchors": ("anchors",), "dice": ("dice",)}
NIVEAUX = ["n1", "n2"] + [f"n3_{p}" for p in PROFILS]
TEMPERATURE = 0.2


def charger_instances(jeu: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Variables d'origine et métadonnées (classe prédite, probabilités) indexées par id_instance."""
    fichiers = {"evaluation": ["evaluation"], "reglage": ["reglage"], "tout": ["evaluation", "reglage"]}[jeu]
    var = pd.concat([pd.read_csv(INST / f"instances_{f}_variables.csv") for f in fichiers]).set_index("id_instance")
    meta = pd.concat([pd.read_csv(INST / f"instances_{f}.csv") for f in fichiers]).set_index("id_instance")
    return var, meta


def fichiers_prompt(niveau: str) -> list[str]:
    """Fichiers de prompts/ utilisés par un niveau (pour la version)."""
    base = ["description_modele.txt"]
    if niveau == "n1":
        return base + ["n1_systeme.txt", "n1_utilisateur.txt"]
    noms = base + ["n2_systeme.txt", "n2_utilisateur.txt", "theorie_domaine.txt"]
    if niveau.startswith("n3_"):
        noms.append(f"n3_{niveau[3:]}.txt")
    return noms


def version_prompt(niveau: str) -> str:
    """Ex. "n2_1a2b3c4d" : le suffixe change dès qu'un des fichiers utilisés change."""
    h = hashlib.sha256()
    for nom in fichiers_prompt(niveau):
        h.update((PROMPTS / nom).read_bytes())
    return f"{niveau}_{h.hexdigest()[:8]}"


def slug(texte: str) -> str:
    return re.sub(r"[^a-zA-Z0-9.-]+", "-", texte).strip("-")


def plan(ids: list[str], types: list[str], niveaux: list[str]) -> list[tuple[str, str, str]]:
    """Ordre des appels : instance, puis type, puis niveau."""
    return [(i, t, n) for i in ids for t in types for n in niveaux]


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", required=True, help="groq, mistral, gemini, openrouter, cerebras, deepseek")
    ap.add_argument("--model", required=True, help="identifiant exact du modèle chez le fournisseur")
    ap.add_argument("--jeu", default="evaluation", choices=["evaluation", "reglage", "tout"])
    ap.add_argument("--instances", nargs="*", help="sous-ensemble d'identifiants (ex. E01 E02)")
    ap.add_argument("--types", nargs="*", default=list(TYPES), choices=list(TYPES))
    ap.add_argument("--niveaux", nargs="*", default=NIVEAUX, choices=NIVEAUX)
    ap.add_argument("--pause", type=float, default=7.0,
                    help="secondes d'attente après chaque appel non mis en cache (quotas gratuits)")
    ap.add_argument("--limite", type=int, default=None, help="nombre maximal de nouveaux appels")
    ap.add_argument("--dry-run", action="store_true", help="affiche le plan sans appeler le LLM")
    args = ap.parse_args(argv)

    var, meta = charger_instances(args.jeu)
    ids = args.instances or list(var.index)
    xai = {m: charger(XAI, m) for m in ("shap", "lime", "anchors", "dice")}
    modele = (PROMPTS / "description_modele.txt").read_text(encoding="utf-8").strip()

    taches, ignorees = [], []
    for id_i, type_x, niveau in plan(ids, args.types, args.niveaux):
        methodes = {m: xai[m].get(id_i) for m in TYPES[type_x]}
        if not any(methodes.values()):
            ignorees.append((id_i, type_x))
            continue
        taches.append((id_i, type_x, niveau, methodes))

    print(f"{args.provider} / {args.model} : {len(taches)} explications prévues "
          f"({len(ids)} instances x {len(args.types)} types x {len(args.niveaux)} niveaux)")
    if ignorees:
        print(f"  {len(ignorees)} explications ignorées faute de sortie XAI pour : "
              f"{', '.join(sorted({f'{t} ({i})' for i, t in ignorees}))}")
    if args.dry_run:
        id_i, type_x, niveau, methodes = taches[0]
        champs = {"modele": modele, "instance": "...", "prediction": "...", "xai": serialiser(id_i, **methodes)}
        s, u = construire(niveau[:2], champs, profil=niveau[3:] or None)
        print(f"  exemple ({id_i}, {type_x}, {niveau}, version {version_prompt(niveau)}) :"
              f" {len((s + u).split())} mots hors instance")
        return

    from src.llm_client import call_llm   # importé ici : --dry-run fonctionne sans clé ni réseau

    SORTIE.mkdir(parents=True, exist_ok=True)
    fichier = SORTIE / f"{slug(args.provider)}__{slug(args.model)}.jsonl"
    anciens = {}
    if fichier.exists():
        for ligne in fichier.read_text(encoding="utf-8").splitlines():
            r = json.loads(ligne)
            anciens[(r["instance"], r["type"], r["niveau"])] = r

    nouveaux = echecs = 0
    for k, (id_i, type_x, niveau, methodes) in enumerate(taches, 1):
        if args.limite is not None and nouveaux >= args.limite:
            print(f"limite de {args.limite} nouveaux appels atteinte")
            break
        m = meta.loc[id_i]
        champs = {
            "modele": modele,
            "instance": decrire_instance(var.loc[id_i]),
            "prediction": decrire_prediction(m["classe_predite"], {c: m[f"proba_{c}"] for c in CLASSES}),
            "xai": serialiser(id_i, **methodes),
        }
        profil = niveau[3:] if niveau.startswith("n3_") else None
        systeme, utilisateur = construire(niveau[:2], champs, profil=profil)
        version = version_prompt(niveau)
        tag = f"instance={id_i};type={type_x};niveau={niveau}"
        try:
            rep = call_llm(args.provider, args.model, systeme, utilisateur, temperature=TEMPERATURE,
                           prompt_version=version, tag=tag)
        except Exception as e:                          # quota épuisé, erreur 5xx... : on continue
            echecs += 1
            print(f"[{k}/{len(taches)}] {tag} : ÉCHEC {type(e).__name__} : {str(e)[:150]}")
            time.sleep(args.pause)
            continue
        anciens[(id_i, type_x, niveau)] = {
            "instance": id_i, "type": type_x, "niveau": niveau, "profil": profil,
            "provider": args.provider, "model": args.model, "temperature": TEMPERATURE,
            "prompt_version": version, "date": rep["record"]["date"],
            "classe_predite": m["classe_predite"], "classe_reelle": m["classe_reelle"],
            "explication": rep["text"],
        }
        if not rep["cached"]:
            nouveaux += 1
            print(f"[{k}/{len(taches)}] {tag} : {len(rep['text'].split())} mots")
            time.sleep(args.pause)

    lignes = sorted(anciens.values(), key=lambda r: (r["instance"], r["type"], NIVEAUX.index(r["niveau"])))
    fichier.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in lignes), encoding="utf-8")
    print(f"{nouveaux} nouveaux appels, {echecs} échecs ; {len(lignes)} explications dans "
          f"{fichier.relative_to(ROOT)}")
    if echecs:
        print("Relancer la même commande pour compléter (les réponses obtenues sont en cache).")


if __name__ == "__main__":
    main()
