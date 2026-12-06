#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pipeline de traitement des besoins numériques déclarés des artisans (Côte d’Ivoire).
Unité d'analyse : le besoin (11 domaines), puis le répondant (classification Gower + PAM).
Fichier unique : contrôle, indicateurs, tests, segmentation des domaines, classification des répondants.
Usage : py pipeline_besoins.py --input base_analyse.xlsx --outdir out --perm 999 --boot 999
"""
import os, sys, argparse, json, warnings, textwrap
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np, pandas as pd
from scipy import stats
from scipy.cluster.hierarchy import linkage, fcluster, dendrogram
from scipy.spatial.distance import pdist, squareform
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from scipy import optimize
warnings.filterwarnings("ignore")
plt.rcParams.update({"font.size":10,"axes.labelsize":10,"xtick.labelsize":10,"ytick.labelsize":10,"legend.fontsize":9,"axes.titlesize":10.5})
MIN_DIFFUSION = 10
C_BLUE, C_ORANGE, C_INK, C_MUTED, C_SURF = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#fcfcfb"
RAMP5 = ["#86b6ef", "#3987e5", "#256abf", "#184f95", "#0d366b"]
DIVERGING = LinearSegmentedColormap.from_list("div", [C_ORANGE, "#e9e8e4", C_BLUE])
SHORT = {"equipements": "Équipements", "connexion": "Connexion", "competences": "Compétences", "communication": "Communication",
         "clientele": "Clientèle", "commandes": "Commandes", "gestion": "Gestion", "paiements": "Paiements",
         "information": "Information", "securite": "Sécurité", "livraison": "Livraison"}
CHOIX = {"equip": (10, "Équipements"), "outil": (21, "Outils et services utilisés"), "obst": (89, "Obstacles"),
         "sujet": (105, "Sujets de formation"), "appui": (117, "Appuis publics")}

THEMES = ["equipements", "connexion", "competences", "communication", "clientele", "commandes",
          "gestion", "paiements", "information", "securite", "livraison"]
LABEL = {"equipements": "Équipements et outils", "connexion": "Connexion et accès Internet",
         "competences": "Compétences et formation", "communication": "Communication et visibilité",
         "clientele": "Recherche et fidélisation clientèle", "commandes": "Commandes et vente en ligne",
         "gestion": "Gestion de l'activité", "paiements": "Paiements numériques",
         "information": "Information et démarches", "securite": "Sécurité et protection des données",
         "livraison": "Livraison et suivi"}
NIV = {"Aucun besoin": 0, "Besoin faible": 1, "Besoin modéré": 2, "Besoin élevé": 3, "Besoin très élevé": 4}
URG = {"Pas urgent": 0, "Pas urgent : au-delà de 12 mois": 0, "Urgent : dans les 12 prochains mois": 1,
       "Très urgent : dans les 3 prochains mois": 2}
SAT = {"Pas du tout satisfait": 1, "Peu satisfait": 2, "Moyennement satisfait": 3, "Satisfait": 4, "Très satisfait": 5}
ZONES = {"Abidjan": "Sud-Abidjan", "La Mé": "Sud-Abidjan", "Sud-Comoé": "Sud-Abidjan", "Lôh-Djiboua": "Sud-Abidjan",
         "San-Pédro": "Ouest", "Nawa": "Ouest", "Cavally": "Ouest", "Gôh": "Centre-Ouest", "Haut-Sassandra": "Centre-Ouest",
         "Tonkpi": "Ouest", "Gbôklé": "Ouest", "Gbêkê": "Centre", "Bélier": "Centre", "Indénié-Djuablin": "Est", "Poro": "Nord", "Bagoué": "Nord", "Tchologo": "Nord", "Woroba": "Nord"}


def log(*a):
    print(*a, flush=True)


def bh(p):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p)
    q = p[o] * n / (np.arange(n) + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(n); out[o] = np.minimum(q, 1)
    return out


# ------------------------------------------------------------------ 1. chargement et audit
def load_clean(path):
    raw = pd.read_excel(path)
    if "ID_repondant" not in raw.columns:
        sys.exit("Fichier d'entrée non reconnu : la colonne « ID_repondant » est absente. Ce programme attend la base préparée "
                 "(base_analyse_2081.xlsx, 2 081 lignes et 129 colonnes), et non l'export brut de KoboToolbox. "
                 "Commande : py pipeline_besoins.py --input base_analyse_2081.xlsx --output resultats_besoins")
    audit = {"lignes_brutes": len(raw), "colonnes_brutes": raw.shape[1]}
    c = raw.columns
    d = pd.DataFrame(index=raw.index)
    d["id_brut"] = raw["ID_repondant"]
    audit["id_dupliques_lignes"] = int(raw["ID_repondant"].duplicated(keep=False).sum())
    audit["id_uniques"] = int(raw["ID_repondant"].nunique())
    d["uid"] = ["R%05d" % (i + 1) for i in range(len(raw))]
    if "date_enquete" in raw.columns:
        dt = pd.to_datetime(raw["date_enquete"], errors="coerce", format="mixed", dayfirst=True)
        audit["dates_invalides"] = int(dt.isna().sum())
        d["date"] = dt
    else:
        audit["dates_invalides"] = "colonne absente (date non utilisée dans les analyses)"
    d["genre"] = raw[c[1]]; d["age"] = raw[c[2]].str.strip()
    d["branche"] = raw[c[3]].str.extract(r"(B\.\d)")[0]
    d["district"] = raw[c[4]]; d["zone"] = d["district"].map(ZONES)
    d["milieu"] = raw[c[5]]; d["anciennete"] = raw[c[6]]
    d["instruction"] = raw[c[7]]; d["taille"] = raw[c[8]]; d["formel"] = raw[c[9]]
    d["aisance"] = raw[c[31]].str.replace("’", "'")
    for nm_, ix_ in [("acces_internet", 18), ("freq_internet", 19), ("cout_connexion", 20), ("souhait_formation", 104),
                     ("format_formation", 115), ("mode_accompagnement", 116)]:
        d[nm_] = raw[c[ix_]].astype(str).str.replace("’", "'").where(raw[c[ix_]].notna())
    for k, t in enumerate(THEMES):
        b = 33 + 4 * k
        d["niv_" + t] = raw[c[b + 1]].map(NIV)
        d["urg_" + t] = raw[c[b + 2]].map(URG)
        d["sat_" + t] = raw[c[b + 3]].map(SAT)
    for k, t in enumerate(THEMES):
        d["pri_" + t] = raw[c[78 + k]].astype(float)
    d["nb_priorites"] = d[["pri_" + t for t in THEMES]].sum(axis=1)
    audit["consentement_non"] = int((raw[c[0]] != "Oui").sum())
    audit["mineurs"] = int((d["age"] == "Moins de 18 ans").sum())
    audit["mineurs_plus_10_ans"] = int(((d["age"] == "Moins de 18 ans") & (d["anciennete"] == "Plus de 10 ans")).sum())
    audit["priorites_diff_de_3"] = int((d["nb_priorites"] != 3).sum())
    audit["aucun_besoin_mais_prioritaire"] = int(sum(((d["niv_" + t] == 0) & (d["pri_" + t] == 1)).sum() for t in THEMES))
    audit["besoin_faible_ou_nul_et_tres_urgent"] = int(sum(((d["niv_" + t] <= 1) & (d["urg_" + t] == 2)).sum() for t in THEMES))
    audit["satisfait_et_besoin_tres_eleve"] = int(sum(((d["sat_" + t] >= 4) & (d["niv_" + t] == 4)).sum() for t in THEMES))
    for v in ["niv", "urg", "sat"]:
        audit["NA_" + v] = {t: int(d[f"{v}_{t}"].isna().sum()) for t in THEMES}
    colonnes_a_ignorer = [col for col in ["ID_repondant", "date_enquete"] if col in raw.columns]
    audit["lignes_identiques_hors_id"] = int(raw.drop(columns=colonnes_a_ignorer).duplicated().sum())
    for pre, (st, lab) in CHOIX.items():
        for j in range(st + 1, len(c)):
            if not str(c[j]).startswith(str(c[st]) + "/"):
                break
            d[pre + "__" + str(c[j]).split("/", 1)[1]] = raw[c[j]].astype(float)
    d["mineur"] = (d["age"] == "Moins de 18 ans")
    return d, audit


def mats(d):
    B = d[["niv_" + t for t in THEMES]].to_numpy(float)
    U = d[["urg_" + t for t in THEMES]].to_numpy(float)
    S = d[["sat_" + t for t in THEMES]].to_numpy(float)
    P = d[["pri_" + t for t in THEMES]].to_numpy(float)
    return B, U, S, P


# ------------------------------------------------------------------ 2. caractéristiques par besoin
def need_features(B, U, S, P):
    nm = np.nanmean
    f = pd.DataFrame(index=THEMES)
    f["niveau_moyen"] = nm(B, 0)
    f["pct_eleve"] = nm(np.where(np.isnan(B), np.nan, B >= 3), 0) * 100
    f["pct_urgent"] = nm(np.where(np.isnan(U), np.nan, U >= 1), 0) * 100
    f["pct_tres_urgent"] = nm(np.where(np.isnan(U), np.nan, U == 2), 0) * 100
    f["pct_insatisfait"] = nm(np.where(np.isnan(S), np.nan, S <= 2), 0) * 100
    f["satisfaction_0_100"] = (nm(S, 0) - 1) / 4 * 100
    f["importance_0_100"] = nm(B, 0) / 4 * 100
    f["opportunite"] = f["importance_0_100"] + np.maximum(f["importance_0_100"] - f["satisfaction_0_100"], 0)
    f["pct_priorite"] = nm(P, 0) * 100
    return f


FEATS = ["niveau_moyen", "pct_urgent", "pct_insatisfait", "pct_priorite", "opportunite"]


def zs(F):
    X = F[FEATS].to_numpy(float)
    sd = X.std(0, ddof=1); sd[sd == 0] = 1
    return (X - X.mean(0)) / sd


def sil(D, lab):
    n = len(lab); s = np.zeros(n)
    for i in range(n):
        own = lab == lab[i]
        if own.sum() <= 1:
            continue
        a = D[i, own & (np.arange(n) != i)].mean()
        b = min(D[i, lab == k].mean() for k in np.unique(lab) if k != lab[i])
        s[i] = (b - a) / max(a, b)
    return s.mean()


def cluster_needs(Z, ks=(2, 3, 4), method="ward"):
    D = squareform(pdist(Z))
    L = linkage(Z if method == "ward" else pdist(Z), method)
    out = {}
    for k in ks:
        lab = fcluster(L, k, "maxclust")
        out[k] = (lab, sil(D, lab) if len(np.unique(lab)) > 1 else -1.0)
    return out, L


def gap_statistique(Z, kmax=5, B=999, seed=2025):
    """Statistique Gap (Tibshirani et al., 2001) avec Ward et références uniformes sur la boîte englobante."""
    rng = np.random.default_rng(seed)
    def logW(X, k):
        if k == 1: return np.log(((X - X.mean(0)) ** 2).sum())
        lab = fcluster(linkage(X, "ward"), k, "maxclust")
        return np.log(sum(((X[lab == g] - X[lab == g].mean(0)) ** 2).sum() for g in np.unique(lab)))
    lo, hi = Z.min(0), Z.max(0); ref = np.zeros((B, kmax))
    for b in range(B):
        R = rng.uniform(lo, hi, Z.shape)
        for k in range(1, kmax + 1): ref[b, k - 1] = logW(R, k)
    obs = np.array([logW(Z, k) for k in range(1, kmax + 1)])
    gap = ref.mean(0) - obs; sk = ref.std(0) * np.sqrt(1 + 1 / B)
    kr = next((k for k in range(1, kmax) if gap[k - 1] >= gap[k] - sk[k]), kmax)
    return pd.DataFrame({"k": range(1, kmax + 1), "gap": gap.round(3), "erreur_type": sk.round(3), "k_retenu_regle_Tibshirani": kr})


def sensibilite_indicateurs(F):
    """Retrait successif de chacun des cinq indicateurs : k = 2, silhouette et ARI par rapport à la partition principale."""
    from sklearn.metrics import adjusted_rand_score as ari
    base = fcluster(linkage(zs(F), "ward"), 2, "maxclust"); rows = []
    for ret in FEATS:
        X = F[[c for c in FEATS if c != ret]].to_numpy(float); sd = X.std(0, ddof=1); Z = (X - X.mean(0)) / sd
        lab = fcluster(linkage(Z, "ward"), 2, "maxclust")
        rows.append({"indicateur_retire": ret, "silhouette_k2": round(sil(squareform(pdist(Z)), lab), 3), "ARI_vs_principale": round(ari(base, lab), 3)})
    X = F[["pct_urgent", "pct_insatisfait", "pct_priorite"]].to_numpy(float); Z = (X - X.mean(0)) / X.std(0, ddof=1)
    lab = fcluster(linkage(Z, "ward"), 2, "maxclust")
    rows.append({"indicateur_retire": "seuls urgence, insatisfaction et priorite conserves", "silhouette_k2": round(sil(squareform(pdist(Z)), lab), 3), "ARI_vs_principale": round(ari(base, lab), 3)})
    rows.append({"indicateur_retire": "corr(niveau_moyen, opportunite)", "silhouette_k2": round(F["niveau_moyen"].corr(F["opportunite"]), 3), "ARI_vs_principale": np.nan})
    rows.append({"indicateur_retire": "corr(niveau_moyen, pct_priorite)", "silhouette_k2": round(F["niveau_moyen"].corr(F["pct_priorite"]), 3), "ARI_vs_principale": np.nan})
    return pd.DataFrame(rows)


def best_k(Z, ks=(2, 3, 4)):
    o, _ = cluster_needs(Z, ks)
    k = max(o, key=lambda q: o[q][1])
    return k, o[k][1], o[k][0]


# ------------------------------------------------------------------ 3. modèles de besoins
def need_models(B, P):
    out = {}
    cc = ~np.isnan(B).any(1)
    X = B[cc]
    chi, p = stats.friedmanchisquare(*[X[:, j] for j in range(X.shape[1])])
    n, k = X.shape
    out["friedman"] = {"n_cas_complets": int(n), "chi2": float(chi), "ddl": k - 1, "p": float(p), "W_kendall": float(chi / (n * (k - 1)))}
    Pn = P[~np.isnan(P).any(1)]
    n2, k2 = Pn.shape
    T = Pn.sum(0); R = Pn.sum(1)
    Q = (k2 - 1) * (k2 * (T ** 2).sum() - T.sum() ** 2) / (k2 * R.sum() - (R ** 2).sum())
    out["cochran"] = {"n": int(n2), "Q": float(Q), "ddl": k2 - 1, "p": float(stats.chi2.sf(Q, k2 - 1))}
    rows = []
    for j, t in enumerate(THEMES):
        oth = np.nanmean(np.delete(B, j, 1), 1)
        m = ~np.isnan(B[:, j]) & ~np.isnan(oth)
        diff = B[m, j] - oth[m]
        try:
            pv = stats.wilcoxon(diff).pvalue
        except Exception:
            pv = np.nan
        rows.append({"besoin": t, "n": int(m.sum()), "ecart_moyen_vs_autres": diff.mean(), "p_wilcoxon": pv})
    r = pd.DataFrame(rows)
    r["p_BH"] = bh(r["p_wilcoxon"].to_numpy())
    return out, r


# ------------------------------------------------------------------ 4. segmentation des besoins : validation
def need_segmentation(B, U, S, P, nperm, nboot, seed=2025):
    rng = np.random.default_rng(seed)
    F = need_features(B, U, S, P)
    k, s, lab = best_k(zs(F))
    rng_obs = float(np.ptp(F["niveau_moyen"]))
    allk, _ = cluster_needs(zs(F))
    n = B.shape[0]
    ns, nr = [], []; nsk = {kk: [] for kk in (2, 3, 4)}
    for _ in range(nperm):
        idx = np.argsort(rng.random(B.shape), axis=1)
        Bp, Up, Sp, Pp = (np.take_along_axis(M, idx, 1) for M in (B, U, S, P))
        Fp = need_features(Bp, Up, Sp, Pp)
        oo_, _ = cluster_needs(zs(Fp))
        for kk in nsk: nsk[kk].append(oo_[kk][1])
        ns.append(max(v[1] for v in oo_.values())); nr.append(float(np.ptp(Fp["niveau_moyen"])))
    ns = np.array(ns); nr = np.array(nr)
    p_sil = (1 + (ns >= s).sum()) / (nperm + 1)
    p_rng = (1 + (nr >= rng_obs).sum()) / (nperm + 1)
    J = np.zeros((nboot, k)); co = np.zeros((len(THEMES),) * 2); ranks = np.zeros((nboot, len(THEMES))); ks = []
    for b in range(nboot):
        ii = rng.integers(0, n, n)
        Fb = need_features(B[ii], U[ii], S[ii], P[ii]); Zb = zs(Fb)
        o, _ = cluster_needs(Zb, (k,)); lb = o[k][0]
        for q, r in enumerate(np.unique(lab)):
            J[b, q] = max(((lab == r) & (lb == z)).sum() / ((lab == r) | (lb == z)).sum() for z in np.unique(lb))
        co += (lb[:, None] == lb[None, :])
        ranks[b] = stats.rankdata(-Fb["opportunite"].to_numpy())
        ks.append(best_k(Zb)[0])
    return {"F": F, "k": k, "sil": s, "lab": lab, "allk": {kk: float(v[1]) for kk, v in allk.items()},
            "p_sil": float(p_sil), "p_range": float(p_rng), "range_obs": rng_obs,
            "null_sil": ns, "null_k": {kk: np.array(v) for kk, v in nsk.items()}, "jaccard_all": J, "null_rng": nr, "jaccard": J.mean(0),
            "co": co / nboot, "rank_ci": np.percentile(ranks, [2.5, 50, 97.5], axis=0),
            "k_boot": pd.Series(ks).value_counts(normalize=True).to_dict()}


# ------------------------------------------------------------------ 5. effets de contexte
def ctx_T(G, Bz, M, mj):
    cnt = G.T @ M; sm = G.T @ Bz
    with np.errstate(invalid="ignore", divide="ignore"):
        mc = sm / cnt
    return np.nansum(cnt * (mc - mj) ** 2)


def ctx_effects(d, B, nperm, seed=7):
    rng = np.random.default_rng(seed)
    M = (~np.isnan(B)).astype(float); Bz = np.nan_to_num(B)
    rows = []
    for var in ["branche", "zone", "milieu", "genre", "age", "formel", "instruction", "taille", "anciennete", "aisance"]:
        g = d[var].astype("category"); ok = g.notna().to_numpy()
        codes = g.cat.codes.to_numpy(); L = len(g.cat.categories)
        G = np.eye(L)[codes[ok]]; Mo, Bo = M[ok], Bz[ok]
        mjo = Bo.sum(0) / Mo.sum(0)
        T = ctx_T(G, Bo, Mo, mjo)
        nl = np.array([ctx_T(G[rng.permutation(len(G))], Bo, Mo, mjo) for _ in range(nperm)])
        sst = np.nansum(((Bo - mjo) ** 2) * Mo)
        rows.append({"contexte": var, "niveaux": L, "T": T, "R2": T / sst, "p_perm": (1 + (nl >= T).sum()) / (nperm + 1)})
    r = pd.DataFrame(rows); r["p_BH"] = bh(r["p_perm"].to_numpy())
    return r


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n; den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (c - h, c + h)


def need_by_context(d, B, P, var, nmin=10):
    rows = []
    for lv in sorted(d[var].dropna().unique()):
        m = (d[var] == lv).to_numpy(); n = int(m.sum())
        for j, t in enumerate(THEMES):
            b = B[m, j]; b = b[~np.isnan(b)]; k = int(P[m, j].sum()); lo, hi = wilson(k, n); ok = n >= nmin
            rows.append({"contexte": var, "niveau": lv, "n": n, "besoin": t,
                         "niveau_moyen": b.mean() if ok and len(b) else np.nan,
                         "pct_priorite": 100 * k / n if ok else np.nan,
                         "IC95_bas": 100 * lo if ok else np.nan, "IC95_haut": 100 * hi if ok else np.nan})
    return pd.DataFrame(rows)


def priorite_contexte(d, P, var, nboot, seed=11):
    rng = np.random.default_rng(seed); rows = []
    for lv in sorted(d[var].dropna().unique()):
        m = np.where((d[var] == lv).to_numpy())[0]; n = len(m)
        sh = P[m].mean(0); top = int(np.argmax(sh)); win = 0
        for _ in range(nboot):
            ii = rng.choice(m, n)
            win += int(np.argmax(P[ii].mean(0)) == top)
        rows.append({"contexte": var, "niveau": lv, "n": n, "besoin_prioritaire": THEMES[top],
                     "pct": 100 * sh[top], "proba_bootstrap_rang1": win / nboot})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ 6. témoin positif
def positive_control(n=2000, nperm=199, nboot=199, seed=3):
    rng = np.random.default_rng(seed)
    grp = np.array([0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2])
    mu = np.array([3.4, 2.4, 1.3]); pu = np.array([.7, .4, .15]); sat_mu = np.array([1.8, 3.0, 4.2])
    B = np.clip(np.round(rng.normal(mu[grp], 0.9, (n, 11))), 0, 4)
    U = (rng.random((n, 11)) < pu[grp]).astype(float) + (rng.random((n, 11)) < pu[grp] / 2)
    S = np.clip(np.round(rng.normal(sat_mu[grp], 0.9, (n, 11))), 1, 5)
    P = np.zeros((n, 11)); w = np.array([.6, .3, .1])[grp]
    for i in range(n):
        P[i, rng.choice(11, 3, replace=False, p=w / w.sum())] = 1
    r = need_segmentation(B, U, S, P, nperm, nboot)
    from sklearn.metrics import adjusted_rand_score
    return {"k": r["k"], "sil": r["sil"], "p_sil": r["p_sil"], "jaccard_min": float(r["jaccard"].min()),
            "ARI_vs_verite": float(adjusted_rand_score(grp, r["lab"]))}


# ------------------------------------------------------------------ polychoriques 
_GLx, _GLw = np.polynomial.legendre.leggauss(48)


def bvn_cdf(h, k, rho):
    t = 0.5 * rho * (_GLx + 1)
    w = 0.5 * rho * _GLw
    h3, k3 = h[..., None], k[..., None]
    integrand = np.exp(-(h3 * h3 - 2 * h3 * k3 * t + k3 * k3) / (2 * (1 - t * t))) / np.sqrt(1 - t * t)
    return stats.norm.cdf(h) * stats.norm.cdf(k) + (integrand * w).sum(-1) / (2 * np.pi)


def polychoric(x, y, K):
    T = np.zeros((K, K))
    np.add.at(T, (x.astype(int), y.astype(int)), 1)
    N = T.sum()
    if N < 30:
        return np.nan, int(N)
    cx, cy = np.cumsum(T.sum(1)) / N, np.cumsum(T.sum(0)) / N
    a = np.r_[-8, stats.norm.ppf(np.clip(cx[:-1], 1e-6, 1 - 1e-6)), 8]
    b = np.r_[-8, stats.norm.ppf(np.clip(cy[:-1], 1e-6, 1 - 1e-6)), 8]
    H, Kk = np.meshgrid(a, b, indexing="ij")

    def nll(rho):
        F = bvn_cdf(H, Kk, rho)
        P = F[1:, 1:] - F[:-1, 1:] - F[1:, :-1] + F[:-1, :-1]
        return -(T * np.log(np.clip(P, 1e-10, None))).sum()

    r = optimize.minimize_scalar(nll, bounds=(-0.98, 0.98), method="bounded", options={"xatol": 1e-4})
    return float(r.x), int(N)


def polychoric_matrix(M, K):
    cols = list(M.columns)
    p = len(cols)
    R = np.eye(p)
    ns = []
    for i in range(p):
        for j in range(i + 1, p):
            d = M[[cols[i], cols[j]]].dropna()
            r, n = polychoric(d.iloc[:, 0].values, d.iloc[:, 1].values, K)
            R[i, j] = R[j, i] = r
            ns.append(n)
    return pd.DataFrame(R, index=cols, columns=cols), int(np.median(ns))


def smooth_corr(R):
    w, V = np.linalg.eigh(R)
    if w.min() > 1e-6:
        return R
    w = np.clip(w, 1e-3, None)
    S = V @ np.diag(w) @ V.T
    d = np.sqrt(np.diag(S))
    return S / np.outer(d, d)


def kmo_bartlett(R, n):
    R = smooth_corr(R)
    p = R.shape[0]
    inv = np.linalg.inv(R)
    pc = -inv / np.sqrt(np.outer(np.diag(inv), np.diag(inv)))
    off = ~np.eye(p, dtype=bool)
    r2, p2 = (R[off] ** 2).sum(), (pc[off] ** 2).sum()
    kmo = r2 / (r2 + p2)
    msa = [(R[i, off[i]] ** 2).sum() / ((R[i, off[i]] ** 2).sum() + (pc[i, off[i]] ** 2).sum()) for i in range(p)]
    chi2 = -(n - 1 - (2 * p + 5) / 6) * np.log(np.linalg.det(R))
    dof = p * (p - 1) / 2
    return float(kmo), np.array(msa), float(chi2), dof, float(1 - stats.chi2.cdf(chi2, dof))




def structure(B, U, S):
    rows, store = [], {}
    sets = {"besoins": (B, 5), "urgence": (U, 3), "satisfaction": (S - 1, 5)}
    for name, (M, K) in sets.items():
        R, n = polychoric_matrix(pd.DataFrame(M, columns=THEMES), K)
        kmo, msa, chi2, dof, p = kmo_bartlett(R.values, n)
        ev = np.sort(np.linalg.eigvalsh(smooth_corr(R.values)))[::-1]
        off = R.values[~np.eye(11, dtype=bool)]
        rows.append({"jeu": name, "n_median_paires": n, "correl_moyenne": round(float(off.mean()), 3),
                     "correl_max_abs": round(float(np.abs(off).max()), 3), "KMO": round(kmo, 3), "Bartlett_chi2": round(chi2, 1),
                     "ddl": int(dof), "Bartlett_p": p, "nb_vp_sup_1": int((ev > 1).sum()), "part_variance_1re_vp": round(float(ev[0] / ev.sum()), 3),
                     "decision": "ACP/AF justifiée" if (kmo >= 0.6 and p < 0.05) else "structure latente non démontrée"})
        store[name] = (R, ev)
    return pd.DataFrame(rows), store


def kw_context(d, B):
    rows = []
    for var in ["branche", "zone", "milieu", "genre", "age", "instruction", "anciennete", "taille", "formel"]:
        for j, t in enumerate(THEMES):
            m = d[var].notna().to_numpy() & ~np.isnan(B[:, j])
            groups = [B[m & (d[var] == lv).to_numpy(), j] for lv in d[var].dropna().unique()]
            groups = [g for g in groups if len(g) >= 5]
            H, p = stats.kruskal(*groups)
            n = sum(len(g) for g in groups)
            rows.append({"facteur": var, "besoin": t, "n": n, "H": H, "p": p, "epsilon2": H / (n - 1) if n > 1 else np.nan})
    r = pd.DataFrame(rows); r["p_BH"] = bh(r["p"].to_numpy()); r["significatif_bh_5pct"] = r["p_BH"] < 0.05
    return r


def besoins_par_theme(B, U, S):
    rows = []
    for j, t in enumerate(THEMES):
        b = B[:, j]; bv = b[~np.isnan(b)]; u = U[:, j]; u = u[~np.isnan(u)]; s_ = S[:, j]; s_ = s_[~np.isnan(s_)]
        r = {"theme": SHORT[t], "n_valides": len(bv), "moyenne_besoin_0_4": round(bv.mean(), 2), "mediane_besoin": float(np.median(bv)),
             "pct_eleve_ou_tres_eleve": round(100 * (bv >= 3).mean(), 1), "pct_tres_urgent_ou_urgent": round(100 * (u >= 1).mean(), 1),
             "pct_peu_ou_pas_satisfait": round(100 * (s_ <= 2).mean(), 1)}
        for v, nm in enumerate(["Aucun", "Faible", "Modéré", "Élevé", "Très élevé"]):
            r["pct_" + nm] = round(100 * (bv == v).mean(), 1)
        for v, nm in enumerate(["Pas urgent", "Urgent", "Très urgent"]):
            r["urg_" + nm] = round(100 * (u == v).mean(), 1)
        for v, nm in enumerate(["Pas du tout", "Peu", "Moyennement", "Satisfait", "Très satisfait"]):
            r["sat_" + nm] = round(100 * (s_ == v + 1).mean(), 1)
        rows.append(r)
    return pd.DataFrame(rows)


def choix_multiples(d):
    rows = []
    n = len(d)
    for pre, (st, lab) in CHOIX.items():
        for c in [c for c in d.columns if c.startswith(pre + "__")]:
            k = int(d[c].sum()); lo, hi = wilson(k, n)
            rows.append({"question": lab, "modalite": c.split("__", 1)[1], "n_oui": k, "base": n,
                         "pct_repondants": round(100 * k / n, 1), "ic95_bas": round(100 * lo, 1), "ic95_haut": round(100 * hi, 1)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ figures 
def style(ax, grid="y"):
    ax.set_facecolor(C_SURF)
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    for s_ in ("left", "bottom"):
        ax.spines[s_].set_color("#c9c8c3")
    ax.tick_params(colors=C_MUTED, labelsize=9)
    if grid:
        ax.grid(axis=grid, color="#e6e5e1", lw=0.8); ax.set_axisbelow(True)


def savefig(fig, path):
    fig.patch.set_facecolor(C_SURF); fig.savefig(path, dpi=200, bbox_inches="tight", facecolor=C_SURF); plt.close(fig)


def stacked(ax, t, names, cols, prefix, title):
    left = np.zeros(len(t))
    for nm, col in zip(names, cols):
        v = t[prefix + nm].values
        ax.barh(t["theme"], v, left=left, color=col, edgecolor=C_SURF, linewidth=1.5, label=nm); left += v
    style(ax, "x"); ax.set_xlabel("% des répondants (réponses valides)", color=C_MUTED)
    ax.set_title(title, loc="left", color=C_INK, fontsize=10.5)
    ax.legend(ncol=5, frameon=False, fontsize=9.5, loc="upper center", bbox_to_anchor=(0.5, -0.12), labelcolor=C_MUTED)


def make_figures(out, d, B, bpt, res, st, kw, ctxr):
    fd = os.path.join(out, "figures"); os.makedirs(fd, exist_ok=True)
    F = res["F"]; lab = res["lab"]
    t = bpt.sort_values("moyenne_besoin_0_4")
    fig, ax = plt.subplots(figsize=(6.3, 4.8))
    stacked(ax, t, ["Aucun", "Faible", "Modéré", "Élevé", "Très élevé"], RAMP5, "pct_", "Niveau de besoin déclaré par thème")
    savefig(fig, fd + "/fig1_besoins_par_theme.png")
    fig, axes = plt.subplots(2, 1, figsize=(6.3, 8.4), sharey=False)
    stacked(axes[0], t, ["Pas urgent", "Urgent", "Très urgent"], [RAMP5[0], RAMP5[2], RAMP5[4]], "urg_", "Urgence du besoin")
    stacked(axes[1], t, ["Pas du tout", "Peu", "Moyennement", "Satisfait", "Très satisfait"], RAMP5, "sat_", "Satisfaction actuelle du besoin")
    axes[1].set_ylabel(""); fig.tight_layout(); savefig(fig, fd + "/fig2_urgence_satisfaction.png")
    R, _ = st["besoins"]; labs = [SHORT[x] for x in THEMES]
    fig, ax = plt.subplots(figsize=(6.3, 6.2))
    im = ax.imshow(R.values, cmap=DIVERGING, vmin=-1, vmax=1)
    ax.set_xticks(range(11), labs, rotation=60, ha="right", fontsize=9.5); ax.set_yticks(range(11), labs, fontsize=9.5)
    for i in range(11):
        for j in range(11):
            ax.text(j, i, f"{R.values[i, j]:.2f}", ha="center", va="center", fontsize=9.5, color=C_INK)
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title("Corrélations polychoriques entre niveaux de besoin", loc="left", fontsize=10.5, color=C_INK)
    savefig(fig, fd + "/fig3_polychorique.png")
    ks = [2, 3, 4]; obs = [res["allk"][k] for k in ks]
    nk = res["null_k"]
    fig, axes = plt.subplots(2, 1, figsize=(6.3, 7.0))
    ax = axes[0]
    ax.fill_between(ks, [np.percentile(nk[k], 5) for k in ks], [np.percentile(nk[k], 95) for k in ks], color=C_ORANGE, alpha=0.25, lw=0)
    ax.plot(ks, [np.median(nk[k]) for k in ks], color=C_ORANGE, lw=2, label="Besoins permutés (médiane, 5-95 %)")
    ax.plot(ks, obs, color=C_BLUE, lw=2, marker="o", ms=6, mfc=C_BLUE, mec=C_SURF, mew=1.5, label="Besoins observés")
    ax.axhline(0.5, color="#9a9893", lw=1, ls="--"); ax.text(2, 0.51, "seuil de décision : 0,5", fontsize=9.5, color=C_MUTED)
    style(ax); ax.set_ylim(0, 1); ax.set_xticks(ks); ax.set_xlabel("Nombre de segments k", color=C_MUTED); ax.set_ylabel("Silhouette moyenne", color=C_MUTED)
    ax.set_title("Silhouette : observé vs permuté", loc="left", fontsize=10.5, color=C_INK); ax.legend(frameon=False, fontsize=9.5, labelcolor=C_MUTED, loc="upper right")
    ax = axes[1]
    ax.hist(res["null_rng"], bins=30, color="#c9c8c3", edgecolor=C_SURF); ax.axvline(res["range_obs"], color=C_BLUE, lw=2)
    style(ax); ax.set_xlabel("Étendue du niveau moyen entre besoins", color=C_MUTED); ax.set_ylabel("Permutations", color=C_MUTED)
    ax.set_title(f"Étendue observée vs nulle (p = {res['p_range']:.3f})", loc="left", fontsize=10.5, color=C_INK)
    fig.tight_layout(); savefig(fig, fd + "/fig4_silhouette_nul.png")
    ev = st["besoins"][1]
    fig, ax = plt.subplots(figsize=(6.3, 3.9))
    ax.plot(range(1, 12), ev, color=C_BLUE, lw=2, marker="o", ms=6, mfc=C_BLUE, mec=C_SURF, mew=1.5); ax.axhline(1, color="#9a9893", lw=1, ls="--")
    style(ax); ax.set_xlabel("Composante", color=C_MUTED); ax.set_ylabel("Valeur propre", color=C_MUTED)
    ax.set_title("Valeurs propres (polychoriques, niveaux de besoin)", loc="left", fontsize=10.5, color=C_INK); savefig(fig, fd + "/fig5_valeurs_propres.png")
    fig, ax = plt.subplots(figsize=(6.3, 3.9))
    ax.bar([str(i + 1) for i in range(len(res["jaccard"]))], res["jaccard"], color=C_BLUE, width=0.6)
    ax.axhline(0.75, color="#9a9893", lw=1, ls="--"); ax.axhline(0.6, color="#9a9893", lw=1, ls=":")
    style(ax); ax.set_ylim(0, 1); ax.set_xlabel(f"Segment de besoins (k = {res['k']})", color=C_MUTED); ax.set_ylabel("Indice de Jaccard moyen", color=C_MUTED)
    ax.set_title("Stabilité bootstrap des segments de besoins", loc="left", fontsize=10.5, color=C_INK); savefig(fig, fd + "/fig6_stabilite.png")
    facs = ["branche", "zone", "milieu", "genre", "age", "instruction", "anciennete", "taille", "formel"]
    E = kw.pivot(index="facteur", columns="besoin", values="epsilon2").reindex(index=facs, columns=THEMES)
    G = kw.pivot(index="facteur", columns="besoin", values="significatif_bh_5pct").reindex(index=facs, columns=THEMES)
    fig, ax = plt.subplots(figsize=(6.3, 4.7))
    im = ax.imshow(E.values, cmap=LinearSegmentedColormap.from_list("seq", ["#e9f1fc", "#256abf"]), vmin=0, vmax=0.10)
    ax.set_xticks(range(11), [SHORT[x] for x in THEMES], rotation=60, ha="right", fontsize=9.5); ax.set_yticks(range(len(facs)), facs, fontsize=9.5)
    for i in range(E.shape[0]):
        for j in range(E.shape[1]):
            ax.text(j, i, ("*" if G.values[i, j] else "") + f"{E.values[i, j]:.3f}".lstrip("0"), ha="center", va="center", fontsize=9.5, color=C_INK)
    fig.colorbar(im, ax=ax, shrink=0.8, label="Taille d’effet ε² (0 à 0,10)")
    ax.set_title("Taille d’effet contexte × besoin (* : significatif, BH)", loc="left", fontsize=10.5, color=C_INK)
    savefig(fig, fd + "/fig7_effets_contexte.png")
    # figures propres à la segmentation des besoins
    cols = [C_BLUE, C_ORANGE, "#3a9d6b", "#8a5ad6"]
    fig, ax = plt.subplots(figsize=(6.3, 5.6))
    for j, t_ in enumerate(THEMES):
        x, y = F.loc[t_, "satisfaction_0_100"], F.loc[t_, "importance_0_100"]
        ax.scatter(x, y, s=60 + 6 * F.loc[t_, "pct_priorite"], color=cols[lab[j] - 1], edgecolor=C_SURF)
        ax.annotate(SHORT[t_], (x, y), fontsize=9.5, xytext=(5, 4), textcoords="offset points", color=C_INK)
    ax.axvline(F["satisfaction_0_100"].mean(), ls=":", c="#9a9893"); ax.axhline(F["importance_0_100"].mean(), ls=":", c="#9a9893")
    style(ax, "both"); ax.set_xlabel("Satisfaction (0-100)", color=C_MUTED); ax.set_ylabel("Importance : niveau de besoin (0-100)", color=C_MUTED)
    ax.set_title("Besoins : importance et satisfaction (couleur = segment, taille = % priorité)", loc="left", fontsize=10.5, color=C_INK)
    savefig(fig, fd + "/fig8_importance_satisfaction.png")
    o = np.argsort(F["opportunite"].to_numpy())[::-1]; ci = res["rank_ci"]
    fig, ax = plt.subplots(figsize=(6.3, 4.8))
    for i, j in enumerate(o):
        ax.plot([ci[0, j], ci[2, j]], [i, i], c=C_MUTED, lw=2); ax.scatter(ci[1, j], i, c=C_BLUE, zorder=3)
    ax.set_yticks(range(11), [SHORT[THEMES[j]] for j in o]); ax.invert_yaxis(); style(ax, "x")
    ax.set_xlabel("Rang de l'indice d'opportunité (1 = plus fort) : médiane et IC95 bootstrap", color=C_MUTED)
    ax.set_title("Stabilité du classement des besoins", loc="left", fontsize=10.5, color=C_INK); savefig(fig, fd + "/fig9_rangs_opportunite.png")
    oo = np.argsort(lab, kind="stable"); fig, ax = plt.subplots(figsize=(6.3, 6.0))
    im = ax.imshow(res["co"][np.ix_(oo, oo)], vmin=0, vmax=1, cmap=LinearSegmentedColormap.from_list("seq", ["#e9f1fc", "#184f95"]))
    ax.set_xticks(range(11), [SHORT[THEMES[j]] for j in oo], rotation=60, ha="right", fontsize=9.5); ax.set_yticks(range(11), [SHORT[THEMES[j]] for j in oo], fontsize=9.5)
    fig.colorbar(im, ax=ax, shrink=0.8, label="co-affectation (bootstrap)")
    ax.set_title("Co-affectation des besoins sur les rééchantillons", loc="left", fontsize=10.5, color=C_INK); savefig(fig, fd + "/fig10_coaffectation.png")
    _, L = cluster_needs(zs(F)); fig, ax = plt.subplots(figsize=(6.3, 4.4))
    dendrogram(L, labels=[SHORT[x] for x in THEMES], leaf_rotation=60, leaf_font_size=9, ax=ax, color_threshold=0, above_threshold_color=C_BLUE)
    style(ax); ax.set_title("Classification hiérarchique des besoins (Ward)", loc="left", fontsize=10.5, color=C_INK); savefig(fig, fd + "/fig11_dendrogramme.png")
    br = sorted(d["branche"].dropna().unique())
    H = np.array([[np.nanmean(B[(d["branche"] == b_).to_numpy(), j]) for b_ in br] for j in range(11)])
    fig, ax = plt.subplots(figsize=(6.3, 5.2))
    im = ax.imshow(H, cmap=LinearSegmentedColormap.from_list("seq", ["#e9f1fc", "#256abf"]), aspect="auto")
    ax.set_xticks(range(len(br)), br); ax.set_yticks(range(11), [SHORT[x] for x in THEMES], fontsize=9.5)
    for i in range(11):
        for j in range(len(br)):
            ax.text(j, i, "%.2f" % H[i, j], ha="center", va="center", fontsize=9.5, color=C_INK)
    fig.colorbar(im, ax=ax, shrink=0.8, label="niveau moyen (0-4)")
    ax.set_title("Niveau de besoin selon la branche", loc="left", fontsize=10.5, color=C_INK); savefig(fig, fd + "/fig12_besoin_branche.png")
    o2 = np.argsort(F["pct_priorite"].to_numpy()); fig, ax = plt.subplots(figsize=(6.3, 4.6))
    ax.barh([SHORT[THEMES[j]] for j in o2], F["pct_priorite"].to_numpy()[o2], color=C_BLUE); ax.axvline(300 / 11, ls="--", c=C_ORANGE)
    style(ax, "x"); ax.set_xlabel("% de répondants citant le besoin parmi leurs trois priorités", color=C_MUTED, fontsize=9.5)
    ax.set_title("Besoins cités parmi les trois priorités", loc="left", fontsize=10.5, color=C_INK); savefig(fig, fd + "/fig13_priorites.png")


# ------------------------------------------------------------------ 8. objectifs 1, 4, 5, 6, 7, 8 (accès, indicateurs, écarts, familles, validation, recommandations)
ORD_FREQ = {"Jamais": 0, "Rarement": 1, "Quelques fois par mois": 2, "Environ une fois par semaine": 3,
            "Plusieurs fois par semaine": 4, "Tous les jours": 5}
ORD_AISANCE = {"Pas du tout à l'aise": 0, "Peu à l'aise": 1, "Moyennement à l'aise": 2, "Assez à l'aise": 3, "Très à l'aise": 4}
ORD_ANC = {"Moins de 2 ans": 0, "De 2 à 5 ans": 1, "De 6 à 10 ans": 2, "Plus de 10 ans": 3}
ORD_AGE = {"18-24 ans": 0, "25-34 ans": 1, "35-44 ans": 2, "45-54 ans": 3, "55-64 ans": 4, "65 ans et plus": 5}
ORD_INSTR = {"Aucun enseignement formel": 0, "Primaire": 1, "Secondaire": 2, "Formation technique ou professionnelle": 3, "Supérieur": 4}
ORD_TAILLE = {"1 personne": 0, "2 à 4 personnes": 1, "5 à 9 personnes": 2, "10 personnes ou plus": 3}
ORDINALES = {"age": ORD_AGE, "instruction": ORD_INSTR, "anciennete": ORD_ANC, "taille": ORD_TAILLE}
IND = ["ind_equipement", "ind_connexion", "ind_competences", "ind_usages", "ind_contraintes",
       "ind_besoins", "ind_urgence", "ind_insatisfaction", "ind_accompagnement"]
IND_LAB = {"ind_equipement": "Équipement", "ind_connexion": "Usage d’Internet", "ind_competences": "Aisance autoévaluée", "ind_usages": "Usages",
           "ind_contraintes": "Contraintes", "ind_besoins": "Besoins déclarés", "ind_urgence": "Urgence",
           "ind_insatisfaction": "Insatisfaction", "ind_accompagnement": "Accompagnement"}
GROUPE_BESOIN = {"equipements": "accès et équipement", "connexion": "accès et équipement", "competences": "compétences",
                 "communication": "usages commerciaux", "clientele": "usages commerciaux", "commandes": "usages commerciaux",
                 "gestion": "usages commerciaux", "paiements": "usages commerciaux", "livraison": "usages commerciaux",
                 "information": "services et protection", "securite": "services et protection"}
OUTIL_BESOIN = [("WhatsApp", "communication"), ("Réseaux sociaux", "communication"), ("Paiement mobile", "paiements"),
                ("Plateforme", "commandes"), ("Outil numérique de gestion", "gestion"), ("Services publics", "information")]


def cols_pre(d, pre, excl=("Aucun", "Autre")):
    return [c for c in d.columns if c.startswith(pre + "__") and not any(k in c.split("__", 1)[1] for k in excl)]


def indicateurs_repondant(d, B, U, S):
    I = pd.DataFrame(index=d.index)
    eq = [c for c in d.columns if c.startswith("equip__") and any(k in c for k in ["Smartphone", "Ordinateur", "Tablette", "Imprimante"])]
    I["ind_equipement"] = d[eq].sum(axis=1) / len(eq) * 100
    I["ind_connexion"] = d["freq_internet"].map(ORD_FREQ) / 5 * 100
    I["ind_competences"] = d["aisance"].map(ORD_AISANCE) / 4 * 100
    ou = cols_pre(d, "outil"); I["ind_usages"] = d[ou].sum(axis=1) / len(ou) * 100
    ob = cols_pre(d, "obst"); I["ind_contraintes"] = d[ob].sum(axis=1) / len(ob) * 100
    I["ind_besoins"] = np.nanmean(B, 1) / 4 * 100
    I["ind_urgence"] = np.nanmean(np.where(np.isnan(U), np.nan, U >= 1), 1) * 100
    I["ind_insatisfaction"] = np.nanmean(np.where(np.isnan(S), np.nan, S <= 2), 1) * 100
    su, ap = cols_pre(d, "sujet"), cols_pre(d, "appui")
    souhait = d["souhait_formation"].map({"Oui": 100, "Pas encore décidé": 50, "Non": 0})
    I["ind_accompagnement"] = pd.concat([souhait, d[su].sum(axis=1) / len(su) * 100, d[ap].sum(axis=1) / len(ap) * 100], axis=1).mean(axis=1)
    return I


def indicateurs_synthese(I, d, nboot=499, seed=21):
    rng = np.random.default_rng(seed); rows = []
    for c in IND:
        v = I[c].dropna().to_numpy(); m = [rng.choice(v, len(v)).mean() for _ in range(nboot)]
        rows.append({"indicateur": IND_LAB[c], "n": len(v), "moyenne_0_100": round(v.mean(), 1), "mediane": round(float(np.median(v)), 1),
                     "ecart_type": round(v.std(ddof=1), 1), "IC95_bas": round(np.percentile(m, 2.5), 1), "IC95_haut": round(np.percentile(m, 97.5), 1)})
    return pd.DataFrame(rows)


def indicateurs_par_contexte(I, d, ctxs, nmin=10):
    rows = []
    for var in ctxs:
        for lv in sorted(d[var].dropna().unique()):
            m = (d[var] == lv).to_numpy(); n = int(m.sum())
            r = {"contexte": var, "niveau": lv, "n": n}
            for c in IND:
                r[IND_LAB[c]] = round(I.loc[m, c].mean(), 1) if n >= nmin else np.nan
            rows.append(r)
    return pd.DataFrame(rows)


def acces_usages(d):
    rows = []
    for var, lab in [("acces_internet", "Mode d'accès à Internet"), ("freq_internet", "Fréquence d'usage d'Internet"),
                     ("cout_connexion", "Coût de la connexion comme obstacle"), ("aisance", "Aisance avec le numérique"),
                     ("souhait_formation", "Souhait de formation ou d'accompagnement"), ("format_formation", "Format souhaité"),
                     ("mode_accompagnement", "Mode d'accès à l'accompagnement")]:
        s = d[var].dropna(); n = len(s)
        for lv, k in s.value_counts().items():
            lo, hi = wilson(int(k), n)
            rows.append({"question": lab, "modalite": lv, "n": int(k), "base": n, "pct": round(100 * k / n, 1),
                         "ic95_bas": round(100 * lo, 1), "ic95_haut": round(100 * hi, 1)})
    return pd.DataFrame(rows)


def acces_par_contexte(d, ctxs, nmin=10):
    ind = {"Smartphone": d["equip__Smartphone"] == 1, "Ordinateur": d["equip__Ordinateur"] == 1,
           "Mobile money": d[[c for c in d.columns if "mobile money" in c][0]] == 1,
           "Plateforme ou vente en ligne": d[[c for c in d.columns if c.startswith("outil__Plateforme")][0]] == 1,
           "Internet quotidien": d["freq_internet"] == "Tous les jours",
           "Coût fortement obstacle": d["cout_connexion"] == "Oui, fortement",
           "Peu ou pas à l'aise": d["aisance"].isin(["Peu à l'aise", "Pas du tout à l'aise"]),
           "Souhaite une formation": d["souhait_formation"] == "Oui"}
    rows = []
    for var in ctxs:
        for lv in sorted(d[var].dropna().unique()):
            m = (d[var] == lv).to_numpy(); n = int(m.sum())
            for nm, s in ind.items():
                k = int(s[m].sum()); lo, hi = wilson(k, n); ok = n >= nmin
                rows.append({"contexte": var, "niveau": lv, "n": n, "indicateur": nm, "pct": round(100 * k / n, 1) if ok else np.nan,
                             "ic95_bas": round(100 * lo, 1) if ok else np.nan, "ic95_haut": round(100 * hi, 1) if ok else np.nan})
    return pd.DataFrame(rows)


def dimensions_situation(I):
    X = I[IND]; R = X.corr(method="spearman"); n = int(X.dropna().shape[0])
    kmo, msa, chi2, dof, p = kmo_bartlett(R.values, n)
    ev, vec = np.linalg.eigh(R.values); o = np.argsort(ev)[::-1]; ev, vec = ev[o], vec[:, o]
    load = pd.DataFrame(vec[:, :3] * np.sqrt(np.maximum(ev[:3], 0)), index=[IND_LAB[c] for c in IND], columns=["CP1", "CP2", "CP3"]).round(3)
    off = R.values[~np.eye(len(IND), dtype=bool)]
    syn = {"n": n, "KMO": round(kmo, 3), "Bartlett_p": float(p), "nb_vp_sup_1": int((ev > 1).sum()),
           "part_variance_CP1": round(float(ev[0] / ev.sum()), 3), "correl_abs_moyenne": round(float(np.abs(off).mean()), 3),
           "correl_abs_max": round(float(np.abs(off).max()), 3),
           "decision": "structure en dimensions justifiée" if (kmo >= 0.6 and p < 0.05 and (ev > 1).sum() >= 2) else "dimensions non démontrées"}
    h1 = []
    for c in ["ind_besoins", "ind_urgence", "ind_insatisfaction", "ind_accompagnement"]:
        m = I[["ind_equipement", c]].dropna(); r_, p_ = stats.spearmanr(m.iloc[:, 0], m.iloc[:, 1])
        h1.append({"indicateur_besoin": IND_LAB[c], "n": len(m), "rho_spearman_avec_equipement": round(r_, 3), "p": p_, "part_variance_partagee": round(r_ ** 2, 4)})
    R.index = R.columns = [IND_LAB[c] for c in IND]
    return syn, R.round(3), load, pd.DataFrame(h1)


def ecarts(d, B, S):
    rows = []
    eq = (d["equip__Smartphone"] == 1) | (d["equip__Ordinateur"] == 1) | (d["equip__Tablette"] == 1)
    ok = d["aisance"].isin(list(ORD_AISANCE))
    faible = d["aisance"].isin(["Peu à l'aise", "Pas du tout à l'aise"])
    def add(nom, k, n, note=""):
        lo, hi = wilson(int(k), int(n)); rows.append({"ecart": nom, "n_base": int(n), "n": int(k), "pct": round(100 * k / n, 1) if n else np.nan,
                                                       "ic95_bas": round(100 * lo, 1), "ic95_haut": round(100 * hi, 1), "note": note})
    add("Équipés (smartphone, ordinateur ou tablette) mais peu ou pas à l'aise", (eq & faible & ok).sum(), (eq & ok).sum(), "base : équipés ayant évalué leur aisance")
    ju = d["freq_internet"].isin(["Tous les jours", "Plusieurs fois par semaine"]) & ok
    add("Internet au moins plusieurs fois par semaine mais peu ou pas à l'aise", (ju & faible).sum(), ju.sum(), "base : utilisateurs fréquents")
    tout = d[cols_pre(d, "outil")].sum(axis=1) >= 1
    for t, nb in [("securite", "Sécurité"), ("gestion", "Gestion")]:
        j = THEMES.index(t); v = ~np.isnan(S[:, j]) & tout.to_numpy()
        add(f"Utilisateurs d'au moins un outil, peu satisfaits en {nb.lower()}", (S[v, j] <= 2).sum(), v.sum(), "satisfaction 1-2 sur 5")
    wantt = (d["souhait_formation"] == "Oui")
    add("Utilisateurs d'au moins un outil souhaitant un accompagnement", (tout & wantt).sum(), tout.sum(), "base : utilisateurs d'au moins un outil")
    t2 = []
    for outil, t in OUTIL_BESOIN:
        c = [c for c in d.columns if c.startswith("outil__") and outil in c][0]; j = THEMES.index(t)
        u = (d[c] == 1).to_numpy(); v = ~np.isnan(B[:, j]) & ~np.isnan(S[:, j])
        uu = u & v; nu = ~u & ~np.isnan(B[:, j])
        t2.append({"outil": outil, "besoin": SHORT[t], "n_utilisateurs": int(uu.sum()),
                   "pct_besoin_eleve_utilisateurs": round(100 * (B[uu, j] >= 3).mean(), 1),
                   "pct_peu_satisfaits_utilisateurs": round(100 * (S[uu, j] <= 2).mean(), 1),
                   "pct_besoin_eleve_non_utilisateurs": round(100 * (B[nu, j] >= 3).mean(), 1) if nu.sum() else np.nan})
    return pd.DataFrame(rows), pd.DataFrame(t2)


def facteurs_indicateurs(d, I, ctxs):
    rows = []
    for var, mp in ORDINALES.items():
        x = d[var].map(mp)
        for c in IND:
            m = x.notna() & I[c].notna(); r_, p_ = stats.spearmanr(x[m], I[c][m])
            rows.append({"facteur": var, "type": "ordinal (Spearman)", "indicateur": IND_LAB[c], "n": int(m.sum()), "statistique": round(r_, 3), "taille_effet": round(abs(r_), 3), "p": p_})
    for var in ctxs:
        for c in IND:
            m = d[var].notna() & I[c].notna()
            g = [I.loc[m & (d[var] == lv), c].to_numpy() for lv in d.loc[m, var].unique()]; g = [x for x in g if len(x) >= 5]
            H, p_ = stats.kruskal(*g); n = sum(len(x) for x in g)
            rows.append({"facteur": var, "type": "catégoriel (Kruskal-Wallis)", "indicateur": IND_LAB[c], "n": n, "statistique": round(H, 2), "taille_effet": round(H / (n - 1), 4), "p": p_})
    r = pd.DataFrame(rows); r["p_BH"] = bh(r["p"].to_numpy()); r["significatif_bh_5pct"] = r["p_BH"] < 0.05
    return r


def modele_lineaire(d, I, y="ind_besoins"):
    facs = ["branche", "zone", "milieu", "genre", "formel", "instruction", "taille", "age", "anciennete", "aisance"]
    m = I[y].notna()
    for f in facs: m &= d[f].notna()
    n = int(m.sum()); yv = I.loc[m, y].to_numpy()
    blocks = {f: pd.get_dummies(d.loc[m, f], drop_first=True).astype(float).to_numpy() for f in facs}
    def fit(cols):
        X = np.column_stack([np.ones(n)] + [blocks[f] for f in cols]); b = np.linalg.lstsq(X, yv, rcond=None)[0]
        res = yv - X @ b; return (res ** 2).sum(), X.shape[1]
    sse_f, k_f = fit(facs); sst = ((yv - yv.mean()) ** 2).sum()
    r2 = 1 - sse_f / sst; r2a = 1 - (1 - r2) * (n - 1) / (n - k_f)
    F = ((sst - sse_f) / (k_f - 1)) / (sse_f / (n - k_f)); pF = stats.f.sf(F, k_f - 1, n - k_f)
    rows = []
    for f in facs:
        sse_r, k_r = fit([g for g in facs if g != f]); dfn = k_f - k_r
        Fp = ((sse_r - sse_f) / dfn) / (sse_f / (n - k_f)); rows.append({"facteur": f, "ddl": dfn, "F_partiel": round(Fp, 3), "p": stats.f.sf(Fp, dfn, n - k_f), "delta_R2": round((sse_r - sse_f) / sst, 4)})
    t = pd.DataFrame(rows); t["p_BH"] = bh(t["p"].to_numpy())
    return {"n": n, "R2": round(r2, 4), "R2_ajuste": round(r2a, 4), "F": round(F, 2), "p_F": float(pF), "variable_expliquee": y}, t


def kmedoids_exact(D, k):
    from itertools import combinations
    best = (np.inf, None)
    for med in combinations(range(len(D)), k):
        c = D[:, med].min(1).sum()
        if c < best[0]: best = (c, med)
    return D[:, best[1]].argmin(1)


def comparer_methodes(F):
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score as ari
    Z = zs(F); D = squareform(pdist(Z)); rows = []; labs = {}
    for meth in ["ward", "average", "complete"]:
        o, _ = cluster_needs(Z, (2, 3, 4), meth)
        for k in (2, 3, 4): labs[(meth, k)] = o[k][0]
    for k in (2, 3, 4):
        labs[("k-means", k)] = KMeans(n_clusters=k, n_init=50, random_state=0).fit_predict(Z) + 1
        labs[("PAM (k-médoïdes)", k)] = kmedoids_exact(D, k) + 1
    for (meth, k), lab in labs.items():
        s = sil(D, lab) if len(np.unique(lab)) > 1 else np.nan
        rows.append({"methode": meth, "k": k, "silhouette": round(s, 3), "ARI_vs_Ward": round(ari(labs[("ward", k)], lab), 3),
                     "composition": " | ".join(", ".join(SHORT[t] for t, l in zip(THEMES, lab) if l == g) for g in sorted(set(lab)))})
    return pd.DataFrame(rows)


def replication(d, B, U, S, P, lab_ref, k, ctxs, nrep=200, seed=5):
    from sklearn.metrics import adjusted_rand_score as ari
    rng = np.random.default_rng(seed); n = len(B); rows = []
    def seg(ix):
        Fx = need_features(B[ix], U[ix], S[ix], P[ix]); o, _ = cluster_needs(zs(Fx), (k,)); return o[k][0], best_k(zs(Fx))[0]
    for r in range(nrep):
        p = rng.permutation(n); a, b = p[: n // 2], p[n // 2:]
        la, ka = seg(a); lb, kb = seg(b)
        rows.append({"type": "moitiés aléatoires", "groupe": f"rep{r + 1}", "ARI_A_vs_B": ari(la, lb), "ARI_A_vs_ref": ari(la, lab_ref), "ARI_B_vs_ref": ari(lb, lab_ref), "k_A": ka, "k_B": kb})
    out = pd.DataFrame(rows); loo = []
    for var in ctxs:
        for lv in sorted(d[var].dropna().unique()):
            ix = np.where((d[var] != lv).to_numpy())[0]; l, kk = seg(ix)
            loo.append({"type": "exclusion d'un groupe", "groupe": f"{var} = {lv}", "n": len(ix), "ARI_vs_ref": ari(l, lab_ref), "k_meilleur": kk})
    return out, pd.DataFrame(loo)


def intitule_famille(codes):
    g = []
    for t in codes:
        x = GROUPE_BESOIN[t]
        if x not in g: g.append(x)
    return "Besoins d'" + g[0] if g[0].startswith("accès") else "Besoins de " + ", ".join(g[:3])


def familles(d, B, U, S, P, F, lab, I):
    rows, obst = [], []
    ob = cols_pre(d, "obst")
    for sg in sorted(set(lab)):
        idx = [j for j, l in enumerate(lab) if l == sg]; codes = [THEMES[j] for j in idx]
        Fs = F.loc[codes]
        dom = Fs["opportunite"].idxmax()
        rows.append({"famille": int(sg), "intitule_prudent": intitule_famille(codes), "nb_besoins": len(codes), "besoins": ", ".join(SHORT[t] for t in codes),
                     "niveau_moyen": round(Fs["niveau_moyen"].mean(), 2), "pct_urgent": round(Fs["pct_urgent"].mean(), 1),
                     "pct_insatisfait": round(Fs["pct_insatisfait"].mean(), 1), "pct_priorite": round(Fs["pct_priorite"].mean(), 1),
                     "opportunite_moyenne": round(Fs["opportunite"].mean(), 1), "besoin_dominant": SHORT[dom]})
        sc = np.nanmean(B[:, idx], 1); fort = sc >= 3
        for c in ob:
            k = int(d.loc[fort, c].sum()); n = int(fort.sum()); lo, hi = wilson(k, n)
            obst.append({"famille": int(sg), "n_fortement_concernes": n, "obstacle": c.split("__", 1)[1], "pct": round(100 * k / n, 1) if n >= 10 else np.nan,
                         "ic95_bas": round(100 * lo, 1), "ic95_haut": round(100 * hi, 1)})
    return pd.DataFrame(rows), pd.DataFrame(obst)


def fmt(x):
    return f"{x:.0f}".replace(".", ",")


def recommandations(d, F, cm, acces, I, B, S, ctxs_p):
    def pc(q, key):
        r = cm[(cm.question == q) & cm.modalite.str.contains(key)]; return float(r.pct_repondants.iloc[0])
    def top(q, n=3, excl=("Autre", "Aucun")):
        r = cm[(cm.question == q) & ~cm.modalite.str.contains("|".join(excl))].sort_values("pct_repondants", ascending=False).head(n)
        return ", ".join(f"{m[0].lower() + m[1:] if m.split()[0].istitle() and m.split()[0] not in ('WhatsApp',) else m} ({fmt(p)} %)" for m, p in zip(r.modalite, r.pct_repondants))
    def a(q, key):
        r = acces[(acces.question == q) & (acces.modalite.str.contains(key))]; return float(r.pct.iloc[0])
    rur = d["milieu"] == "Rural"; urb = d["milieu"] == "Urbain"
    j = THEMES.index("connexion"); ins_r = np.nanmean(S[rur.to_numpy(), j] <= 2) * 100; ins_u = np.nanmean(S[urb.to_numpy(), j] <= 2) * 100
    top3 = F.sort_values("opportunite", ascending=False).head(3).index
    souh = a("Souhait de formation ou d'accompagnement", "Oui")
    faible = a("Aisance avec le numérique", "Peu à l'aise") + a("Aisance avec le numérique", "Pas du tout")
    rows = [
        {"axe": "3.1 Accès et équipement", "constat": f"{fmt(pc('Équipements', 'Smartphone'))} % des artisans disposent d'un smartphone et {fmt(pc('Équipements', 'Ordinateur'))} % d'un ordinateur ; {fmt(a('Coût de la connexion comme obstacle', 'fortement'))} % jugent le coût de la connexion fortement limitant ; l'insatisfaction sur la connexion est de {fmt(ins_r)} % en milieu rural contre {fmt(ins_u)} % en milieu urbain.",
         "recommandation": "Étudier des appuis à l'équipement et à la connexion adaptés aux métiers, en testant d'abord le coût de la connexion et en distinguant milieux rural et urbain.", "limite": "Aucun coût ni effet d'un dispositif n'est mesuré ici."},
        {"axe": "3.2 Compétences", "constat": f"{fmt(faible)} % se déclarent peu ou pas à l'aise avec le numérique ; sujets de formation les plus cités : {top('Sujets de formation')}.",
         "recommandation": "Proposer des formations pratiques liées aux métiers, centrées sur les sujets les plus cités, avec un suivi après la formation.", "limite": "Les compétences sont déclarées et non testées."},
        {"axe": "3.3 Usages professionnels", "constat": f"Les trois besoins au plus fort indice d'opportunité sont {', '.join(SHORT[t].lower() for t in top3)}. Outils les plus utilisés : {top('Outils et services utilisés')}.",
         "recommandation": f"Examiner des outils simples sur ces thèmes ({', '.join(SHORT[t].lower() for t in top3)}) avant d'élargir l'offre.", "limite": "Les rangs des besoins se recouvrent en partie (voir intervalles de rang)."},
        {"axe": "3.4 Accompagnement", "constat": f"{fmt(souh)} % souhaitent une formation ou un accompagnement ; appuis publics les plus cités : {top('Appuis publics')}.",
         "recommandation": "S'appuyer sur les chambres de métiers et organisations professionnelles pour des points d'assistance de proximité et des diagnostics individuels ou collectifs.", "limite": "La faisabilité institutionnelle n'est pas évaluée."},
        {"axe": "3.5 Gouvernance des données", "constat": f"Sécurité et protection des données : rang {int(F['opportunite'].rank(ascending=False)['securite'])} sur 11 pour l'opportunité ; confiance ou crainte des arnaques citée par {fmt(pc('Obstacles', 'arnaques'))} % des artisans.",
         "recommandation": "Actualiser régulièrement les données, les utiliser sous forme agrégée et ne pas considérer les familles de besoins comme permanentes.", "limite": "Enquête transversale : les besoins peuvent évoluer."}]
    return pd.DataFrame(rows)


def make_figures2(out, d, cm, I, indctx, ec1, ec2, meth, rep, loo, F, lab):
    fd = os.path.join(out, "figures"); os.makedirs(fd, exist_ok=True)
    # fig14 : accès et usages
    fig, axs = plt.subplots(2, 1, figsize=(6.3, 8.0))
    for ax, q, ttl in [(axs[0], "Équipements", "Équipements numériques"), (axs[1], "Outils et services utilisés", "Outils et services utilisés")]:
        t = cm[cm.question == q].sort_values("pct_repondants")
        ax.barh(t.modalite.map(lambda x: textwrap.fill(x, 40)), t.pct_repondants, color=C_BLUE, edgecolor=C_SURF)
        ax.errorbar(t.pct_repondants, range(len(t)), xerr=[t.pct_repondants - t.ic95_bas, t.ic95_haut - t.pct_repondants], fmt="none", ecolor=C_INK, lw=1, capsize=2)
        style(ax, "x"); ax.set_title(ttl, loc="left", color=C_INK, fontsize=10.5); ax.set_xlabel("% des artisans (IC95 Wilson)", color=C_MUTED)
    fig.tight_layout(); savefig(fig, fd + "/fig14_acces_usages.png")
    # fig15 : indicateurs par zone
    z = indctx[indctx.contexte == "zone"].set_index("niveau")[[IND_LAB[c] for c in IND]]
    fig, ax = plt.subplots(figsize=(6.3, 4.6)); im = ax.imshow(z.to_numpy(float), cmap="Blues", aspect="auto", vmin=0, vmax=100)
    ax.set_xticks(range(z.shape[1])); ax.set_xticklabels(z.columns, rotation=35, ha="right", color=C_MUTED, fontsize=9.5)
    ax.set_yticks(range(z.shape[0])); ax.set_yticklabels(z.index, color=C_MUTED)
    for i in range(z.shape[0]):
        for j in range(z.shape[1]):
            v = z.iloc[i, j]; ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=9.5, color="white" if v > 55 else C_INK)
    ax.set_title("Indicateurs standardisés (0-100) par zone", loc="left", color=C_INK, fontsize=10.5); fig.colorbar(im, ax=ax, shrink=.8)
    savefig(fig, fd + "/fig15_indicateurs_zone.png")
    # fig16 : écarts
    fig, ax = plt.subplots(figsize=(6.3, 5.6)); t = ec1.iloc[::-1]
    ax.barh([textwrap.fill(x, 38) for x in t.ecart], t.pct, color=C_ORANGE, edgecolor=C_SURF)
    ax.errorbar(t.pct, range(len(t)), xerr=[t.pct - t.ic95_bas, t.ic95_haut - t.pct], fmt="none", ecolor=C_INK, lw=1, capsize=2)
    style(ax, "x"); ax.set_xlabel("% de la base indiquée (IC95 Wilson)", color=C_MUTED); ax.set_title("Écarts entre accès, compétences, usages et besoins", loc="left", color=C_INK, fontsize=10.5)
    savefig(fig, fd + "/fig16_ecarts.png")
    # fig17 : méthodes et réplication
    fig, axs = plt.subplots(2, 1, figsize=(6.3, 7.2)); w = 0.15
    for i, m_ in enumerate(meth.methode.unique()):
        t = meth[meth.methode == m_]; axs[0].bar(t.k + (i - 2) * w, t.silhouette, w, label=m_, color=[C_BLUE, "#3987e5", "#86b6ef", C_ORANGE, "#f2a07c"][i], edgecolor=C_SURF)
    axs[0].axhline(0.5, color=C_INK, ls="--", lw=1); axs[0].set_xticks([2, 3, 4]); axs[0].set_xlabel("Nombre de familles (k)", color=C_MUTED)
    axs[0].set_ylabel("Silhouette", color=C_MUTED); axs[0].legend(frameon=False, fontsize=9.5); style(axs[0], "y"); axs[0].set_title("Comparaison des méthodes", loc="left", color=C_INK, fontsize=10.5)
    axs[1].hist(rep["ARI_A_vs_B"], bins=15, color=C_BLUE, edgecolor=C_SURF); style(axs[1], "y"); axs[1].set_xlabel("ARI entre deux moitiés aléatoires", color=C_MUTED)
    axs[1].set_title("Réplication par moitiés", loc="left", color=C_INK, fontsize=10.5)
    savefig(fig, fd + "/fig17_methodes_replication.png")
    # fig18 : obstacles, sujets, appuis
    fig, axs = plt.subplots(3, 1, figsize=(6.3, 8.8))
    for ax, q in zip(axs, ["Obstacles", "Sujets de formation", "Appuis publics"]):
        t = cm[(cm.question == q) & ~cm.modalite.str.contains("Autre|Aucun")].sort_values("pct_repondants")
        ax.barh(t.modalite.map(lambda x: textwrap.fill(x, 60)), t.pct_repondants, color=C_BLUE, edgecolor=C_SURF); style(ax, "x")
        ax.set_title(q, loc="left", color=C_INK, fontsize=10.5); ax.set_xlabel("% des artisans", color=C_MUTED)
    fig.tight_layout(h_pad=1.8); savefig(fig, fd + "/fig18_obstacles_formation_appuis.png")
    # fig19 : profil des familles
    fig, ax = plt.subplots(figsize=(6.3, 4.4)); cols = ["niveau_moyen", "pct_urgent", "pct_insatisfait", "pct_priorite"]
    Fn = F.copy(); Fn["niveau_moyen"] = Fn["niveau_moyen"] / 4 * 100
    for sg, col in zip(sorted(set(lab)), [C_BLUE, C_ORANGE, "#3a9b5c", "#8a5cc6"]):
        idx = [THEMES[j] for j, l in enumerate(lab) if l == sg]
        ax.bar(np.arange(4) + (sg - 1) * 0.35, Fn.loc[idx, cols].mean().to_numpy(), 0.35, label=f"Famille {sg} ({len(idx)} besoins)", color=col, edgecolor=C_SURF)
    ax.set_xticks(np.arange(4) + 0.17); ax.set_xticklabels(["Niveau moyen (0-100)", "% urgent", "% insatisfait", "% priorité"], color=C_MUTED)
    style(ax, "y"); ax.legend(frameon=False); ax.set_title("Profil des familles de besoins", loc="left", color=C_INK, fontsize=10.5)
    savefig(fig, fd + "/fig19_profil_familles.png")


def bilan_objectifs(R):
    res, kw, ctxr, sens, dimS, fi, rep, loo, st = R["res"], R["kw"], R["ctxr"], R["sens"], R["dimS"], R["fi"], R["rep"], R["loo"], R["st"]
    nsig = int(fi.significatif_bh_5pct.sum()) + int(kw.significatif_bh_5pct.sum()) + int((ctxr.p_BH < 0.05).sum())
    ks = sens["k"].unique()
    latent = bool((st["decision"] == "ACP/AF justifiée").any()) or dimS["decision"].startswith("structure")
    rows = [
        ("Décrire l'accès et les usages numériques", "Atteint", "Tables d'accès, d'usages, de connexion et d'aisance avec IC95 ; indicateurs par zone, milieu et branche. Valable pour l'échantillon étudié, sans généralisation."),
        ("Identifier les dimensions des besoins", "Atteint" if latent else "Partiellement atteint",
         f"Onze domaines mesurés ; corrélations entre besoins : {st['decision'].iloc[0]} (KMO = {st['KMO'].iloc[0]}) ; entre indicateurs de situation : {dimS['decision']} (KMO = {dimS['KMO']})."),
        ("Mesurer le niveau, l'urgence et l'insatisfaction", "Atteint", "Niveau, urgence, satisfaction et priorité pour les onze domaines, avec valeurs manquantes déclarées."),
        ("Construire des indicateurs", "Atteint", f"{len(IND)} indicateurs standardisés par répondant (0-100) et 5 indicateurs par domaine, dont un indice d'opportunité exploratoire."),
        ("Analyser les facteurs associés", "Atteint (analyses réalisées)" , f"{nsig} association(s) significative(s) après correction de Benjamini-Hochberg ; modèle linéaire R² ajusté = {R['ols']['R2_ajuste']}. L'accès antérieur à une formation n'a pas été collecté : variable non évaluable."),
        ("Identifier des familles homogènes de besoins", "Atteint" if len(ks) == 1 else "Partiellement atteint",
         f"{res['k']} famille(s) sur l'échantillon principal ; scénarios de sensibilité : k = {', '.join(str(k) for k in ks)} ; accord entre méthodes dans la table de comparaison."),
        ("Évaluer la qualité, la stabilité et l'interprétabilité", "Partiellement atteint",
         f"Silhouette = {res['sil']:.2f}, Jaccard minimal = {res['jaccard'].min():.2f}, ARI moyen entre moitiés = {rep['ARI_A_vs_B'].mean():.2f}, ARI minimal en excluant un groupe = {loo['ARI_vs_ref'].min():.2f}. Aucune validation externe sur un nouvel échantillon n'est possible avec cette base."),
        ("Formuler des recommandations prudentes", "Atteint comme propositions", "Table de recommandations dérivée des résultats ; les coûts et l'efficacité des interventions ne sont pas mesurés.")]
    return pd.DataFrame(rows, columns=["objectif_specifique", "statut", "justification_chiffree"])


# ------------------------------------------------------------------ rapport
def build_report(R):
    a, res, mdl, stt, kw, ctxr = R["audit"], R["res"], R["mdl"], R["st"], R["kw"], R["ctxr"]
    F = res["F"]; dec = R["dec"]; pc = R["pc"]
    L = ["# Rapport automatique du pipeline (modélisation et segmentation des besoins)\n"]
    L.append(f"Base : {a['lignes_brutes']} lignes, {a['colonnes_brutes']} colonnes. Base d'analyse (18 ans et plus) : {a['n_analyse']} artisans. Unité d'analyse : le besoin (11 domaines).\n")
    L.append("## 1. Contrôle initial\n")
    L.append(f"- Identifiants uniques : {a['id_uniques']} pour {a['lignes_brutes']} lignes ({a['id_dupliques_lignes']} lignes partagent un identifiant) ; lignes identiques hors identifiant : {a['lignes_identiques_hors_id']}.")
    L.append(f"- Consentement refusé : {a['consentement_non']} ; mineurs écartés : {a['mineurs']} (dont {a['mineurs_plus_10_ans']} déclarant plus de 10 ans d'activité) ; état de date_enquete : {a['dates_invalides']}.")
    L.append(f"- Répondants sans exactement trois priorités : {a['priorites_diff_de_3']}.")
    L.append(f"- Besoin faible ou nul déclaré très urgent : {a['besoin_faible_ou_nul_et_tres_urgent']} cas (sur 11 besoins × répondants) ; besoin très élevé déclaré satisfait : {a['satisfait_et_besoin_tres_eleve']} cas.")
    L.append(f"- Valeurs manquantes par besoin (niveau : « ne sait pas / ne peut pas évaluer »; urgence : « ne sait pas »; satisfaction : « non concerné / ne sait pas ») : niveau {min(a['NA_niv'].values())}-{max(a['NA_niv'].values())}, urgence {min(a['NA_urg'].values())}-{max(a['NA_urg'].values())}, satisfaction {min(a['NA_sat'].values())}-{max(a['NA_sat'].values())}.\n")
    L.append("## 2. Modèle de comparaison des besoins\n")
    f = mdl["friedman"]; c = mdl["cochran"]
    L.append(f"- Test de Friedman sur les niveaux de besoin (n = {f['n_cas_complets']} cas complets) : chi2 = {f['chi2']:.1f}, ddl = {f['ddl']}, p = {f['p']:.2g} ; W de Kendall = {f['W_kendall']:.4f} (faible différenciation globale des rangs dans cet échantillon; ce résultat ne démontre pas une équivalence des besoins).")
    L.append(f"- Q de Cochran sur les priorités (n = {c['n']}) : Q = {c['Q']:.1f}, ddl = {c['ddl']}, p = {c['p']:.2g}.")
    top = F.sort_values("opportunite", ascending=False)
    L.append(f"- Niveau moyen de besoin : de {F['niveau_moyen'].min():.2f} ({SHORT[F['niveau_moyen'].idxmin()]}) à {F['niveau_moyen'].max():.2f} ({SHORT[F['niveau_moyen'].idxmax()]}) sur 0-4.")
    L.append(f"- Indice d'opportunité : premier = {SHORT[top.index[0]]} ({top['opportunite'].iloc[0]:.1f}), dernier = {SHORT[top.index[-1]]} ({top['opportunite'].iloc[-1]:.1f}).")
    ci = res["rank_ci"]
    L.append("- Intervalles de rang (IC95 bootstrap) : " + " ; ".join(f"{SHORT[t]} {ci[0, j]:.0f}-{ci[2, j]:.0f}" for j, t in enumerate(THEMES)) + ".\n")
    L.append("## 3. Structure entre besoins (4.3)\n")
    for _, r in stt.iterrows():
        pb = "< 0,0001" if r["Bartlett_p"] < 1e-4 else f"= {r['Bartlett_p']:.4f}"
        L.append(f"- {r['jeu']} : corrélation polychorique moyenne = {r['correl_moyenne']}, KMO = {r['KMO']}, Bartlett p {pb} -> {r['decision']}.")
    L.append("")
    L.append("## 4. Segmentation des besoins (4.4-4.5)\n")
    L.append(f"- k retenu : {res['k']} (silhouette = {res['sil']:.3f} ; silhouettes par k : " + ", ".join(f"k={k}: {v:.3f}" for k, v in res['allk'].items()) + ").")
    L.append(f"- Test de permutation des besoins à l'intérieur de chaque répondant ({R['nperm']} permutations) : p silhouette = {res['p_sil']:.3f} ; p étendue des niveaux moyens = {res['p_range']:.3f}.")
    L.append(f"- Stabilité bootstrap ({R['nboot']} rééchantillonnages) : Jaccard moyen par segment = {', '.join(f'{x:.2f}' for x in res['jaccard'])} ; k identique dans {100 * res['k_boot'].get(res['k'], 0):.1f} % des rééchantillons.")
    for sg in sorted(set(res["lab"])):
        L.append(f"- Segment {sg} : " + ", ".join(SHORT[t] for t, l in zip(THEMES, res["lab"]) if l == sg) + ".")
    if dec:
        L.append("- **Décision : segmentation retenue** (p < 0,05, Jaccard >= 0,6, silhouette >= 0,5).")
        L.append(f"- Lecture prudente : l'étendue des niveaux moyens n'est que de {res['range_obs']:.2f} point sur 4. La séparation est statistiquement nette mais substantiellement modeste, et elle ne distingue pas les besoins du grand segment entre eux.\n")
    else:
        L.append("- **Décision : aucune segmentation n'est retenue.**\n")
    L.append("## 5. Effets du contexte (4.5)\n")
    for _, r in ctxr.iterrows():
        L.append(f"- {r['contexte']} : T = {r['T']:.1f}, part de variance expliquée = {100 * r['R2']:.2f} %, p de permutation = {r['p_perm']:.3f}, p corrigé BH = {r['p_BH']:.3f}.")
    L.append(f"- Kruskal-Wallis facteur × besoin : {len(kw)} tests, {int(kw.significatif_bh_5pct.sum())} significatifs après correction BH ; epsilon² maximal = {kw.epsilon2.max():.3f}.\n")
    L.append("## 6. Sensibilité\n")
    for r in R["sens"].to_dict("records"):
        L.append(f"- {r['scenario']} : n = {r['n']}, k = {r['k']}, silhouette = {r['silhouette']:.3f}.")
    L.append("")
    L.append("## 7. Contrôle positif (données synthétiques à 3 groupes de besoins connus)\n")
    L.append(f"- k retrouvé = {pc['k']}, silhouette = {pc['sil']:.3f}, p = {pc['p_sil']:.3f}, Jaccard minimal = {pc['jaccard_min']:.2f}, indice de Rand ajusté contre la vérité = {pc['ARI_vs_verite']:.2f}.")
    L.append("- La méthode détecte donc une structure de besoins quand elle existe.\n")
    L.append("## 8. Accès, équipements et usages (objectif 1)\n")
    acc = R["acc"]
    for q in ["Mode d'accès à Internet", "Fréquence d'usage d'Internet", "Aisance avec le numérique", "Souhait de formation ou d'accompagnement"]:
        t = acc[acc.question == q].sort_values("pct", ascending=False)
        L.append(f"- {q} : " + " ; ".join(f"{r.modalite} {r.pct:.1f} %" for r in t.itertuples()) + ".")
    L.append("")
    L.append("## 9. Indicateurs standardisés par répondant, 0-100 (objectif 4)\n")
    for r in R["ind_syn"].itertuples():
        L.append(f"- {r.indicateur} : moyenne {r.moyenne_0_100} (IC95 {r.IC95_bas}-{r.IC95_haut}), médiane {r.mediane}, n = {r.n}.")
    L.append("")
    L.append("## 10. Dimensions des besoins (objectif 2)\n")
    d_ = R["dimS"]
    L.append(f"- Indicateurs de situation (n = {d_['n']}) : corrélation absolue moyenne = {d_['correl_abs_moyenne']}, maximale = {d_['correl_abs_max']}, KMO = {d_['KMO']}, Bartlett p = {d_['Bartlett_p']:.3g}, valeurs propres > 1 : {d_['nb_vp_sup_1']} -> {d_['decision']}.")
    for r in R["h1"].itertuples():
        L.append(f"- H1 : corrélation de Spearman entre équipement et {r.indicateur_besoin.lower()} = {r.rho_spearman_avec_equipement} (p = {r.p:.3g}) ; part de variance partagée = {100 * r.part_variance_partagee:.2f} %.")
    L.append("")
    L.append("## 11. Écarts entre accès, compétences et usages (objectif 3 du chapitre 3)\n")
    for r in R["ec1"].itertuples():
        L.append(f"- {r.ecart} : {r.pct} % (IC95 {r.ic95_bas}-{r.ic95_haut}, n = {r.n} sur {r.n_base}).")
    for r in R["ec2"].itertuples():
        L.append(f"- {r.outil} / {r.besoin} : parmi les utilisateurs (n = {r.n_utilisateurs}), {r.pct_besoin_eleve_utilisateurs} % ont un besoin élevé et {r.pct_peu_satisfaits_utilisateurs} % sont peu satisfaits ; non-utilisateurs : {r.pct_besoin_eleve_non_utilisateurs} % de besoin élevé.")
    L.append("")
    L.append("## 12. Facteurs associés (objectif 5)\n")
    fi = R["fi"]; o_ = R["ols"]
    L.append(f"- {len(fi)} tests facteur × indicateur ; {int(fi.significatif_bh_5pct.sum())} significatifs après correction de Benjamini-Hochberg ; taille d'effet maximale = {fi.taille_effet.max():.3f}.")
    for r in fi[fi.significatif_bh_5pct].sort_values("p_BH").head(10).itertuples():
        L.append(f"  - {r.facteur} × {r.indicateur} : statistique = {r.statistique}, taille d'effet = {r.taille_effet}, p corrigé = {r.p_BH:.3g}.")
    L.append(f"- Modèle linéaire du niveau de besoin (n = {o_['n']}) : R² = {o_['R2']}, R² ajusté = {o_['R2_ajuste']}, F = {o_['F']}, p = {o_['p_F']:.3g}.")
    L.append("- Accès antérieur à une formation numérique : variable absente du questionnaire, donc non évaluable.\n")
    L.append("## 13. Familles de besoins et comparaison de méthodes (objectif 6)\n")
    for r in R["fam"].itertuples():
        L.append(f"- Famille {r.famille} « {r.intitule_prudent} » : {r.besoins} ; niveau moyen {r.niveau_moyen}, urgent {r.pct_urgent} %, insatisfait {r.pct_insatisfait} %, priorité {r.pct_priorite} % ; besoin dominant : {r.besoin_dominant}.")
    for r in R["meth"].itertuples():
        L.append(f"- {r.methode}, k = {r.k} : silhouette {r.silhouette}, ARI vs Ward {r.ARI_vs_Ward}.")
    L.append("")
    L.append("## 14. Qualité et stabilité (objectif 7)\n")
    rp, lo_ = R["rep"], R["loo"]
    L.append(f"- Réplication par moitiés aléatoires ({len(rp)} tirages) : ARI moyen entre moitiés = {rp.ARI_A_vs_B.mean():.2f} (minimum {rp.ARI_A_vs_B.min():.2f}) ; k identique dans {100 * (rp.k_A == rp.k_B).mean():.0f} % des tirages.")
    L.append(f"- Exclusion d'un groupe (branche ou zone) : ARI minimal contre la partition de référence = {lo_.ARI_vs_ref.min():.2f}, moyen = {lo_.ARI_vs_ref.mean():.2f}.")
    L.append("- Ces vérifications sont internes. Une validation externe exige un nouvel échantillon.\n")
    L.append("## 15. Recommandations prudentes (objectif 8)\n")
    for r in R["reco"].itertuples():
        L.append(f"- {r.axe} : {r.constat} -> {r.recommandation} Limite : {r.limite}")
    L.append("")
    L.append("## 16. Bilan des objectifs\n")
    for r in R["bilan"].itertuples():
        L.append(f"- {r.objectif_specifique} : **{r.statut}**. {r.justification_chiffree}")
    L.append("")
    L.append("## Écarts par rapport au protocole du chapitre 2\n")
    L.append("- Le regroupement des districts en zones est un choix de l'auteur à valider.")
    L.append("- Avec 11 besoins seulement, la classification porte sur 11 points : la silhouette est sensible à un ou deux besoins atypiques, d'où le recours au test de permutation et au bootstrap.")
    L.append("- Les mineurs sont exclus par défaut (option --keep-minors pour les conserver).")
    return "\n".join(L)


POWERBI_DOC = """# Tableau de bord Power BI - dictionnaire et pages

Charger tous les CSV de ce dossier (encodage UTF-8). Aucune table ne contient d'identifiant ni de réponse individuelle ; les cellules de moins de 10 observations sont vides.

## Pages proposées (section 6 du chapitre 3)
1. Structure générale : bilan_objectifs, besoins_par_theme.
2. Répartition géographique : besoin_par_zone, acces_par_contexte (contexte = zone), indicateurs_par_contexte (contexte = zone).
3. Indicateurs clés : indicateurs_synthese, acces_usages.
4. Comparaison des familles : familles, familles_obstacles, segments_besoins, comparaison_methodes.
5. Filtres par métier et par zone : besoin_par_branche, besoin_par_zone, indicateurs_par_contexte.
6. Besoins prioritaires par groupe : priorite_par_contexte, besoin_x_contexte, ecarts_acces_competences, ecarts_outils_besoins, recommandations.

## Relations à créer
Aucune clé étrangère obligatoire : chaque table est agrégée. Utiliser les colonnes contexte et niveau comme segments (filtres) communs.
"""

README = """# Pipeline - modélisation et segmentation des besoins numériques des artisans

## Lancer
    python3 pipeline_besoins.py --input artisans_besoins.xlsx --outdir outputs --perm 999 --boot 999
Dépendances : pandas, numpy, scipy, scikit-learn, matplotlib, xlsxwriter, openpyxl.

## Sorties (outputs/)
- resultats_besoins.xlsx : audit, fiche des besoins, Friedman, Cochran, Wilcoxon, structure polychorique, segmentation, effets de contexte, sensibilité, témoin positif.
- rapport_pipeline.md : synthèse automatique ; synthese.json : résultats chiffrés.
- donnees_propres.csv : base recodée (sans variables identifiantes brutes autres que l'identifiant d'origine).
- powerbi/*.csv : tables agrégées (cellules < 10 masquées) à charger dans Power BI.
- figures/*.png : figures 1 à 19.
- powerbi/DICTIONNAIRE_ET_PAGES.md : pages proposées du tableau de bord.

## Règle de décision (segmentation des besoins)
Retenue seulement si p de permutation < 0,05, Jaccard minimal >= 0,6 et silhouette >= 0,5. Cellules < 10 masquées.
"""


CL_SEED, CL_BOOT, CL_PERM = 2026, 100, 49   # classification des répondants


def gower_dist(X):
    n = len(X); D = np.zeros((n, n)); W = np.zeros((n, n))
    for k in range(X.shape[1]):
        x = X[:, k]; v = ~np.isnan(x); xx = np.where(v, x, 0)
        m = v[:, None] & v[None, :]
        D += np.abs(xx[:, None] - xx[None, :]) * m; W += m
    return D / np.maximum(W, 1)

def pam_medoides(D, k, rng, n_init=3):
    n = len(D); best = None
    for _ in range(n_init):
        med = list(rng.choice(n, k, replace=False)); cost = D[:, med].min(1).sum()
        while True:
            improved = False
            for mi in range(k):
                others = [m for j, m in enumerate(med) if j != mi]
                base = D[:, others].min(1)
                tot = np.minimum(D, base[:, None]).sum(0)
                c = int(tot.argmin())
                if tot[c] < cost - 1e-9: med[mi] = c; cost = tot[c]; improved = True
            if not improved: break
        if best is None or cost < best[0]: best = (cost, med)
    return D[:, best[1]].argmin(1), best[1]

def classification_repondants(df, out):
    """Classification complémentaire des répondants (Gower + PAM)."""
    from sklearn.metrics import silhouette_score, adjusted_rand_score
    from scipy.stats import chi2_contingency
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(CL_SEED)
    X = np.hstack([df[['niv_'+j for j in THEMES]].values/4.0, df[['pri_'+j for j in THEMES]].values])
    D = gower_dist(X); labs = {}; rows = []
    for k in (2,3,4,5):
        lab, _ = pam_medoides(D, k, rng); labs[k] = lab
        rows.append((k, silhouette_score(D, lab, metric='precomputed'), *np.bincount(lab)))
    pd.DataFrame(rows).to_csv(f'{out}/silhouettes.csv', index=False)
    reg = df['district'].values; regs = np.unique(reg); boot = []
    for _ in range(CL_BOOT):
        pick = rng.choice(regs, len(regs), replace=True)
        idx = np.unique(np.concatenate([np.where(reg == r)[0] for r in pick]))
        l2, _ = pam_medoides(D[np.ix_(idx, idx)], 3, rng, 2); boot.append(adjusted_rand_score(labs[3][idx], l2))
    pd.Series(boot).describe(percentiles=[.025,.5,.975]).to_csv(f'{out}/ari_bootstrap_regions.csv')
    null = []
    for _ in range(CL_PERM):
        Xp = X.copy()
        for c in range(Xp.shape[1]): Xp[:, c] = rng.permutation(Xp[:, c])
        Dp = gower_dist(Xp); l, _ = pam_medoides(Dp, 3, rng, 2); null.append(silhouette_score(Dp, l, metric='precomputed'))
    obs = silhouette_score(D, labs[3], metric='precomputed')
    pd.Series({'obs': obs, 'null_mean': np.mean(null), 'null_max': np.max(null),
               'p': (1+sum(n >= obs for n in null))/(CL_PERM+1)}).to_csv(f'{out}/permutation.csv')
    df = df.copy(); df["groupe"] = labs[3]
    df.groupby('groupe')[['niv_'+j for j in THEMES]].mean().round(2).T.to_csv(f'{out}/profil_niveaux.csv')
    df.groupby('groupe')[['pri_'+j for j in THEMES]].mean().round(2).T.to_csv(f'{out}/profil_priorites.csv')
    res = []
    for v in ('zone','milieu','genre'):
        c = pd.crosstab(df['groupe'], df[v]); ch, p, _, _ = chi2_contingency(c)
        res.append((v, ch, p, (ch/(c.values.sum()*(min(c.shape)-1)))**.5))
    pd.DataFrame(res, columns=['variable','chi2','p','V_Cramer']).to_csv(f'{out}/croisements.csv', index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True); ap.add_argument("--outdir", "--output", dest="outdir", default="outputs")
    ap.add_argument("--perm", type=int, default=999); ap.add_argument("--boot", type=int, default=999)
    ap.add_argument("--keep-minors", action="store_true"); ap.add_argument("--sans-classification", action="store_true")
    a = ap.parse_args(); out = a.outdir; os.makedirs(out + "/powerbi", exist_ok=True)
    d, audit = load_clean(a.input)
    if not a.keep_minors:
        d = d[~d["mineur"]].reset_index(drop=True)
    audit["n_analyse"] = len(d); log("n analysé", len(d))
    B, U, S, P = mats(d); F = need_features(B, U, S, P)
    mdl, post = need_models(B, P)
    res = need_segmentation(B, U, S, P, a.perm, a.boot); log("seg", res["k"], res["sil"], res["p_sil"])
    stt, store = structure(B, U, S); log(stt)
    kw = kw_context(d, B); ctxr = ctx_effects(d, B, a.perm)
    ctxs = ["branche", "zone", "milieu", "genre", "formel"]
    NC = pd.concat([need_by_context(d, B, P, v) for v in ctxs]); NC["besoin"] = NC["besoin"].map(SHORT)
    PC = pd.concat([priorite_contexte(d, P, v, min(a.boot, 499)) for v in ctxs]); PC["besoin_prioritaire"] = PC["besoin_prioritaire"].map(SHORT)
    pc = positive_control(nperm=min(a.perm, 199), nboot=min(a.boot, 199)); log("pc", pc)
    cc = ~np.isnan(B).any(1) & ~np.isnan(U).any(1) & ~np.isnan(S).any(1); sens = []
    for nom, m in [("principal", np.ones(len(d), bool)), ("cas complets", cc)]:
        Fs = need_features(B[m], U[m], S[m], P[m]); ks, ss, _ = best_k(zs(Fs)); sens.append({"scenario": nom, "n": int(m.sum()), "k": ks, "silhouette": ss})
    for meth in ["average", "complete"]:
        o, _ = cluster_needs(zs(F), (2, 3, 4), meth); kk = max(o, key=lambda q: o[q][1]); sens.append({"scenario": "liaison " + meth, "n": len(d), "k": kk, "silhouette": o[kk][1]})
    sens = pd.DataFrame(sens)
    dec = bool(res["p_sil"] < 0.05 and res["jaccard"].min() >= 0.6 and res["sil"] >= 0.5)
    bpt = besoins_par_theme(B, U, S); cm = choix_multiples(d)
    # ---- objectifs 1, 4, 5, 6, 7, 8
    I = indicateurs_repondant(d, B, U, S)
    for c_ in IND: d[c_] = I[c_]
    ctxs2 = ["branche", "zone", "milieu", "genre", "formel"]
    ind_syn = indicateurs_synthese(I, d); ind_ctx = indicateurs_par_contexte(I, d, ctxs2)
    acc = acces_usages(d); acc_ctx = acces_par_contexte(d, ctxs2)
    dimS, dimR, dimL, h1 = dimensions_situation(I)
    ec1, ec2 = ecarts(d, B, S)
    fi = facteurs_indicateurs(d, I, ctxs2)
    ols, olst = modele_lineaire(d, I)
    meth = comparer_methodes(F)
    gapt = gap_statistique(zs(F), B=a.boot)
    sensi_ind = sensibilite_indicateurs(F)
    rep, loo = replication(d, B, U, S, P, res["lab"], res["k"], ["branche", "zone"], nrep=min(a.boot, 200))
    fam, fam_ob = familles(d, B, U, S, P, F, res["lab"], I)
    reco = recommandations(d, F, cm, acc, I, B, S, None)
    make_figures(out, d, B, bpt, res, store, kw, ctxr)
    make_figures2(out, d, cm, I, ind_ctx, ec1, ec2, meth, rep, loo, F, res["lab"])
    bilan = bilan_objectifs({"res": res, "kw": kw, "ctxr": ctxr, "sens": sens, "dimS": dimS, "fi": fi, "rep": rep, "loo": loo, "st": stt, "ols": ols})
    for nm_, df_ in [("indicateurs_synthese", ind_syn), ("indicateurs_par_contexte", ind_ctx), ("acces_usages", acc), ("acces_par_contexte", acc_ctx),
                     ("ecarts_acces_competences", ec1), ("ecarts_outils_besoins", ec2), ("familles", fam), ("familles_obstacles", fam_ob),
                     ("comparaison_methodes", meth), ("recommandations", reco), ("bilan_objectifs", bilan), ("facteurs_indicateurs", fi.round(4))]:
        df_.to_csv(out + "/powerbi/" + nm_ + ".csv", index=False, encoding="utf-8-sig")
    open(out + "/powerbi/DICTIONNAIRE_ET_PAGES.md", "w", encoding="utf-8").write(POWERBI_DOC)
    F2 = F.copy(); F2["segment"] = res["lab"]; F2["rang_opportunite"] = stats.rankdata(-F2["opportunite"]).astype(int)
    F2["rang_IC95_bas"] = res["rank_ci"][0]; F2["rang_IC95_haut"] = res["rank_ci"][2]; F2.insert(0, "libelle", [LABEL[t] for t in THEMES])
    F2 = F2.round(3)
    # Power BI
    pb = out + "/powerbi/"
    bpt.to_csv(pb + "besoins_par_theme.csv", index=False, encoding="utf-8-sig")
    cm.to_csv(pb + "choix_multiples.csv", index=False, encoding="utf-8-sig")
    F2.rename_axis("code").reset_index().to_csv(pb + "segments_besoins.csv", index=False, encoding="utf-8-sig")
    PC.round(3).to_csv(pb + "priorite_par_contexte.csv", index=False, encoding="utf-8-sig")
    for v in ctxs:
        NC[NC.contexte == v].drop(columns="contexte").round(3).to_csv(pb + f"besoin_par_{v}.csv", index=False, encoding="utf-8-sig")
    NC.round(3).to_csv(pb + "besoin_x_contexte.csv", index=False, encoding="utf-8-sig")
    F2.to_csv(out + "/besoins_fiche.csv", encoding="utf-8-sig")
    d.drop(columns=["mineur"]).to_csv(out + "/donnees_propres.csv", index=False, encoding="utf-8-sig")
    valid = pd.DataFrame([{"k_retenu": res["k"], "silhouette": res["sil"], "p_perm_silhouette": res["p_sil"], "etendue_niveau_moyen": res["range_obs"],
                           "p_perm_etendue": res["p_range"], "jaccard_min": res["jaccard"].min(), "jaccard_moy": res["jaccard"].mean(),
                           "segmentation_retenue": dec, **{"sil_k%d" % k: v for k, v in res["allk"].items()}}])
    with pd.ExcelWriter(out + "/resultats_besoins.xlsx", engine="xlsxwriter") as w:
        hdr = w.book.add_format({"bold": True, "bg_color": "#E9F1FC", "border": 1})
        sheets = {"audit": pd.DataFrame([{"indicateur": k, "valeur": json.dumps(v, ensure_ascii=False) if isinstance(v, dict) else v} for k, v in audit.items()]),
                  "fiche_besoins": F2.reset_index(names="code"), "besoins_par_theme": bpt, "friedman": pd.DataFrame([mdl["friedman"]]),
                  "cochran_priorites": pd.DataFrame([mdl["cochran"]]), "wilcoxon_vs_autres": post.round(4), "structure": stt,
                  "polychorique": store["besoins"][0].round(3).reset_index(names="theme"), "segmentation_validation": valid.round(4),
                  "coaffectation": pd.DataFrame(res["co"], index=THEMES, columns=THEMES).round(3).reset_index(names="theme"),
                  "effets_contexte": ctxr.round(4), "kruskal_contexte_besoin": kw.round(4), "besoin_x_contexte": NC.round(3),
                  "priorite_par_contexte": PC.round(3), "choix_multiples": cm, "sensibilite": sens.round(3), "temoin_positif": pd.DataFrame([pc]),
                  "indicateurs_synthese": ind_syn, "indicateurs_contexte": ind_ctx, "acces_usages": acc, "acces_contexte": acc_ctx,
                  "ecarts_acces_competences": ec1, "ecarts_outils_besoins": ec2, "dimensions_situation": pd.concat([pd.DataFrame([dimS]), h1], axis=0),
                  "correl_indicateurs": dimR.reset_index(names="indicateur"), "facteurs_indicateurs": fi.round(4), "modele_lineaire": olst.round(4),
                  "comparaison_methodes": meth, "gap_statistique": gapt, "sensibilite_indicateurs": sensi_ind, "replication": rep.round(3), "exclusion_groupe": loo.round(3), "familles": fam,
                  "familles_obstacles": fam_ob, "recommandations": reco, "bilan_objectifs": bilan}
        for nm, df in sheets.items():
            df.to_excel(w, sheet_name=nm[:31], index=False); ws = w.sheets[nm[:31]]
            for i, c in enumerate(df.columns):
                ws.write(0, i, c, hdr); ws.set_column(i, i, min(60, max(10, len(str(c)) + 2)))
            ws.freeze_panes(1, 0)
    R = {"audit": audit, "res": res, "mdl": mdl, "st": stt, "kw": kw, "ctxr": ctxr, "dec": dec, "pc": pc, "sens": sens, "nperm": a.perm, "nboot": a.boot, "ind_syn": ind_syn, "dimS": dimS, "dimR": dimR, "h1": h1, "ec1": ec1, "ec2": ec2,
         "fi": fi, "ols": ols, "olst": olst, "meth": meth, "rep": rep, "loo": loo, "fam": fam, "fam_ob": fam_ob, "reco": reco, "bilan": bilan, "acc": acc}
    open(out + "/rapport_pipeline.md", "w", encoding="utf-8").write(build_report(R))
    open(out + "/README.md", "w", encoding="utf-8").write(README)
    import shutil; shutil.copy(__file__, out + "/pipeline_besoins.py")
    json.dump({"audit": audit, "friedman": mdl["friedman"], "cochran": mdl["cochran"], "valid": valid.iloc[0].to_dict(), "decision": dec,
               "segments": {LABEL[t]: int(l) for t, l in zip(THEMES, res["lab"])}, "pc": pc, "dimensions_situation": dimS, "modele_lineaire": ols, "ctx": ctxr.round(4).to_dict("records")},
              open(out + "/synthese.json", "w"), ensure_ascii=False, indent=1, default=str)
    if not a.sans_classification:
        classification_repondants(d.drop(columns=["mineur"], errors="ignore"), out + "/classification_repondants"); log("classification des répondants OK")
    log("OK")


if __name__ == "__main__":
    main()
#commande d'execution: py pipeline_besoins.py --input base_analyse.xlsx --outdir out --perm 999 --boot 999