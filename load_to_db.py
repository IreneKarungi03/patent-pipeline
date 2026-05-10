"""
Step 3 — database_loader.py (refactored)

Loads cleaned CSV files into a SQLite database (patents.db).

Pipeline:
1. Apply schema (tables + indexes)
2. Load CSVs into tables
3. Print validation summary
"""

import os
import sqlite3
import pandas as pd


# ─────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

DATA_DIR = os.path.join(ROOT_DIR, "clean_data")
DB_FILE = os.path.join(ROOT_DIR, "patents.db")
SCHEMA_FILE = os.path.join(ROOT_DIR, "sql", "schema.sql")


# CSV → Table mapping
DATASETS = {
    "patents": "clean_patents.csv",
    "inventors": "clean_inventors.csv",
    "companies": "clean_companies.csv",
    "relationships": "clean_relationships.csv",
}


# ─────────────────────────────────────────────
# Schema setup
# ─────────────────────────────────────────────
def initialize_schema(connection):
    """Create database structure from schema.sql."""
    with open(SCHEMA_FILE, "r", encoding="utf-8") as file:
        connection.executescript(file.read())

    connection.commit()
    print("[OK] Database schema initialized")


# ─────────────────────────────────────────────
# Data loader
# ─────────────────────────────────────────────
def insert_csv(connection, table_name, file_name):
    """Load a CSV file into a SQLite table."""

    file_path = os.path.join(DATA_DIR, file_name)

    if not os.path.exists(file_path):
        print(f"[SKIP] Missing file: {file_name}")
        return

    print(f"Loading {file_name} → {table_name} ...")

    df = pd.read_csv(file_path, low_memory=False)

    df.to_sql(
        table_name,
        connection,
        if_exists="replace",
        index=False
    )

    row_count = connection.execute(
        f"SELECT COUNT(*) FROM {table_name}"
    ).fetchone()[0]

    print(f"  → {row_count:,} rows inserted")


# ─────────────────────────────────────────────
# Summary
# ─────────────────────────────────────────────
def show_summary(connection):
    print("\nDatabase summary:")

    for table in DATASETS.keys():
        count = connection.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"  {table:<15} {count:>10,} rows")


# ─────────────────────────────────────────────
# Main pipeline
# ─────────────────────────────────────────────
def run_loader():
    print("\n==============================")
    print("  SQLite Database Loader")
    print("==============================\n")

    conn = sqlite3.connect(DB_FILE)

    print("Initializing schema...")
    initialize_schema(conn)

    print("\nImporting datasets...")
    for table, csv_file in DATASETS.items():
        insert_csv(conn, table, csv_file)

    show_summary(conn)

    conn.close()

    print("\n==============================")
    print(f"Database ready → {DB_FILE}")
    print("Next step: run analysis scripts")
    print("==============================\n")


if __name__ == "__main__":
    run_loader()