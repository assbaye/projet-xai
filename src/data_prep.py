"""Bloc 2 – Chargement, découpage 70/30 et prétraitement (responsable : Halimatou).

Usage en ligne de commande (produit data/train.csv, data/test.csv, outputs/data/split.csv) :

    python -m src.data_prep

Usage dans les notebooks des blocs suivants (ne PAS refaire le prétraitement) :

    from src.data_prep import load_split, make_preprocessor
    X_train, X_test, y_train, y_test = load_split()
    pipe = Pipeline([("prep", make_preprocessor(scale=True)), ("clf", LogisticRegression())])

Les choix (one-hot, normalisation, gestion du déséquilibre) sont justifiés dans
notebooks/01_donnees_preparation.ipynb et docs/bloc2_donnees.md.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.data_dictionary import BINARY, CLASSES, NOMINAL, NUMERIC, TARGET, clean_column_name

ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT / "data" / "data.csv"
TRAIN_CSV = ROOT / "data" / "train.csv"
TEST_CSV = ROOT / "data" / "test.csv"
SPLIT_CSV = ROOT / "outputs" / "data" / "split.csv"   # versionné : id -> train/test

RANDOM_STATE = 42
TEST_SIZE = 0.30
FEATURES = NOMINAL + BINARY + NUMERIC  # 36 variables, ordre fixe


def load_raw(path: Path = RAW_CSV) -> pd.DataFrame:
    """Charge data.csv (séparateur ';'), nettoie les noms de colonnes.

    Ajoute une colonne 'id' = numéro de ligne d'origine (0..4423), qui permet de
    retrouver une instance dans tous les fichiers du projet.
    """
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig")
    df.columns = [clean_column_name(c) for c in df.columns]
    df.insert(0, "id", range(len(df)))
    missing = set(FEATURES + [TARGET]) - set(df.columns)
    if missing:
        raise ValueError(f"Colonnes inattendues, manquantes : {missing}")
    return df


def encode_target(y: pd.Series) -> pd.Series:
    """'Dropout'/'Enrolled'/'Graduate' -> 0/1/2 (entiers, comme demandé par DiCE)."""
    return y.map({c: i for i, c in enumerate(CLASSES)}).astype(int)


def split(df: pd.DataFrame):
    """Découpage stratifié 70 % / 30 %, graine 42 (imposé par le sujet)."""
    train_df, test_df = train_test_split(
        df, test_size=TEST_SIZE, stratify=df[TARGET], random_state=RANDOM_STATE
    )
    return train_df.sort_values("id"), test_df.sort_values("id")


def save_split() -> None:
    df = load_raw()
    train_df, test_df = split(df)
    train_df.to_csv(TRAIN_CSV, index=False)
    test_df.to_csv(TEST_CSV, index=False)
    SPLIT_CSV.parent.mkdir(parents=True, exist_ok=True)
    ids = pd.concat([
        pd.DataFrame({"id": train_df["id"], "set": "train"}),
        pd.DataFrame({"id": test_df["id"], "set": "test"}),
    ]).sort_values("id")
    ids.to_csv(SPLIT_CSV, index=False)
    print(f"train : {len(train_df)} lignes -> {TRAIN_CSV.relative_to(ROOT)}")
    print(f"test  : {len(test_df)} lignes -> {TEST_CSV.relative_to(ROOT)}")
    print(f"identifiants du découpage -> {SPLIT_CSV.relative_to(ROOT)} (versionné)")


def load_split(with_id: bool = False):
    """Renvoie X_train, X_test, y_train, y_test (y encodé 0/1/2).

    Les fichiers sont régénérés automatiquement s'ils n'existent pas.
    with_id=True garde la colonne 'id' dans X (utile au bloc 4 pour tirer les instances ;
    à retirer avant de donner X au modèle).
    """
    if not (TRAIN_CSV.exists() and TEST_CSV.exists()):
        save_split()
    train_df, test_df = pd.read_csv(TRAIN_CSV), pd.read_csv(TEST_CSV)
    cols = (["id"] if with_id else []) + FEATURES
    return (train_df[cols], test_df[cols],
            encode_target(train_df[TARGET]), encode_target(test_df[TARGET]))


def make_preprocessor(scale: bool = True, min_frequency: int = 20) -> ColumnTransformer:
    """Préprocesseur commun à tous les modèles (à mettre en 1re étape d'un Pipeline).

    - Variables nominales (codes sans ordre : Course, professions...) -> one-hot.
      Les modalités vues moins de `min_frequency` fois dans le train sont regroupées
      en une colonne « infrequent », et une modalité inconnue au test y est rangée.
    - Variables binaires (0/1) -> laissées telles quelles.
    - Variables numériques -> standardisées si scale=True (régression logistique, MLP,
      KNN, SVM) ; laissées brutes si scale=False (arbres, forêt, boosting).

    Le préprocesseur accepte le DataFrame brut, donc le Pipeline final h aussi
    (exigence de DiCE au bloc 5).
    """
    onehot = OneHotEncoder(handle_unknown="infrequent_if_exist",
                           min_frequency=min_frequency, sparse_output=False)
    num = StandardScaler() if scale else "passthrough"
    return ColumnTransformer(
        [("nominal", onehot, NOMINAL), ("binaire", "passthrough", BINARY), ("num", num, NUMERIC)],
        verbose_feature_names_out=False,
    )


if __name__ == "__main__":
    save_split()
