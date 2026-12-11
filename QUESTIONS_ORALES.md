# 7. Questions possibles à l'oral — Réponses préparées

Ce document reprend les questions de la section 7 du sujet et propose des réponses précises adaptées à notre projet **AstroViz** (catalogue **NASA Exoplanet Archive**, `mcp_exoplanets_server.py`, `viz.py`, `agent.py`, `app.py`).

---

### 1. « Montre le tool que l'agent a appelé pour cette réponse. Pourquoi celui-là ? »
- **Où le montrer** : Dans `app.py`, chaque réponse de l'assistant possède un bloc déroulant `🔧 Outils appelés (trace ReAct)` qui affiche la liste `etapes` retournée par `run_agent()` (extraite des `tool_calls` des messages LangGraph). On peut aussi le voir dans la section 7 du notebook `notebooks/01_exploration.ipynb`.
- **Pourquoi ce tool** : Le LLM lit le **nom** et la **docstring** (plus le schéma JSON des arguments) de chaque tool. Par exemple :
  - Pour une vue globale du jeu de données, il choisit `describe_catalog()` (imposé en premier par le system prompt).
  - Pour compter les découvertes par méthode depuis une année, il choisit `count_by_method(min_year=...)`.
  - Pour classer les plus grandes ou plus chaudes planètes, il choisit `top_planets(metric=..., order=..., limit=...)`.
  - Pour chercher des mondes potentiellement tempérés, il choisit `habitable_candidates(...)`.

---

### 2. « Pose une question hors de ton jeu de données. Que se passe-t-il ? »
- **Exemple** : *« Quelle est la population actuelle de la France ? »* ou *« Quel est le cours du Bitcoin ? »*
- **Comportement** :
  1. Le system prompt (`SYSTEM_PROMPT_FR` / `SYSTEM_PROMPT_EN` dans `agent.py`) interdit formellement d'inventer des chiffres et demande de préciser les limites du catalogue.
  2. L'agent constate qu'aucun tool MCP (`describe_catalog`, `search_exoplanets`, etc.) ne contient ces données (au maximum, s'il appelle `describe_catalog()`, il voit que le jeu ne concerne que les exoplanètes de la NASA).
  3. Il répond poliment que la question sort du périmètre du catalogue NASA Exoplanet Archive et qu'il ne peut pas y répondre à partir des données disponibles.

---

### 3. « Pourquoi ton tool MCP retourne-t-il une chaîne et pas un DataFrame ? »
- **Raison 1 (Protocole MCP & JSON-RPC)** : Le serveur MCP communique avec le client via JSON-RPC 2.0. Un `DataFrame` pandas n'est pas sérialisable nativement en JSON sans perte ou surcharge.
- **Raison 2 (Contexte du LLM)** : Le retour d'un tool est injecté directement dans l'historique de messages du LLM (sous forme de `ToolMessage`). Un LLM consomme du **texte** (`str`), pas des objets binaires Python. Retourner une chaîne formatée (tableau texte ou résumé agrégé) limite le nombre de tokens et évite de saturer la fenêtre de contexte.

---

### 4. « Quelle est la différence entre un tool `@tool` local et un tool exposé par ton serveur MCP ? »
- **Tool `@tool` local (`make_dashboard` dans `viz.py`)** :
  - S'exécute **dans le même processus Python** que l'agent (`agent.py` importe directement `from viz import make_dashboard`).
  - Idéal pour produire un effet de bord local (générer un fichier HTML `assets/dashboard.html` avec Plotly) ou accéder à des ressources partagées dans le même process.
- **Tool MCP (`@mcp.tool()` dans `mcp_exoplanets_server.py`)** :
  - S'exécute **dans un processus serveur séparé**, isolé de l'agent.
  - Exposé selon le standard **Model Context Protocol**, donc réutilisable par n'importe quel client compatible MCP (LangGraph, Claude Desktop, Cursor, etc.), indépendamment du langage ou du framework de l'agent.

---

### 5. « Qu'est-ce qui circule entre ton client et ton serveur MCP, et par quel transport ? »
- **Transport** : `stdio` (entrée/sortie standard). Dans `agent.py`, `MultiServerMCPClient` lance `sys.executable mcp_exoplanets_server.py` en sous-processus et communique via `stdin` / `stdout`.
- **Messages échangés** : Des messages **JSON-RPC 2.0** :
  - À l'initialisation : négociation de capacités (`initialize`) et découverte des outils (`tools/list`, qui renvoie noms, descriptions et schémas JSON des paramètres).
  - À l'exécution : appels d'outils (`tools/call` avec nom du tool et arguments JSON) et réponses (`content` contenant le texte `str` retourné).

---

### 6. « Que fait ton system prompt, et quel comportement de l'agent impose-t-il ? »
Dans `agent.py` (`SYSTEM_PROMPT_FR` et `SYSTEM_PROMPT_EN`), le system prompt impose 4 règles strictes :
1. **Ordre d'appel des tools** : appeler `describe_catalog` en premier si la structure du catalogue n'est pas encore connue dans la conversation, puis enchaîner avec les tools spécialisés (`count_by_method`, `top_planets`, `search_exoplanets`, `habitable_candidates`), et n'appeler `make_dashboard` que si une visualisation est demandée.
2. **Interdiction d'halluciner** : chaque chiffre, nom de planète ou statistique cité doit provenir d'une sortie de tool.
3. **Gestion du hors-sujet** : refuser poliment de répondre si la question ne porte pas sur les exoplanètes.
4. **Format et langue** : réponse claire, structurée et dans la langue choisie (`fr` ou `en`).

---

### 7. « Relance la question de suivi sans la mémoire. Qu'est-ce qui casse ? »
- **Avec mémoire (`MemorySaver` + même `thread_id`)** :
  - Question 1 : *« Quelles sont les 5 exoplanètes tempérées les plus proches de la Terre ? »*
  - Question 2 (suivi) : *« Compare ces résultats avec le top 5 des plus grandes planètes détectées par Transit. »*
  - Grâce au `MemorySaver`, l'agent retrouve les 5 planètes tempérées de l'échange précédent dans l'état du graphe (`thread_id`) et effectue la comparaison.
- **Sans mémoire (ou avec un `thread_id` différent à chaque appel)** :
  - L'agent ne sait plus à quoi renvoie *« ces résultats »*. Il soit demande à l'utilisateur de préciser de quelles planètes il parle, soit relance une requête arbitraire qui ne correspond plus à la question précédente.

---

### 8. « Quelle différence y a-t-il entre appeler une API REST et appeler un tool MCP ? »
- **API REST** :
  - Interface HTTP classique (`GET`/`POST`, URL, headers, JSON) conçue pour des applications logicielles.
  - Le développeur doit coder explicitement chaque appel, gérer la documentation OpenAPI/Swagger à la main et adapter les schémas pour le LLM.
- **Tool MCP** :
  - Protocole standardisé **pour les agents IA**.
  - Le serveur **auto-décrit** ses outils (`tools/list` avec docstrings et JSON Schema) au client, qui les transmet automatiquement au LLM. Le transport peut être `stdio` (local sans port réseau) ou HTTP/SSE.

---

### 9. « Décris le chemin d'une question jusqu'au graphique affiché. »
1. **Interface (`app.py`)** : L'utilisateur saisit une question dans `st.chat_input` (ou clique sur une suggestion) et sélectionne la langue/thème.
2. **Agent (`agent.py`)** : `run_agent(question, thread_id, lang)` lance `MultiServerMCPClient` (qui démarre `mcp_exoplanets_server.py` via `sys.executable`) et exécute l'agent ReAct (`create_react_agent` + `Ollama llama3.2` + `MemorySaver`).
3. **Raisonnement & Tools** : Le LLM décide d'appeler un ou plusieurs tools MCP (requête SQL paramétrée via DuckDB sur `data/exoplanets.csv`) et/ou le tool local `make_dashboard` (`viz.py`).
4. **Visualisation (`viz.py` / `app.py`)** : `make_dashboard` génère la figure Plotly (4 sous-graphiques) et l'enregistre dans `assets/dashboard.html`. Dans l'onglet Dashboard de `app.py`, `build_dashboard_figure` affiche directement la figure interactive via `st.plotly_chart(...)` avec le thème sombre/clair et la langue choisis.

---

### 10. « Pourquoi as-tu choisi DuckDB pour lire ton jeu de données plutôt que pandas seul ? »
- **Requêtes SQL expressives et sûres** : DuckDB permet d'écrire des agrégations (`GROUP BY`, `ORDER BY`, `BETWEEN`, `ILIKE`) directement sur le fichier CSV avec des **paramètres liés (`?`)**, ce qui protège contre les injections SQL.
- **Performance et mémoire** : DuckDB exécute les requêtes en moteur vectorisé et colonnaire sans charger inutilement tout le CSV en mémoire Python sous forme d'objets pandas lourds.
- **Scalabilité** : Si le fichier grossit fortement, DuckDB sait filtrer et agréger en streaming ou sur disque (out-of-core), là où pandas seul risque le dépassement mémoire.

---

### 11. « Ton jeu passe de 1 000 à 1 000 000 de lignes : qu'est-ce qui change ? »
1. **Stockage & lecture** : Convertir `exoplanets.csv` en **Parquet** (format colonnaire compressé) ou en base **DuckDB** persistante indexée, afin d'éviter de re-parser le CSV à chaque appel de tool.
2. **Connexion serveur MCP** : Conserver une connexion ou un catalogue DuckDB déjà chargé au niveau du serveur au lieu de réouvrir et re-scanner le CSV à chaque invocation de tool.
3. **Visualisations (`viz.py`)** : Sur 1 000 000 de points, un scatter plot Plotly saturerait le navigateur. Il faut soit **échantillonner** (`sample`, déjà en place à 2 500 points max dans `viz.py`), soit **agréger** côté DuckDB (histogrammes 2D / heatmaps / moyennes par bin) avant d'envoyer les données à Plotly.
4. **Pagination / `LIMIT`** : Imposer strictement `LIMIT` dans tous les tools MCP (déjà plafonné à 25 dans `mcp_exoplanets_server.py`) pour ne jamais saturer le contexte du LLM.
