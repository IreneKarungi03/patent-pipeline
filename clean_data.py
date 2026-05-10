"""
Step 2 — clean_data.py (refactored version)

Cleans raw PatentsView TSV datasets and outputs normalized CSV files
for database loading.

Pipeline:
1. Patents
2. Inventors
3. Companies (assignees)
4. Relationships
"""

import os
import pandas as pd

# ─────────────────────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────────────────────
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_PATH = os.path.join(ROOT_DIR, "data", "raw")
OUT_PATH = os.path.join(ROOT_DIR, "clean_data")

LIMIT_ROWS = 1_000_000


# ─────────────────────────────────────────────────────────────
# File utilities
# ─────────────────────────────────────────────────────────────
def get_raw_file(name):
    return os.path.join(RAW_PATH, name)


def get_out_file(name):
    return os.path.join(OUT_PATH, name)


def read_tsv(file_name, columns, rows=LIMIT_ROWS, optional=False):
    path = get_raw_file(file_name)

    if not os.path.exists(path):
        if optional:
            print(f"Skipping missing optional file: {file_name}")
            return None
        raise FileNotFoundError(f"Missing file: {path}")

    print(f"Loading {file_name} ...")

    return pd.read_csv(
        path,
        sep="\t",
        usecols=columns,
        nrows=rows,
        low_memory=False,
        on_bad_lines="skip",
    )


# ─────────────────────────────────────────────────────────────
# 1. PATENTS
# ─────────────────────────────────────────────────────────────
def process_patents():
    df = read_tsv(
        "g_patent.tsv",
        ["patent_id", "patent_date", "patent_title"]
    )

    df.rename(columns={
        "patent_date": "date",
        "patent_title": "title"
    }, inplace=True)

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["year"] = df["date"].dt.year
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")

    df["title"] = df["title"].str.strip()

    # optional abstract join
    abs_df = read_tsv(
        "g_patent_abstract.tsv",
        ["patent_id", "patent_abstract"],
        optional=True
    )

    if abs_df is not None:
        abs_df.rename(columns={"patent_abstract": "abstract"}, inplace=True)
        df = df.merge(abs_df, on="patent_id", how="left")
    else:
        df["abstract"] = None

    df = df.dropna(subset=["patent_id", "title"])
    df = df.drop_duplicates(subset="patent_id")

    df = df[["patent_id", "title", "abstract", "date", "year"]]

    df.to_csv(get_out_file("clean_patents.csv"), index=False)
    print(f"Saved patents: {len(df):,}")


# ─────────────────────────────────────────────────────────────
# 2. INVENTORS
# ─────────────────────────────────────────────────────────────
def process_inventors():
    inv = read_tsv(
        "g_inventor_disambiguated.tsv",
        ["inventor_id",
         "disambig_inventor_name_first",
         "disambig_inventor_name_last",
         "location_id"]
    )

    inv["name"] = (
        inv["disambig_inventor_name_first"].fillna("").str.strip()
        + " "
        + inv["disambig_inventor_name_last"].fillna("").str.strip()
    ).str.strip()

    loc = read_tsv(
        "g_location_disambiguated.tsv",
        ["location_id", "disambig_country"],
        optional=True
    )

    if loc is not None:
        loc.rename(columns={"disambig_country": "country"}, inplace=True)
        inv = inv.merge(loc, on="location_id", how="left")
        inv["country"] = inv["country"].str.upper()
    else:
        inv["country"] = None

    inv = inv[["inventor_id", "name", "country"]]
    inv = inv.dropna(subset=["inventor_id"]).drop_duplicates("inventor_id")

    inv.to_csv(get_out_file("clean_inventors.csv"), index=False)
    print(f"Saved inventors: {len(inv):,}")


# ─────────────────────────────────────────────────────────────
# 3. COMPANIES
# ─────────────────────────────────────────────────────────────
def process_companies():
    df = read_tsv(
        "g_assignee_disambiguated.tsv",
        ["assignee_id",
         "disambig_assignee_organization",
         "disambig_assignee_individual_name_first",
         "disambig_assignee_individual_name_last"]
    )

    org = df["disambig_assignee_organization"].fillna("").str.strip()

    name_person = (
        df["disambig_assignee_individual_name_first"].fillna("")
        + " "
        + df["disambig_assignee_individual_name_last"].fillna("")
    ).str.strip()

    df["name"] = org.where(org != "", name_person)

    df = df.rename(columns={"assignee_id": "company_id"})
    df = df[["company_id", "name"]]

    df = df.dropna().drop_duplicates("company_id")
    df = df[df["name"] != ""]

    df.to_csv(get_out_file("clean_companies.csv"), index=False)
    print(f"Saved companies: {len(df):,}")


# ─────────────────────────────────────────────────────────────
# 4. RELATIONSHIPS
# ─────────────────────────────────────────────────────────────
def process_relationships():
    inv = read_tsv(
        "g_inventor_disambiguated.tsv",
        ["patent_id", "inventor_id"]
    ).dropna()

    comp = read_tsv(
        "g_assignee_disambiguated.tsv",
        ["patent_id", "assignee_id"]
    )

    comp = comp.rename(columns={"assignee_id": "company_id"}).dropna()

    merged = inv.merge(comp, on="patent_id", how="left").drop_duplicates()

    merged.to_csv(get_out_file("clean_relationships.csv"), index=False)
    print(f"Saved relationships: {len(merged):,}")


# ─────────────────────────────────────────────────────────────
# MAIN PIPELINE
# ─────────────────────────────────────────────────────────────
def run_pipeline():
    os.makedirs(OUT_PATH, exist_ok=True)

    print("\n=== Starting Patent Cleaning Pipeline ===\n")

    process_patents()
    process_inventors()
    process_companies()
    process_relationships()

    print("\n=== Pipeline Complete ===")


if __name__ == "__main__":
    run_pipeline()