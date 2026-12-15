"""Chargement des fichiers de outputs/ pour le dashboard.

Aucun appel réseau, aucune clé : on ne fait que lire les fichiers produits par les campagnes.
Ce module n'utilise ni streamlit ni plotly : il se teste seul.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"

NIVEAUX = ["n1", "n2", "n3_etudiant", "n3_parents", "n3_enseignant"]
TYPES = ["shap_lime", "anchors", "dice"]


def lire_jsonl(chemin: Path) -> list[dict]:
    lignes = []
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if ligne:
            lignes.append(json.loads(ligne))
    return lignes


def lire_json(chemin: Path) -> dict:
    return json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else {}


def charger_generations(sortie: Path = OUT) -> pd.DataFrame:
    """Une ligne par explication produite par un LLM (tous les fichiers outputs/generations/*.jsonl)."""
    lignes: list[dict] = []
    dossier = sortie / "generations"
    for f in sorted(dossier.glob("*.jsonl")) if dossier.exists() else []:
        lignes += lire_jsonl(f)
    if not lignes:
        return pd.DataFrame()
    df = pd.DataFrame(lignes)
    df["generateur"] = df["provider"].astype(str) + " / " + df["model"].astype(str)
    df["explication"] = df["explication"].fillna("")
    df["mots"] = df["explication"].str.split().str.len()
    return df


def charger_instances(sortie: Path = OUT) -> pd.DataFrame:
    """Métadonnées des instances (classe prédite, classe réelle, probabilités), indexées par id_instance."""
    morceaux = []
    for nom in ("instances_evaluation.csv", "instances_reglage.csv"):
        f = sortie / "instances" / nom
        if f.exists():
            morceaux.append(pd.read_csv(f))
    if not morceaux:
        return pd.DataFrame()
    return pd.concat(morceaux).set_index("id_instance")


def charger_xai(sortie: Path = OUT) -> dict[str, dict]:
    xai = sortie / "xai"
    return {m: lire_json(xai / f"{m}.json") for m in ("shap", "anchors", "dice")}


def charger_juge(sortie: Path = OUT) -> pd.DataFrame:
    """Notes du juge. Le format exact dépend du script du juge : on accepte un champ `scores`
    (dictionnaire) ou des colonnes numériques à plat ; les notes sont renommées score_<critère>."""
    dossier = sortie / "judge"
    lignes: list[dict] = []
    for f in sorted(dossier.glob("*.jsonl")) if dossier.exists() else []:
        lignes += lire_jsonl(f)
    if not lignes:
        return pd.DataFrame()
    df = pd.DataFrame(lignes)
    if "scores" in df.columns and df["scores"].apply(lambda x: isinstance(x, dict)).any():
        notes = pd.json_normalize([x if isinstance(x, dict) else {} for x in df["scores"]])
        notes = notes.add_prefix("score_")
        df = pd.concat([df.drop(columns="scores").reset_index(drop=True), notes], axis=1)
    return df


def colonnes_scores(df: pd.DataFrame) -> list[str]:
    """Colonnes numériques qui sont des notes (préfixe score_ ou, à défaut, tout ce qui est numérique)."""
    if df.empty:
        return []
    avec_prefixe = [c for c in df.columns if c.startswith("score") and pd.api.types.is_numeric_dtype(df[c])]
    if avec_prefixe:
        return avec_prefixe
    exclues = {"temperature", "mots"}
    return [c for c in df.columns if c not in exclues and pd.api.types.is_numeric_dtype(df[c])]


def colonnes_groupes(df: pd.DataFrame, max_modalites: int = 20) -> list[str]:
    """Colonnes textuelles qui servent à regrouper (peu de valeurs distinctes)."""
    texte = [c for c in df.columns
             if (pd.api.types.is_object_dtype(df[c]) or pd.api.types.is_string_dtype(df[c]))
             and c != "explication"]
    return [c for c in texte if 1 < df[c].astype(str).nunique() <= max_modalites]


def completude(gen: pd.DataFrame, attendu: int = 225) -> pd.DataFrame:
    """Nombre d'explications évaluées par générateur, comparé aux 225 attendues (15 x 3 x 5)."""
    if gen.empty:
        return pd.DataFrame()
    ev = gen[gen["instance"].str.startswith("E")]
    c = ev.groupby("generateur").size().rename("explications").to_frame()
    c["attendues"] = attendu
    c["manquantes"] = (attendu - c["explications"]).clip(lower=0)
    return c.reset_index()
