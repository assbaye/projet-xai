"""Sérialisation des sorties XAI en texte structuré <explication_xai ...>, lu par les LLM.

Entrées (dictionnaires, un par méthode, format décrit dans docs/format_sorties_xai.md) :
  shap, lime : {"classe_expliquee": "Dropout", "top": [{"variable", "valeur", "contribution"}, ...]}
  anchors    : {"classe": "Dropout", "regle": ["cond", ...], "precision": 0.96, "couverture": 0.12}
  dice       : {"classe_cible": "Graduate", "changements": [{"variable", "avant", "apres"}, ...]}
Une méthode absente (None) est simplement omise.
"""
from __future__ import annotations

import json
from pathlib import Path

try:
    from src.data_dictionary import CLASSES, CLASSES_FR, VARIABLES, label, decode
except ImportError:                      # exécution depuis src/
    from data_dictionary import CLASSES, CLASSES_FR, VARIABLES, label, decode


def classe_fr(c: str) -> str:
    return f"{c} ({CLASSES_FR.get(c, c).lower()})"


def _val(var: str, valeur) -> str:
    """Valeur décodée et lisible (« Génie informatique », « oui », 12.5)."""
    if isinstance(valeur, float) and valeur == int(valeur) and VARIABLES.get(var, ("",))[0] != "numérique":
        valeur = int(valeur)
    return decode(var, valeur)


def decrire_instance(x) -> str:
    """Toutes les variables de l'étudiant, groupées par thème (pour {instance} dans les prompts)."""
    groupes: dict[str, list[str]] = {}
    for var, (_, _, groupe) in VARIABLES.items():
        if var in x.index:
            groupes.setdefault(groupe, []).append(f"- {label(var)} : {_val(var, x[var])}")
    return "\n".join(f"[{g}]\n" + "\n".join(lignes) for g, lignes in groupes.items())


def decrire_prediction(classe: str, probas: dict) -> str:
    """Phrase de prédiction avec les trois probabilités (scores de risque)."""
    p = " ; ".join(f"{c} {probas[c]:.2f}" for c in CLASSES)
    return f"Classe prédite : {classe_fr(classe)}. Probabilités : {p}."


def _bloc_contributions(nom: str, d: dict, mot: str) -> str:
    cible = d["classe_expliquee"]
    lignes = []
    for i, e in enumerate(d["top"], 1):
        c = float(e["contribution"])
        sens = f"pousse vers {cible}" if c > 0 else f"éloigne de {cible}"
        lignes.append(f"{i}. {label(e['variable'])} = {_val(e['variable'], e['valeur'])} : {sens} ({mot} {c:+.3f})")
    if "autres" in d:
        total = "totale" if mot == "contribution" else "total"
        lignes.append(f"Autres variables : {mot} {total} {float(d['autres']):+.3f}")
    if d.get("unite"):
        lignes.append(f"Unité : {d['unite']}")
    return f'<{nom} classe_expliquee="{cible}">\n' + "\n".join(lignes) + f"\n</{nom}>"


def _bloc_anchors(d: dict) -> str:
    noms = sorted(VARIABLES, key=len, reverse=True)
    conds = []
    for cond in d["regle"]:
        for v in noms:
            cond = cond.replace(v, label(v))
        conds.append(cond)
    regle = " ET ".join(conds)
    return (f'<anchors precision="{d["precision"]:.2f}" couverture="{d["couverture"]:.2f}">\n'
            f"SI {regle} ALORS {d['classe']}\n</anchors>")


def _bloc_dice(d: dict) -> str:
    cible = d["classe_cible"]
    if not d.get("changements"):
        return f'<contrefactuel classe_cible="{cible}">\nAucun contrefactuel valide trouvé.\n</contrefactuel>'
    lignes = [f"- {label(c['variable'])} : {_val(c['variable'], c['avant'])} -> {_val(c['variable'], c['apres'])}"
              for c in d["changements"]]
    return (f'<contrefactuel classe_cible="{cible}">\n'
            f"Pour que le modèle prédise {cible}, il faudrait changer :\n" + "\n".join(lignes) + "\n</contrefactuel>")


def serialiser(id_instance: str, shap=None, lime=None, anchors=None, dice=None) -> str:
    """Bloc <explication_xai> d'une instance, avec les méthodes disponibles."""
    parties = []
    if shap:
        parties.append(_bloc_contributions("shap", shap, "contribution"))
    if lime:
        parties.append(_bloc_contributions("lime", lime, "poids"))
    if anchors:
        parties.append(_bloc_anchors(anchors))
    if dice:
        parties.append(_bloc_dice(dice))
    return f'<explication_xai instance="{id_instance}">\n' + "\n".join(parties) + "\n</explication_xai>"


def charger(dossier: Path, nom: str) -> dict:
    """Lit outputs/xai/<nom>.json s'il existe, sinon {}."""
    f = Path(dossier) / f"{nom}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def serialiser_tout(dossier: Path, ids: list[str]) -> dict[str, str]:
    """Écrit outputs/xai/<id>.txt pour chaque instance et renvoie les textes."""
    dossier = Path(dossier)
    sources = {n: charger(dossier, n) for n in ("shap", "lime", "anchors", "dice")}
    textes = {}
    for i in ids:
        t = serialiser(i, **{n: s.get(i) for n, s in sources.items()})
        (dossier / f"{i}.txt").write_text(t, encoding="utf-8")
        textes[i] = t
    return textes
