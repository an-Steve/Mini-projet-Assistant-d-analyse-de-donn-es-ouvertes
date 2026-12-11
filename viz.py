"""Outil de visualisation Plotly pour le catalogue d'exoplanètes (NASA Exoplanet Archive)."""

import os
import duckdb
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from langchain_core.tools import tool

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "exoplanets.csv")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
DEFAULT_HTML_PATH = os.path.join(ASSETS_DIR, "dashboard.html")

LABELS = {
    "fr": {
        "title": "Tableau de bord — Catalogue d'exoplanètes (NASA)",
        "all": "Toutes les méthodes",
        "sub1": "Découvertes par année",
        "sub2": "Répartition par méthode de détection",
        "sub3": "Rayon (R⊕) vs Période orbitale (jours, log)",
        "sub4": "Température d'équilibre (K) selon le rayon",
        "year": "Année de découverte",
        "count": "Nombre d'exoplanètes",
        "period": "Période orbitale (jours)",
        "radius": "Rayon (Rayons terrestres R⊕)",
        "temp": "Température d'équilibre (K)",
        "method": "Méthode",
    },
    "en": {
        "title": "Dashboard — NASA Exoplanet Catalog",
        "all": "All methods",
        "sub1": "Discoveries per year",
        "sub2": "Distribution by discovery method",
        "sub3": "Radius (R⊕) vs Orbital Period (days, log)",
        "sub4": "Equilibrium Temperature (K) by Planet Radius",
        "year": "Discovery Year",
        "count": "Number of Exoplanets",
        "period": "Orbital Period (days)",
        "radius": "Planet Radius (Earth Radii R⊕)",
        "temp": "Equilibrium Temperature (K)",
        "method": "Method",
    },
}


def _load_filtered_df(discoverymethod: str = "ALL") -> pd.DataFrame:
    """Charge les données nettoyées depuis DuckDB avec filtrage paramétré."""
    con = duckdb.connect(database=":memory:")
    try:
        if discoverymethod and discoverymethod.upper() != "ALL":
            query = """
                SELECT pl_name, hostname, discoverymethod, disc_year, disc_facility,
                       pl_orbper, pl_rade, pl_bmasse, pl_eqt, st_teff, sy_dist
                FROM read_csv_auto(?, header=true, ignore_errors=true)
                WHERE pl_name IS NOT NULL
                  AND LOWER(discoverymethod) = LOWER(?)
            """
            df = con.execute(query, [DATA_PATH, discoverymethod.strip()]).df()
        else:
            query = """
                SELECT pl_name, hostname, discoverymethod, disc_year, disc_facility,
                       pl_orbper, pl_rade, pl_bmasse, pl_eqt, st_teff, sy_dist
                FROM read_csv_auto(?, header=true, ignore_errors=true)
                WHERE pl_name IS NOT NULL
            """
            df = con.execute(query, [DATA_PATH]).df()
    finally:
        con.close()
    return df


def build_dashboard_figure(
    discoverymethod: str = "ALL",
    theme: str = "dark",
    lang: str = "fr",
) -> tuple[go.Figure, dict]:
    """Construit une figure Plotly à 4 graphiques et retourne (figure, statistiques)."""
    lang_key = "en" if str(lang).lower().startswith("en") else "fr"
    t = LABELS[lang_key]
    df = _load_filtered_df(discoverymethod)

    is_dark = str(theme).lower() != "light"
    template = "plotly_dark" if is_dark else "plotly_white"
    bg_color = "#0f172a" if is_dark else "#f8fafc"
    paper_color = "#131c31" if is_dark else "#ffffff"
    font_color = "#e2e8f0" if is_dark else "#0f172a"

    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=(t["sub1"], t["sub2"], t["sub3"], t["sub4"]),
        vertical_spacing=0.14,
        horizontal_spacing=0.10,
    )

    # 1. Découvertes par année
    yearly = (
        df.dropna(subset=["disc_year"])
        .groupby("disc_year")
        .size()
        .reset_index(name="count")
        .sort_values("disc_year")
    )
    fig.add_trace(
        go.Bar(
            x=yearly["disc_year"],
            y=yearly["count"],
            name=t["sub1"],
            marker_color="#38bdf8",
        ),
        row=1,
        col=1,
    )

    # 2. Répartition par méthode de détection (top 8)
    all_df = _load_filtered_df("ALL") if discoverymethod.upper() != "ALL" else df
    methods = (
        all_df["discoverymethod"]
        .dropna()
        .value_counts()
        .head(8)
        .reset_index()
    )
    methods.columns = ["discoverymethod", "count"]
    fig.add_trace(
        go.Bar(
            x=methods["count"],
            y=methods["discoverymethod"],
            orientation="h",
            name=t["sub2"],
            marker_color="#a78bfa",
        ),
        row=1,
        col=2,
    )

    # 3. Rayon vs Période orbitale (log-log)
    scatter_df = df.dropna(subset=["pl_orbper", "pl_rade"]).copy()
    scatter_df = scatter_df[(scatter_df["pl_orbper"] > 0) & (scatter_df["pl_rade"] > 0)]
    if len(scatter_df) > 2500:
        scatter_df = scatter_df.sample(2500, random_state=42)
    fig.add_trace(
        go.Scattergl(
            x=scatter_df["pl_orbper"],
            y=scatter_df["pl_rade"],
            mode="markers",
            text=scatter_df["pl_name"],
            name=t["sub3"],
            marker=dict(size=5, opacity=0.65, color="#34d399"),
        ),
        row=2,
        col=1,
    )

    # 4. Température d'équilibre vs Rayon
    temp_df = df.dropna(subset=["pl_rade", "pl_eqt"]).copy()
    temp_df = temp_df[(temp_df["pl_rade"] > 0) & (temp_df["pl_eqt"] > 0)]
    if len(temp_df) > 2500:
        temp_df = temp_df.sample(2500, random_state=42)
    fig.add_trace(
        go.Scattergl(
            x=temp_df["pl_rade"],
            y=temp_df["pl_eqt"],
            mode="markers",
            text=temp_df["pl_name"],
            name=t["sub4"],
            marker=dict(
                size=5,
                opacity=0.7,
                color=temp_df["pl_eqt"],
                colorscale="Plasma",
                showscale=False,
            ),
        ),
        row=2,
        col=2,
    )

    fig.update_xaxes(title_text=t["year"], row=1, col=1)
    fig.update_yaxes(title_text=t["count"], row=1, col=1)
    fig.update_xaxes(title_text=t["count"], row=1, col=2)
    fig.update_xaxes(title_text=t["period"], type="log", row=2, col=1)
    fig.update_yaxes(title_text=t["radius"], type="log", row=2, col=1)
    fig.update_xaxes(title_text=t["radius"], type="log", row=2, col=2)
    fig.update_yaxes(title_text=t["temp"], row=2, col=2)

    scope_label = t["all"] if not discoverymethod or discoverymethod.upper() == "ALL" else discoverymethod
    fig.update_layout(
        title=f"{t['title']} ({scope_label})",
        template=template,
        height=760,
        showlegend=False,
        paper_bgcolor=paper_color,
        plot_bgcolor=bg_color,
        font=dict(color=font_color),
        margin=dict(l=50, r=30, t=80, b=50),
    )

    stats = {
        "total_planets": int(len(df)),
        "unique_stars": int(df["hostname"].nunique()),
        "median_radius": round(float(df["pl_rade"].median()), 2) if df["pl_rade"].notna().any() else None,
        "median_temp": round(float(df["pl_eqt"].median()), 1) if df["pl_eqt"].notna().any() else None,
    }
    return fig, stats


@tool
def make_dashboard(
    discoverymethod: str = "ALL",
    theme: str = "dark",
    lang: str = "fr",
) -> str:
    """Génère un tableau de bord Plotly multi-graphiques sur les exoplanètes et l'enregistre en HTML dans assets/dashboard.html.

    Args:
        discoverymethod: Filtre optionnel sur la méthode de découverte (ex: 'Transit', 'Radial Velocity', ou 'ALL' pour tout inclure).
        theme: Thème visuel ('dark' ou 'light').
        lang: Langue des titres ('fr' ou 'en').

    Returns:
        Chaîne décrivant le chemin du fichier HTML généré et les statistiques clés.
    """
    try:
        os.makedirs(ASSETS_DIR, exist_ok=True)
        fig, stats = build_dashboard_figure(
            discoverymethod=discoverymethod,
            theme=theme,
            lang=lang,
        )
        fig.write_html(DEFAULT_HTML_PATH, include_plotlyjs="cdn")
        return (
            f"Dashboard enregistré dans {DEFAULT_HTML_PATH}. "
            f"Planètes analysées : {stats['total_planets']} | "
            f"Étoiles hôtes : {stats['unique_stars']} | "
            f"Rayon médian : {stats['median_radius']} R⊕ | "
            f"Température médiane : {stats['median_temp']} K."
        )
    except Exception as exc:
        return f"Erreur lors de la génération du dashboard : {exc}"
