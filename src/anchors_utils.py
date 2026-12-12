"""Bloc 5 – Outils pour les explications Anchors (responsable : Djiby).

Implémentation utilisée : `anchor-exp`, le code de référence des auteurs de la méthode
(Ribeiro, Singh et Guestrin, AAAI 2018). alibi n'est pas installable avec Python >= 3.13
(il impose numpy < 2 et blis < 0.8).

anchor-exp attend des variables catégorielles codées 0..k-1. `EncodeurAnchors` passe des codes
d'origine (Course = 9119, ...) à ces indices et inversement, pour que le modèle h reçoive toujours
le DataFrame d'origine.

Les règles produites sont des chaînes de la forme :
    "Tuition_fees_up_to_date = non"                 (catégorielle, valeur décodée)
    "Curricular_units_2nd_sem_approved <= 2.00"     (numérique)
    "Age_at_enrollment > 24.00"
    "1.00 < Curricular_units_1st_sem_approved <= 5.00"
`satisfait` les réévalue sur n'importe quel jeu de données (précision et couverture sur le test).
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

try:
    from src.data_dictionary import BINARY, NOMINAL, decode
except ImportError:                      # exécution depuis src/
    from data_dictionary import BINARY, NOMINAL, decode

CATEGORIELLES = NOMINAL + BINARY


class EncodeurAnchors:
    """Conversion DataFrame d'origine <-> tableau numpy attendu par anchor-exp."""

    def __init__(self, X_ref: pd.DataFrame, X_autres: list[pd.DataFrame] | None = None):
        self.colonnes = list(X_ref.columns)
        self.dtypes = X_ref.dtypes.to_dict()
        tous = pd.concat([X_ref] + list(X_autres or []))
        # modalités connues (train + test) : un code absent du train reste encodable
        self.codes = {v: sorted(tous[v].unique()) for v in CATEGORIELLES if v in self.colonnes}
        self._index = {v: {c: i for i, c in enumerate(cs)} for v, cs in self.codes.items()}

    def encoder(self, X: pd.DataFrame) -> np.ndarray:
        a = X[self.colonnes].to_numpy(dtype=float).copy()
        for v, m in self._index.items():
            a[:, self.colonnes.index(v)] = X[v].map(m).to_numpy(dtype=float)
        return a

    def decoder(self, a: np.ndarray) -> pd.DataFrame:
        X = pd.DataFrame(np.atleast_2d(a), columns=self.colonnes)
        for v, cs in self.codes.items():
            X[v] = np.asarray(cs)[X[v].round().astype(int).to_numpy()]
        return X.astype(self.dtypes)

    def noms_categories(self) -> dict[int, list[str]]:
        """{indice de colonne: [libellé de chaque modalité]} pour AnchorTabularExplainer."""
        return {self.colonnes.index(v): [decode(v, c) for c in cs] for v, cs in self.codes.items()}


_NUM = r"-?\d+(?:\.\d+)?"
_INTERVALLE = re.compile(rf"^({_NUM}) < (\w+) <= ({_NUM})$")
_COMPARAISON = re.compile(rf"^(\w+) (<=|>|<|>=) ({_NUM})$")
_EGALITE = re.compile(r"^(\w+) = (.+)$")


def satisfait(X: pd.DataFrame, regle: list[str]) -> pd.Series:
    """Masque des lignes de X (colonnes d'origine) qui vérifient toutes les conditions de la règle."""
    masque = pd.Series(True, index=X.index)
    for cond in regle:
        if m := _INTERVALLE.match(cond):
            bas, var, haut = float(m[1]), m[2], float(m[3])
            masque &= (X[var] > bas) & (X[var] <= haut)
        elif m := _COMPARAISON.match(cond):
            var, op, val = m[1], m[2], float(m[3])
            masque &= {"<=": X[var] <= val, ">": X[var] > val,
                       "<": X[var] < val, ">=": X[var] >= val}[op]
        elif m := _EGALITE.match(cond):
            var, libelle = m[1], m[2]
            masque &= X[var].map(lambda c, v=var: decode(v, c)) == libelle
        else:
            raise ValueError(f"condition non reconnue : {cond!r}")
    return masque


def mesures(X: pd.DataFrame, classes_predites: np.ndarray, regle: list[str], classe: int) -> dict:
    """Couverture (part de X qui vérifie la règle) et précision (part de ces lignes que h classe
    comme l'instance expliquée), mesurées sur un jeu de données réel."""
    m = satisfait(X, regle).to_numpy()
    n = int(m.sum())
    return {"n": n, "couverture": n / len(X),
            "precision": float((np.asarray(classes_predites)[m] == classe).mean()) if n else float("nan")}
