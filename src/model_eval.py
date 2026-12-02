"""Bloc 3 – Protocole d'évaluation commun à tous les modèles (Halimatou, pour Djiby et Halimatou).

Chaque modèle passe par `evaluate_model`, pour que le tableau récapitulatif compare
des choses comparables :

1. recherche d'hyperparamètres (grille ou aléatoire) en validation croisée stratifiée
   5 plis, graine 42, critère F1 macro, sur le TRAIN uniquement ;
2. avec les meilleurs hyperparamètres : prédictions « hors pli » (cross_val_predict, même
   découpage) -> F1 macro, rappel par classe, matrice de confusion, calibration ;
3. temps d'entraînement et d'inférence (moyenne sur les 5 plis).

Le jeu de test n'est jamais utilisé ici (il est réservé au bloc 4).

Exemple (notebook d'un modèle) :

    from src.model_eval import evaluate_model, summary_table
    res = evaluate_model("Forêt aléatoire", pipeline, param_grid, X_train, y_train)
    summary_table()   # agrège tous les modèles déjà évalués (outputs/models/*.json)
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import (brier_score_loss, confusion_matrix, f1_score, log_loss,
                             recall_score, precision_score, accuracy_score)
from sklearn.model_selection import (GridSearchCV, RandomizedSearchCV, StratifiedKFold,
                                     cross_val_predict, cross_validate)

from src.data_dictionary import CLASSES

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "outputs" / "models"
RANDOM_STATE = 42
CV = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower().encode("ascii", "ignore").decode()).strip("_")


def evaluate_model(name: str, pipeline, param_space: dict, X, y, *, family: str = "",
                   search: str = "grid", n_iter: int = 30, fit_params: dict | None = None,
                   interpretability: str = "", n_jobs: int = -1, save: bool = True) -> dict:
    """Recherche d'hyperparamètres + évaluation hors pli. Sauvegarde outputs/models/<slug>.json."""
    fit_params = fit_params or {}
    if search == "grid":
        searcher = GridSearchCV(pipeline, param_space, scoring="f1_macro", cv=CV, n_jobs=n_jobs)
    else:
        searcher = RandomizedSearchCV(pipeline, param_space, n_iter=n_iter, scoring="f1_macro",
                                      cv=CV, n_jobs=n_jobs, random_state=RANDOM_STATE)
    t0 = time.perf_counter()
    searcher.fit(X, y, **fit_params)
    search_time = time.perf_counter() - t0
    best = clone(searcher.best_estimator_)

    # Temps d'entraînement / inférence et dispersion du F1 entre plis (stabilité)
    cvres = cross_validate(best, X, y, cv=CV, scoring="f1_macro", params=fit_params or None, n_jobs=1)
    # Prédictions hors pli : chaque étudiant du train est prédit par un modèle qui ne l'a pas vu
    proba = cross_val_predict(best, X, y, cv=CV, method="predict_proba", params=fit_params or None, n_jobs=n_jobs)
    pred = proba.argmax(axis=1)

    y = np.asarray(y)
    onehot = np.eye(len(CLASSES))[y]
    rec = recall_score(y, pred, average=None, labels=range(len(CLASSES)))
    prec = precision_score(y, pred, average=None, labels=range(len(CLASSES)), zero_division=0)
    res = {
        "modele": name,
        "famille": family,
        "recherche": f"{'grille' if search == 'grid' else f'aléatoire ({n_iter} tirages)'} – "
                     f"{len(searcher.cv_results_['params'])} combinaisons × 5 plis",
        "espace": {k: [str(v) for v in vals] if isinstance(vals, (list, tuple)) else str(vals)
                   for k, vals in param_space.items()},
        "meilleurs_parametres": {k: (v if isinstance(v, (int, float, str, bool, type(None))) else str(v))
                                 for k, v in searcher.best_params_.items()},
        "f1_macro": float(f1_score(y, pred, average="macro")),
        "f1_macro_std_plis": float(cvres["test_score"].std()),
        "accuracy": float(accuracy_score(y, pred)),
        **{f"rappel_{c}": float(rec[i]) for i, c in enumerate(CLASSES)},
        **{f"precision_{c}": float(prec[i]) for i, c in enumerate(CLASSES)},
        "log_loss": float(log_loss(y, proba)),
        "brier_moyen": float(np.mean([brier_score_loss(onehot[:, i], proba[:, i]) for i in range(len(CLASSES))])),
        "matrice_confusion": confusion_matrix(y, pred, labels=range(len(CLASSES))).tolist(),
        "temps_entrainement_s": float(cvres["fit_time"].mean()),
        # score_time = prédiction d'un pli de validation (~n/5 exemples) -> ms pour 1000 exemples
        "temps_inference_ms_par_1000": float(cvres["score_time"].mean() / (len(y) / 5) * 1e6),
        "temps_recherche_s": float(search_time),
        "interpretabilite": interpretability,
    }
    if save:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        (RESULTS_DIR / f"{slug(name)}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        np.save(RESULTS_DIR / f"{slug(name)}_proba_oof.npy", proba)
    res["_best_estimator"] = searcher.best_estimator_
    res["_proba_oof"] = proba
    return res


def summary_table(results_dir: Path = RESULTS_DIR) -> pd.DataFrame:
    """Tableau récapitulatif : une ligne par modèle évalué, trié par F1 macro."""
    rows = []
    for f in sorted(results_dir.glob("*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        rows.append({
            "modèle": r["modele"], "famille": r["famille"],
            "F1 macro": r["f1_macro"], "± (plis)": r["f1_macro_std_plis"],
            "rappel Dropout": r["rappel_Dropout"], "rappel Enrolled": r["rappel_Enrolled"],
            "rappel Graduate": r["rappel_Graduate"], "précision Dropout": r["precision_Dropout"],
            "exactitude": r["accuracy"], "log loss": r["log_loss"], "Brier": r["brier_moyen"],
            "entraînement (s)": r["temps_entrainement_s"],
            "inférence (ms / 1000 ex.)": r["temps_inference_ms_par_1000"],
            "interprétabilité": r["interpretabilite"],
        })
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values("F1 macro", ascending=False).reset_index(drop=True)
