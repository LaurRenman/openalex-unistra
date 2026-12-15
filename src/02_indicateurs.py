"""Étape 2 – Indicateurs bibliométriques et graphiques.

Entrées : data/processed/*.parquet (produits par 01_collecte.py)
Sorties : outputs/tables/*.csv, outputs/figures/*.png, outputs/indicateurs.json

Indicateurs :
  1. Volume : publications par année, par type et par discipline (OpenAlex « field »).
  2. Accès ouvert : part en accès ouvert, par année, statut et discipline.
  3. Citations : moyenne, médiane, part dans le top 10 % mondial,
     FWCI OpenAlex et un indice normalisé « maison » (citations / moyenne
     mondiale de la même discipline et de la même année, estimée sur un
     échantillon aléatoire OpenAlex).
  4. Collaborations : pays et institutions co-signataires.
"""
import json
import time

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import requests

import config as C

matplotlib.use("Agg")
BLEU, ORANGE, GRIS, TEXTE, TEXTE2 = "#257de0", "#f47230", "#b5b5b5", "#191919", "#666666"
plt.rcParams.update({
    "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#cccccc", "axes.labelcolor": TEXTE2, "xtick.color": TEXTE2,
    "ytick.color": TEXTE, "axes.titleweight": "bold", "axes.titlesize": 11,
    "figure.dpi": 150, "savefig.bbox": "tight",
})

TRADUCTION_DISCIPLINES = {  # libellés OpenAlex (anglais) -> français
    "Medicine": "Médecine", "Biochemistry, Genetics and Molecular Biology":
    "Biochimie, génétique, biologie mol.", "Chemistry": "Chimie",
    "Physics and Astronomy": "Physique et astronomie", "Materials Science":
    "Science des matériaux", "Engineering": "Ingénierie", "Social Sciences":
    "Sciences sociales", "Arts and Humanities": "Arts et humanités",
    "Computer Science": "Informatique", "Agricultural and Biological Sciences":
    "Agronomie et biologie", "Earth and Planetary Sciences": "Sciences de la Terre",
    "Environmental Science": "Environnement", "Neuroscience": "Neurosciences",
    "Immunology and Microbiology": "Immunologie et microbiologie",
    "Pharmacology, Toxicology and Pharmaceutics": "Pharmacologie, toxicologie",
    "Mathematics": "Mathématiques", "Psychology": "Psychologie",
    "Economics, Econometrics and Finance": "Économie et finance",
    "Business, Management and Accounting": "Gestion", "Chemical Engineering":
    "Génie chimique", "Energy": "Énergie", "Health Professions":
    "Professions de santé", "Nursing": "Soins infirmiers", "Dentistry":
    "Odontologie", "Veterinary": "Médecine vétérinaire", "Decision Sciences":
    "Sciences de la décision",
}
NOMS_COURTS = {  # pour la lisibilité des graphiques uniquement
    "Centre National de la Recherche Scientifique": "CNRS",
    "Institut National de Recherche pour l'Agriculture, l'Alimentation et l'Environnement": "INRAE",
    "Commissariat à l'Énergie Atomique et aux Énergies Alternatives": "CEA",
    "Assistance Publique – Hôpitaux de Paris": "AP-HP",
    "Hôpitaux Universitaires de Strasbourg": "Hôpitaux universitaires de Strasbourg",
}
OA_ORDRE = ["diamond", "gold", "hybrid", "green", "bronze", "closed"]
OA_COULEURS = ["#00b894", "#f2a600", "#f47230", "#008a17", "#ee7fac", GRIS]


# ---------------------------------------------------------------------------
def charger():
    w = pd.read_parquet(C.DATA / "works.parquet")
    a = pd.read_parquet(C.DATA / "authorships.parquet")
    meta = json.load(open(C.DATA / "meta.json"))
    w["discipline_fr"] = w["discipline"].map(TRADUCTION_DISCIPLINES).fillna(w["discipline"])
    return w, a, meta


def sauver(df: pd.DataFrame, nom: str):
    df.to_csv(C.TABLES / f"{nom}.csv", index=True, encoding="utf-8-sig")


def barres_h(serie: pd.Series, titre: str, fichier: str, fmt="{:,.0f}", xlabel="",
             ref=None, couleur=BLEU):
    """Barres horizontales triées, une seule série, valeurs écrites en bout de barre."""
    s = serie.sort_values()
    fig, ax = plt.subplots(figsize=(7.5, 0.32 * len(s) + 1))
    ax.barh(s.index, s.values, color=couleur, height=0.7)
    for y, v in enumerate(s.values):
        ax.text(v, y, " " + fmt.format(v).replace(",", " "), va="center",
                fontsize=8, color=TEXTE2)
    if ref is not None:
        ax.axvline(ref, color=TEXTE2, lw=1, ls="--")
        ax.text(ref, len(s) - 0.3, f" moyenne mondiale = {ref}", fontsize=8, color=TEXTE2)
    ax.set_title(titre, loc="left")
    ax.set_xlabel(xlabel)
    ax.grid(axis="x", color="#eeeeee")
    ax.set_axisbelow(True)
    fig.savefig(C.FIGURES / fichier)
    plt.close(fig)


# ---------------------------------------------------------------------------
def volume(w):
    par_annee = w.groupby("annee").size().rename("publications")
    par_type = pd.crosstab(w["type"], w["annee"], margins=True, margins_name="Total") \
        .sort_values("Total", ascending=False)
    par_disc = pd.crosstab(w["discipline_fr"], w["annee"], margins=True,
                           margins_name="Total").sort_values("Total", ascending=False)
    sauver(par_annee.to_frame(), "01_publications_par_annee")
    sauver(par_type, "02_publications_par_type")
    sauver(par_disc, "03_publications_par_discipline")

    top = par_disc.drop("Total")["Total"].head(15)
    barres_h(top, "Publications par discipline (2024-2025, top 15)",
             "01_publications_par_discipline.png", xlabel="Nombre de publications")
    return par_annee, par_disc


def acces_ouvert(w):
    taux_annee = w.groupby("annee")["oa"].mean().mul(100).round(1)
    statut = pd.crosstab(w["annee"], w["oa_statut"], normalize="index").mul(100)
    statut = statut.reindex(columns=[c for c in OA_ORDRE if c in statut.columns]).round(1)
    taux_disc = (w.groupby("discipline_fr")
                 .agg(publications=("oa", "size"), taux_oa=("oa", "mean")))
    taux_disc["taux_oa"] = taux_disc["taux_oa"].mul(100).round(1)
    taux_disc = taux_disc.sort_values("publications", ascending=False)
    sauver(taux_annee.to_frame("taux_oa_%"), "04_acces_ouvert_par_annee")
    sauver(statut, "05_acces_ouvert_par_statut")
    sauver(taux_disc, "06_acces_ouvert_par_discipline")

    # Figure : barres empilées 100 % par année et par statut
    fig, ax = plt.subplots(figsize=(7.5, 2.2))
    for i, annee in enumerate(statut.index):
        gauche = 0
        for col, coul in zip(OA_ORDRE, OA_COULEURS):
            if col not in statut.columns:
                continue
            v = statut.loc[annee, col]
            ax.barh(i, v, left=gauche, color=coul, height=0.6, edgecolor="white",
                    linewidth=2, label=col if i == 0 else None)
            if v >= 5:
                ax.text(gauche + v / 2, i, f"{v:.0f} %", ha="center", va="center",
                        fontsize=8, color=TEXTE)
            gauche += v
    ax.set_yticks(range(len(statut.index)), [str(a) for a in statut.index])
    ax.set_xlim(0, 100)
    ax.set_xlabel("% des publications")
    ax.set_title("Statut d'accès ouvert des publications (OpenAlex)", loc="left")
    ax.legend(ncol=6, fontsize=8, frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.45))
    fig.savefig(C.FIGURES / "02_acces_ouvert_par_statut.png")
    plt.close(fig)

    top = taux_disc.head(15)["taux_oa"]
    barres_h(top, "Part en accès ouvert par discipline (15 disciplines les plus productives)",
             "03_acces_ouvert_par_discipline.png", fmt="{:.0f} %", xlabel="% en accès ouvert")
    return taux_annee, statut, taux_disc


# ---------------------------------------------------------------------------
def moyennes_mondiales(w, taille=600) -> pd.DataFrame:
    """Citations moyennes « monde » par (discipline, année) pour les articles.

    Échantillon aléatoire OpenAlex (paramètre sample + seed : reproductible).
    Résultat mis en cache dans data/processed/reference_mondiale.csv.
    """
    cache = C.DATA / "reference_mondiale.csv"
    if cache.exists():
        return pd.read_csv(cache)
    s = requests.Session()
    s.headers["Accept-Encoding"] = "gzip"
    champs = s.get(f"{C.API}/fields", params={**C.params_base(), "per_page": 50},
                          timeout=60).json()["results"]
    id_champ = {f["display_name"]: f["id"].rsplit("/", 1)[-1] for f in champs}
    lignes = []
    for disc in sorted(w["discipline"].dropna().unique()):
        for annee in C.ANNEES:
            cites = []
            for page in range(1, taille // 200 + 1):
                r = s.get(f"{C.API}/works", timeout=60, params={
                    **C.params_base(), "sample": taille, "seed": 42, "per_page": 200,
                    "page": page, "select": "cited_by_count",
                    "filter": f"primary_topic.field.id:{id_champ[disc]},"
                              f"publication_year:{annee},type:article"})
                r.raise_for_status()
                cites += [x["cited_by_count"] for x in r.json()["results"]]
                time.sleep(0.1)
            lignes.append({"discipline": disc, "annee": annee, "n_echantillon": len(cites),
                           "citations_moy_monde": sum(cites) / max(len(cites), 1)})
            print(f"  référence {disc} {annee} : {lignes[-1]['citations_moy_monde']:.2f}")
    ref = pd.DataFrame(lignes)
    ref.to_csv(cache, index=False)
    return ref


def citations(w):
    art = w[w["type"] == "article"].copy()
    ref = moyennes_mondiales(w)
    art = art.merge(ref, on=["discipline", "annee"], how="left")
    art["indice_normalise"] = art["citations"] / art["citations_moy_monde"]

    def resume(g):
        return pd.Series({
            "articles": len(g),
            "citations_moyenne": g["citations"].mean(),
            "citations_mediane": g["citations"].median(),
            "indice_normalise_moyen": g["indice_normalise"].mean(),
            "fwci_moyen_openalex": g["fwci"].mean(),
            "fwci_median_openalex": g["fwci"].median(),
            "part_top10_monde_%": 100 * g["top10pct"].fillna(False).mean(),
        })

    par_annee = art.groupby("annee").apply(resume, include_groups=False).round(2)
    par_disc = art.groupby("discipline_fr").apply(resume, include_groups=False).round(2) \
        .sort_values("articles", ascending=False)
    sauver(par_annee, "07_citations_par_annee")
    sauver(par_disc, "08_citations_par_discipline")
    art[["work_id", "doi", "titre", "annee", "discipline_fr", "citations", "fwci"]] \
        .sort_values("citations", ascending=False).head(20) \
        .to_csv(C.TABLES / "09_articles_les_plus_cites.csv", index=False, encoding="utf-8-sig")

    top = par_disc[par_disc["articles"] >= 100].head(15)["indice_normalise_moyen"]
    barres_h(top, "Impact normalisé des articles par discipline (1 = moyenne mondiale)",
             "04_impact_normalise_par_discipline.png", fmt="{:.2f}",
             xlabel="Citations / moyenne mondiale (même discipline, même année)", ref=1)
    return par_annee, par_disc


# ---------------------------------------------------------------------------
def collaborations(w, a, meta):
    n = len(w)
    # pays : nombre de publications distinctes avec au moins une institution du pays
    pays = (a.dropna(subset=["pays"]).drop_duplicates(["work_id", "pays"])
            .groupby("pays").size().sort_values(ascending=False).rename("publications"))
    pays = pays.to_frame()
    pays["part_%"] = (100 * pays["publications"] / n).round(1)
    sauver(pays, "10_pays_cosignataires")

    etrangers = a[(a["pays"].notna()) & (a["pays"] != "FR")]["work_id"].nunique()
    taux_inter = round(100 * etrangers / n, 1)

    partenaires = (a[~a["est_unistra"]].drop_duplicates(["work_id", "inst_id"])
                   .groupby(["inst_id", "institution", "pays"]).size()
                   .sort_values(ascending=False).rename("publications").reset_index())
    partenaires["part_%"] = (100 * partenaires["publications"] / n).round(1)
    partenaires.head(100).to_csv(C.TABLES / "11_institutions_cosignataires.csv",
                                 index=False, encoding="utf-8-sig")

    top_pays = pays.drop(index="FR", errors="ignore").head(15)["publications"]
    barres_h(top_pays, "Pays co-signataires (hors France, top 15)",
             "05_pays_cosignataires.png", xlabel="Publications co-signées")
    top_inst = partenaires.head(15).assign(
        institution=lambda d: d["institution"].replace(NOMS_COURTS)
    ).set_index("institution")["publications"]
    barres_h(top_inst, "Institutions co-signataires (top 15)",
             "06_institutions_cosignataires.png", xlabel="Publications co-signées")
    return pays, partenaires, taux_inter


# ---------------------------------------------------------------------------
def main():
    w, a, meta = charger()
    print(f"{len(w)} publications chargées ({meta['nom']}, {meta['annees']})")
    par_annee, par_disc = volume(w)
    taux_oa, statut_oa, oa_disc = acces_ouvert(w)
    cit_annee, cit_disc = citations(w)
    pays, partenaires, taux_inter = collaborations(w, a, meta)

    art = w[w["type"] == "article"]
    synthese = {
        "institution": meta["nom"], "annees": meta["annees"],
        "date_extraction": meta["date_extraction"],
        "publications_total": int(len(w)),
        "publications_par_annee": {int(k): int(v) for k, v in par_annee.items()},
        "part_articles_%": round(100 * len(art) / len(w), 1),
        "taux_oa_global_%": round(100 * w["oa"].mean(), 1),
        "taux_oa_par_annee_%": {int(k): float(v) for k, v in taux_oa.items()},
        "citations_moyenne_articles": round(art["citations"].mean(), 2),
        "citations_mediane_articles": float(art["citations"].median()),
        "fwci_moyen_articles": round(art["fwci"].mean(), 2),
        "fwci_median_articles": round(art["fwci"].median(), 2),
        # robustesse : sans les grandes collaborations (> 50 institutions)
        "fwci_moyen_articles_hors_grandes_collab": round(
            art.loc[art["nb_institutions"] <= 50, "fwci"].mean(), 2),
        "part_top10_monde_%": round(100 * art["top10pct"].fillna(False).mean(), 1),
        "taux_oa_articles_%": round(100 * art["oa"].mean(), 1),
        "taux_collaboration_internationale_%": taux_inter,
        "nb_pays_partenaires": int(len(pays) - (1 if "FR" in pays.index else 0)),
        "top5_pays_hors_FR": pays.drop(index="FR", errors="ignore").head(5)["publications"].to_dict(),
        "top5_institutions": partenaires.head(5)[["institution", "publications"]].to_dict("records"),
        "publications_auteurs_tronques": int(w["auteurs_tronques"].fillna(False).sum()),
        "publications_sans_discipline": int(w["discipline"].isna().sum()),
    }
    json.dump(synthese, open(C.RACINE / "outputs" / "indicateurs.json", "w"),
              ensure_ascii=False, indent=2)
    print(json.dumps(synthese, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
