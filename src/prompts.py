"""Construction des prompts N1, N2, N3 et juge à partir des fichiers de prompts/.

Les textes sont lus dans prompts/ (versionnés), jamais écrits ici. Les champs
{modele}, {instance}, {prediction}, {xai}, {theorie}, {profil_nom} et {explication}
sont remplacés par les valeurs fournies. N2 = N1 + théorie du domaine ; N3 = N2 + fiche profil.
"""
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent / "prompts"
PROFILS = ("etudiant", "parents", "enseignant")


def _lire(nom: str) -> str:
    return (DOSSIER / nom).read_text(encoding="utf-8").strip()


def _remplir(texte: str, champs: dict) -> str:
    for cle, valeur in champs.items():
        texte = texte.replace("{" + cle + "}", str(valeur))
    return texte


def construire(niveau: str, champs: dict, profil: str | None = None) -> tuple[str, str]:
    """Renvoie (message système, message utilisateur) pour le niveau "n1", "n2" ou "n3"."""
    if niveau == "n1":
        systeme, utilisateur = _lire("n1_systeme.txt"), _lire("n1_utilisateur.txt")
    elif niveau == "n2":
        systeme, utilisateur = _lire("n2_systeme.txt"), _lire("n2_utilisateur.txt")
    elif niveau == "n3":
        if profil not in PROFILS:
            raise ValueError(f"profil attendu parmi {PROFILS}, reçu {profil!r}")
        systeme = _lire("n2_systeme.txt") + "\n\n" + _lire(f"n3_{profil}.txt")
        utilisateur = _lire("n2_utilisateur.txt")
    else:
        raise ValueError(f"niveau inconnu : {niveau!r}")
    return _remplir(systeme, champs), _remplir(utilisateur, champs)


def construire_juge(champs: dict) -> tuple[str, str]:
    """Renvoie (message système, message utilisateur) pour le LLM-juge."""
    return _lire("juge_systeme.txt"), _remplir(_lire("juge_utilisateur.txt"), champs)
