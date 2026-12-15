"""Tire 30 explications (10 par generateur, graine 42) pour la relecture humaine, en aveugle.

Produit :
  outputs/humain/relecture_30.csv   fichier a donner aux relecteurs (ni generateur, ni niveau, ni notes du juge)
  outputs/humain/relecture_30.md    meme contenu, lisible
  outputs/humain/cle_relecture.csv  CLE (generateur, niveau) : ne pas la montrer aux relecteurs avant la fin
"""
import csv, json, random, re
from pathlib import Path

FICHIERS = [
    "outputs/generations/openrouter__meta-muse-ember-1.1-free.jsonl",
    "outputs/generations/gemini__gemini-2.5-flash.jsonl",
    "outputs/generations/deepseek__deepseek-flash.jsonl",
]
PAR_GENERATEUR = 10
GRAINE = 42
METHODE = {"shap_lime": "shap", "anchors": "anchor", "dice": "dice"}
DESTINATAIRE = {
    "n3_etudiant": "un étudiant",
    "n3_parents": "les parents ou la famille de l'étudiant",
    "n3_enseignant": "l'enseignant référent",
}
CRITERES = ["fidelite", "absence_hallucination", "respect_theorie", "adequation_profil", "actionnabilite"]


def xai_du_type(instance, type_):
    texte = Path(f"outputs/xai/{instance}.txt").read_text(encoding="utf-8")
    balise = {"shap_lime": "shap", "anchors": "anchors", "dice": "contrefactuel"}[type_]
    m = re.search(rf"<{balise}[ >].*?</{balise}>", texte, flags=re.S)
    return m.group(0).strip() if m else texte.strip()


def main():
    rng = random.Random(GRAINE)
    tirage = []
    for f in FICHIERS:
        recs, vus = [], set()
        for ligne in open(f, encoding="utf-8"):
            r = json.loads(ligne)
            cle = (r["instance"], r["type"], r["niveau"])
            if r["instance"].startswith("E") and cle not in vus and r.get("explication"):
                vus.add(cle)
                recs.append(r)
        tirage += rng.sample(recs, PAR_GENERATEUR)
    rng.shuffle(tirage)  # ordre melange : on ne devine pas le generateur par la position

    Path("outputs/humain").mkdir(parents=True, exist_ok=True)
    entetes = ["id", "instance", "classe_reelle", "classe_predite", "destinataire",
               "sortie_xai_reference", "explication_a_noter"] + CRITERES + ["commentaire"]
    md = ["# Relecture en aveugle (30 explications)\n",
          "Notes de 1 à 5 sur cinq critères (grille du sujet). Ne pas regarder les notes du juge.\n"]
    with open("outputs/humain/relecture_30.csv", "w", newline="", encoding="utf-8-sig") as fa, \
         open("outputs/humain/cle_relecture.csv", "w", newline="", encoding="utf-8-sig") as fk:
        wa, wk = csv.writer(fa), csv.writer(fk)
        wa.writerow(entetes)
        wk.writerow(["id", "instance", "type", "niveau", "generateur"])
        for i, r in enumerate(tirage, 1):
            ident = f"A{i:02d}"
            dest = DESTINATAIRE.get(r["niveau"], "un lecteur non spécialiste, sans profil particulier")
            xai = xai_du_type(r["instance"], r["type"])
            wa.writerow([ident, r["instance"], r["classe_reelle"], r["classe_predite"], dest, xai,
                         r["explication"]] + [""] * (len(CRITERES) + 1))
            wk.writerow([ident, r["instance"], r["type"], r["niveau"], f'{r["provider"]}/{r["model"]}'])
            md.append(f"\n---\n\n## {ident} (instance {r['instance']})\n\n"
                      f"Classe réelle : {r['classe_reelle']} · classe prédite : {r['classe_predite']} · "
                      f"destinataire : {dest}\n\n**Sortie XAI de référence**\n\n```\n{xai}\n```\n\n"
                      f"**Explication à noter**\n\n{r['explication']}\n")
    Path("outputs/humain/relecture_30.md").write_text("\n".join(md), encoding="utf-8")
    print(f"{len(tirage)} explications tirées -> outputs/humain/relecture_30.csv, .md et cle_relecture.csv")


if __name__ == "__main__":
    main()
