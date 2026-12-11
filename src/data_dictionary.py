"""Dictionnaire des 36 variables du jeu UCI « Predict Students' Dropout and Academic Success ».

Source des codes : documentation officielle UCI (https://archive.ics.uci.edu/dataset/697/,
API https://archive.ics.uci.edu/api/dataset?id=697). Les libellés sont traduits en français.

Ce module est partagé par toute l'équipe :
- bloc 2 : tableau récapitulatif des variables ;
- bloc 5 : sérialisation lisible des explications XAI (valeurs décodées) ;
- bloc 6 : théorie du domaine (sens des codes) ;
- bloc 9 : tableau de bord.
"""
from __future__ import annotations

import re

# --------------------------------------------------------------------------------------
# 1. Noms de colonnes : nom brut du CSV -> nom propre (style du sujet, ex. Age_at_enrollment)
# --------------------------------------------------------------------------------------

def clean_column_name(raw: str) -> str:
    """'Curricular units 1st sem (grade)' -> 'Curricular_units_1st_sem_grade'.

    Retire le BOM, les tabulations, les apostrophes et les parenthèses ; remplace
    espaces et '/' par '_'. 'Nacionality' (faute de la source) devient 'Nationality'.
    """
    name = raw.replace("﻿", "").strip()
    name = name.replace("'", "").replace("(", "").replace(")", "")
    name = re.sub(r"[\s/]+", "_", name)
    name = name.replace("Nacionality", "Nationality")
    return name


# --------------------------------------------------------------------------------------
# 2. Tables de codes (traduites de la documentation UCI)
# --------------------------------------------------------------------------------------

MARITAL_STATUS = {
    1: "célibataire", 2: "marié(e)", 3: "veuf/veuve", 4: "divorcé(e)",
    5: "union libre", 6: "séparé(e) légalement",
}

APPLICATION_MODE = {
    1: "1re phase – contingent général",
    2: "Arrêté n° 612/93",
    5: "1re phase – contingent spécial (Açores)",
    7: "Titulaire d'un autre diplôme du supérieur",
    10: "Arrêté n° 854-B/99",
    15: "Étudiant international (licence)",
    16: "1re phase – contingent spécial (Madère)",
    17: "2e phase – contingent général",
    18: "3e phase – contingent général",
    26: "Arrêté n° 533-A/99, b2 (autre cursus)",
    27: "Arrêté n° 533-A/99, b3 (autre établissement)",
    39: "Plus de 23 ans",
    42: "Transfert",
    43: "Changement de filière",
    44: "Titulaire d'un diplôme de spécialisation technologique",
    51: "Changement d'établissement/de filière",
    53: "Titulaire d'un diplôme de cycle court",
    57: "Changement d'établissement/de filière (international)",
}

COURSE = {
    33: "Technologies de production de biocarburants",
    171: "Animation et design multimédia",
    8014: "Service social (cours du soir)",
    9003: "Agronomie",
    9070: "Design de la communication",
    9085: "Soins vétérinaires",
    9119: "Génie informatique",
    9130: "Équiculture",
    9147: "Gestion",
    9238: "Service social",
    9254: "Tourisme",
    9500: "Soins infirmiers",
    9556: "Hygiène bucco-dentaire",
    9670: "Gestion de la publicité et du marketing",
    9773: "Journalisme et communication",
    9853: "Éducation de base (formation des enseignants)",
    9991: "Gestion (cours du soir)",
}

# Diplômes : codes communs à Previous_qualification, Mothers_ et Fathers_qualification
QUALIFICATION = {
    1: "Enseignement secondaire (12e année ou équivalent)",
    2: "Supérieur – bachelor",
    3: "Supérieur – licence",
    4: "Supérieur – master",
    5: "Supérieur – doctorat",
    6: "Études supérieures suivies (sans diplôme)",
    9: "12e année non terminée",
    10: "11e année non terminée",
    11: "7e année (ancien système)",
    12: "Autre – 11e année",
    13: "2e année de lycée complémentaire",
    14: "10e année",
    15: "10e année non terminée",
    18: "Cours général de commerce",
    19: "Éducation de base 3e cycle (9e-11e année) ou équivalent",
    20: "Lycée complémentaire",
    22: "Formation technique et professionnelle",
    25: "Lycée complémentaire non terminé",
    26: "7e année",
    27: "2e cycle du lycée général",
    29: "9e année non terminée",
    30: "8e année",
    31: "Cours général d'administration et de commerce",
    33: "Comptabilité et administration (complémentaire)",
    34: "Inconnu",
    35: "Ne sait ni lire ni écrire",
    36: "Sait lire sans avoir la 4e année",
    37: "Éducation de base 1er cycle (4e/5e année) ou équivalent",
    38: "Éducation de base 2e cycle (6e-8e année) ou équivalent",
    39: "Cours de spécialisation technologique",
    40: "Supérieur – licence (1er cycle)",
    41: "Études supérieures spécialisées",
    42: "Formation technique supérieure professionnelle",
    43: "Supérieur – master (2e cycle)",
    44: "Supérieur – doctorat (3e cycle)",
}

NATIONALITY = {
    1: "portugaise", 2: "allemande", 6: "espagnole", 11: "italienne", 13: "néerlandaise",
    14: "anglaise", 17: "lituanienne", 21: "angolaise", 22: "cap-verdienne", 24: "guinéenne",
    25: "mozambicaine", 26: "santoméenne", 32: "turque", 41: "brésilienne", 62: "roumaine",
    100: "moldave", 101: "mexicaine", 103: "ukrainienne", 105: "russe", 108: "cubaine",
    109: "colombienne",
}

# Professions : codes communs à Mothers_ et Fathers_occupation
OCCUPATION = {
    0: "Étudiant",
    1: "Élus, dirigeants et cadres de direction",
    2: "Spécialistes des activités intellectuelles et scientifiques",
    3: "Techniciens et professions intermédiaires",
    4: "Personnel administratif",
    5: "Services aux personnes, sécurité et vente",
    6: "Agriculteurs et ouvriers qualifiés (agriculture, pêche, forêt)",
    7: "Ouvriers qualifiés de l'industrie, du bâtiment et artisans",
    8: "Conducteurs d'installations et de machines, ouvriers d'assemblage",
    9: "Ouvriers non qualifiés",
    10: "Forces armées",
    90: "Autre situation",
    99: "(non renseigné)",
    101: "Officiers des forces armées",
    102: "Sous-officiers des forces armées",
    103: "Autres personnels des forces armées",
    112: "Directeurs des services administratifs et commerciaux",
    114: "Directeurs d'hôtellerie, restauration, commerce",
    121: "Spécialistes des sciences physiques, mathématiques et ingénierie",
    122: "Professionnels de santé",
    123: "Enseignants",
    124: "Spécialistes finance, comptabilité, administration, relations publiques",
    125: "Spécialistes des technologies de l'information (TIC)",
    131: "Techniciens intermédiaires en sciences et ingénierie",
    132: "Techniciens intermédiaires de santé",
    134: "Techniciens intermédiaires des services juridiques, sociaux, sportifs, culturels",
    135: "Techniciens des TIC",
    141: "Employés de bureau, secrétaires, opérateurs de saisie",
    143: "Opérateurs comptabilité, statistiques, services financiers",
    144: "Autres employés administratifs",
    151: "Employés des services aux personnes",
    152: "Vendeurs",
    153: "Aides à la personne",
    154: "Personnel de protection et de sécurité",
    161: "Agriculteurs et éleveurs qualifiés (orientés marché)",
    163: "Agriculteurs, éleveurs, pêcheurs de subsistance",
    171: "Ouvriers qualifiés du bâtiment (hors électriciens)",
    172: "Ouvriers qualifiés de la métallurgie",
    173: "Ouvriers qualifiés de l'imprimerie, instruments de précision, artisans",
    174: "Ouvriers qualifiés en électricité et électronique",
    175: "Ouvriers de l'agroalimentaire, du bois, de l'habillement",
    181: "Conducteurs d'installations fixes et de machines",
    182: "Ouvriers d'assemblage",
    183: "Conducteurs de véhicules et d'engins",
    191: "Agents de nettoyage",
    192: "Ouvriers non qualifiés agriculture, élevage, pêche, forêt",
    193: "Ouvriers non qualifiés industrie extractive, bâtiment, transport",
    194: "Aides de cuisine",
    195: "Vendeurs ambulants",
}

YES_NO = {0: "non", 1: "oui"}
GENDER = {0: "femme", 1: "homme"}
ATTENDANCE = {0: "soir", 1: "journée"}

# Variable -> table de codes (pour décoder une valeur)
CODE_TABLES: dict[str, dict[int, str]] = {
    "Marital_status": MARITAL_STATUS,
    "Application_mode": APPLICATION_MODE,
    "Course": COURSE,
    "Daytime_evening_attendance": ATTENDANCE,
    "Previous_qualification": QUALIFICATION,
    "Nationality": NATIONALITY,
    "Mothers_qualification": QUALIFICATION,
    "Fathers_qualification": QUALIFICATION,
    "Mothers_occupation": OCCUPATION,
    "Fathers_occupation": OCCUPATION,
    "Displaced": YES_NO,
    "Educational_special_needs": YES_NO,
    "Debtor": YES_NO,
    "Tuition_fees_up_to_date": YES_NO,
    "Gender": GENDER,
    "Scholarship_holder": YES_NO,
    "International": YES_NO,
}

# --------------------------------------------------------------------------------------
# 3. Description des variables : (type, signification en français, groupe)
#    type : "nominale" (code sans ordre), "binaire", "numérique"
# --------------------------------------------------------------------------------------

VARIABLES: dict[str, tuple[str, str, str]] = {
    "Marital_status": ("nominale", "État civil", "démographie"),
    "Application_mode": ("nominale", "Voie d'admission (phase, contingent, transfert...)", "parcours antérieur"),
    "Application_order": ("numérique", "Rang du vœu (0 = premier choix, 9 = dernier)", "parcours antérieur"),
    "Course": ("nominale", "Filière suivie", "parcours antérieur"),
    "Daytime_evening_attendance": ("binaire", "Cours en journée (1) ou le soir (0)", "parcours antérieur"),
    "Previous_qualification": ("nominale", "Diplôme obtenu avant l'entrée", "parcours antérieur"),
    "Previous_qualification_grade": ("numérique", "Note du diplôme précédent (sur 200)", "parcours antérieur"),
    "Nationality": ("nominale", "Nationalité", "démographie"),
    "Mothers_qualification": ("nominale", "Niveau de diplôme de la mère", "socio-économique"),
    "Fathers_qualification": ("nominale", "Niveau de diplôme du père", "socio-économique"),
    "Mothers_occupation": ("nominale", "Profession de la mère", "socio-économique"),
    "Fathers_occupation": ("nominale", "Profession du père", "socio-économique"),
    "Admission_grade": ("numérique", "Note d'admission (sur 200)", "parcours antérieur"),
    "Displaced": ("binaire", "Étudiant déplacé (loin du domicile familial)", "démographie"),
    "Educational_special_needs": ("binaire", "Besoins éducatifs particuliers", "démographie"),
    "Debtor": ("binaire", "Débiteur envers l'établissement", "socio-économique"),
    "Tuition_fees_up_to_date": ("binaire", "Frais de scolarité à jour", "socio-économique"),
    "Gender": ("binaire", "Genre (1 = homme, 0 = femme)", "démographie"),
    "Scholarship_holder": ("binaire", "Boursier", "socio-économique"),
    "Age_at_enrollment": ("numérique", "Âge à l'inscription (années)", "démographie"),
    "International": ("binaire", "Étudiant international", "démographie"),
    "Curricular_units_1st_sem_credited": ("numérique", "Unités d'enseignement (UE) créditées (équivalences) au S1", "résultats S1"),
    "Curricular_units_1st_sem_enrolled": ("numérique", "UE inscrites au S1", "résultats S1"),
    "Curricular_units_1st_sem_evaluations": ("numérique", "Nombre d'évaluations passées au S1", "résultats S1"),
    "Curricular_units_1st_sem_approved": ("numérique", "UE validées au S1", "résultats S1"),
    "Curricular_units_1st_sem_grade": ("numérique", "Moyenne au S1 (sur 20)", "résultats S1"),
    "Curricular_units_1st_sem_without_evaluations": ("numérique", "UE sans évaluation au S1", "résultats S1"),
    "Curricular_units_2nd_sem_credited": ("numérique", "UE créditées (équivalences) au S2", "résultats S2"),
    "Curricular_units_2nd_sem_enrolled": ("numérique", "UE inscrites au S2", "résultats S2"),
    "Curricular_units_2nd_sem_evaluations": ("numérique", "Nombre d'évaluations passées au S2", "résultats S2"),
    "Curricular_units_2nd_sem_approved": ("numérique", "UE validées au S2", "résultats S2"),
    "Curricular_units_2nd_sem_grade": ("numérique", "Moyenne au S2 (sur 20)", "résultats S2"),
    "Curricular_units_2nd_sem_without_evaluations": ("numérique", "UE sans évaluation au S2", "résultats S2"),
    "Unemployment_rate": ("numérique", "Taux de chômage national (%) l'année d'inscription", "macro-économie"),
    "Inflation_rate": ("numérique", "Taux d'inflation (%) l'année d'inscription", "macro-économie"),
    "GDP": ("numérique", "Croissance du PIB (%) l'année d'inscription", "macro-économie"),
}

NOMINAL = [v for v, (t, _, _) in VARIABLES.items() if t == "nominale"]
BINARY = [v for v, (t, _, _) in VARIABLES.items() if t == "binaire"]
NUMERIC = [v for v, (t, _, _) in VARIABLES.items() if t == "numérique"]

TARGET = "Target"
CLASSES = ["Dropout", "Enrolled", "Graduate"]          # encodage entier 0, 1, 2 (demandé par DiCE)
CLASSES_FR = {"Dropout": "Décrochage", "Enrolled": "Toujours inscrit", "Graduate": "Diplômé"}


def label(var: str) -> str:
    """Libellé français d'une variable."""
    return VARIABLES[var][1] if var in VARIABLES else var


def decode(var: str, value) -> str:
    """Valeur lisible : decode('Course', 9119) -> 'Génie informatique'."""
    table = CODE_TABLES.get(var)
    if table is None:
        return f"{value:g}" if isinstance(value, float) else str(value)
    try:
        return table.get(int(value), f"code {value} (inconnu)")
    except (TypeError, ValueError):
        return str(value)
