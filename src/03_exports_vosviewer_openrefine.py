"""Étape 3 – Réseaux de co-publication pour VOSviewer et fichier à nettoyer dans OpenRefine.

Sorties (outputs/vosviewer/) :
  pays_map.txt / pays_network.txt                    réseau des pays
  institutions_map.txt / institutions_network.txt    réseau des institutions
  pays.json / institutions.json                      les mêmes réseaux au format JSON VOSviewer

Format VOSviewer (manuel VOSviewer, « map file » et « network file ») :
  - map file     : texte tabulé, en-tête obligatoire ; colonnes id, label,
                   weight<…> (taille des cercles) et score<…> (couleur en
                   mode « overlay ») ; sans x/y, VOSviewer calcule la carte.
  - network file : texte tabulé sans en-tête ; id1, id2, force du lien
                   (= nombre de publications co-signées).

Sortie (outputs/openrefine/) :
  affiliations_a_nettoyer.csv : une ligne par chaîne d'affiliation brute
  mentionnant Strasbourg, avec l'institution reconnue par OpenAlex.

Choix méthodologiques :
  - comptage entier (full counting) : une publication compte 1 pour chaque
    pays / institution présent ;
  - publications à plus de MAX_INSTITUTIONS institutions exclues du réseau
    (grandes collaborations, ex. physique des particules) : elles relient
    tout à tout et rendent la carte illisible ;
  - toutes les structures rattachées à l'Unistra (laboratoires, UMR) sont
    regroupées en un seul nœud « Université de Strasbourg ».
"""
import itertools
import json
from collections import Counter

import pandas as pd

import config as C

MAX_INSTITUTIONS = 50
TOP_INSTITUTIONS = 150   # nœuds gardés dans le réseau des institutions
MIN_PUBLIS_PAYS = 5      # un pays doit avoir au moins 5 co-publications


def construire_reseau(paires: pd.DataFrame, col_id: str, works: pd.DataFrame,
                      noeuds_gardes: set) -> tuple[pd.DataFrame, pd.DataFrame]:
    """paires : une ligne par (work_id, nœud). Renvoie (nœuds, liens)."""
    paires = paires[paires[col_id].isin(noeuds_gardes)].drop_duplicates(["work_id", col_id])
    liens = Counter()
    for _, groupe in paires.groupby("work_id")[col_id]:
        for a, b in itertools.combinations(sorted(groupe), 2):
            liens[(a, b)] += 1
    impact = paires.merge(works[["work_id", "fwci"]], on="work_id", how="left")
    noeuds = impact.groupby(col_id).agg(publications=("work_id", "nunique"),
                                        fwci_moyen=("fwci", "mean")).reset_index()
    liens = pd.DataFrame([(a, b, n) for (a, b), n in liens.items()],
                         columns=["source", "cible", "force"])
    return noeuds, liens


def ecrire_vosviewer(noeuds: pd.DataFrame, liens: pd.DataFrame, col_id: str,
                     col_label: str, nom: str):
    noeuds = noeuds.sort_values("publications", ascending=False).reset_index(drop=True)
    noeuds["vos_id"] = noeuds.index + 1           # VOSviewer veut des id entiers
    corresp = dict(zip(noeuds[col_id], noeuds["vos_id"]))

    carte = pd.DataFrame({
        "id": noeuds["vos_id"],
        "label": noeuds[col_label].str.replace("\t", " "),
        "weight<Publications>": noeuds["publications"],
        "score<FWCI moyen>": noeuds["fwci_moyen"].round(2).fillna(0),
    })
    carte.to_csv(C.VOS / f"{nom}_map.txt", sep="\t", index=False, encoding="utf-8")

    res = pd.DataFrame({"id1": liens["source"].map(corresp),
                        "id2": liens["cible"].map(corresp),
                        "force": liens["force"]})
    res.to_csv(C.VOS / f"{nom}_network.txt", sep="\t", index=False, header=False)

    # Format JSON (VOSviewer ≥ 1.6.16) : un seul fichier, ouvrable aussi
    # dans VOSviewer Online (app.vosviewer.com).
    js = {"network": {
        "items": [{"id": int(r.id), "label": r.label,
                   "weights": {"Publications": int(r._3)},
                   "scores": {"FWCI moyen": float(r._4)}}
                  for r in carte.itertuples()],
        "links": [{"source_id": int(r.id1), "target_id": int(r.id2),
                   "strength": int(r.force)} for r in res.itertuples()],
    }}
    json.dump(js, open(C.VOS / f"{nom}.json", "w"), ensure_ascii=False)
    print(f"{nom} : {len(carte)} nœuds, {len(res)} liens -> {C.VOS}")


def main():
    works = pd.read_parquet(C.DATA / "works.parquet")
    auth = pd.read_parquet(C.DATA / "authorships.parquet")
    meta = json.load(open(C.DATA / "meta.json"))

    gardees = set(works.loc[works["nb_institutions"] <= MAX_INSTITUTIONS, "work_id"])
    print(f"{len(gardees)} publications gardées sur {len(works)} "
          f"(≤ {MAX_INSTITUTIONS} institutions)")
    a = auth[auth["work_id"].isin(gardees)].copy()

    # --- Réseau des pays ------------------------------------------------------
    p = a.dropna(subset=["pays"])[["work_id", "pays"]]
    compte = p.drop_duplicates().groupby("pays").size()
    pays_gardes = set(compte[compte >= MIN_PUBLIS_PAYS].index)
    noeuds, liens = construire_reseau(p, "pays", works, pays_gardes)
    noeuds["label"] = noeuds["pays"]
    ecrire_vosviewer(noeuds, liens, "pays", "label", "pays")

    # --- Réseau des institutions (Unistra regroupée) ----------------------------
    a.loc[a["est_unistra"], "inst_id"] = meta["id"]
    a.loc[a["est_unistra"], "institution"] = meta["nom"]
    i = a.dropna(subset=["inst_id"])[["work_id", "inst_id", "institution"]]
    libelles = i.drop_duplicates("inst_id").set_index("inst_id")["institution"]
    compte = i.drop_duplicates(["work_id", "inst_id"]).groupby("inst_id").size()
    inst_gardees = set(compte.sort_values(ascending=False).head(TOP_INSTITUTIONS).index)
    noeuds, liens = construire_reseau(i, "inst_id", works, inst_gardees)
    noeuds["label"] = noeuds["inst_id"].map(libelles)
    ecrire_vosviewer(noeuds, liens, "inst_id", "label", "institutions")

    # --- Structures internes de l'Unistra (tableau de bord) ----------------------
    internes = (auth[auth["est_unistra"]].drop_duplicates(["work_id", "inst_id"])
                .groupby("institution").size().sort_values(ascending=False)
                .rename("publications"))
    internes.to_csv(C.TABLES / "12_structures_unistra.csv", encoding="utf-8-sig")

    # --- Fichier OpenRefine -------------------------------------------------------
    af = pd.read_parquet(C.DATA / "affiliations.parquet")
    af = af[af["affiliation_brute"].str.contains("strasb|estrasburgo|straßburg",
                                                  case=False, na=False)]
    noms = auth.drop_duplicates("inst_id").set_index("inst_id")["institution"]
    unistra_ids = set(auth.loc[auth["est_unistra"], "inst_id"])

    def reconnues(ids: str) -> str:
        return " | ".join(noms.get(x, x) for x in ids.split("|") if x)

    def rattachee(ids: str) -> bool:
        return any(x in unistra_ids for x in ids.split("|"))

    # adresses e-mail : partie personnelle masquée, domaine conservé
    # (un domaine @unistra.fr est un indice d'affiliation utile à l'analyse)
    af["affiliation_brute"] = af["affiliation_brute"].str.replace(
        r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)", r"[e-mail]@\1", regex=True)
    agg = (af.groupby(["affiliation_brute", "inst_ids_openalex"])
           .agg(occurrences=("work_id", "size"), publications=("work_id", "nunique"))
           .reset_index())
    agg["institutions_reconnues"] = agg["inst_ids_openalex"].map(reconnues)
    agg["rattachee_unistra_par_openalex"] = agg["inst_ids_openalex"].map(rattachee)
    agg = agg.sort_values("occurrences", ascending=False)
    agg.to_csv(C.REFINE / "affiliations_a_nettoyer.csv", index=False, encoding="utf-8")
    non = agg[~agg["rattachee_unistra_par_openalex"]]
    print(f"OpenRefine : {len(agg)} chaînes distinctes mentionnant Strasbourg ; "
          f"{len(non)} ne sont pas rattachées à l'Unistra par OpenAlex "
          f"({non['occurrences'].sum()} occurrences) -> {C.REFINE}")


if __name__ == "__main__":
    main()
