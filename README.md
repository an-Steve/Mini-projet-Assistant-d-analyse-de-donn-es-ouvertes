# 🪐 AstroViz — Assistant d'analyse de données astronomiques

Assistant conversationnel d'analyse d'exoplanètes combinant un serveur **MCP** (`FastMCP` + `DuckDB`), un agent **ReAct** (`LangGraph` + `Ollama`), une visualisation **Plotly** et une interface **Streamlit** bilingue (FR/EN) avec thème sombre/clair.

---

## 1. Jeu de données

- **Source** : [NASA Exoplanet Archive — Planetary Systems Composite Parameters (`pscomppars`)](https://exoplanetarchive.ipac.caltech.edu/)
- **Licence** : Domaine public (données scientifiques NASA / Caltech)
- **Taille** : ~6 000+ exoplanètes confirmées, 15 colonnes (voir [`data/SOURCE.md`](data/SOURCE.md))
- **Script reproductible** : `python data/download_data.py`
- **Colonnes principales** :
  - `pl_name`, `hostname` : nom de l'exoplanète et de son étoile hôte
  - `discoverymethod`, `disc_year`, `disc_facility` : méthode, année et télescope de découverte
  - `pl_orbper`, `pl_rade`, `pl_bmasse`, `pl_eqt` : période orbitale (jours), rayon ($R_\oplus$), masse ($M_\oplus$), température d'équilibre (K)
  - `st_teff`, `st_rad`, `st_mass`, `sy_dist` : caractéristiques de l'étoile hôte et distance (parsecs)

---

## 2. Questions métier auxquelles le projet répond

1. **Évolution des détections** : Comment le nombre de découvertes d'exoplanètes et les méthodes utilisées (*Transit*, *Radial Velocity*, *Imaging*, etc.) ont-ils évolué depuis 1995 ?
2. **Extrêmes physiques** : Quelles sont les exoplanètes les plus massives, les plus grandes ou les plus chaudes selon la méthode de détection ?
3. **Mondes potentiellement tempérés** : Quelles exoplanètes confirmées présentent un rayon rocheux ($\le 2{,}5\,R_\oplus$) et une température d'équilibre tempérée ($180\text{–}320\text{ K}$), et à quelle distance se trouvent-elles ?

---

## 3. Architecture

![Architecture du projet](assets/architecture.png)

- **`mcp_exoplanets_server.py`** : serveur MCP (`FastMCP`) exposant 5 tools DuckDB paramétrés (`describe_catalog`, `count_by_method`, `top_planets`, `search_exoplanets`, `habitable_candidates`), retournant tous des `str`.
- **`viz.py`** : tool local `@tool` `make_dashboard` générant un tableau de bord Plotly à 4 graphiques enregistré dans `assets/dashboard.html`.
- **`agent.py`** : agent ReAct (`create_react_agent`) connecté au serveur MCP via `MultiServerMCPClient` (`sys.executable` + transport `stdio`), doté d'une mémoire `MemorySaver` et du modèle local `llama3.2` via Ollama.
- **`app.py`** : interface Streamlit complète avec :
  - **Mode Sombre / Mode Clair** : sélecteur dans la barre latérale adaptant dynamiquement le CSS de l'application (`#0b1020` vs `#f8fafc`) ainsi que les thèmes Plotly (`plotly_dark` vs `plotly_white`).
  - **Mode Français / Anglais (FR / EN)** : traduction complète de l'interface, des KPIs, des suggestions, des titres Plotly et du system prompt de l'agent ReAct.
  - **Chat IA (ReAct + MCP)** : historique de conversation, suggestions cliquables, trace des tools appelés (`etapes`) et diagnostic en direct d'Ollama.
  - **Dashboard Plotly interactif** : filtrable par méthode de détection avec export HTML (`assets/dashboard.html`).
  - **Explorateur de données** : recherche par planète/étoile, filtre par année et export CSV.
- **`QUESTIONS_ORALES.md`** : réponses préparées aux 11 questions de la section 7 du sujet.
- **`BASE_DE_DONNEES.md`** & **`rapport.pdf`** : justification détaillée du jeu de données NASA et rapport complet du projet.

---

## 4. Aperçu de l'interface (Dark/Light & FR/EN)

### Mode Sombre — Français (Chat IA & KPIs)
![Interface Dark FR](assets/ui_dark_fr.png)

### Mode Clair — Anglais (Interface bilingue)
![Interface Light EN](assets/ui_light_en.png)

### Dashboard Plotly interactif (4 graphiques)
![Dashboard Plotly](assets/ui_dashboard.png)

---

## 5. Installation

```bash
pip install -r requirements.txt
ollama pull llama3.2
```

*(Optionnel : exécuter `python data/download_data.py` pour rafraîchir le catalogue depuis la NASA.)*

---

## 6. Lancement

1. Démarrer Ollama en arrière-plan :
   ```bash
   ollama serve
   ```
2. Lancer l'interface Streamlit :
   ```bash
   python -m streamlit run app.py
   ```

---

## 7. Exemples de questions testées

1. **Question simple** : *« Combien d'exoplanètes ont été découvertes par méthode depuis 2010 ? »*
   - Tool appelé : `describe_catalog()` puis `count_by_method(min_year=2010)`
   - Réponse : répartition exacte dominée par *Transit* (Kepler/TESS) suivi de *Radial Velocity* et *Microlensing*.
2. **Question multi-tools** : *« Quelles sont les 5 exoplanètes tempérées les plus proches, et compare avec le top 5 des plus grandes planètes par Transit ? »*
   - Tools appelés : `habitable_candidates(limit=5)` et `top_planets(metric="pl_rade", order="DESC", limit=5, discoverymethod="Transit")`.
3. **Question de suivi (mémoire `thread_id`)** : *« Génère un dashboard Plotly pour la méthode Transit. »*
   - Tool appelé : `make_dashboard(discoverymethod="Transit")`, produisant `assets/dashboard.html`.

---

## 8. Limites connues

- **Biais observationnels** : le catalogue reflète la sensibilité des instruments (Kepler/TESS favorisent les planètes proches de leur étoile à courte période).
- **Valeurs manquantes** : certaines planètes n'ont pas de température d'équilibre (`pl_eqt`) ou de masse (`pl_bmasse`) mesurée.
- **Modèle local** : les performances de tool-calling dépendent du modèle Ollama utilisé (`llama3.2` peut parfois nécessiter un prompt strict pour respecter les noms de colonnes exacts).
