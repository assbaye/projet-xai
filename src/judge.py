"""Bloc 8 – LLM-juge : note chaque explication produite par les générateurs.

Pour chaque explication de outputs/generations/*.jsonl, le juge reçoit, SANS savoir quel modèle, quel
niveau de prompt ni quelle méthode l'a produite : la description du modèle, l'instance, la prédiction,
la sortie XAI de référence, la théorie du domaine, le destinataire et l'explication à évaluer. Il répond
par un objet JSON (affirmations vérifiées + 5 notes de 1 à 5), à température 0.

Sortie : outputs/judge/<fournisseur>__<modele>.jsonl, une ligne par explication jugée, lue par le dashboard.

Exemples :
    python -m src.judge --provider openrouter --model <modele-du-juge> --dry-run
    python -m src.judge --provider openrouter --model <modele-du-juge> --jeu reglage --limite 5
    python -m src.judge --provider openrouter --model <modele-du-juge> --pause 2

Le juge doit être d'une famille différente des générateurs (ici : Meta, Google, Mistral). Les réponses déjà
obtenues sont en cache : relancer la même commande après une interruption reprend là où elle s'était arrêtée.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.generation import TYPES, XAI, charger_instances, slug          # noqa: E402
from src.prompts import DOSSIER as PROMPTS, construire_juge             # noqa: E402
from src.xai_serialize import charger, decrire_instance, decrire_prediction, serialiser  # noqa: E402

GENERATIONS = ROOT / "outputs" / "generations"
SORTIE = ROOT / "outputs" / "judge"
CRITERES = ["fidelite", "absence_hallucination", "respect_theorie", "adequation_profil", "actionnabilite"]
TEMPERATURE = 0.0
DESTINATAIRES = {
    "etudiant": "l'étudiant concerné",
    "parents": "les parents de l'étudiant",
    "enseignant": "l'enseignant référent de l'étudiant",
    None: "un lecteur non spécialiste, sans profil particulier",
}
RAPPEL_JSON = "\n\nRappel : réponds uniquement par un objet JSON valide, sans aucun texte avant ni après."


def version_juge() -> str:
    """Ex. "juge_1a2b3c4d" : change dès qu'un fichier du juge change."""
    h = hashlib.sha256()
    for nom in ("juge_systeme.txt", "juge_utilisateur.txt", "theorie_domaine.txt"):
        h.update((PROMPTS / nom).read_bytes())
    return f"juge_{h.hexdigest()[:8]}"


def extraire_json(texte: str) -> dict | None:
    """Premier objet JSON de la réponse (tolère les balises ```json et du texte autour)."""
    t = re.sub(r"```(?:json)?", "", texte or "")
    debut, fin = t.find("{"), t.rfind("}")
    if debut < 0 or fin <= debut:
        return None
    try:
        obj = json.loads(t[debut:fin + 1])
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def lire_reponse(obj: dict) -> dict | None:
    """Notes (1 à 5), justifications, comptage des verdicts et erreurs graves ; None si incomplet."""
    notes_brutes = obj.get("notes")
    if not isinstance(notes_brutes, dict):
        return None
    scores, justifs = {}, {}
    for c in CRITERES:
        v = notes_brutes.get(c)
        note, just = (v.get("note"), v.get("justification", "")) if isinstance(v, dict) else (v, "")
        try:
            note = int(round(float(note)))
        except (TypeError, ValueError):
            return None
        if not 1 <= note <= 5:
            return None
        scores[c], justifs[c] = note, str(just)
    verdicts = [a.get("verdict") for a in obj.get("affirmations", []) if isinstance(a, dict)]
    erreurs = obj.get("erreurs_graves", [])
    erreurs = [str(e) for e in erreurs] if isinstance(erreurs, list) else [str(erreurs)]
    return {
        "scores": scores,
        "justifications": justifs,
        "n_affirmations": len(verdicts),
        "n_correctes": verdicts.count("correcte"),
        "n_incorrectes": verdicts.count("incorrecte"),
        "n_non_verifiables": verdicts.count("non_verifiable"),
        "n_erreurs_graves": len(erreurs),
        "erreurs_graves": erreurs,
    }


def lire_generations(fichiers: list[Path], jeu: str, ids: list[str] | None) -> list[dict]:
    prefixes = {"evaluation": ("E",), "reglage": ("R",), "tout": ("E", "R")}[jeu]
    out = []
    for f in fichiers:
        for ligne in f.read_text(encoding="utf-8").splitlines():
            if ligne.strip():
                r = json.loads(ligne)
                if r["instance"].startswith(prefixes) and (not ids or r["instance"] in ids):
                    out.append(r)
    return out


def cle(r: dict) -> tuple:
    return (r["provider"], r["model"], r["instance"], r["type"], r["niveau"])


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", required=True, help="fournisseur du JUGE")
    ap.add_argument("--model", required=True, help="modèle du JUGE (famille différente des générateurs)")
    ap.add_argument("--generations", nargs="*", help="fichiers .jsonl à juger (défaut : tous ceux de outputs/generations)")
    ap.add_argument("--jeu", default="evaluation", choices=["evaluation", "reglage", "tout"])
    ap.add_argument("--instances", nargs="*", help="sous-ensemble d'identifiants (ex. E01 E02)")
    ap.add_argument("--pause", type=float, default=2.0, help="secondes d'attente après chaque appel non mis en cache")
    ap.add_argument("--limite", type=int, default=None, help="nombre maximal de nouveaux appels")
    ap.add_argument("--essais", type=int, default=6, help="tentatives par appel non mis en cache (1 = une seule, sans attente)")
    ap.add_argument("--dry-run", action="store_true", help="affiche le plan et un prompt sans appeler le LLM")
    args = ap.parse_args(argv)

    fichiers = [Path(f) for f in args.generations] if args.generations else sorted(GENERATIONS.glob("*.jsonl"))
    if not fichiers:
        sys.exit("Aucun fichier de génération trouvé dans outputs/generations/.")
    gens = lire_generations(fichiers, args.jeu, args.instances)
    var, meta = charger_instances(args.jeu)
    xai = {m: charger(XAI, m) for m in ("shap", "lime", "anchors", "dice")}
    modele = (PROMPTS / "description_modele.txt").read_text(encoding="utf-8").strip()
    version = version_juge()

    par_generateur: dict[str, int] = {}
    for r in gens:
        g = f"{r['provider']} / {r['model']}"
        par_generateur[g] = par_generateur.get(g, 0) + 1
    print(f"juge {args.provider} / {args.model} ({version}) : {len(gens)} explications à juger")
    for g, n in sorted(par_generateur.items()):
        print(f"  - {g} : {n}")
    memes = [g for g in par_generateur if g == f"{args.provider} / {args.model}"]
    if memes:
        print("  ATTENTION : le juge est aussi un générateur (" + ", ".join(memes) + ") : biais d'auto-préférence.")

    def prompt_pour(r: dict) -> tuple[str, str]:
        id_i = r["instance"]
        m = meta.loc[id_i]
        methodes = {x: xai[x].get(id_i) for x in TYPES[r["type"]]}
        champs = {
            "modele": modele,
            "instance": decrire_instance(var.loc[id_i]),
            "prediction": decrire_prediction(m["classe_predite"], {c: m[f"proba_{c}"] for c in ("Dropout", "Enrolled", "Graduate")}),
            "xai": serialiser(id_i, **methodes),
            "profil_nom": DESTINATAIRES.get(r.get("profil")),
            "explication": r["explication"],
        }
        return construire_juge(champs)

    if args.dry_run:
        if gens:
            s, u = prompt_pour(gens[0])
            restes = sorted(set(re.findall(r"\{[a-z_]+\}", s + u)))
            print(f"exemple ({gens[0]['instance']}, {gens[0]['type']}, {gens[0]['niveau']}) : "
                  f"{len((s + u).split())} mots ; champs non remplis : {restes or 'aucun'}")
        return

    from src.llm_client import call_llm   # importé ici : --dry-run fonctionne sans clé ni réseau

    SORTIE.mkdir(parents=True, exist_ok=True)
    fichier = SORTIE / f"{slug(args.provider)}__{slug(args.model)}.jsonl"
    anciens: dict[tuple, dict] = {}
    if fichier.exists():
        for ligne in fichier.read_text(encoding="utf-8").splitlines():
            if ligne.strip():
                j = json.loads(ligne)
                anciens[(j["gen_provider"], j["gen_model"], j["instance"], j["type"], j["niveau"])] = j

    def ecrire() -> None:
        lignes = sorted(anciens.values(), key=lambda j: (j["generateur"], j["instance"], j["type"], j["niveau"]))
        fichier.write_text("".join(json.dumps(j, ensure_ascii=False) + "\n" for j in lignes), encoding="utf-8")

    nouveaux = echecs = illisibles = 0
    for k, r in enumerate(gens, 1):
        if args.limite is not None and nouveaux >= args.limite:
            print(f"limite de {args.limite} nouveaux appels atteinte")
            break
        tag = f"juge;instance={r['instance']};type={r['type']};niveau={r['niveau']};gen={slug(r['model'])}"
        systeme, utilisateur = prompt_pour(r)
        try:
            rep = call_llm(args.provider, args.model, systeme, utilisateur, temperature=TEMPERATURE,
                           prompt_version=version, tag=tag, max_retries=args.essais)
            lu = lire_reponse(extraire_json(rep["text"]) or {})
            if lu is None:                      # réponse illisible : un seul nouvel essai, JSON rappelé
                rep = call_llm(args.provider, args.model, systeme, utilisateur + RAPPEL_JSON,
                               temperature=TEMPERATURE, prompt_version=version + "_retry", tag=tag + ";retry", max_retries=args.essais)
                lu = lire_reponse(extraire_json(rep["text"]) or {})
        except Exception as e:                  # quota épuisé, erreur 5xx... : on continue
            echecs += 1
            print(f"[{k}/{len(gens)}] {tag} : ÉCHEC {type(e).__name__} : {str(e)[:150]}")
            time.sleep(args.pause)
            continue
        if lu is None:
            illisibles += 1
            print(f"[{k}/{len(gens)}] {tag} : réponse illisible, non enregistrée")
            continue
        anciens[cle(r)] = {
            "instance": r["instance"], "type": r["type"], "niveau": r["niveau"], "profil": r.get("profil"),
            "generateur": f"{r['provider']} / {r['model']}", "gen_provider": r["provider"], "gen_model": r["model"],
            "juge": f"{args.provider} / {args.model}", "version_juge": version, "temperature": TEMPERATURE,
            "classe_predite": r.get("classe_predite"), "classe_reelle": r.get("classe_reelle"),
            **lu,
        }
        if not rep["cached"]:
            nouveaux += 1
            moy = sum(lu["scores"].values()) / len(CRITERES)
            print(f"[{k}/{len(gens)}] {tag} : moyenne {moy:.1f}, {lu['n_incorrectes']} affirmation(s) incorrecte(s)")
            time.sleep(args.pause)
            if nouveaux % 25 == 0:
                ecrire()

    ecrire()
    print(f"{nouveaux} nouveaux appels, {echecs} échecs, {illisibles} réponses illisibles ; "
          f"{len(anciens)} explications jugées dans {fichier.relative_to(ROOT)}")
    if echecs or illisibles:
        print("Relancer la même commande pour compléter (les réponses obtenues sont en cache).")


if __name__ == "__main__":
    main()
