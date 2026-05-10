"""
Patent Analytics Dashboard — Streamlit
Connects to patents.db and renders interactive analytics.
"""

import os
import sqlite3
import json
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ─────────────────────────────────────────────────────────────
# Page config  (must be first Streamlit call)
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Patent Intelligence",
    page_icon="⚗️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────
# Custom CSS — dark industrial theme
# ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

/* ── Root theme ── */
:root {
    --bg:       #0d0f14;
    --surface:  #141720;
    --border:   #232736;
    --accent:   #3b82f6;
    --accent2:  #60a5fa;
    --muted:    #6b7280;
    --text:     #e2e8f0;
    --text-dim: #94a3b8;
}

html, body, [data-testid="stAppViewContainer"] {
    background: var(--bg) !important;
    color: var(--text) !important;
    font-family: 'Syne', sans-serif;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] * { color: var(--text) !important; }

/* Main block */
[data-testid="block-container"] { padding-top: 1.5rem !important; }

/* Metric cards */
[data-testid="stMetric"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1rem 1.25rem !important;
}
[data-testid="stMetricLabel"] { color: var(--text-dim) !important; font-size: 0.75rem; letter-spacing: .08em; text-transform: uppercase; }
[data-testid="stMetricValue"] { color: var(--text) !important; font-weight: 800; font-size: 2rem; }
[data-testid="stMetricDelta"] { color: var(--accent2) !important; }

/* Dataframe */
[data-testid="stDataFrame"] { border-radius: 8px; overflow: hidden; }

/* Selectbox / slider */
[data-testid="stSelectbox"] label,
[data-testid="stSlider"] label { color: var(--text-dim) !important; font-size: .8rem; letter-spacing: .06em; text-transform: uppercase; }

/* Section headers */
.section-title {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.1rem;
    letter-spacing: .04em;
    color: var(--text);
    margin: 1.5rem 0 .75rem;
    padding-bottom: .4rem;
    border-bottom: 1px solid var(--border);
    text-transform: uppercase;
}

/* Hero header */
.hero {
    display: flex;
    align-items: baseline;
    gap: .75rem;
    margin-bottom: 1.75rem;
}
.hero-title {
    font-family: 'Syne', sans-serif;
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -.01em;
    color: var(--text);
}
.hero-sub {
    font-family: 'JetBrains Mono', monospace;
    font-size: .75rem;
    color: var(--accent2);
    background: rgba(59,130,246,.12);
    border: 1px solid rgba(59,130,246,.25);
    border-radius: 4px;
    padding: 2px 8px;
}

/* Tab strip */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    background: var(--surface);
    border-radius: 8px;
    padding: 4px;
    gap: 4px;
    border: 1px solid var(--border);
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    border-radius: 6px !important;
    font-family: 'Syne', sans-serif !important;
    font-size: .82rem !important;
    font-weight: 600 !important;
    letter-spacing: .05em !important;
    text-transform: uppercase !important;
    color: var(--muted) !important;
    background: transparent !important;
    border: none !important;
}
[data-testid="stTabs"] [aria-selected="true"] {
    background: var(--accent) !important;
    color: #fff !important;
}

/* Plotly containers */
.js-plotly-plot { border-radius: 10px; }

/* Scrollbar */
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: var(--surface); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 4px; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# Plotly theme helper
# ─────────────────────────────────────────────────────────────
PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Syne, sans-serif", color="#e2e8f0", size=12),
    title_font=dict(family="Syne, sans-serif", size=14, color="#e2e8f0"),
    margin=dict(l=10, r=10, t=40, b=10),
    xaxis=dict(gridcolor="#232736", linecolor="#232736", tickcolor="#6b7280"),
    yaxis=dict(gridcolor="#232736", linecolor="#232736", tickcolor="#6b7280"),
    colorway=["#3b82f6", "#60a5fa", "#93c5fd", "#bfdbfe", "#1d4ed8", "#2563eb"],
    hoverlabel=dict(bgcolor="#141720", bordercolor="#232736", font_family="JetBrains Mono"),
)

def apply_theme(fig):
    fig.update_layout(**PLOTLY_LAYOUT)
    return fig


# ─────────────────────────────────────────────────────────────
# Database connection (cached)
# ─────────────────────────────────────────────────────────────
@st.cache_resource
def get_connection(db_path):
    return sqlite3.connect(db_path, check_same_thread=False)


@st.cache_data(ttl=300)
def query(_conn, sql, params=()):
    return pd.read_sql_query(sql, _conn, params=params)


# ─────────────────────────────────────────────────────────────
# Sidebar — DB picker
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚗️ Patent Intelligence")
    st.markdown("---")

    # Resolve patents.db — works whether dashboard.py is in the project
    # root itself or one level deep inside a subfolder (scripts/, src/, etc.)
    _here = os.path.abspath(os.path.dirname(__file__))
    _candidate_same  = os.path.join(_here, "patents.db")          # root/dashboard.py
    _candidate_up    = os.path.join(_here, "..", "patents.db")    # root/scripts/dashboard.py
    if os.path.exists(_candidate_same):
        default_db = _candidate_same
    elif os.path.exists(_candidate_up):
        default_db = os.path.abspath(_candidate_up)
    else:
        default_db = _candidate_up  # best guess, user can correct in sidebar

    db_path = st.text_input("Database path", value=default_db)

    st.markdown("---")
    st.markdown("**Filters**")
    top_n = st.slider("Top N results", 5, 50, 15)
    year_range = st.slider("Year range", 1980, 2025, (1990, 2025))

    st.markdown("---")
    st.markdown(
        "<span style='font-size:.72rem;color:#6b7280;font-family:JetBrains Mono'>PatentsView · SQLite</span>",
        unsafe_allow_html=True
    )

# ─────────────────────────────────────────────────────────────
# DB connection guard
# ─────────────────────────────────────────────────────────────
if not os.path.exists(db_path):
    st.error(f"Database not found at: `{db_path}`\n\nRun `database_loader.py` first to build `patents.db`.")
    st.stop()

conn = get_connection(db_path)

# ─────────────────────────────────────────────────────────────
# Hero header
# ─────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <span class="hero-title">Patent Intelligence</span>
  <span class="hero-sub">ANALYTICS DASHBOARD</span>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# KPI metrics row
# ─────────────────────────────────────────────────────────────
try:
    n_patents   = conn.execute("SELECT COUNT(*) FROM patents").fetchone()[0]
    n_inventors = conn.execute("SELECT COUNT(DISTINCT inventor_id) FROM inventors").fetchone()[0]
    n_companies = conn.execute("SELECT COUNT(DISTINCT company_id) FROM companies").fetchone()[0]
    n_rels      = conn.execute("SELECT COUNT(*) FROM relationships").fetchone()[0]
except Exception as e:
    st.error(f"Could not read database tables: {e}")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Patents",    f"{n_patents:,}")
c2.metric("Unique Inventors", f"{n_inventors:,}")
c3.metric("Companies",        f"{n_companies:,}")
c4.metric("Relationships",    f"{n_rels:,}")

st.markdown("<br>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# Tabs
# ─────────────────────────────────────────────────────────────
tab_trend, tab_inv, tab_comp, tab_geo, tab_explore = st.tabs([
    "📈 Trends", "🧑‍🔬 Inventors", "🏢 Companies", "🌍 Geography", "🔍 Explorer"
])

# ══════════════════════════════════════════════════════════════
# TAB 1 — YEARLY TRENDS
# ══════════════════════════════════════════════════════════════
with tab_trend:
    st.markdown('<div class="section-title">Patent Filing Trends</div>', unsafe_allow_html=True)

    yearly = query(conn, """
        SELECT year, COUNT(*) AS patents
        FROM patents
        WHERE year BETWEEN ? AND ?
        GROUP BY year ORDER BY year
    """, params=(year_range[0], year_range[1]))

    if yearly.empty:
        st.info("No patent data in selected year range.")
    else:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=yearly["year"], y=yearly["patents"],
            mode="lines",
            line=dict(color="#3b82f6", width=2.5),
            fill="tozeroy",
            fillcolor="rgba(59,130,246,0.08)",
            name="Patents",
            hovertemplate="<b>%{x}</b><br>%{y:,} patents<extra></extra>",
        ))
        apply_theme(fig)
        fig.update_layout(
            title="Annual Patent Filings",
            xaxis_title="Year",
            yaxis_title="Patents",
            height=380,
        )
        st.plotly_chart(fig, use_container_width=True)

        # YoY growth
        if len(yearly) > 1:
            yearly["pct_change"] = yearly["patents"].pct_change() * 100
            fig2 = go.Figure(go.Bar(
                x=yearly["year"],
                y=yearly["pct_change"],
                marker_color=yearly["pct_change"].apply(
                    lambda v: "#3b82f6" if v >= 0 else "#ef4444"
                ),
                hovertemplate="<b>%{x}</b><br>%{y:.1f}% YoY<extra></extra>",
            ))
            apply_theme(fig2)
            fig2.update_layout(
                title="Year-over-Year Growth (%)",
                xaxis_title="Year",
                yaxis_title="Growth %",
                height=280,
                showlegend=False,
            )
            st.plotly_chart(fig2, use_container_width=True)

        # decade roll-up
        st.markdown('<div class="section-title">By Decade</div>', unsafe_allow_html=True)
        decade_df = yearly.copy()
        decade_df["decade"] = (decade_df["year"] // 10 * 10).astype(str) + "s"
        decade_agg = decade_df.groupby("decade", as_index=False)["patents"].sum()

        fig3 = px.bar(decade_agg, x="decade", y="patents",
                      color_discrete_sequence=["#3b82f6"])
        apply_theme(fig3)
        fig3.update_layout(title="Patents by Decade", xaxis_title="Decade",
                           yaxis_title="Patents", height=300)
        st.plotly_chart(fig3, use_container_width=True)


# ══════════════════════════════════════════════════════════════
# TAB 2 — INVENTORS
# ══════════════════════════════════════════════════════════════
with tab_inv:
    st.markdown('<div class="section-title">Top Inventors</div>', unsafe_allow_html=True)

    inv_df = query(conn, f"""
        SELECT i.name, i.country, COUNT(r.patent_id) AS patents
        FROM relationships r
        JOIN inventors i ON i.inventor_id = r.inventor_id
        GROUP BY r.inventor_id
        ORDER BY patents DESC
        LIMIT {top_n}
    """)

    if inv_df.empty:
        st.info("No inventor data found.")
    else:
        col_a, col_b = st.columns([3, 2])

        with col_a:
            df_plot = inv_df.head(top_n).iloc[::-1]
            fig = go.Figure(go.Bar(
                x=df_plot["patents"],
                y=df_plot["name"],
                orientation="h",
                marker=dict(
                    color=df_plot["patents"],
                    colorscale=[[0, "#1e3a8a"], [1, "#60a5fa"]],
                    showscale=False,
                ),
                hovertemplate="<b>%{y}</b><br>%{x:,} patents<extra></extra>",
            ))
            apply_theme(fig)
            fig.update_layout(
                title=f"Top {top_n} Inventors by Patent Count",
                xaxis_title="Patents",
                height=max(350, top_n * 28),
                yaxis=dict(tickfont=dict(size=11)),
            )
            st.plotly_chart(fig, use_container_width=True)

        with col_b:
            st.markdown('<div class="section-title">Country Breakdown</div>', unsafe_allow_html=True)
            country_inv = (
                inv_df.dropna(subset=["country"])
                      .groupby("country", as_index=False)["patents"]
                      .sum()
                      .sort_values("patents", ascending=False)
                      .head(10)
            )
            if not country_inv.empty:
                fig2 = px.pie(
                    country_inv, names="country", values="patents",
                    hole=0.55,
                    color_discrete_sequence=px.colors.sequential.Blues_r,
                )
                apply_theme(fig2)
                fig2.update_layout(height=350, showlegend=True,
                                   legend=dict(font=dict(size=10)))
                fig2.update_traces(textposition="inside", textinfo="percent+label")
                st.plotly_chart(fig2, use_container_width=True)

        st.markdown('<div class="section-title">Prolific Inventors (>5 patents)</div>', unsafe_allow_html=True)
        prolific = query(conn, """
            WITH counts AS (
                SELECT inventor_id, COUNT(*) AS total
                FROM relationships GROUP BY inventor_id
            )
            SELECT i.name, i.country, c.total AS patents
            FROM counts c
            JOIN inventors i ON i.inventor_id = c.inventor_id
            WHERE c.total > 5
            ORDER BY c.total DESC
            LIMIT 50
        """)
        st.dataframe(
            prolific.style.background_gradient(subset=["patents"], cmap="Blues"),
            use_container_width=True, hide_index=True
        )


# ══════════════════════════════════════════════════════════════
# TAB 3 — COMPANIES
# ══════════════════════════════════════════════════════════════
with tab_comp:
    st.markdown('<div class="section-title">Top Companies / Assignees</div>', unsafe_allow_html=True)

    comp_df = query(conn, f"""
        SELECT c.name, COUNT(r.patent_id) AS patents
        FROM relationships r
        JOIN companies c ON c.company_id = r.company_id
        WHERE c.name IS NOT NULL AND c.name != ''
        GROUP BY r.company_id
        ORDER BY patents DESC
        LIMIT {top_n}
    """)

    if comp_df.empty:
        st.info("No company data found.")
    else:
        df_plot = comp_df.iloc[::-1]
        fig = go.Figure(go.Bar(
            x=df_plot["patents"],
            y=df_plot["name"],
            orientation="h",
            marker=dict(
                color=df_plot["patents"],
                colorscale=[[0, "#172554"], [1, "#3b82f6"]],
                showscale=True,
                colorbar=dict(thickness=8, len=0.6, title="Patents"),
            ),
            hovertemplate="<b>%{y}</b><br>%{x:,} patents<extra></extra>",
        ))
        apply_theme(fig)
        fig.update_layout(
            title=f"Top {top_n} Companies by Patent Count",
            xaxis_title="Patents",
            height=max(380, top_n * 30),
        )
        st.plotly_chart(fig, use_container_width=True)

        # Concentration analysis
        st.markdown('<div class="section-title">Market Concentration</div>', unsafe_allow_html=True)
        total_comp_patents = query(conn, """
            SELECT COUNT(r.patent_id) AS total
            FROM relationships r
            JOIN companies c ON c.company_id = r.company_id
            WHERE c.name IS NOT NULL AND c.name != ''
        """)["total"].iloc[0]

        top5_share = comp_df.head(5)["patents"].sum() / total_comp_patents * 100
        top10_share = comp_df.head(10)["patents"].sum() / total_comp_patents * 100

        mc1, mc2 = st.columns(2)
        mc1.metric("Top 5 Share", f"{top5_share:.1f}%", help="% of patents held by top 5 companies")
        mc2.metric("Top 10 Share", f"{top10_share:.1f}%", help="% of patents held by top 10 companies")

        st.dataframe(comp_df, use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════
# TAB 4 — GEOGRAPHY
# ══════════════════════════════════════════════════════════════
with tab_geo:
    st.markdown('<div class="section-title">Inventor Geography</div>', unsafe_allow_html=True)

    geo_df = query(conn, f"""
        SELECT country, COUNT(DISTINCT inventor_id) AS inventors
        FROM inventors
        WHERE country IS NOT NULL AND country != ''
        GROUP BY country
        ORDER BY inventors DESC
        LIMIT {top_n}
    """)

    if geo_df.empty:
        st.info("No geographic data found.")
    else:
        # Choropleth
        fig_map = px.choropleth(
            geo_df,
            locations="country",
            locationmode="ISO-3 alpha",
            color="inventors",
            color_continuous_scale="Blues",
            labels={"inventors": "Inventors"},
            title="Inventor Distribution by Country",
        )
        fig_map.update_layout(
            **{k: v for k, v in PLOTLY_LAYOUT.items() if k not in ("xaxis", "yaxis")},
            height=420,
            geo=dict(
                bgcolor="rgba(0,0,0,0)",
                lakecolor="rgba(0,0,0,0)",
                landcolor="#1a1f2e",
                showframe=False,
                coastlinecolor="#232736",
                countrycolor="#2d3348",
            ),
            coloraxis_colorbar=dict(thickness=10, len=0.5),
        )
        st.plotly_chart(fig_map, use_container_width=True)

        # Bar
        df_bar = geo_df.head(20).iloc[::-1]
        fig2 = go.Figure(go.Bar(
            x=df_bar["inventors"],
            y=df_bar["country"],
            orientation="h",
            marker=dict(color="#3b82f6"),
            hovertemplate="<b>%{y}</b><br>%{x:,} inventors<extra></extra>",
        ))
        apply_theme(fig2)
        fig2.update_layout(
            title="Top Countries by Inventor Count",
            xaxis_title="Inventors",
            height=max(320, min(20, top_n) * 26),
        )
        st.plotly_chart(fig2, use_container_width=True)

        st.dataframe(geo_df, use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════
# TAB 5 — EXPLORER
# ══════════════════════════════════════════════════════════════
with tab_explore:
    st.markdown('<div class="section-title">Patent Explorer</div>', unsafe_allow_html=True)

    ex_col1, ex_col2 = st.columns([2, 1])

    with ex_col1:
        search_term = st.text_input("Search patent titles", placeholder="e.g. machine learning, battery...")

    with ex_col2:
        year_filter = st.selectbox("Filter by year", ["All"] + list(range(year_range[1], year_range[0] - 1, -1)))

    base_sql = """
        SELECT p.patent_id, p.title, p.year, p.date,
               i.name AS inventor, i.country,
               COALESCE(c.name, '—') AS company
        FROM patents p
        JOIN relationships r ON p.patent_id = r.patent_id
        JOIN inventors i ON r.inventor_id = i.inventor_id
        LEFT JOIN companies c ON r.company_id = c.company_id
        WHERE 1=1
    """
    params = []

    if search_term:
        base_sql += " AND LOWER(p.title) LIKE ?"
        params.append(f"%{search_term.lower()}%")

    if year_filter != "All":
        base_sql += " AND p.year = ?"
        params.append(int(year_filter))

    base_sql += " LIMIT 500"

    explore_df = query(conn, base_sql, params=tuple(params))

    st.caption(f"{len(explore_df):,} results shown (max 500)")

    st.dataframe(
        explore_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "patent_id": st.column_config.TextColumn("Patent ID", width="small"),
            "title": st.column_config.TextColumn("Title", width="large"),
            "year": st.column_config.NumberColumn("Year", format="%d", width="small"),
            "date": st.column_config.TextColumn("Date", width="small"),
            "inventor": st.column_config.TextColumn("Inventor"),
            "country": st.column_config.TextColumn("Country", width="small"),
            "company": st.column_config.TextColumn("Company"),
        }
    )

    # Raw SQL runner
    st.markdown('<div class="section-title">Custom SQL Query</div>', unsafe_allow_html=True)
    custom_sql = st.text_area(
        "Run a custom query against patents.db",
        height=120,
        placeholder="SELECT * FROM patents LIMIT 10",
    )

    if st.button("▶ Run Query", type="primary"):
        if custom_sql.strip():
            try:
                result = query(conn, custom_sql)
                st.success(f"{len(result):,} rows returned")
                st.dataframe(result, use_container_width=True, hide_index=True)
            except Exception as e:
                st.error(f"Query error: {e}")
        else:
            st.warning("Enter a SQL query above.")
