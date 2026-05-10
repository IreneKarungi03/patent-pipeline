"""
Step 5 — report_generation.py (refactored)

Reads patents.db and generates:
- Console summary report
- CSV exports
- JSON report
- Optional charts (matplotlib)
"""

import os
import json
import sqlite3
import pandas as pd

# ─────────────────────────────────────────────
# Optional plotting dependency
# ─────────────────────────────────────────────
try:
    import matplotlib.pyplot as plt
    import matplotlib.ticker as mticker
    HAS_PLOTS = True
except ImportError:
    HAS_PLOTS = False
    print("[!] matplotlib missing → charts disabled")


# ─────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DB_FILE = os.path.join(ROOT, "patents.db")
OUT_DIR = os.path.join(ROOT, "reports")


# ─────────────────────────────────────────────
# SQL Layer
# ─────────────────────────────────────────────
class PatentQueries:
    def __init__(self, conn):
        self.conn = conn

    def scalar(self, q):
        return self.conn.execute(q).fetchone()[0]

    def df(self, q):
        return pd.read_sql_query(q, self.conn)

    def totals(self):
        return {
            "patents": self.scalar("SELECT COUNT(*) FROM patents"),
            "inventors": self.scalar("SELECT COUNT(DISTINCT inventor_id) FROM inventors"),
            "companies": self.scalar("SELECT COUNT(DISTINCT company_id) FROM companies"),
        }

    def top_inventors(self, n=20):
        return self.df(f"""
            SELECT i.name AS name,
                   i.country,
                   COUNT(r.patent_id) AS patents
            FROM relationships r
            JOIN inventors i ON i.inventor_id = r.inventor_id
            GROUP BY r.inventor_id
            ORDER BY patents DESC
            LIMIT {n}
        """)

    def top_companies(self, n=20):
        return self.df(f"""
            SELECT c.name AS name,
                   COUNT(r.patent_id) AS patents
            FROM relationships r
            JOIN companies c ON c.company_id = r.company_id
            WHERE c.name IS NOT NULL AND c.name != ''
            GROUP BY r.company_id
            ORDER BY patents DESC
            LIMIT {n}
        """)

    def country_stats(self, n=30):
        return self.df(f"""
            SELECT country,
                   COUNT(DISTINCT inventor_id) AS inventors
            FROM inventors
            WHERE country IS NOT NULL AND country != ''
            GROUP BY country
            ORDER BY inventors DESC
            LIMIT {n}
        """)

    def yearly_trends(self):
        return self.df("""
            SELECT year, COUNT(*) AS patents
            FROM patents
            WHERE year BETWEEN 1980 AND 2025
            GROUP BY year
            ORDER BY year
        """)


# ─────────────────────────────────────────────
# Console Output
# ─────────────────────────────────────────────
def show_summary(stats, inv, comp, country):
    print("\n" + "=" * 55)
    print("        PATENT INSIGHTS DASHBOARD")
    print("=" * 55)

    print(f"Patents     : {stats['patents']:,}")
    print(f"Inventors   : {stats['inventors']:,}")
    print(f"Companies   : {stats['companies']:,}")

    print("\nTop Inventors")
    for i, r in enumerate(inv.head(10).itertuples(), 1):
        tag = f"({r.country})" if pd.notna(r.country) else ""
        print(f"{i:2}. {r.name:<30} {tag:<6} {r.patents}")

    print("\nTop Companies")
    for i, r in enumerate(comp.head(10).itertuples(), 1):
        print(f"{i:2}. {r.name:<40} {r.patents}")

    print("\nTop Countries")
    for i, r in enumerate(country.head(10).itertuples(), 1):
        print(f"{i:2}. {r.country:<12} {r.inventors}")


# ─────────────────────────────────────────────
# File Exporters
# ─────────────────────────────────────────────
def export_csv(inv, comp, country):
    inv.to_csv(os.path.join(OUT_DIR, "top_inventors.csv"), index=False)
    comp.to_csv(os.path.join(OUT_DIR, "top_companies.csv"), index=False)
    country.to_csv(os.path.join(OUT_DIR, "country_trends.csv"), index=False)

    print("CSV exports completed")


def export_json(stats, inv, comp, country):
    payload = {
        "totals": stats,
        "top_inventors": inv.to_dict("records")[:20],
        "top_companies": comp.to_dict("records")[:20],
        "top_countries": country.to_dict("records")[:20],
    }

    with open(os.path.join(OUT_DIR, "report.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print("JSON report created")


# ─────────────────────────────────────────────
# Charts
# ─────────────────────────────────────────────
def create_charts(inv, comp, country, yearly):
    if not HAS_PLOTS:
        return

    def save(name):
        plt.tight_layout()
        plt.savefig(os.path.join(OUT_DIR, name), dpi=120)
        plt.close()

    # Inventors
    d = inv.head(10).iloc[::-1]
    plt.figure(figsize=(10, 6))
    plt.barh(d["name"], d["patents"], color="#2563eb")
    save("chart_inventors.png")

    # Companies
    d = comp.head(10).iloc[::-1]
    plt.figure(figsize=(10, 6))
    plt.barh(d["name"], d["patents"], color="#1d4ed8")
    save("chart_companies.png")

    # Trends
    if not yearly.empty:
        plt.figure(figsize=(12, 5))
        plt.plot(yearly["year"], yearly["patents"], color="#1e40af")
        save("chart_trends.png")

    # Countries
    d = country.head(15)
    plt.figure(figsize=(12, 5))
    plt.bar(d["country"], d["inventors"], color="#1e3a8a")
    plt.xticks(rotation=30)
    save("chart_countries.png")

    print("Charts generated")


# ─────────────────────────────────────────────
# Main pipeline
# ─────────────────────────────────────────────
def run():
    if not os.path.exists(DB_FILE):
        print("Database missing. Run load_to_db.py first.")
        return

    os.makedirs(OUT_DIR, exist_ok=True)

    conn = sqlite3.connect(DB_FILE)
    q = PatentQueries(conn)

    stats = q.totals()
    inv = q.top_inventors()
    comp = q.top_companies()
    country = q.country_stats()
    yearly = q.yearly_trends()

    conn.close()

    show_summary(stats, inv, comp, country)

    print("\nExporting reports...")
    export_csv(inv, comp, country)
    export_json(stats, inv, comp, country)
    create_charts(inv, comp, country, yearly)

    print("Done → reports folder")


if __name__ == "__main__":
    run()