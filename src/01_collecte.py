"""Étape 1 – Collecte des publications de l'Université de Strasbourg via OpenAlex.

1. Retrouve l'institution à partir de son identifiant ROR.
2. Télécharge toutes les publications des années choisies, page par page,
   avec la pagination par curseur (cursor=*), 200 notices par page.
3. Conserve les réponses brutes (JSONL compressé) puis les aplatit en trois
   tables Parquet :
     - works.parquet        : une ligne par publication
     - authorships.parquet  : une ligne par (publication, auteur, institution)
     - affiliations.parquet : une ligne par (publication, auteur, chaîne d'affiliation brute)

Usage : python src/01_collecte.py [--force]
"""
import gzip
import json
import sys
import time

import pandas as pd
import requests

import config as C

SESSION = requests.Session()
# gzip plutôt que brotli : certaines versions de requests décodent mal le brotli.
SESSION.headers["Accept-Encoding"] = "gzip"


def get(url: str, params: dict, essais: int = 5) -> dict:
    """GET avec reprise automatique en cas d'erreur 429 / 5xx."""
    for i in range(essais):
        try:
            r = SESSION.get(url, params={**C.params_base(), **params}, timeout=60)
        except requests.exceptions.RequestException as e:
            print(f"  erreur réseau ({type(e).__name__}), nouvel essai dans {2 ** i} s")
            time.sleep(2 ** i)
            continue
        if r.status_code == 200:
            return r.json()
        if r.status_code in (429, 500, 502, 503, 504):
            attente = 2 ** i
            print(f"  HTTP {r.status_code}, nouvel essai dans {attente} s")
            time.sleep(attente)
            continue
        r.raise_for_status()
    raise RuntimeError(f"Échec après {essais} essais : {url}")


def trouver_institution() -> dict:
    ror = C.ROR_UNISTRA.rsplit("/", 1)[-1]
    inst = get(f"{C.API}/institutions/ror:{ror}", {})
    print(f"Institution : {inst['display_name']} | {inst['id']} | ROR {inst['ror']}")
    return inst


def telecharger_annee(inst_id: str, annee: int, force: bool) -> list[dict]:
    fichier = C.DATA_RAW / f"works_{annee}.jsonl.gz"
    if fichier.exists() and not force:
        print(f"{annee} : déjà téléchargé ({fichier.name}), relecture du cache")
        with gzip.open(fichier, "rt", encoding="utf-8") as f:
            return [json.loads(l) for l in f]

    cle = "authorships.institutions.lineage" if C.INCLURE_STRUCTURES_RATTACHEES \
        else "authorships.institutions.id"
    params = {
        "filter": f"{cle}:{inst_id},publication_year:{annee}",
        "per_page": 200,
        "select": ",".join(C.CHAMPS),
    }
    # Deux modes de pagination :
    #  - avec clé API : curseur (cursor=* puis next_cursor), sans limite de volume ;
    #  - sans clé     : numéro de page (page=1, 2, …), limité aux 10 000 premiers
    #                   résultats ; un tri explicite rend l'ordre stable.
    avec_curseur = bool(C.API_KEY)
    if avec_curseur:
        params["cursor"] = "*"
    else:
        params["sort"] = "publication_date:asc"
        params["page"] = 1
    notices, page, total = [], 0, None
    while True:
        rep = get(f"{C.API}/works", params)
        page += 1
        notices.extend(rep["results"])
        if total is None:
            total = rep["meta"]["count"]
            mode = "curseur" if avec_curseur else "numéro de page"
            print(f"{annee} : {total} publications annoncées (pagination par {mode})")
            if not avec_curseur and total > 10_000:
                raise SystemExit("Plus de 10 000 résultats : définir OPENALEX_API_KEY "
                                 "pour paginer par curseur.")
        if page % 10 == 0:
            print(f"  page {page}, {len(notices)} notices")
        if avec_curseur:
            params["cursor"] = rep["meta"].get("next_cursor")
            if not params["cursor"] or not rep["results"]:
                break
        else:
            if len(notices) >= total or not rep["results"]:
                break
            params["page"] += 1
        time.sleep(0.1)  # politesse envers l'API
    uniques = {n["id"] for n in notices}
    print(f"{annee} : {len(notices)} notices téléchargées en {page} pages "
          f"({len(uniques)} uniques / {total} annoncées)")

    with gzip.open(fichier, "wt", encoding="utf-8") as f:
        for n in notices:
            f.write(json.dumps(n, ensure_ascii=False) + "\n")
    return notices


def court(url: str | None) -> str | None:
    """https://openalex.org/I68947357 -> I68947357"""
    return url.rsplit("/", 1)[-1] if url else None


def aplatir(notices: list[dict], inst_id: str):
    works, auth, affil = [], [], []
    for w in notices:
        wid = court(w["id"])
        oa = w.get("open_access") or {}
        t = w.get("primary_topic") or {}
        loc = (w.get("primary_location") or {}).get("source") or {}
        cnp = w.get("citation_normalized_percentile") or {}
        works.append({
            "work_id": wid,
            "doi": w.get("doi"),
            "titre": w.get("title"),
            "annee": w.get("publication_year"),
            "date": w.get("publication_date"),
            "type": w.get("type"),
            "langue": w.get("language"),
            "citations": w.get("cited_by_count", 0),
            "fwci": w.get("fwci"),
            "percentile_citations": cnp.get("value"),
            "top10pct": cnp.get("is_in_top_10_percent"),
            "top1pct": cnp.get("is_in_top_1_percent"),
            "oa": oa.get("is_oa"),
            "oa_statut": oa.get("oa_status"),
            "domaine": (t.get("domain") or {}).get("display_name"),
            "discipline": (t.get("field") or {}).get("display_name"),
            "sous_discipline": (t.get("subfield") or {}).get("display_name"),
            "thematique": t.get("display_name"),
            "source": loc.get("display_name"),
            "nb_auteurs": len(w.get("authorships") or []),
            "auteurs_tronques": w.get("is_authors_truncated"),
            "nb_pays": w.get("countries_distinct_count"),
            "nb_institutions": w.get("institutions_distinct_count"),
        })
        for a in w.get("authorships") or []:
            aut = a.get("author") or {}
            base = {
                "work_id": wid,
                "position": a.get("author_position"),
                "auteur_id": court(aut.get("id")),
                "auteur": aut.get("display_name"),
                "orcid": aut.get("orcid"),
            }
            for i in a.get("institutions") or []:
                lignee = [court(x) for x in i.get("lineage") or []]
                auth.append({
                    **base,
                    "inst_id": court(i.get("id")),
                    "institution": i.get("display_name"),
                    "ror": i.get("ror"),
                    "pays": i.get("country_code"),
                    "type_inst": i.get("type"),
                    "est_unistra": inst_id in lignee,
                })
            for af in a.get("affiliations") or []:
                ids = [court(x) for x in af.get("institution_ids") or []]
                affil.append({
                    **base,
                    "affiliation_brute": af.get("raw_affiliation_string"),
                    "inst_ids_openalex": "|".join(ids),
                    "nb_inst_reconnues": len(ids),
                })
    return pd.DataFrame(works), pd.DataFrame(auth), pd.DataFrame(affil)


def main():
    force = "--force" in sys.argv
    inst = trouver_institution()
    inst_id = court(inst["id"])
    toutes = []
    for annee in C.ANNEES:
        toutes.extend(telecharger_annee(inst_id, annee, force))

    works, auth, affil = aplatir(toutes, inst_id)
    n0 = len(works)
    works = works.drop_duplicates("work_id")
    if len(works) < n0:
        print(f"{n0 - len(works)} doublons supprimés")
    works.to_parquet(C.DATA / "works.parquet", index=False)
    auth.to_parquet(C.DATA / "authorships.parquet", index=False)
    affil.to_parquet(C.DATA / "affiliations.parquet", index=False)
    json.dump({"id": inst_id, "nom": inst["display_name"], "ror": inst["ror"],
               "annees": C.ANNEES, "lineage": C.INCLURE_STRUCTURES_RATTACHEES,
               "date_extraction": time.strftime("%Y-%m-%d")},
              open(C.DATA / "meta.json", "w"), ensure_ascii=False, indent=2)
    print(f"OK : {len(works)} publications, {len(auth)} lignes auteur×institution, "
          f"{len(affil)} affiliations brutes -> {C.DATA}")


if __name__ == "__main__":
    main()
