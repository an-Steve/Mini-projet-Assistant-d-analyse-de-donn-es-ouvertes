"""Interface Streamlit — Exoplanet Studio (NASA Exoplanet Archive + MCP + LangGraph + Plotly)."""

import asyncio
import html
import json
import os
import urllib.request

import duckdb
import pandas as pd
import streamlit as st

from agent import run_agent, OLLAMA_MODEL
from theme import get_app_logo_data_uri, inject_theme_css, render_metric_card_html
from viz import build_dashboard_figure, make_dashboard, DATA_PATH, DEFAULT_HTML_PATH

st.set_page_config(
    page_title="Exoplanet Studio — NASA Archive",
    page_icon="🪐",
    layout="wide",
    initial_sidebar_state="expanded",
)

I18N = {
    "fr": {
        "brand_title": "Exoplanet Studio",
        "brand_sub": "Observatoire IA · NASA Archive",
        "nav_section": "Navigation",
        "nav_home": "Accueil",
        "nav_assistant": "Assistant IA (ReAct + MCP)",
        "nav_dashboard": "Dashboard Plotly",
        "nav_explorer": "Explorateur & Dataset",
        "prefs_section": "Préférences",
        "lang_label": "Langue / Language",
        "to_light": "Passer en mode clair",
        "to_dark": "Passer en mode sombre",
        "ollama_status": "Statut Ollama",
        "ollama_ok": "Connecté ({model})",
        "ollama_err": "Indisponible — lancez `ollama serve` et `ollama pull llama3.2`",
        "reset_chat": "Réinitialiser la conversation",
        "author_section": "Auteur",
        "author_role": "Master 2 I2A · Data & IA",
        "hero_eyebrow": "OBSERVATOIRE AGENTIQUE · FASTMCP & LANGGRAPH",
        "hero_title": "Exoplanet Studio — NASA Archive",
        "hero_sub": "Explorez les exoplanètes confirmées par la NASA en langage naturel grâce à un serveur MCP DuckDB, un agent ReAct avec mémoire et des visualisations Plotly interactives.",
        "cta_assistant": "Ouvrir l'Assistant IA",
        "cta_dashboard": "Explorer le Dashboard",
        "cta_dataset": "Voir le Dataset",
        "kpi_planets": "Exoplanètes confirmées",
        "kpi_planets_sub": "Table NASA pscomppars",
        "kpi_stars": "Étoiles hôtes",
        "kpi_stars_sub": "Systèmes distincts",
        "kpi_radius": "Rayon médian",
        "kpi_radius_sub": "Rayons terrestres (R⊕)",
        "kpi_temp": "Température médiane",
        "kpi_temp_sub": "Équilibre thermique (K)",
        "quick_title": "Requêtes de démarrage rapide",
        "suggestions": [
            "Combien d'exoplanètes ont été découvertes par méthode depuis 2010 ?",
            "Quelles sont les 5 exoplanètes tempérées (180-320 K) les plus proches de la Terre ?",
            "Compare ces résultats avec le top 5 des plus grandes planètes détectées par Transit.",
            "Génère un dashboard Plotly pour la méthode Transit.",
        ],
        "chat_placeholder": "Posez une question sur les exoplanètes (ex: Quelles planètes autour de TRAPPIST-1 ?)...",
        "thinking": "L'agent interroge le serveur MCP...",
        "tools_used": "🔧 Outils appelés (trace ReAct)",
        "agent_error": "Impossible de contacter l'agent (Ollama ou serveur MCP indisponible). Détail : {err}",
        "dash_filter": "Filtrer par méthode de détection",
        "dash_all": "Toutes les méthodes",
        "dash_export": "Régénérer & sauvegarder assets/dashboard.html",
        "dash_download": "Télécharger le dashboard HTML",
        "dash_saved": "Dashboard sauvegardé avec succès !",
        "data_search": "Rechercher une planète ou une étoile",
        "data_year": "Plage d'années de découverte",
        "data_download": "Télécharger les données filtrées (CSV)",
        "data_rows": "{n} exoplanètes affichées",
    },
    "en": {
        "brand_title": "Exoplanet Studio",
        "brand_sub": "AI Observatory · NASA Archive",
        "nav_section": "Navigation",
        "nav_home": "Home",
        "nav_assistant": "AI Assistant (ReAct + MCP)",
        "nav_dashboard": "Plotly Dashboard",
        "nav_explorer": "Explorer & Dataset",
        "prefs_section": "Preferences",
        "lang_label": "Language / Langue",
        "to_light": "Switch to light mode",
        "to_dark": "Switch to dark mode",
        "ollama_status": "Ollama Status",
        "ollama_ok": "Connected ({model})",
        "ollama_err": "Unavailable — run `ollama serve` and `ollama pull llama3.2`",
        "reset_chat": "Reset conversation",
        "author_section": "Author",
        "author_role": "MSc AI · Data & Agentic Viz",
        "hero_eyebrow": "AGENTIC OBSERVATORY · FASTMCP & LANGGRAPH",
        "hero_title": "Exoplanet Studio — NASA Archive",
        "hero_sub": "Explore NASA confirmed exoplanets in natural language powered by a DuckDB MCP server, a stateful ReAct agent, and interactive Plotly visualizations.",
        "cta_assistant": "Open AI Assistant",
        "cta_dashboard": "Explore Dashboard",
        "cta_dataset": "Inspect Dataset",
        "kpi_planets": "Confirmed Exoplanets",
        "kpi_planets_sub": "NASA pscomppars table",
        "kpi_stars": "Host Stars",
        "kpi_stars_sub": "Distinct stellar systems",
        "kpi_radius": "Median Radius",
        "kpi_radius_sub": "Earth Radii (R⊕)",
        "kpi_temp": "Median Eq. Temp",
        "kpi_temp_sub": "Equilibrium (K)",
        "quick_title": "Quick-start queries",
        "suggestions": [
            "How many exoplanets were discovered by method since 2010?",
            "What are the 5 closest temperate exoplanets (180-320 K) to Earth?",
            "Compare those with the top 5 largest planets detected by Transit.",
            "Generate a Plotly dashboard for the Transit method.",
        ],
        "chat_placeholder": "Ask a question about exoplanets (e.g. Which planets orbit TRAPPIST-1?)...",
        "thinking": "Agent is querying the MCP server...",
        "tools_used": "🔧 Tools called (ReAct trace)",
        "agent_error": "Unable to reach the agent (Ollama or MCP server unavailable). Details: {err}",
        "dash_filter": "Filter by discovery method",
        "dash_all": "All methods",
        "dash_export": "Regenerate & save assets/dashboard.html",
        "dash_download": "Download HTML Dashboard",
        "dash_saved": "Dashboard saved successfully!",
        "data_search": "Search planet or host star",
        "data_year": "Discovery year range",
        "data_download": "Download filtered data (CSV)",
        "data_rows": "{n} exoplanets displayed",
    },
}


def check_ollama_health() -> tuple[bool, list[str]]:
    """Vérifie si Ollama répond sur localhost:11434."""
    try:
        req = urllib.request.Request("http://localhost:11434/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=2) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            return True, [m.get("name", "") for m in payload.get("models", [])]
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
if "page" not in st.session_state:
    st.session_state.page = qp.get("page", "home") if qp.get("page") in ("home", "assistant", "dashboard", "explorer") else "home"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "thread_id" not in st.session_state:
    st.session_state.thread_id = "streamlit-session-1"
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

lang = st.session_state.lang
theme = st.session_state.theme
t = I18N[lang]
inject_theme_css(theme)
ollama_ok, _ = check_ollama_health()
df_catalog = load_catalog()
year_min = int(df_catalog["disc_year"].dropna().min())
year_max = int(df_catalog["disc_year"].dropna().max())

# --- Sidebar (Exoplanet Studio style) ---
with st.sidebar:
    logo_uri = get_app_logo_data_uri()
    st.markdown(
        f"""
<div class="sidebar-brand">
  <img src="{logo_uri}" alt="Exoplanet Studio" width="36" height="36" style="border-radius: 9px;" />
  <div>
    <div class="sidebar-brand-title">{html.escape(t['brand_title'])}</div>
    <div class="sidebar-brand-sub">{html.escape(t['brand_sub'])}</div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    st.markdown(f'<div class="sidebar-section-label">{html.escape(t["nav_section"])}</div>', unsafe_allow_html=True)
    for page_key, label_key, icon_name in (
        ("home", "nav_home", ":material/home:"),
        ("assistant", "nav_assistant", ":material/chat:"),
        ("dashboard", "nav_dashboard", ":material/bar_chart:"),
        ("explorer", "nav_explorer", ":material/database:"),
    ):
        if st.button(
            t[label_key],
            type="primary" if st.session_state.page == page_key else "secondary",
            icon=icon_name,
            use_container_width=True,
            key=f"nav_{page_key}",
        ):
            st.session_state.page = page_key
            st.rerun()

    st.markdown(f'<div class="sidebar-section-label">{html.escape(t["prefs_section"])}</div>', unsafe_allow_html=True)
    lc1, lc2 = st.columns(2, gap="small")
    with lc1:
        if st.button("🇫🇷 FR", type="primary" if lang == "fr" else "secondary", use_container_width=True, key="btn_fr"):
            st.session_state.lang = "fr"
            st.rerun()
    with lc2:
        if st.button("🇬🇧 EN", type="primary" if lang == "en" else "secondary", use_container_width=True, key="btn_en"):
            st.session_state.lang = "en"
            st.rerun()

    toggle_label = t["to_light"] if theme == "dark" else t["to_dark"]
    toggle_icon = ":material/light_mode:" if theme == "dark" else ":material/dark_mode:"
    if st.button(toggle_label, icon=toggle_icon, use_container_width=True, key="btn_theme"):
        st.session_state.theme = "light" if theme == "dark" else "dark"
        st.rerun()

    st.caption(t["ollama_status"])
    if ollama_ok:
        st.success(t["ollama_ok"].format(model=OLLAMA_MODEL))
    else:
        st.error(t["ollama_err"])

    if st.button(t["reset_chat"], icon=":material/delete:", use_container_width=True, key="btn_reset"):
        st.session_state.messages = []
        st.session_state.thread_id = f"streamlit-session-{os.getpid()}-{len(st.session_state.messages) + 1}"
        st.rerun()

    st.markdown(f'<div class="sidebar-section-label">{html.escape(t["author_section"])}</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
<div class="sidebar-personal-card">
  <div class="personal-name">ANTON NELCON Steve</div>
  <div class="personal-role">{html.escape(t['author_role'])}</div>
  <div class="personal-links">
    <a class="personal-link-btn" href="https://www.linkedin.com/in/ansteve" target="_blank">LinkedIn</a>
    <a class="personal-link-btn" href="https://github.com/an-Steve" target="_blank">GitHub</a>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

# --- Main Views ---
if st.session_state.page == "home":
    st.markdown(
        f"""
<div class="home-hero">
  <div style="margin-bottom: 10px;">
    <img src="{logo_uri}" alt="Exoplanet Studio" width="58" height="58"
         style="border-radius: 14px; box-shadow: 0 8px 24px rgba(56, 189, 248, 0.28);" />
  </div>
  <div class="home-eyebrow">{html.escape(t['hero_eyebrow'])}</div>
  <h1>{html.escape(t['hero_title'])}</h1>
  <p>{html.escape(t['hero_sub'])}</p>
  <div class="home-hero-pills">
    <span class="sci-badge">pscomppars · {year_min}–{year_max}</span>
    <span class="sci-badge secondary">FR · EN</span>
    <span class="sci-badge secondary">FastMCP · DuckDB · LangGraph · Plotly</span>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        if st.button(t["cta_assistant"], type="primary", icon=":material/chat:", use_container_width=True, key="cta_a"):
            st.session_state.page = "assistant"
            st.rerun()
    with c2:
        if st.button(t["cta_dashboard"], icon=":material/bar_chart:", use_container_width=True, key="cta_d"):
            st.session_state.page = "dashboard"
            st.rerun()
    with c3:
        if st.button(t["cta_dataset"], icon=":material/database:", use_container_width=True, key="cta_e"):
            st.session_state.page = "explorer"
            st.rerun()

    st.write("")
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    k1.markdown(render_metric_card_html(t["kpi_planets"], f"{len(df_catalog):,}", t["kpi_planets_sub"]), unsafe_allow_html=True)
    k2.markdown(render_metric_card_html(t["kpi_stars"], f"{df_catalog['hostname'].nunique():,}", t["kpi_stars_sub"]), unsafe_allow_html=True)
    k3.markdown(render_metric_card_html(t["kpi_radius"], f"{df_catalog['pl_rade'].median():.2f}", t["kpi_radius_sub"]), unsafe_allow_html=True)
    k4.markdown(render_metric_card_html(t["kpi_temp"], f"{df_catalog['pl_eqt'].median():.0f}", t["kpi_temp_sub"]), unsafe_allow_html=True)

    st.write("")
    st.subheader(t["quick_title"])
    q_cols = st.columns(2, gap="medium")
    for idx, sug in enumerate(t["suggestions"]):
        if q_cols[idx % 2].button(sug, use_container_width=True, key=f"home_sug_{idx}"):
            st.session_state.pending_prompt = sug
            st.session_state.page = "assistant"
            st.rerun()

elif st.session_state.page == "assistant":
    st.title(f"💬 {t['nav_assistant']}")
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
                            run_agent(prompt, thread_id=st.session_state.thread_id, lang=lang)
                        )
                        st.markdown(reponse)
                        if etapes:
                            with st.expander(t["tools_used"]):
                                for step in etapes:
                                    st.code(step, language="text")
                        st.session_state.messages.append({"role": "assistant", "content": reponse, "etapes": etapes})
                    except Exception as exc:
                        err_msg = t["agent_error"].format(err=exc)
                        st.error(err_msg)
                        st.session_state.messages.append({"role": "assistant", "content": err_msg, "etapes": []})

elif st.session_state.page == "dashboard":
    st.title(f"📊 {t['nav_dashboard']}")
    methods_list = [t["dash_all"]] + sorted(df_catalog["discoverymethod"].dropna().unique().tolist())
    selected_method = st.selectbox(t["dash_filter"], methods_list)
    method_arg = "ALL" if selected_method == t["dash_all"] else selected_method

    fig, _ = build_dashboard_figure(discoverymethod=method_arg, theme=theme, lang=lang)
    st.plotly_chart(fig, use_container_width=True)

    c_btn1, c_btn2 = st.columns(2)
    with c_btn1:
        if st.button(t["dash_export"], type="primary", icon=":material/save:", use_container_width=True):
            res = make_dashboard.invoke({"discoverymethod": method_arg, "theme": theme, "lang": lang})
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

elif st.session_state.page == "explorer":
    st.title(f"🔭 {t['nav_explorer']}")
    f1, f2 = st.columns([2, 2])
    with f1:
        search_txt = st.text_input(t["data_search"], "")
    with f2:
        year_range = st.slider(t["data_year"], year_min, year_max, (year_min, year_max))

    filtered = df_catalog[(df_catalog["disc_year"] >= year_range[0]) & (df_catalog["disc_year"] <= year_range[1])]
    if search_txt.strip():
        mask = filtered["pl_name"].str.contains(search_txt, case=False, na=False) | filtered["hostname"].str.contains(
            search_txt, case=False, na=False
        )
        filtered = filtered[mask]

    st.caption(t["data_rows"].format(n=len(filtered)))
    st.dataframe(filtered.head(500), use_container_width=True, height=440)
    st.download_button(
        t["data_download"],
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="exoplanets_filtered.csv",
        mime="text/csv",
    )
