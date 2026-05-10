"""
Step 4 — query_runner.py (refactored)

Executes analytical SQL queries on patents.db and prints results.

Includes:
- Aggregations
- Joins
- CTE
- Window functions
"""

import os
import sqlite3
import pandas as pd


# ─────────────────────────────────────────────
# Path setup
# ─────────────────────────────────────────────
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DB_FILE = os.path.join(ROOT, "patents.db")


# ─────────────────────────────────────────────
# Query Engine
# ─────────────────────────────────────────────
class QueryEngine:
    def __init__(self, connection):
        self.conn = connection

    def run(self, sql):
        return pd.read_sql_query(sql, self.conn)


# ─────────────────────────────────────────────
# SQL Definitions
# ─────────────────────────────────────────────
SQL_QUERIES = {

    "Top Inventors": """
        SELECT i.name AS inventor,
               i.country,
               COUNT(r.patent_id) AS patents
        FROM relationships r
        JOIN inventors i ON i.inventor_id = r.inventor_id
        GROUP BY r.inventor_id
        ORDER BY patents DESC
        LIMIT 10;
    """,

    "Top Companies": """
        SELECT c.name AS company,
               COUNT(r.patent_id) AS patents
        FROM relationships r
        JOIN companies c ON c.company_id = r.company_id
        WHERE c.name IS NOT NULL AND c.name != ''
        GROUP BY r.company_id
        ORDER BY patents DESC
        LIMIT 10;
    """,

    "Countries by Inventors": """
        SELECT country,
               COUNT(DISTINCT inventor_id) AS inventors
        FROM inventors
        WHERE country IS NOT NULL AND country != ''
        GROUP BY country
        ORDER BY inventors DESC
        LIMIT 15;
    """,

    "Patent Trends by Year": """
        SELECT year,
               COUNT(*) AS patents
        FROM patents
        WHERE year BETWEEN 1980 AND 2025
        GROUP BY year
        ORDER BY year;
    """,

    "Full Join View": """
        SELECT
            p.patent_id,
            p.title,
            p.year,
            i.name AS inventor,
            i.country,
            COALESCE(c.name, 'Unassigned') AS company
        FROM patents p
        JOIN relationships r ON p.patent_id = r.patent_id
        JOIN inventors i ON r.inventor_id = i.inventor_id
        LEFT JOIN companies c ON r.company_id = c.company_id
        LIMIT 25;
    """,

    "CTE — Prolific Inventors": """
        WITH counts AS (
            SELECT inventor_id,
                   COUNT(*) AS total
            FROM relationships
            GROUP BY inventor_id
        ),
        filtered AS (
            SELECT *
            FROM counts
            WHERE total > 5
        )
        SELECT i.name,
               i.country,
               f.total
        FROM filtered f
        JOIN inventors i ON i.inventor_id = f.inventor_id
        ORDER BY f.total DESC
        LIMIT 15;
    """,

    "Window Ranking": """
        SELECT *
        FROM (
            SELECT
                i.name,
                i.country,
                COUNT(r.patent_id) AS patents,
                RANK() OVER (ORDER BY COUNT(r.patent_id) DESC) AS rank
            FROM relationships r
            JOIN inventors i ON i.inventor_id = r.inventor_id
            GROUP BY r.inventor_id
        )
        WHERE rank <= 20;
    """,
}


# ─────────────────────────────────────────────
# Output formatting
# ─────────────────────────────────────────────
def print_result(title, df):
    print("\n" + "=" * 60)
    print(f" {title}")
    print("=" * 60)

    if df.empty:
        print("No results found.")
    else:
        print(df.to_string(index=False))
        print(f"\nRows: {len(df)}")


# ─────────────────────────────────────────────
# Runner
# ─────────────────────────────────────────────
def run_all(engine):
    for name, sql in SQL_QUERIES.items():
        try:
            df = engine.run(sql)
            print_result(name, df)
        except Exception as e:
            print(f"[ERROR] {name}: {e}")


# ─────────────────────────────────────────────
# Main execution
# ─────────────────────────────────────────────
def main():
    if not os.path.exists(DB_FILE):
        print("Database not found. Run load_to_db.py first.")
        return

    print("\n===================================")
    print(" Patent SQL Analytics Engine")
    print("===================================\n")

    conn = sqlite3.connect(DB_FILE)
    engine = QueryEngine(conn)

    run_all(engine)

    conn.close()

    print("\nDone → next step: generate_reports.py")


if __name__ == "__main__":
    main()