"""Serveur MCP (FastMCP) exposant le catalogue NASA Exoplanet Archive via DuckDB."""

import os
import duckdb
from mcp.server.fastmcp import FastMCP

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "exoplanets.csv")

mcp = FastMCP("exoplanets-catalog")

ALLOWED_METRICS = {
    "pl_rade": ("Rayon (R⊕)", "pl_rade"),
    "pl_bmasse": ("Masse (M⊕)", "pl_bmasse"),
    "pl_eqt": ("Température d'équilibre (K)", "pl_eqt"),
    "pl_orbper": ("Période orbitale (jours)", "pl_orbper"),
    "sy_dist": ("Distance (pc)", "sy_dist"),
    "st_teff": ("Température étoile (K)", "st_teff"),
}


def _get_connection() -> duckdb.DuckDBPyConnection:
    """Ouvre une connexion DuckDB en mémoire."""
    return duckdb.connect(database=":memory:")


def _format_rows(headers: list[str], rows: list[tuple]) -> str:
    """Formate des résultats SQL en tableau texte lisible."""
    if not rows:
        return "Aucun résultat trouvé pour ces critères."
    lines = [" | ".join(headers), "-" * (len(" | ".join(headers)) + 4)]
    for row in rows:
        formatted = []
        for val in row:
            if isinstance(val, float):
                formatted.append(f"{val:.2f}")
            elif val is None:
                formatted.append("N/A")
            else:
                formatted.append(str(val))
        lines.append(" | ".join(formatted))
    return "\n".join(lines)


@mcp.tool()
def describe_catalog() -> str:
    """Retourne un résumé global du catalogue d'exoplanètes (nombre de planètes, étoiles, années couvertes, méthodes)."""
    if not os.path.exists(DATA_PATH):
        return f"Erreur : fichier de données introuvable ({DATA_PATH})."
    con = _get_connection()
    try:
        summary = con.execute(
            """
            SELECT
                COUNT(*) AS total_planets,
                COUNT(DISTINCT hostname) AS total_stars,
                MIN(disc_year) AS min_year,
                MAX(disc_year) AS max_year,
                COUNT(DISTINCT discoverymethod) AS nb_methods
            FROM read_csv_auto(?, header=true, ignore_errors=true)
            WHERE pl_name IS NOT NULL
            """,
            [DATA_PATH],
        ).fetchone()
        methods = con.execute(
            """
            SELECT discoverymethod, COUNT(*) AS n
            FROM read_csv_auto(?, header=true, ignore_errors=true)
            WHERE discoverymethod IS NOT NULL
            GROUP BY discoverymethod
            ORDER BY n DESC
            LIMIT 5
            """,
            [DATA_PATH],
        ).fetchall()
        top_m = ", ".join(f"{m} ({n})" for m, n in methods)
        return (
            f"Catalogue NASA Exoplanet Archive :\n"
            f"- Exoplanètes confirmées : {summary[0]}\n"
            f"- Étoiles hôtes distinctes : {summary[1]}\n"
            f"- Période couverte : {summary[2]} à {summary[3]}\n"
            f"- Nombre de méthodes de détection : {summary[4]}\n"
            f"- Top 5 méthodes : {top_m}"
        )
    except Exception as exc:
        return f"Erreur lors de la description du catalogue : {exc}"
    finally:
        con.close()


@mcp.tool()
def count_by_method(min_year: int = 1990) -> str:
    """Compte le nombre d'exoplanètes découvertes par méthode de détection depuis une année donnée.

    Args:
        min_year: Année minimale de découverte (ex: 1995, 2010, 2020).
    """
    if not os.path.exists(DATA_PATH):
        return f"Erreur : fichier de données introuvable ({DATA_PATH})."
    con = _get_connection()
    try:
        rows = con.execute(
            """
            SELECT discoverymethod, COUNT(*) AS nb_planetes,
                   MIN(disc_year) AS premiere_annee,
                   MAX(disc_year) AS derniere_annee
            FROM read_csv_auto(?, header=true, ignore_errors=true)
            WHERE disc_year >= ? AND discoverymethod IS NOT NULL
            GROUP BY discoverymethod
            ORDER BY nb_planetes DESC
            """,
            [DATA_PATH, int(min_year)],
        ).fetchall()
        return f"Découvertes par méthode depuis {min_year} :\n" + _format_rows(
            ["Méthode", "Nombre", "Première année", "Dernière année"], rows
        )
    except Exception as exc:
        return f"Erreur lors du comptage par méthode : {exc}"
    finally:
        con.close()


@mcp.tool()
def top_planets(
    metric: str = "pl_rade",
    order: str = "DESC",
    limit: int = 10,
    discoverymethod: str = "ALL",
) -> str:
    """Classe les exoplanètes selon une métrique physique (rayon, masse, température, période, distance).

    Args:
        metric: Colonne numérique parmi 'pl_rade', 'pl_bmasse', 'pl_eqt', 'pl_orbper', 'sy_dist', 'st_teff'.
        order: 'DESC' pour les plus grandes valeurs, 'ASC' pour les plus petites.
        limit: Nombre maximum de résultats (entre 1 et 25).
        discoverymethod: Filtrer par méthode (ex: 'Transit', 'Radial Velocity') ou 'ALL'.
    """
    if not os.path.exists(DATA_PATH):
        return f"Erreur : fichier de données introuvable ({DATA_PATH})."
    if metric not in ALLOWED_METRICS:
        valid = ", ".join(ALLOWED_METRICS.keys())
        return f"Métrique invalide '{metric}'. Valeurs autorisées : {valid}."

    safe_order = "ASC" if str(order).upper() == "ASC" else "DESC"
    safe_limit = max(1, min(int(limit), 25))
    label, col = ALLOWED_METRICS[metric]

    con = _get_connection()
    try:
        if discoverymethod and discoverymethod.upper() != "ALL":
            query = f"""
                SELECT pl_name, hostname, discoverymethod, disc_year, {col}
                FROM read_csv_auto(?, header=true, ignore_errors=true)
                WHERE {col} IS NOT NULL AND LOWER(discoverymethod) = LOWER(?)
                ORDER BY {col} {safe_order}
                LIMIT ?
            """
            rows = con.execute(query, [DATA_PATH, discoverymethod.strip(), safe_limit]).fetchall()
        else:
            query = f"""
                SELECT pl_name, hostname, discoverymethod, disc_year, {col}
                FROM read_csv_auto(?, header=true, ignore_errors=true)
                WHERE {col} IS NOT NULL
                ORDER BY {col} {safe_order}
                LIMIT ?
            """
            rows = con.execute(query, [DATA_PATH, safe_limit]).fetchall()

        return f"Top {safe_limit} ({safe_order}) selon {label} :\n" + _format_rows(
            ["Planète", "Étoile", "Méthode", "Année", label], rows
        )
    except Exception as exc:
        return f"Erreur lors du classement des planètes : {exc}"
    finally:
        con.close()


@mcp.tool()
def search_exoplanets(
    planet_or_star: str = "",
    discoverymethod: str = "ALL",
    max_distance_pc: float = 100000.0,
    limit: int = 10,
) -> str:
    """Recherche des exoplanètes par nom de planète ou d'étoile, méthode et distance maximale.

    Args:
        planet_or_star: Texte recherché dans le nom de la planète ou de l'étoile (ex: 'TRAPPIST', 'Kepler-186').
        discoverymethod: Méthode de détection ou 'ALL'.
        max_distance_pc: Distance maximale en parsecs (ex: 50.0).
        limit: Nombre maximum de résultats (entre 1 et 25).
    """
    if not os.path.exists(DATA_PATH):
        return f"Erreur : fichier de données introuvable ({DATA_PATH})."
    safe_limit = max(1, min(int(limit), 25))
    pattern = f"%{planet_or_star.strip()}%"

    con = _get_connection()
    try:
        if discoverymethod and discoverymethod.upper() != "ALL":
            rows = con.execute(
                """
                SELECT pl_name, hostname, discoverymethod, disc_year, pl_rade, pl_eqt, sy_dist
                FROM read_csv_auto(?, header=true, ignore_errors=true)
                WHERE (pl_name ILIKE ? OR hostname ILIKE ?)
                  AND LOWER(discoverymethod) = LOWER(?)
                  AND (sy_dist IS NULL OR sy_dist <= ?)
                ORDER BY sy_dist ASC NULLS LAST
                LIMIT ?
                """,
                [DATA_PATH, pattern, pattern, discoverymethod.strip(), float(max_distance_pc), safe_limit],
            ).fetchall()
        else:
            rows = con.execute(
                """
                SELECT pl_name, hostname, discoverymethod, disc_year, pl_rade, pl_eqt, sy_dist
                FROM read_csv_auto(?, header=true, ignore_errors=true)
                WHERE (pl_name ILIKE ? OR hostname ILIKE ?)
                  AND (sy_dist IS NULL OR sy_dist <= ?)
                ORDER BY sy_dist ASC NULLS LAST
                LIMIT ?
                """,
                [DATA_PATH, pattern, pattern, float(max_distance_pc), safe_limit],
            ).fetchall()

        return "Résultats de recherche :\n" + _format_rows(
            ["Planète", "Étoile", "Méthode", "Année", "Rayon (R⊕)", "Temp (K)", "Dist (pc)"],
            rows,
        )
    except Exception as exc:
        return f"Erreur lors de la recherche d'exoplanètes : {exc}"
    finally:
        con.close()


@mcp.tool()
def habitable_candidates(
    min_temp_k: float = 180.0,
    max_temp_k: float = 320.0,
    max_radius_rearth: float = 2.5,
    limit: int = 15,
) -> str:
    """Identifie des exoplanètes potentiellement tempérées et rocheuses selon leur température d'équilibre et leur rayon.

    Args:
        min_temp_k: Température d'équilibre minimale en Kelvin (défaut: 180 K).
        max_temp_k: Température d'équilibre maximale en Kelvin (défaut: 320 K).
        max_radius_rearth: Rayon maximal en rayons terrestres (défaut: 2.5 R⊕).
        limit: Nombre maximum de résultats (entre 1 et 25).
    """
    if not os.path.exists(DATA_PATH):
        return f"Erreur : fichier de données introuvable ({DATA_PATH})."
    safe_limit = max(1, min(int(limit), 25))
    con = _get_connection()
    try:
        rows = con.execute(
            """
            SELECT pl_name, hostname, disc_year, pl_rade, pl_eqt, pl_orbper, sy_dist
            FROM read_csv_auto(?, header=true, ignore_errors=true)
            WHERE pl_eqt BETWEEN ? AND ?
              AND pl_rade <= ?
              AND pl_rade > 0
            ORDER BY ABS(pl_eqt - 255.0) ASC
            LIMIT ?
            """,
            [DATA_PATH, float(min_temp_k), float(max_temp_k), float(max_radius_rearth), safe_limit],
        ).fetchall()
        return (
            f"Candidates tempérées (T ∈ [{min_temp_k}, {max_temp_k}] K, R ≤ {max_radius_rearth} R⊕) :\n"
            + _format_rows(
                ["Planète", "Étoile", "Année", "Rayon (R⊕)", "Temp (K)", "Période (j)", "Dist (pc)"],
                rows,
            )
        )
    except Exception as exc:
        return f"Erreur lors de la recherche de candidates tempérées : {exc}"
    finally:
        con.close()


if __name__ == "__main__":
    mcp.run()
