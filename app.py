"""Interface Streamlit pour l'Assistant d'Analyse Astronomique (NASA Exoplanet Archive)."""

import asyncio
import json
import os
import urllib.request
import urllib.error

import duckdb
import pandas as pd
import streamlit as st

from agent import run_agent, OLLAMA_MODEL
from viz import build_dashboard_figure, make_dashboard, DATA_PATH, DEFAULT_HTML_PATH

st.set_page_config(
    page_title="AstroViz MCP — Exoplanets AI",
    page_icon="🪐",
    layout="wide",
    initial_sidebar_state="expanded",
)

I18N = {
    "fr": {
        "title": "🪐 AstroViz — Assistant d'Analyse d'Exoplanètes",
        "subtitle": "Explorez le catalogue NASA Exoplanet Archive via MCP, DuckDB, LangGraph & Plotly.",
        "sidebar_settings": "⚙️ Paramètres",
        "theme_label": "Thème visuel",
        "theme_dark": "🌙 Mode Sombre",
        "theme_light": "☀️ Mode Clair",
        "lang_label": "Langue / Language",
        "ollama_status": "Statut Ollama",
        "ollama_ok": "Connecté ({model})",
        "ollama_err": "Indisponible — lancez `ollama serve` et `ollama pull llama3.2`",
        "reset_chat": "🗑️ Réinitialiser la conversation",
        "kpi_planets": "Exoplanètes confirmées",
        "kpi_stars": "Étoiles hôtes",
        "kpi_radius": "Rayon médian (R⊕)",
        "kpi_temp": "Temp. médiane (K)",
        "tab_chat": "💬 Assistant IA (ReAct + MCP)",
        "tab_dash": "📊 Dashboard Plotly",
        "tab_data": "🔭 Explorateur de données",
        "suggestions_title": "Questions suggérées :",
        "suggestions": [
            "Combien d'exoplanètes ont été découvertes par méthode depuis 2010 ?",
            "Quelles sont les 5 exoplanètes tempérées (180-320 K) les plus proches de la Terre ?",
            "Compare ces résultats avec le top 5 des plus grandes planètes détectées par Transit.",
            "Génère un dashboard Plotly pour la méthode Transit.",
        ],
        "chat_placeholder": "Posez une question sur les exoplanètes (ex: Quelles planètes autour de TRAPPIST-1 ?)...",
        "thinking": "L'agent interroge le serveur MCP...",
        "tools_used": "🔧 Outils appelés (trace ReAct)",
        "no_tools": "Aucun outil externe appelé.",
        "agent_error": "Impossible de contacter l'agent (Ollama ou serveur MCP indisponible). Détail : {err}",
        "dash_filter": "Filtrer par méthode de détection",
        "dash_all": "ALL",
        "dash_export": "💾 Régénérer & sauvegarder assets/dashboard.html",
        "dash_download": "⬇️ Télécharger le dashboard HTML",
        "dash_saved": "Dashboard sauvegardé avec succès !",
        "data_search": "Rechercher une planète ou une étoile",
        "data_year": "Plage d'années de découverte",
        "data_download": "⬇️ Télécharger les données filtrées (CSV)",
        "data_rows": "{n} exoplanètes affichées",
    },
    "en": {
        "title": "🪐 AstroViz — Exoplanet Analysis Assistant",
        "subtitle": "Explore the NASA Exoplanet Archive catalog via MCP, DuckDB, LangGraph & Plotly.",
        "sidebar_settings": "⚙️ Settings",
        "theme_label": "Visual Theme",
        "theme_dark": "🌙 Dark Mode",
        "theme_light": "☀️ Light Mode",
        "lang_label": "Language / Langue",
        "ollama_status": "Ollama Status",
        "ollama_ok": "Connected ({model})",
        "ollama_err": "Unavailable — run `ollama serve` and `ollama pull llama3.2`",
        "reset_chat": "🗑️ Reset Conversation",
        "kpi_planets": "Confirmed Exoplanets",
        "kpi_stars": "Host Stars",
        "kpi_radius": "Median Radius (R⊕)",
        "kpi_temp": "Median Eq. Temp (K)",
        "tab_chat": "💬 AI Assistant (ReAct + MCP)",
        "tab_dash": "📊 Plotly Dashboard",
        "tab_data": "🔭 Data Explorer",
        "suggestions_title": "Suggested questions:",
        "suggestions": [
            "How many exoplanets were discovered by method since 2010?",
            "What are the 5 closest temperate exoplanets (180-320 K) to Earth?",
            "Compare those with the top 5 largest planets detected by Transit.",
            "Generate a Plotly dashboard for the Transit method.",
        ],
        "chat_placeholder": "Ask a question about exoplanets (e.g. Which planets orbit TRAPPIST-1?)...",
        "thinking": "Agent is querying the MCP server...",
        "tools_used": "🔧 Tools called (ReAct trace)",
        "no_tools": "No external tools called.",
        "agent_error": "Unable to reach the agent (Ollama or MCP server unavailable). Details: {err}",
        "dash_filter": "Filter by discovery method",
        "dash_all": "ALL",
        "dash_export": "💾 Regenerate & save assets/dashboard.html",
        "dash_download": "⬇️ Download HTML Dashboard",
        "dash_saved": "Dashboard saved successfully!",
        "data_search": "Search planet or host star",
        "data_year": "Discovery year range",
        "data_download": "⬇️ Download filtered data (CSV)",
        "data_rows": "{n} exoplanets displayed",
    },
}


def check_ollama_health() -> tuple[bool, list[str]]:
    """Vérifie si Ollama répond sur localhost:11434."""
    try:
        req = urllib.request.Request("http://localhost:11434/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=2) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            models = [m.get("name", "") for m in payload.get("models", [])]
            return True, models
    except Exception:
        return False, []


@st.cache_data(ttl=300)
def load_catalog() -> pd.DataFrame:
    """Charge le catalogue CSV nettoyé via DuckDB."""
    con = duckdb.connect(database=":memory:")
    try:
        return con.execute(
            "SELECT * FROM read_csv_auto(?, header=true, ignore_errors=true) WHERE pl_name IS NOT NULL",
            [DATA_PATH],
        ).df()
    finally:
        con.close()


def apply_theme_css(theme: str) -> None:
    """Applique le thème sombre ou clair via CSS personnalisé."""
    if theme == "dark":
        st.markdown(
            """
            <style>
            .stApp { background-color: #0b1020; color: #e2e8f0; }
            section[data-testid="stSidebar"] { background-color: #111827; color: #e2e8f0; }
            div[data-testid="stMetric"] {
                background-color: #162033;
                border: 1px solid #293548;
                padding: 12px 16px;
                border-radius: 10px;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <style>
            :root, .stApp {
                --text-color: #0f172a;
                --background-color: #f8fafc;
                --secondary-background-color: #e2e8f0;
                background-color: #f8fafc !important;
                color: #0f172a !important;
            }
            header[data-testid="stHeader"] { background-color: #f8fafc !important; color: #0f172a !important; }
            section[data-testid="stSidebar"] { background-color: #e2e8f0 !important; color: #0f172a !important; }
            section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] span {
                color: #0f172a !important;
            }
            section[data-testid="stSidebar"] div[data-testid="stAlert"] * {
                color: #f8fafc !important;
            }
            div[data-testid="stMetric"] {
                background-color: #ffffff !important;
                border: 1px solid #cbd5e1 !important;
                padding: 12px 16px;
                border-radius: 10px;
            }
            div[data-testid="stMetric"] * { color: #0f172a !important; }
            button[data-baseweb="tab"] * { color: #334155 !important; }
            button[data-baseweb="tab"][aria-selected="true"] * { color: #0f172a !important; font-weight: 600; }
            button[data-testid^="stBaseButton"] {
                background-color: #ffffff !important;
                color: #0f172a !important;
                border: 1px solid #cbd5e1 !important;
            }
            button[data-testid^="stBaseButton"] * { color: #0f172a !important; }
            button[data-testid^="stBaseButton"]:hover {
                background-color: #e2e8f0 !important;
                border-color: #94a3b8 !important;
            }
            div[data-testid="stChatInput"] textarea {
                background-color: #ffffff !important;
                color: #0f172a !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )


def run_async(coro):
    """Exécute une coroutine proprement depuis Streamlit."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import nest_asyncio
            nest_asyncio.apply()
            return loop.run_until_complete(coro)
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


# --- Session State ---
qp = st.query_params
if "lang" not in st.session_state:
    st.session_state.lang = qp.get("lang", "fr") if qp.get("lang") in ("fr", "en") else "fr"
if "theme" not in st.session_state:
    st.session_state.theme = qp.get("theme", "dark") if qp.get("theme") in ("dark", "light") else "dark"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "thread_id" not in st.session_state:
    st.session_state.thread_id = "streamlit-session-1"
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# --- Sidebar ---
with st.sidebar:
    t = I18N[st.session_state.lang]
    st.header(t["sidebar_settings"])

    lang_choice = st.radio(
        t["lang_label"],
        options=["fr", "en"],
        format_func=lambda x: "🇫🇷 Français" if x == "fr" else "🇬🇧 English",
        index=0 if st.session_state.lang == "fr" else 1,
        horizontal=True,
    )
    if lang_choice != st.session_state.lang:
        st.session_state.lang = lang_choice
        st.rerun()

    theme_choice = st.radio(
        t["theme_label"],
        options=["dark", "light"],
        format_func=lambda x: t["theme_dark"] if x == "dark" else t["theme_light"],
        index=0 if st.session_state.theme == "dark" else 1,
        horizontal=True,
    )
    if theme_choice != st.session_state.theme:
        st.session_state.theme = theme_choice
        st.rerun()

    st.divider()
    ollama_ok, models = check_ollama_health()
    st.caption(t["ollama_status"])
    if ollama_ok:
        st.success(t["ollama_ok"].format(model=OLLAMA_MODEL))
    else:
        st.error(t["ollama_err"])

    st.divider()
    if st.button(t["reset_chat"], use_container_width=True):
        st.session_state.messages = []
        st.session_state.thread_id = f"streamlit-session-{len(st.session_state.messages) + 1}-{os.getpid()}"
        st.rerun()

t = I18N[st.session_state.lang]
apply_theme_css(st.session_state.theme)

# --- Header & KPIs ---
st.title(t["title"])
st.caption(t["subtitle"])

df_catalog = load_catalog()
k1, k2, k3, k4 = st.columns(4)
k1.metric(t["kpi_planets"], f"{len(df_catalog):,}")
k2.metric(t["kpi_stars"], f"{df_catalog['hostname'].nunique():,}")
k3.metric(t["kpi_radius"], f"{df_catalog['pl_rade'].median():.2f}")
k4.metric(t["kpi_temp"], f"{df_catalog['pl_eqt'].median():.0f}")

tab_chat, tab_dash, tab_data = st.tabs([t["tab_chat"], t["tab_dash"], t["tab_data"]])

# --- Tab 1: Chat ---
with tab_chat:
    st.caption(t["suggestions_title"])
    s_cols = st.columns(2)
    for idx, suggestion in enumerate(t["suggestions"]):
        if s_cols[idx % 2].button(suggestion, key=f"sug_{idx}", use_container_width=True):
            st.session_state.pending_prompt = suggestion

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("etapes"):
                with st.expander(t["tools_used"]):
                    for step in msg["etapes"]:
                        st.code(step, language="text")

    user_input = st.chat_input(t["chat_placeholder"])
    prompt = st.session_state.pending_prompt or user_input
    if st.session_state.pending_prompt:
        st.session_state.pending_prompt = None

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            if not ollama_ok:
                err_msg = t["ollama_err"]
                st.error(err_msg)
                st.session_state.messages.append({"role": "assistant", "content": err_msg, "etapes": []})
            else:
                with st.spinner(t["thinking"]):
                    try:
                        reponse, etapes = run_async(
                            run_agent(
                                prompt,
                                thread_id=st.session_state.thread_id,
                                lang=st.session_state.lang,
                            )
                        )
                        st.markdown(reponse)
                        if etapes:
                            with st.expander(t["tools_used"]):
                                for step in etapes:
                                    st.code(step, language="text")
                        st.session_state.messages.append(
                            {"role": "assistant", "content": reponse, "etapes": etapes}
                        )
                    except Exception as exc:
                        err_msg = t["agent_error"].format(err=exc)
                        st.error(err_msg)
                        st.session_state.messages.append(
                            {"role": "assistant", "content": err_msg, "etapes": []}
                        )

# --- Tab 2: Dashboard Plotly ---
with tab_dash:
    methods_list = [t["dash_all"]] + sorted(df_catalog["discoverymethod"].dropna().unique().tolist())
    selected_method = st.selectbox(t["dash_filter"], methods_list)
    method_arg = "ALL" if selected_method == t["dash_all"] else selected_method

    fig, _ = build_dashboard_figure(
        discoverymethod=method_arg,
        theme=st.session_state.theme,
        lang=st.session_state.lang,
    )
    st.plotly_chart(fig, use_container_width=True)

    c_btn1, c_btn2 = st.columns(2)
    with c_btn1:
        if st.button(t["dash_export"], use_container_width=True):
            res = make_dashboard.invoke(
                {
                    "discoverymethod": method_arg,
                    "theme": st.session_state.theme,
                    "lang": st.session_state.lang,
                }
            )
            st.success(f"{t['dash_saved']} ({res})")
    with c_btn2:
        if os.path.exists(DEFAULT_HTML_PATH):
            with open(DEFAULT_HTML_PATH, "rb") as f:
                st.download_button(
                    t["dash_download"],
                    data=f.read(),
                    file_name="exoplanets_dashboard.html",
                    mime="text/html",
                    use_container_width=True,
                )

# --- Tab 3: Data Explorer ---
with tab_data:
    f1, f2 = st.columns([2, 2])
    with f1:
        search_txt = st.text_input(t["data_search"], "")
    with f2:
        min_y = int(df_catalog["disc_year"].dropna().min())
        max_y = int(df_catalog["disc_year"].dropna().max())
        year_range = st.slider(t["data_year"], min_y, max_y, (min_y, max_y))

    filtered = df_catalog[
        (df_catalog["disc_year"] >= year_range[0]) & (df_catalog["disc_year"] <= year_range[1])
    ]
    if search_txt.strip():
        mask = filtered["pl_name"].str.contains(search_txt, case=False, na=False) | filtered[
            "hostname"
        ].str.contains(search_txt, case=False, na=False)
        filtered = filtered[mask]

    st.caption(t["data_rows"].format(n=len(filtered)))
    st.dataframe(filtered.head(500), use_container_width=True, height=420)
    st.download_button(
        t["data_download"],
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="exoplanets_filtered.csv",
        mime="text/csv",
    )
