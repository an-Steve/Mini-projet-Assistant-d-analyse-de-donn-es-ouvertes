"""Système de design scientifique / SaaS (mode sombre & mode clair) inspiré d'Exoplanet Studio."""

import base64
import html
import streamlit as st

SCIENTIFIC_COLORWAY = [
    "#38bdf8", "#6366f1", "#10b981", "#f59e0b",
    "#ec4899", "#8b5cf6", "#14b8a6", "#ef4444",
]

THEME_TOKENS = {
    "dark": {
        "bg_app": "#0b1120",
        "bg_sidebar": "#0f172a",
        "bg_card": "#131c31",
        "bg_card_elevated": "#1a2642",
        "bg_input": "#111a2e",
        "bg_hover": "#1e293b",
        "border": "rgba(148, 163, 184, 0.22)",
        "border_strong": "rgba(56, 189, 248, 0.40)",
        "text_primary": "#f1f5f9",
        "text_secondary": "#cbd5e1",
        "text_muted": "#94a3b8",
        "accent": "#38bdf8",
        "accent_btn_bg": "#0369a1",
        "accent_soft": "rgba(56, 189, 248, 0.14)",
        "accent_border": "rgba(56, 189, 248, 0.38)",
        "accent_text": "#7dd3fc",
        "secondary_soft": "rgba(129, 140, 248, 0.16)",
        "secondary_text": "#c7d2fe",
        "plotly_template": "plotly_dark",
        "plotly_bg": "#131c31",
        "plotly_plot_bg": "#0f172a",
        "plotly_font": "#e2e8f0",
        "hero_bg": (
            "radial-gradient(ellipse 40% 70% at 10% 15%, rgba(56,189,248,0.16), transparent 70%), "
            "radial-gradient(ellipse 40% 70% at 90% 15%, rgba(129,140,248,0.16), transparent 70%), "
            "linear-gradient(160deg, #131e36 0%, #111a2e 55%, #16233d 100%)"
        ),
        "shadow": "0 10px 30px rgba(2, 6, 23, 0.42)",
    },
    "light": {
        "bg_app": "#f8fafc",
        "bg_sidebar": "#ffffff",
        "bg_card": "#ffffff",
        "bg_card_elevated": "#f1f5f9",
        "bg_input": "#ffffff",
        "bg_hover": "#e2e8f0",
        "border": "#cbd5e1",
        "border_strong": "#0369a1",
        "text_primary": "#0f172a",
        "text_secondary": "#334155",
        "text_muted": "#475569",
        "accent": "#0369a1",
        "accent_btn_bg": "#0369a1",
        "accent_soft": "rgba(3, 105, 161, 0.10)",
        "accent_border": "rgba(3, 105, 161, 0.34)",
        "accent_text": "#075985",
        "secondary_soft": "rgba(67, 56, 202, 0.10)",
        "secondary_text": "#3730a3",
        "plotly_template": "plotly_white",
        "plotly_bg": "#ffffff",
        "plotly_plot_bg": "#f8fafc",
        "plotly_font": "#0f172a",
        "hero_bg": (
            "radial-gradient(ellipse 40% 70% at 10% 15%, rgba(3,105,161,0.09), transparent 70%), "
            "radial-gradient(ellipse 40% 70% at 90% 15%, rgba(67,56,202,0.09), transparent 70%), "
            "linear-gradient(160deg, #ffffff 0%, #f8fbff 55%, #f1f5fc 100%)"
        ),
        "shadow": "0 8px 24px rgba(15, 23, 42, 0.08)",
    },
}


def get_app_logo_data_uri() -> str:
    """Retourne le logo SVG Exoplanet Studio encodé en data URI."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#38bdf8"/><stop offset="100%" stop-color="#6366f1"/>'
        '</linearGradient></defs>'
        '<rect width="64" height="64" rx="16" fill="#0f172a"/>'
        '<circle cx="32" cy="32" r="15" fill="url(#g)"/>'
        '<ellipse cx="32" cy="32" rx="26" ry="8" transform="rotate(-22 32 32)" '
        'fill="none" stroke="#7dd3fc" stroke-width="2.8" opacity="0.9"/>'
        '<circle cx="48" cy="18" r="2.5" fill="#f8fafc"/>'
        '</svg>'
    )
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def render_metric_card_html(label: str, value: str, sub: str = "") -> str:
    """Génère le HTML d'une carte KPI scientifique."""
    sub_html = f'<div class="sci-kpi-sub">{html.escape(sub)}</div>' if sub else ""
    return (
        '<div class="sci-kpi-card">'
        f'<div class="sci-kpi-label">{html.escape(label)}</div>'
        f'<div class="sci-kpi-value">{html.escape(value)}</div>'
        f'{sub_html}'
        '</div>'
    )


def inject_theme_css(theme_name: str = "dark") -> None:
    """Injecte le CSS complet du thème scientifique SaaS."""
    active = "light" if theme_name == "light" else "dark"
    tk = THEME_TOKENS[active]
    st.markdown(
        f"""
<style>
:root, .stApp {{
    --text-color: {tk['text_primary']};
    --background-color: {tk['bg_app']};
    --secondary-background-color: {tk['bg_sidebar']};
    background-color: {tk['bg_app']} !important;
    color: {tk['text_primary']} !important;
}}
header[data-testid="stHeader"] {{
    background-color: {tk['bg_app']} !important;
    color: {tk['text_primary']} !important;
}}
section[data-testid="stSidebar"] {{
    background-color: {tk['bg_sidebar']} !important;
    border-right: 1px solid {tk['border']};
}}
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span {{
    color: {tk['text_primary']} !important;
}}
section[data-testid="stSidebar"] div[data-testid="stAlert"] * {{
    color: #f8fafc !important;
}}
.sidebar-brand {{
    display: flex; align-items: center; gap: 11px;
    padding: 10px 12px; margin-bottom: 14px;
    background: {tk['bg_card']};
    border: 1px solid {tk['border']};
    border-radius: 12px;
    box-shadow: {tk['shadow']};
}}
.sidebar-brand-title {{ font-size: 0.96rem; font-weight: 700; color: {tk['text_primary']}; line-height: 1.2; }}
.sidebar-brand-sub {{ font-size: 0.75rem; color: {tk['text_muted']}; margin-top: 2px; }}
.sidebar-section-label {{
    font-size: 0.70rem; font-weight: 700; letter-spacing: 0.08em;
    text-transform: uppercase; color: {tk['text_muted']} !important;
    margin: 14px 0 6px 2px;
}}
.home-hero {{
    text-align: center;
    padding: 28px 24px 24px 24px;
    margin-bottom: 18px;
    background: {tk['hero_bg']};
    border: 1px solid {tk['border_strong']};
    border-radius: 18px;
    box-shadow: {tk['shadow']};
}}
.home-eyebrow {{
    font-size: 0.75rem; font-weight: 700; letter-spacing: 0.12em;
    text-transform: uppercase; color: {tk['accent_text']};
    margin-bottom: 6px;
}}
.home-hero h1 {{
    font-size: 2.05rem; font-weight: 800; margin: 0 0 8px 0;
    color: {tk['text_primary']};
}}
.home-hero p {{
    font-size: 0.98rem; color: {tk['text_secondary']};
    max-width: 720px; margin: 0 auto 14px auto;
}}
.home-hero-pills {{ display: flex; justify-content: center; gap: 8px; flex-wrap: wrap; }}
.sci-badge {{
    display: inline-block; padding: 4px 11px; border-radius: 999px;
    font-size: 0.76rem; font-weight: 600;
    background: {tk['accent_soft']}; color: {tk['accent_text']};
    border: 1px solid {tk['accent_border']};
}}
.sci-badge.secondary {{
    background: {tk['secondary_soft']}; color: {tk['secondary_text']};
    border-color: {tk['border']};
}}
.sci-kpi-card {{
    background: {tk['bg_card']};
    border: 1px solid {tk['border']};
    border-radius: 14px;
    padding: 15px 18px;
    box-shadow: {tk['shadow']};
}}
.sci-kpi-label {{ font-size: 0.78rem; font-weight: 600; color: {tk['text_muted']}; }}
.sci-kpi-value {{ font-size: 1.65rem; font-weight: 800; color: {tk['text_primary']}; margin-top: 4px; }}
.sci-kpi-sub {{ font-size: 0.74rem; color: {tk['accent_text']}; margin-top: 3px; }}
.sidebar-personal-card {{
    background: {tk['bg_card']};
    border: 1px solid {tk['border']};
    border-radius: 12px;
    padding: 12px;
    margin-top: 6px;
}}
.personal-name {{ font-size: 0.88rem; font-weight: 700; color: {tk['text_primary']}; }}
.personal-role {{ font-size: 0.74rem; color: {tk['accent_text']}; margin-bottom: 6px; }}
.personal-links {{ display: flex; gap: 8px; margin-top: 8px; }}
.personal-link-btn {{
    flex: 1; text-align: center; padding: 5px 8px; border-radius: 8px;
    font-size: 0.75rem; font-weight: 600; text-decoration: none !important;
    background: {tk['bg_card_elevated']}; color: {tk['text_primary']} !important;
    border: 1px solid {tk['border']};
}}
button[data-testid^="stBaseButton"][kind="secondary"] {{
    background-color: {tk['bg_card']} !important;
    color: {tk['text_primary']} !important;
    border: 1px solid {tk['border']} !important;
}}
button[data-testid^="stBaseButton"][kind="secondary"] * {{
    color: {tk['text_primary']} !important;
}}
button[data-testid^="stBaseButton"][kind="primary"] {{
    background-color: {tk['accent_btn_bg']} !important;
    color: #ffffff !important;
    border: 1px solid {tk['accent_btn_bg']} !important;
}}
button[data-testid^="stBaseButton"][kind="primary"] * {{
    color: #ffffff !important;
}}
div[data-testid="stChatInput"] textarea {{
    background-color: {tk['bg_input']} !important;
    color: {tk['text_primary']} !important;
}}
</style>
""",
        unsafe_allow_html=True,
    )
