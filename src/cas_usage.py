"""Bloc 10 – Cas d'usage synthétique (sujet, étape 9).

Un utilisateur fictif est construit à partir d'une des 15 instances d'évaluation. Pour chacun des
trois destinataires (étudiant, parents, enseignant référent) on déroule :
1. la prédiction ;
2. l'explication reçue : celle déjà produite par la campagne de génération (type shap_lime,
   niveau N3 du profil), relue dans outputs/generations/ et non régénérée ;
3. trois questions de suivi et les réponses du système.

Les réponses de suivi sont produites par le même LLM, avec le prompt N3 du profil complété par
prompts/suivi_systeme.txt et prompts/suivi_utilisateur.txt. Le LLM reçoit les trois sorties XAI
(SHAP, Anchors, contrefactuel) pour pouvoir répondre à « qu'est-ce que je peux changer ? », et les
échanges précédents du même destinataire (conversation). Tous les appels passent par call_llm
(cache, journal logs/llm_calls.jsonl).

Sorties :
    outputs/cas_usage/<instance>__<fournisseur>__<modele>.json   transcription complète
    outputs/cas_usage/<instance>__<fournisseur>__<modele>.md     même contenu, lisible

Exemple :
    python -m src.cas_usage --provider deepseek --model deepseek-flash --instance E02
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.data_dictionary import CLASSES                     # noqa: E402
from src.generation import TEMPERATURE, charger_instances, fichiers_prompt, slug, version_prompt  # noqa: E402
from src.juge import DESTINATAIRES, GENERATIONS, XAI        # noqa: E402
from src.prompts import DOSSIER as PROMPTS, PROFILS, construire  # noqa: E402
from src.xai_serialize import charger, classe_fr, decrire_instance, decrire_prediction, serialiser  # noqa: E402

SORTIE = ROOT / "outputs" / "cas_usage"
FICHIERS_SUIVI = ("suivi_systeme.txt", "suivi_utilisateur.txt")

QUESTIONS = {
    "etudiant": [
        "Pourquoi moi ?",
        "Qu'est-ce que je peux changer ?",
        "Est-ce que je vais échouer ?",
    ],
    "parents": [
        "Pourquoi notre fils est-il considéré comme à risque ?",
        "Le fait que sa mère soit étudiante joue contre lui ? Qu'est-ce qu'on peut y faire ?",
        "Comment pouvons-nous l'aider concrètement sans lui mettre la pression ?",
    ],
    "enseignant": [
        "Quels éléments de son dossier expliquent ce signalement ?",
        "Quelles actions puis-je proposer dès ce semestre ?",
        "Quelle confiance puis-je accorder à cette prédiction ?",
    ],
}


def lire(nom: str) -> str:
    return (PROMPTS / nom).read_text(encoding="utf-8").strip()


def version_suivi(profil: str) -> str:
    """Ex. "suivi_etudiant_1a2b3c4d" : change dès qu'un des fichiers utilisés change."""
    h = hashlib.sha256()
    for nom in fichiers_prompt(f"n3_{profil}") + list(FICHIERS_SUIVI):
        h.update((PROMPTS / nom).read_bytes())
    return f"suivi_{profil}_{h.hexdigest()[:8]}"


def explication_recue(provider: str, model: str, instance: str, profil: str) -> dict:
    fichier = GENERATIONS / f"{slug(provider)}__{slug(model)}.jsonl"
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        r = json.loads(ligne)
        if (r["instance"], r["type"], r["niveau"]) == (instance, "shap_lime", f"n3_{profil}"):
            if r["prompt_version"] != version_prompt(r["niveau"]):
                print(f"attention : explication {profil} produite avec la version {r['prompt_version']} "
                      f"des prompts (actuelle : {version_prompt(r['niveau'])})")
            return r
    raise SystemExit(f"explication introuvable dans {fichier.name} pour {instance} / n3_{profil} : "
                     "lancer d'abord src.generation")


def markdown(t: dict) -> str:
    l = [f"# Cas d'usage synthétique : instance {t['instance']}", "",
         f"Générateur : {t['provider']} / {t['model']}, température {t['temperature']}.", "",
         "## Prédiction", "", t["prediction"], "",
         f"Classe réelle (inconnue du système au moment de la prédiction) : {classe_fr(t['classe_reelle'])}.", ""]
    for p in t["destinataires"]:
        l += [f"## {p['profil'].capitalize()}", "", f"*Destinataire : {p['destinataire']}*", "",
              "### Explication reçue", "", p["explication"].strip(), ""]
        for k, e in enumerate(p["suivi"], 1):
            l += [f"### Question {k} : {e['question']}", "", e["reponse"].strip(), ""]
    return "\n".join(l)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--instance", default="E02")
    args = ap.parse_args(argv)

    from src.llm_client import call_llm   # importé ici : l'aide fonctionne sans clé ni réseau

    var, meta = charger_instances("evaluation")
    i = args.instance
    m = meta.loc[i]
    xai = {x: charger(XAI, x).get(i) for x in ("shap", "lime", "anchors", "dice")}
    champs = {
        "modele": lire("description_modele.txt"),
        "instance": decrire_instance(var.loc[i]),
        "prediction": decrire_prediction(m["classe_predite"], {c: m[f"proba_{c}"] for c in CLASSES}),
        "xai": serialiser(i, shap=xai["shap"], anchors=xai["anchors"], dice=xai["dice"]),
    }

    transcription = {"instance": i, "provider": args.provider, "model": args.model, "temperature": TEMPERATURE,
                     "prediction": champs["prediction"], "classe_reelle": m["classe_reelle"], "destinataires": []}
    for profil in PROFILS:
        recue = explication_recue(args.provider, args.model, i, profil)
        systeme, _ = construire("n3", champs, profil=profil)
        systeme += "\n\n" + lire("suivi_systeme.txt")
        version = version_suivi(profil)
        echanges = []
        for q in QUESTIONS[profil]:
            precedents = "\n\n".join(f"Question : {e['question']}\nRéponse : {e['reponse']}" for e in echanges)
            utilisateur = lire("suivi_utilisateur.txt")
            for cle, valeur in {**champs, "theorie": lire("theorie_domaine.txt"), "explication": recue["explication"],
                                "echanges": precedents or "(aucun)", "question": q}.items():
                utilisateur = utilisateur.replace("{" + cle + "}", str(valeur))
            rep = call_llm(args.provider, args.model, systeme, utilisateur, temperature=TEMPERATURE,
                           prompt_version=version, tag=f"cas_usage;instance={i};profil={profil};question={len(echanges) + 1}")
            echanges.append({"question": q, "reponse": rep["text"], "prompt_version": version,
                             "date": rep["record"]["date"]})
            print(f"{profil} / {q} : {len(rep['text'].split())} mots{' (cache)' if rep['cached'] else ''}")
        transcription["destinataires"].append({
            "profil": profil, "destinataire": DESTINATAIRES[profil],
            "explication": recue["explication"], "explication_prompt_version": recue["prompt_version"],
            "suivi": echanges,
        })

    SORTIE.mkdir(parents=True, exist_ok=True)
    nom = f"{i}__{slug(args.provider)}__{slug(args.model)}"
    (SORTIE / f"{nom}.json").write_text(json.dumps(transcription, ensure_ascii=False, indent=2), encoding="utf-8")
    (SORTIE / f"{nom}.md").write_text(markdown(transcription), encoding="utf-8")
    print(f"écrit : outputs/cas_usage/{nom}.json et .md")


if __name__ == "__main__":
    main()
