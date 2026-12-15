"""Accords annotateurs / juge. Usage:
python -m src.accords --a humain_alimatou.csv --b humain_djiby.csv --juge outputs/judge/X.jsonl
python -m src.accords --simuler --juge outputs/judge/X.jsonl   (TEST, notes simulées, rien n'est écrit dans outputs/)
"""
import argparse, json, numpy as np, pandas as pd
from sklearn.metrics import cohen_kappa_score
from scipy.stats import spearmanr

CRIT = ["fidelite", "absence_hallucination", "respect_theorie", "adequation_profil", "actionnabilite"]

def kw(x, y):
    try: return cohen_kappa_score(x, y, weights="quadratic", labels=[1,2,3,4,5])
    except Exception: return float("nan")

def sp(x, y):
    return spearmanr(x, y)[0] if len(set(x)) > 1 and len(set(y)) > 1 else float("nan")

def charger_juge(chemin):
    L = []
    for l in open(chemin, encoding="utf-8"):
        if l.strip():
            d = json.loads(l); s = d.get("scores") or {}
            L.append({"instance": d["instance"], "type": d["type"], "niveau": d["niveau"],
                      "gen": str(d["generateur"]).lower(), **{"j_"+k: v for k, v in s.items()}})
    return pd.DataFrame(L)

def joindre(cle, juge):
    cle = cle.copy(); cle["gen"] = cle["generateur"].astype(str).str.lower()
    out = []
    for _, r in cle.iterrows():
        m = juge[(juge.instance == r.instance) & (juge.type == r.type) & (juge.niveau == r.niveau)]
        m = m[m.gen.apply(lambda g: g.startswith(r.gen.split("-")[0].split("/")[0]) or r.gen.startswith(g.split("-")[0]))]
        if len(m): out.append({**r.to_dict(), **m.iloc[0].to_dict()})
    return pd.DataFrame(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a"); ap.add_argument("--b"); ap.add_argument("--juge", required=True)
    ap.add_argument("--cle", default="outputs/humain/cle_relecture.csv")
    ap.add_argument("--simuler", action="store_true")
    a = ap.parse_args()
    cle = pd.read_csv(a.cle); jg = charger_juge(a.juge); df = joindre(cle, jg)
    print(f"{len(df)}/{len(cle)} explications retrouvées dans le fichier du juge")
    crit = [c for c in CRIT if "j_"+c in df.columns]
    print("critères communs :", crit)
    if a.simuler:
        rng = np.random.default_rng(0)
        print("*** SIMULATION : notes humaines fictives, uniquement pour tester le script ***")
        for n in ("A", "B"):
            for c in crit:
                df[f"{n}_{c}"] = np.clip(np.round(df["j_"+c] - rng.choice([0,1,1,2], len(df)) + rng.choice([0,0,1], len(df))), 1, 5)
    else:
        A = pd.read_csv(a.a).set_index("id"); B = pd.read_csv(a.b).set_index("id")
        for c in crit:
            df[f"A_{c}"] = df["id"].map(A[c]); df[f"B_{c}"] = df["id"].map(B[c])
    lignes = []
    for c in crit:
        d = df.dropna(subset=[f"A_{c}", f"B_{c}", "j_"+c])
        x, y, j = d[f"A_{c}"].astype(int), d[f"B_{c}"].astype(int), d["j_"+c].astype(int)
        h = (x + y) / 2
        lignes.append({"critère": c, "n": len(d), "kappa_A_B": kw(x, y), "spearman_A_B": sp(x, y),
                       "kappa_juge_A": kw(j, x), "kappa_juge_B": kw(j, y),
                       "spearman_juge_humains": sp(j, h), "moy_humains": h.mean(),
                       "moy_juge": j.mean(), "biais_juge": (j - h).mean()})
    R = pd.DataFrame(lignes).round(2)
    print(R.to_string(index=False))
    df["ecart_max"] = df[[f"A_{c}" for c in crit]].values.__sub__(df[[f"B_{c}" for c in crit]].values).__abs__().max(axis=1)
    print("\nPlus gros désaccords entre annotateurs :")
    print(df.sort_values("ecart_max", ascending=False)[["id", "instance", "type", "niveau", "gen", "ecart_max"]].head(6).to_string(index=False))
    if not a.simuler:
        R.to_csv("outputs/humain/accords.csv", index=False); print("écrit : outputs/humain/accords.csv")

if __name__ == "__main__":
    main()
