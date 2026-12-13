"""Outils pour les contrefactuels DiCE : variables actionnables, plages permises,
réparation d'un contrefactuel incohérent, liste des changements.

Ce module n'a pas besoin de dice_ml : il se teste seul.
"""
from __future__ import annotations

import pandas as pd

# Variables qu'un étudiant (ou l'établissement) peut réellement faire évoluer.
# Tout le reste (âge, genre, nationalité, famille, filière, notes d'entrée, macro-économie...) est figé.
ACTIONNABLES = [
    "Curricular_units_1st_sem_approved", "Curricular_units_1st_sem_grade",
    "Curricular_units_1st_sem_evaluations", "Curricular_units_1st_sem_without_evaluations",
    "Curricular_units_2nd_sem_approved", "Curricular_units_2nd_sem_grade",
    "Curricular_units_2nd_sem_evaluations", "Curricular_units_2nd_sem_without_evaluations",
    "Tuition_fees_up_to_date", "Debtor", "Scholarship_holder",
]
NUM_ACTION = [v for v in ACTIONNABLES if v.startswith("Curricular_units")]
NOTES = [v for v in NUM_ACTION if v.endswith("_grade")]
ENTIERS = [v for v in NUM_ACTION if not v.endswith("_grade")]
SEMESTRES = ("1st", "2nd")
RATIO_EVAL_MAX = 2.0   # évaluations <= 2 x UE inscrites (ou valeur d'origine si plus haute)


def plages(X_train: pd.DataFrame) -> dict:
    """Plage permise de chaque variable numérique actionnable (bornes observées sur le train)."""
    p = {}
    for v in ENTIERS:
        p[v] = [0, int(X_train[v].max())]
    for v in NOTES:
        p[v] = [0.0, 20.0]
    return p


def reparer(ligne: pd.Series, ref: pd.Series | None = None) -> pd.Series:
    """Rend un contrefactuel cohérent : entiers, UE validées <= inscrites, notes plausibles."""
    r = ligne.copy().astype(float)
    for s in SEMESTRES:
        p = f"Curricular_units_{s}_sem_"
        enr = max(0, round(r[p + "enrolled"]))
        app = min(max(0, round(r[p + "approved"])), enr)
        sans = min(max(0, round(r[p + "without_evaluations"])), enr)
        plafond = round(RATIO_EVAL_MAX * enr)
        if ref is not None:                      # ne jamais baisser sous la valeur d'origine
            plafond = max(plafond, int(ref[p + "evaluations"]))
        ev = max(min(max(0, round(r[p + "evaluations"])), plafond), app)
        note = float(r[p + "grade"])
        if app == 0:
            note = 0.0                      # aucune UE validée : pas de moyenne
        else:
            note = min(max(note, 10.0), 20.0)   # une UE validée a au moins 10/20
        r[p + "approved"], r[p + "without_evaluations"], r[p + "evaluations"] = app, sans, ev
        r[p + "grade"] = round(note, 1)
    return r


def changements(avant: pd.Series, apres: pd.Series, tol: float = 0.05) -> list[dict]:
    """Variables actionnables qui diffèrent entre l'instance et son contrefactuel."""
    out = []
    for v in ACTIONNABLES:
        a, b = float(avant[v]), float(apres[v])
        if abs(a - b) > tol:
            out.append({"variable": v, "avant": a, "apres": b})
    return out