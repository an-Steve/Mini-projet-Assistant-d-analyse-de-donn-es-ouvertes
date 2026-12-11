"""Agent ReAct LangGraph connecté au serveur MCP d'exoplanètes et au tool Plotly local."""

import os
import sys
from typing import Tuple, List

from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from viz import make_dashboard

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MCP_SERVER_PATH = os.path.join(BASE_DIR, "mcp_exoplanets_server.py")

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

SYSTEM_PROMPT_FR = """Tu es un assistant astrophysicien expert du catalogue NASA Exoplanet Archive.
Règles strictes :
1. Ordre d'appel des tools :
   - Si tu ne connais pas encore la structure ou la taille du catalogue dans cette conversation, appelle d'abord `describe_catalog`.
   - Enchaîne ensuite avec les tools MCP spécialisés (`count_by_method`, `top_planets`, `search_exoplanets`, `habitable_candidates`) pour obtenir les données exactes.
   - Appelle `make_dashboard` uniquement si l'utilisateur demande un graphique, une visualisation ou un tableau de bord.
2. Interdiction absolue d'inventer des chiffres, des noms de planètes ou des statistiques : chaque valeur citée doit provenir directement de la sortie d'un tool.
3. Si la question est hors sujet (pas liée à l'astronomie ou au catalogue d'exoplanètes), indique poliment que le catalogue ne couvre que les exoplanètes confirmées de la NASA et ne permet pas d'y répondre.
4. Réponds de manière claire, structurée et concise en français."""

SYSTEM_PROMPT_EN = """You are an expert astrophysicist assistant specialized in the NASA Exoplanet Archive catalog.
Strict rules:
1. Tool calling order:
   - If you do not yet know the catalog structure or size in this conversation, call `describe_catalog` first.
   - Then use specialized MCP tools (`count_by_method`, `top_planets`, `search_exoplanets`, `habitable_candidates`) to retrieve exact figures.
   - Call `make_dashboard` only when the user asks for a chart, visualization, or dashboard.
2. Never invent numbers, planet names, or statistics: every figure you cite must come directly from a tool output.
3. If a question is out of scope (unrelated to astronomy or the exoplanet catalog), politely state that the catalog only covers NASA confirmed exoplanets.
4. Answer clearly, concisely, and accurately in English."""

_memory = MemorySaver()


def _get_llm() -> ChatOpenAI:
    """Instancie le modèle Ollama compatible OpenAI."""
    return ChatOpenAI(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        api_key="ollama",
        temperature=0.0,
    )


async def run_agent(
    question: str,
    thread_id: str = "default",
    lang: str = "fr",
) -> Tuple[str, List[str]]:
    """Exécute l'agent ReAct sur une question et retourne (reponse, etapes).

    Args:
        question: Question en langage naturel posée par l'utilisateur.
        thread_id: Identifiant de session pour la mémoire conversationnelle.
        lang: Langue de réponse souhaitée ('fr' ou 'en').

    Returns:
        Tuple contenant la réponse finale (str) et la liste des étapes/tools appelés (list[str]).
    """
    server_config = {
        "exoplanets": {
            "command": sys.executable,
            "args": [MCP_SERVER_PATH],
            "transport": "stdio",
        }
    }

    client = MultiServerMCPClient(server_config)
    # Sous Windows/Jupyter, ipykernel remplace sys.stderr par un OutStream sans fileno(),
    # et mcp.client.stdio.stdio_client capture sys.stderr comme valeur par défaut de errlog.
    import mcp.client.stdio as _mcp_stdio
    import langchain_mcp_adapters.sessions as _lma_sessions

    orig_stdio_client = _mcp_stdio.stdio_client
    orig_lma_stdio_client = getattr(_lma_sessions, "stdio_client", orig_stdio_client)
    devnull_f = None
    try:
        try:
            sys.stderr.fileno()
        except Exception:
            devnull_f = open(os.devnull, "w", encoding="utf-8")

            def _safe_stdio_client(server, errlog=devnull_f):
                return orig_stdio_client(server, errlog=devnull_f)

            _mcp_stdio.stdio_client = _safe_stdio_client
            _lma_sessions.stdio_client = _safe_stdio_client

        mcp_tools = await client.get_tools()
        all_tools = list(mcp_tools) + [make_dashboard]

        system_prompt = SYSTEM_PROMPT_EN if str(lang).lower().startswith("en") else SYSTEM_PROMPT_FR
        agent = create_react_agent(
            model=_get_llm(),
            tools=all_tools,
            prompt=system_prompt,
            checkpointer=_memory,
        )

        config = {"configurable": {"thread_id": str(thread_id)}}
        result = await agent.ainvoke(
            {"messages": [("user", question)]},
            config=config,
        )
    finally:
        _mcp_stdio.stdio_client = orig_stdio_client
        _lma_sessions.stdio_client = orig_lma_stdio_client
        if devnull_f is not None:
            devnull_f.close()

    messages = result.get("messages", [])
    etapes: List[str] = []
    for msg in messages:
        tool_calls = getattr(msg, "tool_calls", None)
        if tool_calls:
            for tc in tool_calls:
                name = tc.get("name", "unknown_tool")
                args = tc.get("args", {})
                etapes.append(f"{name}({args})")

    reponse = ""
    if messages:
        final_content = getattr(messages[-1], "content", "")
        reponse = final_content if isinstance(final_content, str) else str(final_content)

    return reponse, etapes
