"""Étape 5 – Version de référence du nettoyage OpenRefine, reproduite en pandas.

Applique au fichier outputs/openrefine/affiliations_a_nettoyer.csv les mêmes
opérations que celles faites à la main dans OpenRefine :

  1. filtre : affiliations non rattachées à l'Unistra par OpenAlex ;
  2. nettoyage des espaces (trim + espaces multiples) ;
  3. colonne « structure » = premier segment avant la virgule ;
  4. regroupement « key collision / fingerprint » (même algorithme qu'OpenRefine),
     chaque groupe prend la variante la plus fréquente ;
  5. regroupements manuels (variantes de nom qu'aucun algorithme ne relie) ;
  6. colonne « decision » : Unistra / pas Unistra / à vérifier, par expressions
     régulières appliquées dans le même ordre que dans OpenRefine.

Sortie : outputs/openrefine/affiliations_nettoyees_reference.csv
Si outputs/openrefine/affiliations_nettoyees.csv (export OpenRefine) existe,
le script compare les deux versions.
"""
import json
import re
import string
import unicodedata

import pandas as pd

import config as C

# Regroupements manuels : motif (regex) -> nom standard
FUSIONS_MANUELLES = {
    r"(?i)\bIHU\b|image[- ]guided surgery|chirurgie guid[ée]e par l.image":
        "IHU Strasbourg",
    r"(?i)^(?:HUS\b|CHU Strasbourg|h[ôo]pitaux universitaires? de strasbourg|"
    r"strasbourg university hospital|university hospitals? of strasbourg)":
        "Hôpitaux universitaires de Strasbourg",
    r"(?i)^INSA Strasbourg|institut national des sciences appliqu[ée]es.*strasbourg":
        "INSA Strasbourg",
    r"(?i)\bIRCAD\b|research institute against digestive cancer|"
    r"institut de recherche contre les cancers de l.appareil digestif":
        "IRCAD",
    r"(?i)^idip\b": "Idip – Institut de développement et d'innovation pédagogiques",
}

# Décisions, appliquées dans cet ordre : la dernière règle qui correspond l'emporte
REGLES_DECISION = [
    ("pas Unistra", r"(?i)\bHUS\b|\bCHU\b|h[ôo]pitaux universitaires|university hospital|\bINSA\b|\bIRCAD\b"),
    ("Unistra", r"(?i)universit[eéy] (?:de |of )?strasbourg|unistra|univ\.? ?strasbourg|\bidip\b"),
]


def fingerprint(s: str) -> str:
    """Clé « fingerprint » d'OpenRefine : minuscules, sans accents ni
    ponctuation, mots uniques triés."""
    s = s.strip().lower()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(f"[{re.escape(string.punctuation)}]", "", s)
    return " ".join(sorted(set(s.split())))


def ecrire_operations_openrefine(clusters):
    """Écrit les mêmes étapes au format « operations » d'OpenRefine.

    Dans OpenRefine : Undo / Redo -> Apply… -> coller le contenu du fichier.
    Les étapes apparaissent alors une par une dans l'historique Undo / Redo.
    """
    facette = {"type": "list", "name": "rattachee_unistra_par_openalex",
               "columnName": "rattachee_unistra_par_openalex", "expression": "value",
               "omitBlank": False, "omitError": False,
               "selection": [{"v": {"v": "False", "l": "False"}}],
               "selectBlank": False, "selectError": False, "invert": False}
    moteur = {"facets": [facette], "mode": "row-based"}

    def regex_grel(motif):  # (?i)… -> /(?i)…/ pour GREL
        return "/" + motif.replace("/", "\\/") + "/"

    def transformation(col, expr, desc):
        return {"op": "core/text-transform", "engineConfig": moteur, "columnName": col,
                "expression": "grel:" + expr, "onError": "keep-original",
                "repeat": False, "repeatCount": 10, "description": desc}

    ops = [
        transformation("affiliation_brute", "value.trim()",
                       "1. Supprimer les espaces en début et fin (affiliation_brute)"),
        transformation("affiliation_brute", "value.replace(/\\s+/, ' ')",
                       "2. Réduire les espaces multiples (affiliation_brute)"),
        {"op": "core/column-addition", "engineConfig": moteur,
         "baseColumnName": "affiliation_brute",
         "expression": 'grel:value.split(",")[0].trim()', "onError": "set-to-blank",
         "newColumnName": "structure", "columnInsertIndex": 1,
         "description": "3. Créer la colonne structure (premier segment avant la virgule)"},
        {"op": "core/mass-edit", "engineConfig": moteur, "columnName": "structure",
         "expression": "value",
         "edits": [{"from": variantes, "fromBlank": False, "fromError": False, "to": nom}
                   for variantes, nom in clusters],
         "description": f"4. Regroupement key collision / fingerprint ({len(clusters)} groupes)"},
    ]
    for k, (motif, nom) in enumerate(FUSIONS_MANUELLES.items(), start=1):
        ops.append(transformation(
            "structure",
            f'if(value.find({regex_grel(motif)}).length() > 0, "{nom}", value)',
            f"5.{k} Regroupement manuel -> {nom}"))
    pas, oui = REGLES_DECISION[0][1], REGLES_DECISION[1][1]
    ops.append({"op": "core/column-addition", "engineConfig": moteur,
                "baseColumnName": "affiliation_brute",
                "expression": f'grel:if(value.find({regex_grel(oui)}).length() > 0, "Unistra", '
                              f'if(value.find({regex_grel(pas)}).length() > 0, "pas Unistra", '
                              f'"à vérifier"))',
                "onError": "set-to-blank", "newColumnName": "decision",
                "columnInsertIndex": 2,
                "description": "6. Créer la colonne decision (Unistra / pas Unistra / à vérifier)"})
    sortie = C.REFINE / "operations_reference.json"
    sortie.write_text(json.dumps(ops, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Étapes OpenRefine ({len(ops)} opérations) -> {sortie.name}")


def main():
    df = pd.read_csv(C.REFINE / "affiliations_a_nettoyer.csv")
    df = df[~df["rattachee_unistra_par_openalex"]].copy()

    # 2. espaces
    df["affiliation_brute"] = df["affiliation_brute"].str.strip() \
        .str.replace(r"\s+", " ", regex=True)

    # 3. structure = premier segment
    # comme GREL value.split(",")[0] : les segments vides sont ignorés
    df["structure"] = df["affiliation_brute"].map(
        lambda v: next((t for t in v.split(",") if t), "").strip())
    n_avant = df["structure"].nunique()

    # 4. fingerprint : chaque groupe prend la variante la plus fréquente (en lignes)
    df["_cle"] = df["structure"].map(fingerprint)
    freq = df.groupby(["_cle", "structure"]).size().rename("n").reset_index()
    choix = freq.sort_values("n", ascending=False).drop_duplicates("_cle") \
        .set_index("_cle")["structure"]
    groupes = (freq.groupby("_cle").size() > 1).sum()
    clusters = [(sorted(g["structure"]), choix[cle]) for cle, g in freq.groupby("_cle")
                if len(g) > 1]
    df["structure"] = df["_cle"].map(choix)
    n_fp = df["structure"].nunique()

    # 5. fusions manuelles
    for motif, nom in FUSIONS_MANUELLES.items():
        df.loc[df["structure"].str.contains(motif, regex=True, na=False), "structure"] = nom
    n_final = df["structure"].nunique()

    # 6. décision
    df["decision"] = "à vérifier"
    for valeur, motif in REGLES_DECISION:
        df.loc[df["affiliation_brute"].str.contains(motif, regex=True, na=False),
               "decision"] = valeur

    df = df.drop(columns="_cle")
    ecrire_operations_openrefine(clusters)
    colonnes = ["affiliation_brute", "structure", "decision", "inst_ids_openalex",
                "occurrences", "publications", "institutions_reconnues",
                "rattachee_unistra_par_openalex"]
    df[colonnes].to_csv(C.REFINE / "affiliations_nettoyees_reference.csv",
                        index=False, encoding="utf-8")

    print(f"Lignes traitées : {len(df)}")
    print(f"Valeurs distinctes de « structure » : {n_avant} -> {n_fp} après fingerprint "
          f"({groupes} groupes) -> {n_final} après fusions manuelles")
    resume = df.groupby("decision").agg(lignes=("decision", "size"),
                                        occurrences=("occurrences", "sum"))
    print(resume.to_string())

    # Comparaison avec l'export OpenRefine, s'il existe
    perso = C.REFINE / "affiliations_nettoyees.csv"
    if perso.exists():
        p = pd.read_csv(perso)
        print(f"\nExport OpenRefine trouvé : {len(p)} lignes, "
              f"{p['structure'].nunique() if 'structure' in p.columns else '?'} "
              f"valeurs distinctes de « structure » (référence : {n_final})")
        if "structure" in p.columns:
            s = df[["affiliation_brute", "structure"]].merge(
                p[["affiliation_brute", "structure"]], on="affiliation_brute",
                suffixes=("_reference", "_openrefine"))
            diff_s = s[s["structure_reference"] != s["structure_openrefine"]]
            print(f"« structure » identique sur {len(s) - len(diff_s)} lignes / {len(s)}")
            diff_s.to_csv(C.REFINE / "differences_structure.csv", index=False,
                          encoding="utf-8")
            print("Lignes différentes -> differences_structure.csv")
            print(diff_s.groupby(["structure_reference", "structure_openrefine"]).size()
                  .sort_values(ascending=False).head(10).to_string())
        if "decision" not in p.columns:
            print("Pas de colonne « decision » dans l'export : comparaison des "
                  "décisions impossible (étapes 8-10 du guide).")
        else:
            m = df.merge(p[["affiliation_brute", "decision"]], on="affiliation_brute",
                         how="outer", suffixes=("_reference", "_openrefine"),
                         indicator=True)
            print("\nComparaison avec l'export OpenRefine :")
            print(pd.crosstab(m["decision_reference"].fillna("(absent)"),
                              m["decision_openrefine"].fillna("(absent)"),
                              margins=True).to_string())
            diff = m[m["decision_reference"] != m["decision_openrefine"]]
            diff.to_csv(C.REFINE / "differences_reference_vs_openrefine.csv",
                        index=False, encoding="utf-8")
            print(f"{len(diff)} lignes différentes -> differences_reference_vs_openrefine.csv")


if __name__ == "__main__":
    main()


def figure_nettoyage():
    """Figure : des libellés « Strasbourg » aux décisions après nettoyage."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    tous = pd.read_csv(C.REFINE / "affiliations_a_nettoyer.csv")
    ref = pd.read_csv(C.REFINE / "affiliations_nettoyees_reference.csv")
    etapes = [
        ("Libellés citant Strasbourg", len(tous)),
        ("… déjà reliés à l'Unistra par OpenAlex", int(tous["rattachee_unistra_par_openalex"].sum())),
        ("… non reliés (à examiner)", len(ref)),
        ("   dont partenaires (HUS, IRCAD, INSA…)", int((ref["decision"] == "pas Unistra").sum())),
        ("   dont à vérifier (ex. « Strasbourg » seul)", int((ref["decision"] == "à vérifier").sum())),
        ("   dont Unistra oubliée par OpenAlex", int((ref["decision"] == "Unistra").sum())),
    ]
    noms, valeurs = zip(*etapes)
    couleurs = ["#b5b5b5", "#b5b5b5", "#257de0", "#257de0", "#257de0", "#f47230"]
    fig, ax = plt.subplots(figsize=(7.5, 3))
    y = range(len(noms))[::-1]
    ax.barh(list(y), valeurs, color=couleurs, height=0.65)
    for yi, v in zip(y, valeurs):
        ax.text(v, yi, f" {v:,}".replace(",", " "), va="center", fontsize=8, color="#666666")
    ax.set_yticks(list(y), noms, fontsize=9)
    ax.set_xlabel("Libellés d'affiliation distincts", color="#666666")
    ax.set_title("Nettoyage des affiliations (OpenRefine)", loc="left", fontweight="bold")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.savefig(C.FIGURES / "08_nettoyage_affiliations.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("Figure -> 08_nettoyage_affiliations.png")


if __name__ == "__main__":
    figure_nettoyage()
