"""Dashboard : explicabilité démocratisée par des LLM (abandon et réussite d'étudiants).

Lancement, depuis la racine du projet :
    streamlit run dashboard/app.py

Le dashboard LIT uniquement les fichiers de outputs/ : il n'appelle aucune API et n'a besoin d'aucune clé.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import donnees as d  # noqa: E402

st.set_page_config(page_title="Explicabilité démocratisée", layout="wide")


@st.cache_data
def generations() -> pd.DataFrame:
    return d.charger_generations()


@st.cache_data
def instances() -> pd.DataFrame:
    return d.charger_instances()


@st.cache_data
def xai() -> dict:
    return d.charger_xai()


@st.cache_data
def juge() -> pd.DataFrame:
    return d.charger_juge()


gen, meta, sources, notes = generations(), instances(), xai(), juge()

st.title("Démocratiser l'explicabilité d'un modèle d'IA grâce aux LLM")
st.caption("Prédiction de l'abandon et de la réussite d'étudiants (UCI, 4 424 étudiants) · "
           "modèle h : LightGBM · lecture seule des fichiers de outputs/")
if st.sidebar.button("Recharger les fichiers"):
    st.cache_data.clear()
    st.rerun()
inclure_reglage = st.sidebar.checkbox("Inclure les 3 instances de réglage (R01 à R03)", value=False)
if not gen.empty and not inclure_reglage:
    gen = gen[gen["instance"].str.startswith("E")]

onglets = st.tabs(["Vue d'ensemble", "Une instance", "Comparer les LLM", "Juge"])

#  1. vue d'ensemble
with onglets[0]:
    st.subheader("Le modèle h")
    choix = d.lire_json(d.OUT / "models" / "h_choix.json")
    if choix:
        with st.expander("Choix du modèle et paramètres (h_choix.json)"):
            st.json(choix)
    col1, col2 = st.columns(2)
    for col, nom, titre in ((col1, "b4_confusion_test.png", "Matrice de confusion (test)"),
                            (col2, "b4_calibration_test.png", "Calibration (test)")):
        f = d.OUT / "figures" / nom
        if f.exists():
            col.image(str(f), caption=titre)
    st.subheader("Avancement des campagnes")
    comp = d.completude(gen)
    if comp.empty:
        st.info("Aucune explication d'évaluation (E01 à E15) pour l'instant : le fichier est écrit à la fin de chaque campagne.")
    else:
        st.dataframe(comp, hide_index=True)

#  2. une instance
with onglets[1]:
    ids = sorted(meta.index) if not meta.empty else sorted(gen["instance"].unique()) if not gen.empty else []
    if not inclure_reglage:
        ids = [i for i in ids if str(i).startswith("E")]
    if not ids:
        st.info("Aucune instance disponible.")
    else:
        inst = st.selectbox("Instance", ids)
        if not meta.empty and inst in meta.index:
            st.dataframe(meta.loc[[inst]])
        c1, c2, c3 = st.columns(3)

        shap = sources["shap"].get(inst)
        with c1:
            st.markdown("**SHAP** (variables les plus influentes)")
            if shap:
                t = pd.DataFrame(shap["top"])
                t["sens"] = t["contribution"].gt(0).map({True: "pousse vers la classe", False: "éloigne de la classe"})
                t["variable"] = t["variable"].str.replace("Curricular_units_", "UE_", regex=False)
                fig = px.bar(t, x="contribution", y="variable", orientation="h", color="sens",
                             color_discrete_map={"pousse vers la classe": "#1f77b4", "éloigne de la classe": "#d62728"})
                fig.update_yaxes(autorange="reversed", title=None, automargin=True)
                fig.update_layout(height=340, legend_title_text="", margin=dict(l=0, r=0, t=10, b=0),
                                  legend=dict(orientation="h", y=-0.25, x=0))
                st.caption(f"Classe expliquée : {shap.get('classe_expliquee', '?')}")
                st.plotly_chart(fig)
            else:
                st.write("Pas de sortie SHAP.")

        anc = sources["anchors"].get(inst)
        with c2:
            st.markdown("**Anchors** (règle suffisante)")
            if anc:
                st.write(" ET ".join(anc["regle"]) + f" → **{anc['classe']}**")
                st.caption(f"précision {anc['precision']} · couverture {anc['couverture']}")
            else:
                st.write("Pas de règle Anchors.")

        dic = sources["dice"].get(inst)
        with c3:
            st.markdown("**DiCE** (contrefactuel)")
            if dic and dic.get("trouve"):
                st.write(f"Pour atteindre **{dic['classe_cible']}** (score {dic.get('proba_cible', '?')}) :")
                for c in dic["changements"]:
                    st.write(f"- {c['variable']} : {c['avant']} → {c['apres']}")
                if dic.get("cible_de_repli"):
                    st.caption("Classe voisine : la classe visée en premier n'était pas atteignable.")
            else:
                st.write("Aucun contrefactuel actionnable trouvé.")

        st.divider()
        st.subheader("Explications produites par les LLM")
        if gen.empty:
            st.info("Pas encore de génération.")
        else:
            a, b = st.columns(2)
            type_x = a.selectbox("Type d'explication", d.TYPES)
            niveau = b.selectbox("Niveau", d.NIVEAUX)
            sel = gen[(gen["instance"] == inst) & (gen["type"] == type_x) & (gen["niveau"] == niveau)]
            if sel.empty:
                st.write("Aucune explication pour cette combinaison.")
            else:
                colonnes = st.columns(len(sel))
                for col, (_, ligne) in zip(colonnes, sel.iterrows()):
                    col.markdown(f"**{ligne['generateur']}** · {ligne['mots']} mots")
                    col.write(ligne["explication"])

#  3. comparer les LLM
with onglets[2]:
    if gen.empty:
        st.info("Pas encore de génération.")
    else:
        st.subheader("Longueur moyenne des explications")
        m = gen.groupby(["generateur", "niveau"])["mots"].mean().reset_index()
        fig = px.bar(m, x="niveau", y="mots", color="generateur", barmode="group",
                     category_orders={"niveau": d.NIVEAUX})
        fig.update_layout(yaxis_title="mots (moyenne)", xaxis_title=None, legend_title_text="")
        st.plotly_chart(fig)
        st.subheader("Mots par type d'explication")
        m2 = gen.groupby(["generateur", "type"])["mots"].mean().reset_index()
        st.plotly_chart(px.bar(m2, x="type", y="mots", color="generateur", barmode="group"))

#  4. juge
with onglets[3]:
    if notes.empty:
        st.info("Les notes du juge ne sont pas encore disponibles (outputs/judge/*.jsonl).")
    else:
        cols_notes = d.colonnes_scores(notes)
        cols_grp = d.colonnes_groupes(notes)
        if not cols_notes or len(cols_grp) < 2:
            st.warning("Format du juge non reconnu : colonnes disponibles = " + ", ".join(notes.columns))
            st.dataframe(notes.head(20))
        else:
            a, b, c = st.columns(3)
            note = a.selectbox("Note", cols_notes)
            lignes = b.selectbox("Lignes", cols_grp, index=0)
            colonnes = c.selectbox("Colonnes", cols_grp, index=1)
            pivot = notes.pivot_table(index=lignes, columns=colonnes, values=note, aggfunc="mean")
            st.plotly_chart(px.imshow(pivot, text_auto=".2f", aspect="auto", color_continuous_scale="Blues"))
            with st.expander("Données brutes du juge"):
                st.dataframe(notes)
