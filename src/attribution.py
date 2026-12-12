"""Bloc 5 – Attribution de variables : SHAP (TreeSHAP exact) et LIME, pour le modèle h.

Pour chaque instance (15 d'évaluation E01–E15, 3 de réglage R01–R03), on explique la **classe
prédite** par h et on garde les 7 variables les plus importantes (valeur absolue), les autres étant
résumées en une seule contribution (« autres variables »), comme le demande le sujet (§ 6.1).

SHAP
  TreeExplainer sur le LightGBM de h (TreeSHAP exact, chemin dépendant de l'arbre). Les valeurs sont
  dans l'espace des scores bruts du modèle (log-odds de la classe dans le softmax) : une contribution
  positive pousse vers la classe expliquée. h travaille sur 117 colonnes (one-hot) : la contribution
  d'une variable nominale est la somme de celles de ses colonnes (les valeurs de Shapley sont
  additives), ce qui ramène l'explication aux 36 variables d'origine, lisibles par un LLM.

LIME
  LimeTabularExplainer sur les 36 variables brutes (les 9 nominales et 8 binaires déclarées
  catégorielles, les numériques discrétisées en quartiles), 5 000 voisins, graine 42. Le poids est
  celui du modèle linéaire local, en points de probabilité de la classe expliquée.

Sorties (format : docs/format_sorties_xai.md) :
  outputs/xai/shap.json                 transmis aux LLMs (type d'explication « shap_lime »)
  outputs/xai/lime_analyse.json         LIME, pour le rapport seulement : volontairement PAS nommé
                                        lime.json, que src/generation.py transmettrait aux LLMs
                                        (raisons : docs/bloc5_shap_lime.md)
  outputs/xai/attribution_comparaison.csv, outputs/xai/shap_importance_globale.csv,
  outputs/figures/b5_shap_importance.png
  puis réécriture de outputs/xai/<id>.txt avec les méthodes transmises.

Usage :
    python -m src.attribution            # SHAP + LIME + stabilité de LIME + sérialisation
    python -m src.attribution --no-lime  # SHAP seul
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.data_dictionary import BINARY, CLASSES, NOMINAL  # noqa: E402
from src.data_prep import FEATURES, load_split           # noqa: E402
from src.xai_serialize import serialiser_tout            # noqa: E402

MODELE = ROOT / "outputs" / "models" / "h_lightgbm.joblib"
INST = ROOT / "outputs" / "instances"
XAI = ROOT / "outputs" / "xai"
TOP = 7
SEED = 42
LIME_SAMPLES = 5000
LIME_GRAINES_STABILITE = [0, 1, 2, 3, 4]
UNITE_SHAP = ("score interne du modèle (log-odds), à comparer entre variables ; "
              "ce n'est ni un pourcentage ni une probabilité")
UNITE_LIME = ("variation approximative de la probabilité de la classe expliquée "
              "(0.10 = environ 10 points), selon un modèle local simplifié")


# --------------------------------------------------------------------------- données
def charger_instances() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Variables brutes (36 colonnes, ordre de FEATURES) et métadonnées, indexées par id_instance."""
    var = pd.concat([pd.read_csv(INST / f"instances_{j}_variables.csv") for j in ("evaluation", "reglage")])
    meta = pd.concat([pd.read_csv(INST / f"instances_{j}.csv") for j in ("evaluation", "reglage")])
    return var.set_index("id_instance")[FEATURES], meta.set_index("id_instance")


def colonnes_vers_variables(prep) -> list[str]:
    """Pour chaque colonne en sortie du préprocesseur, la variable d'origine dont elle vient."""
    origine = []
    for _, trans, cols in prep.transformers_:
        if trans == "drop" or len(cols) == 0:
            continue
        noms = trans.get_feature_names_out(cols) if hasattr(trans, "get_feature_names_out") else cols
        for n in noms:
            # « Course_9119 » -> Course ; on prend la variable la plus longue qui préfixe le nom
            candidats = [c for c in cols if n == c or n.startswith(f"{c}_")]
            origine.append(max(candidats, key=len))
    return origine


def _valeur(x: pd.Series, var: str):
    v = x[var]
    return int(v) if float(v).is_integer() else round(float(v), 4)


def _top(x: pd.Series, contrib: pd.Series, classe: str) -> dict:
    """Les TOP variables par |contribution| et la somme des autres."""
    ordre = contrib.abs().sort_values(ascending=False).index
    garde, reste = ordre[:TOP], ordre[TOP:]
    return {
        "classe_expliquee": classe,
        "top": [{"variable": v, "valeur": _valeur(x, v), "contribution": round(float(contrib[v]), 4)}
                for v in garde],
        "autres": round(float(contrib[reste].sum()), 4),
    }


# --------------------------------------------------------------------------- SHAP
def shap_instances(h, X: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """TreeSHAP exact sur la classe prédite. Renvoie le JSON et les 36 contributions par instance."""
    import shap

    prep, clf = h.named_steps["prep"], h.named_steps["clf"]
    Xt = prep.transform(X)
    origine = colonnes_vers_variables(prep)
    explainer = shap.TreeExplainer(clf)
    sv = np.asarray(explainer.shap_values(Xt))           # (n, 117, 3)
    if sv.shape[0] == len(CLASSES):                       # anciennes versions : (3, n, 117)
        sv = np.moveaxis(sv, 0, -1)
    base = np.asarray(explainer.expected_value).reshape(-1)

    # contrôle : base + somme des contributions = score brut du modèle (propriété d'efficacité)
    brut = clf.predict(Xt, raw_score=True)
    assert np.allclose(base + sv.sum(axis=1), brut, atol=1e-4), "TreeSHAP : additivité non vérifiée"

    pred = h.predict(X)
    sortie, lignes = {}, {}
    for i, id_ in enumerate(X.index):
        k = int(pred[i])
        par_var = pd.Series(sv[i, :, k], index=origine).groupby(level=0).sum().reindex(FEATURES)
        d = _top(X.loc[id_], par_var, CLASSES[k])
        d["unite"] = UNITE_SHAP
        d["base"] = round(float(base[k]), 4)
        d["score_brut"] = round(float(brut[i, k]), 4)
        sortie[id_] = d
        lignes[id_] = par_var
    return sortie, pd.DataFrame(lignes).T


# --------------------------------------------------------------------------- LIME
def lime_explainer(X_train: pd.DataFrame, graine: int):
    from lime.lime_tabular import LimeTabularExplainer

    cat = [FEATURES.index(c) for c in NOMINAL + BINARY]
    return LimeTabularExplainer(
        X_train[FEATURES].to_numpy(dtype=float), feature_names=FEATURES, class_names=CLASSES,
        categorical_features=cat, discretize_continuous=True, mode="classification",
        random_state=graine,
    )


def lime_une(h, explainer, x: pd.Series) -> tuple[pd.Series, int, float]:
    """Poids LIME des 36 variables pour la classe prédite, la classe et le R² local."""
    def predict_fn(a):
        return h.predict_proba(pd.DataFrame(a, columns=FEATURES))

    k = int(h.predict(x.to_frame().T)[0])
    exp = explainer.explain_instance(x.to_numpy(dtype=float), predict_fn, labels=[k],
                                     num_features=len(FEATURES), num_samples=LIME_SAMPLES)
    poids = pd.Series(0.0, index=FEATURES)
    for j, w in exp.as_map()[k]:
        poids[FEATURES[j]] = w
    return poids, k, float(exp.score)


def lime_instances(h, X_train: pd.DataFrame, X: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    explainer = lime_explainer(X_train, SEED)
    sortie, lignes = {}, {}
    for id_ in X.index:
        poids, k, r2 = lime_une(h, explainer, X.loc[id_])
        d = _top(X.loc[id_], poids, CLASSES[k])
        d["unite"] = UNITE_LIME
        d["r2_local"] = round(r2, 3)
        sortie[id_] = d
        lignes[id_] = poids
    return sortie, pd.DataFrame(lignes).T


def stabilite_lime(h, X_train: pd.DataFrame, X: pd.DataFrame) -> pd.Series:
    """Part moyenne des 7 variables LIME retrouvées d'une graine à l'autre (1 = parfaitement stable)."""
    tops = {}
    for g in LIME_GRAINES_STABILITE:
        explainer = lime_explainer(X_train, g)
        for id_ in X.index:
            poids, _, _ = lime_une(h, explainer, X.loc[id_])
            tops.setdefault(id_, []).append(set(poids.abs().sort_values(ascending=False).index[:TOP]))
    res = {}
    for id_, ens in tops.items():
        paires = [len(a & b) / TOP for i, a in enumerate(ens) for b in ens[i + 1:]]
        res[id_] = float(np.mean(paires))
    return pd.Series(res, name="stabilite_lime")


def importance_globale(h, X: pd.DataFrame) -> pd.Series:
    """Moyenne de |SHAP| par variable (somme des 3 classes), sur les étudiants du test.

    Le test sert ici à décrire le modèle déjà choisi, pas à le choisir : aucune fuite.
    """
    import shap

    prep, clf = h.named_steps["prep"], h.named_steps["clf"]
    Xt = prep.transform(X)
    sv = np.asarray(shap.TreeExplainer(clf).shap_values(Xt))
    if sv.shape[0] == len(CLASSES):
        sv = np.moveaxis(sv, 0, -1)
    par_col = np.abs(sv).sum(axis=2).mean(axis=0)            # (117,)
    s = pd.Series(par_col, index=colonnes_vers_variables(prep)).groupby(level=0).sum()
    return s.sort_values(ascending=False).rename("shap_moyen_abs")


def figure_importance(imp: pd.Series, chemin: Path, n: int = 12) -> None:
    """Barres horizontales des n variables les plus importantes (une seule série, une seule teinte)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from src.data_dictionary import label

    top = imp.head(n)[::-1]
    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=200)
    ax.barh([label(v) for v in top.index], top.values, height=0.6, color="#257de0")
    fig.suptitle(f"Les {n} variables les plus importantes pour h (moyenne de |SHAP|)",
                 x=0.02, ha="left", fontsize=11, color="#191919")
    ax.set_xlabel("Moyenne de |SHAP| sur les 1 328 étudiants du test (log-odds, 3 classes cumulées)",
                  fontsize=8.5, color="#666666")
    ax.tick_params(axis="y", labelsize=8.5, colors="#191919", length=0)
    ax.tick_params(axis="x", labelsize=8, colors="#666666")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#cccccc")
    ax.grid(axis="x", color="#eeeeee", linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(chemin)
    plt.close(fig)


# --------------------------------------------------------------------------- comparaison
def comparer(shap_c: pd.DataFrame, lime_c: pd.DataFrame | None) -> pd.DataFrame:
    """Accord SHAP / LIME par instance : variables communes dans le top 7 et accord des signes."""
    lignes = []
    for id_ in shap_c.index:
        s = shap_c.loc[id_]
        top_s = list(s.abs().sort_values(ascending=False).index[:TOP])
        ligne = {"id_instance": id_, "top_shap": " | ".join(top_s)}
        if lime_c is not None:
            l = lime_c.loc[id_]
            top_l = list(l.abs().sort_values(ascending=False).index[:TOP])
            communes = [v for v in top_s if v in top_l]
            ligne.update({
                "top_lime": " | ".join(top_l),
                "communes_top7": len(communes),
                "meme_signe": int(sum(np.sign(s[v]) == np.sign(l[v]) for v in communes)),
                "meme_1re_variable": top_s[0] == top_l[0],
            })
        lignes.append(ligne)
    return pd.DataFrame(lignes).set_index("id_instance")


def ecrire(nom: str, d: dict) -> None:
    (XAI / f"{nom}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-lime", action="store_true", help="ne calcule que SHAP")
    ap.add_argument("--no-stabilite", action="store_true", help="saute le test de stabilité de LIME")
    args = ap.parse_args(argv)

    h = joblib.load(MODELE)   # modèle h produit par l'équipe au bloc 4, versionné dans le dépôt
    X, meta = charger_instances()
    pred = [CLASSES[int(k)] for k in h.predict(X)]
    assert pred == meta.loc[X.index, "classe_predite"].tolist(), "h ne redonne pas les classes du bloc 4"

    shap_json, shap_c = shap_instances(h, X)
    ecrire("shap", shap_json)
    print(f"SHAP : {len(shap_json)} instances -> outputs/xai/shap.json")

    lime_c = None
    if not args.no_lime:
        X_train, _, _, _ = load_split()
        lime_json, lime_c = lime_instances(h, X_train, X)
        ecrire("lime_analyse", lime_json)
        print(f"LIME : {len(lime_json)} instances -> outputs/xai/lime_analyse.json")

    _, X_test, _, _ = load_split()
    imp = importance_globale(h, X_test[FEATURES])
    imp.to_csv(XAI / "shap_importance_globale.csv")
    figure_importance(imp, ROOT / "outputs" / "figures" / "b5_shap_importance.png")
    print("Importance globale : outputs/xai/shap_importance_globale.csv, outputs/figures/b5_shap_importance.png")

    comp = comparer(shap_c, lime_c)
    if lime_c is not None and not args.no_stabilite:
        comp = comp.join(stabilite_lime(h, X_train, X))
    comp.to_csv(XAI / "attribution_comparaison.csv")
    print(comp.drop(columns=[c for c in comp.columns if c.startswith("top_")]).to_string())

    serialiser_tout(XAI, list(X.index))
    print("Sérialisation : outputs/xai/<id>.txt réécrits")


if __name__ == "__main__":
    main()
