"""Bloc 8 - Agrégats des notes du juge (section 6.3 du rapport : comparaison des générateurs).

Lit un fichier de notes produit par src/judge.py (outputs/judge/<fournisseur>__<modèle>.jsonl) et calcule :
  - par générateur : moyenne et écart-type de chaque critère, score de cohérence
    (affirmations correctes / affirmations vérifiables), part des explications avec au moins
    une affirmation incorrecte, part des explications avec au moins une erreur grave ;
  - les mêmes moyennes par générateur et niveau, et par générateur et type de sortie XAI ;
  - un test de Kruskal-Wallis par critère (les trois générateurs ont-ils la même distribution de notes ?).

Les résultats vont dans outputs/judge/agregats/ (CSV) avec un résumé lisible (resume.md).

Usage :
    python src/agregats_juge.py                                  # le seul fichier présent dans outputs/judge
    python src/agregats_juge.py --juge outputs/judge/nvidia__z-ai-glm-5.3-flash.jsonl
    python src/agregats_juge.py --exclure qwen                   # écarte un générateur (sous-chaîne)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import kruskal

ROOT = Path(__file__).resolve().parent.parent
JUGE = ROOT / "outputs" / "judge"
CRITERES = ["fidelite", "absence_hallucination", "respect_theorie", "adequation_profil", "actionnabilite"]
NIVEAUX = ["n1", "n2", "n3_etudiant", "n3_parents", "n3_enseignant"]
# La campagne Qwen a été faite avec les anciens prompts et n'est pas complète : elle est exclue par défaut.
EXCLUS_DEFAUT = ["qwen"]


def charger(fichier: Path, exclure: list[str]) -> pd.DataFrame:
    lignes = [json.loads(l) for l in fichier.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not lignes:
        sys.exit(f"{fichier} est vide.")
    df = pd.DataFrame(lignes)
    notes = pd.json_normalize(df["scores"].tolist())[CRITERES]
    df = pd.concat([df.drop(columns="scores").reset_index(drop=True), notes], axis=1)
    if exclure:
        garde = ~df["generateur"].str.lower().apply(lambda g: any(x.lower() in g for x in exclure))
        df = df[garde].reset_index(drop=True)
    df["moyenne_5"] = df[CRITERES].mean(axis=1)
    verifiables = df["n_correctes"] + df["n_incorrectes"]
    df["coherence"] = (df["n_correctes"] / verifiables).where(verifiables > 0)
    df["au_moins_une_incorrecte"] = df["n_incorrectes"] > 0
    df["au_moins_une_erreur_grave"] = df["n_erreurs_graves"] > 0
    return df


def resume(df: pd.DataFrame, groupes: list[str]) -> pd.DataFrame:
    """Moyenne ± écart-type des critères, cohérence et taux d'erreurs pour chaque groupe."""
    g = df.groupby(groupes, sort=False)
    out = g.size().rename("n").to_frame()
    for c in CRITERES + ["moyenne_5"]:
        out[f"{c}_moy"] = g[c].mean()
        out[f"{c}_et"] = g[c].std()
    out["coherence_moy"] = g["coherence"].mean()
    out["part_incorrecte"] = g["au_moins_une_incorrecte"].mean()
    out["part_erreur_grave"] = g["au_moins_une_erreur_grave"].mean()
    return out.round(3).reset_index()


def tests(df: pd.DataFrame) -> pd.DataFrame:
    """Kruskal-Wallis par critère entre générateurs (notes ordinales, pas d'hypothèse de normalité)."""
    gens = sorted(df["generateur"].unique())
    lignes = []
    for c in CRITERES + ["moyenne_5", "coherence"]:
        echantillons = [df.loc[df["generateur"] == g, c].dropna() for g in gens]
        if len(gens) < 2 or any(len(e) == 0 for e in echantillons):
            continue
        try:
            h, p = kruskal(*echantillons)
        except ValueError:          # toutes les notes identiques : aucun écart à tester
            h, p = 0.0, 1.0
        lignes.append({"critere": c, "H": round(h, 3), "p_valeur": round(p, 4)})
    return pd.DataFrame(lignes)


def tableau_md(df: pd.DataFrame, colonnes: list[str]) -> str:
    entete = "| " + " | ".join(colonnes) + " |"
    sep = "|" + "|".join("---" for _ in colonnes) + "|"
    corps = ["| " + " | ".join(str(v) for v in ligne) + " |" for ligne in df[colonnes].itertuples(index=False)]
    return "\n".join([entete, sep, *corps])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--juge", help="fichier .jsonl du juge (défaut : le seul présent dans outputs/judge)")
    ap.add_argument("--exclure", nargs="*", default=EXCLUS_DEFAUT,
                    help="générateurs à écarter (sous-chaîne du nom) ; --exclure sans valeur pour tout garder")
    ap.add_argument("--sortie", default=str(JUGE / "agregats"))
    args = ap.parse_args()

    if args.juge:
        fichier = Path(args.juge)
    else:
        fichiers = sorted(JUGE.glob("*.jsonl"))
        if len(fichiers) != 1:
            sys.exit(f"{len(fichiers)} fichiers dans {JUGE} : préciser --juge.")
        fichier = fichiers[0]
    df = charger(fichier, args.exclure)
    sortie = Path(args.sortie)
    sortie.mkdir(parents=True, exist_ok=True)

    par_gen = resume(df, ["generateur"]).sort_values("moyenne_5_moy", ascending=False)
    par_niveau = resume(df, ["generateur", "niveau"])
    par_niveau["ordre"] = par_niveau["niveau"].map({n: i for i, n in enumerate(NIVEAUX)})
    par_niveau = par_niveau.sort_values(["generateur", "ordre"]).drop(columns="ordre")
    par_type = resume(df, ["generateur", "type"]).sort_values(["generateur", "type"])
    kw = tests(df)

    par_gen.to_csv(sortie / "par_generateur.csv", index=False)
    par_niveau.to_csv(sortie / "par_generateur_niveau.csv", index=False)
    par_type.to_csv(sortie / "par_generateur_type.csv", index=False)
    kw.to_csv(sortie / "kruskal_wallis.csv", index=False)

    attendu = df.groupby("generateur").size()
    cols_gen = ["generateur", "n"] + [f"{c}_moy" for c in CRITERES] + ["moyenne_5_moy", "coherence_moy",
                                                                       "part_incorrecte", "part_erreur_grave"]
    cols_moy = ["generateur", "n", "moyenne_5_moy", "fidelite_moy", "absence_hallucination_moy", "coherence_moy"]
    md = [
        f"# Agrégats du juge ({fichier.name})",
        "",
        f"{len(df)} explications jugées ; générateurs exclus : {', '.join(args.exclure) or 'aucun'}.",
        "Explications jugées par générateur (225 attendues) : "
        + ", ".join(f"{g} {n}" for g, n in attendu.items()) + ".",
        "",
        "## Par générateur", "", tableau_md(par_gen, cols_gen), "",
        "## Par générateur et niveau", "", tableau_md(par_niveau, cols_moy[:1] + ["niveau"] + cols_moy[1:]), "",
        "## Par générateur et type de sortie XAI", "", tableau_md(par_type, cols_moy[:1] + ["type"] + cols_moy[1:]), "",
        "## Kruskal-Wallis entre générateurs", "", tableau_md(kw, ["critere", "H", "p_valeur"]) if len(kw) else "(non calculé)", "",
    ]
    (sortie / "resume.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"\nCSV et resume.md écrits dans {sortie.relative_to(ROOT) if sortie.is_relative_to(ROOT) else sortie}")


if __name__ == "__main__":
    main()
