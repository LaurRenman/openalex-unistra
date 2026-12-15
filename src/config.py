"""Paramètres communs du projet OpenAlex – Université de Strasbourg."""
import os
from pathlib import Path

# --- Périmètre de l'étude -------------------------------------------------
ROR_UNISTRA = "https://ror.org/00pg6eq24"   # identifiant ROR de l'Université de Strasbourg
ANNEES = [2024, 2025]                        # deux années civiles complètes

# Filtre « lineage » : inclut les publications signées par une structure
# rattachée à l'université dans la hiérarchie OpenAlex (laboratoires, UMR…).
# Mettre False pour ne garder que l'affiliation exacte « Université de Strasbourg ».
INCLURE_STRUCTURES_RATTACHEES = True

# --- API OpenAlex ------------------------------------------------------------
API = "https://api.openalex.org"
# Adresse générique : OpenAlex demande un contact, mais il ne faut pas y mettre
# une adresse personnelle dans un dépôt public. On peut la remplacer par une
# variable d'environnement OPENALEX_MAILTO.
MAILTO = os.environ.get("OPENALEX_MAILTO", "openalex-unistra@example.org")
# Clé facultative (gratuite) : sans clé, le budget journalier est partagé par IP.
API_KEY = os.environ.get("OPENALEX_API_KEY")

# Champs demandés (paramètre select) : on ne télécharge que ce qui sert.
CHAMPS = [
    "id", "doi", "title", "publication_year", "publication_date", "type",
    "language", "cited_by_count", "fwci", "citation_normalized_percentile",
    "open_access", "primary_topic", "primary_location", "authorships",
    "is_authors_truncated", "countries_distinct_count",
    "institutions_distinct_count",
]

# --- Arborescence ------------------------------------------------------------
RACINE = Path(__file__).resolve().parents[1]
DATA_RAW = RACINE / "data" / "raw"
DATA = RACINE / "data" / "processed"
FIGURES = RACINE / "outputs" / "figures"
TABLES = RACINE / "outputs" / "tables"
VOS = RACINE / "outputs" / "vosviewer"
REFINE = RACINE / "outputs" / "openrefine"
for d in (DATA_RAW, DATA, FIGURES, TABLES, VOS, REFINE):
    d.mkdir(parents=True, exist_ok=True)


def params_base() -> dict:
    p = {"mailto": MAILTO}
    if API_KEY:
        p["api_key"] = API_KEY
    return p
