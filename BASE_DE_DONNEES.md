# Choix de la base de données — NASA Exoplanet Archive (`pscomppars`)

## 1. Présentation générale

Pour ce projet d'assistant d'analyse de données ouvertes sur le thème de l'**astronomie**, nous avons retenu le catalogue officiel **NASA Exoplanet Archive — Planetary Systems Composite Parameters (`pscomppars`)**.

- **URL officielle** : https://exoplanetarchive.ipac.caltech.edu/
- **Fichier local** : `data/exoplanets.csv` (téléchargeable de manière reproductible via `python data/download_data.py`)
- **Date de récupération** : 2026-12-11
- **Licence** : Domaine public (données scientifiques NASA / Caltech / IPAC)
- **Volume** : Plus de 6 000 exoplanètes confirmées et 15 colonnes astrophysiques exploitables (largement au-dessus du seuil minimal de 500 lignes et 5 colonnes).
- **Données personnelles** : Aucune donnée nominative ou identifiante (données purement physiques et orbitales).

---

## 2. Justification selon les critères de qualité

### Pertinence
Ce jeu de données répond à un besoin concret d'exploration scientifique : permettre à un étudiant, un passionné d'astronomie ou un chercheur d'interroger le catalogue des exoplanètes confirmées en langage naturel (ex. trouver des mondes tempérés proches, comparer les performances de Kepler et TESS, ou identifier les géantes gazeuses les plus chaudes).

### Couverture
- **Période couverte** : Des premières détections historiques (début des années 1990, notamment 51 Pegasi b en 1995) jusqu'aux découvertes les plus récentes (2025/2026).
- **Périmètre** : Toutes les exoplanètes confirmées par la communauté astronomique internationale et validées dans le catalogue composite de la NASA.

### Description des variables principales
| Colonne | Signification | Unité |
|---|---|---|
| `pl_name` | Nom de l'exoplanète | - |
| `hostname` | Nom de l'étoile hôte | - |
| `discoverymethod` | Méthode de détection (*Transit*, *Radial Velocity*, *Imaging*, *Microlensing*, etc.) | - |
| `disc_year` | Année de découverte | année |
| `disc_facility` | Télescope ou observatoire (*Kepler*, *TESS*, *La Silla*, etc.) | - |
| `pl_orbper` | Période orbitale | jours |
| `pl_rade` | Rayon planétaire | $R_\oplus$ (rayons terrestres) |
| `pl_bmasse` | Masse planétaire | $M_\oplus$ (masses terrestres) |
| `pl_eqt` | Température d'équilibre estimée | K |
| `st_teff`, `st_rad`, `st_mass` | Température (K), rayon ($R_\odot$) et masse ($M_\odot$) de l'étoile hôte | K, $R_\odot$, $M_\odot$ |
| `sy_dist` | Distance du système par rapport à la Terre | parsec (pc) |
| `sy_snum`, `sy_pnum` | Nombre d'étoiles et de planètes dans le système | - |

### Limites et biais identifiés
1. **Biais observationnel** : La méthode du *Transit* (Kepler, TESS) détecte préférentiellement des planètes de grande taille et très proches de leur étoile (courte période orbitale), car la probabilité géométrique d'alignement y est plus forte.
2. **Valeurs manquantes** : Toutes les grandeurs physiques ne sont pas mesurables pour chaque planète (par exemple, `pl_bmasse` manque souvent pour les planètes détectées uniquement par Transit sans suivi par vitesse radiale, et `pl_eqt` dépend de modèles d'albédo).
3. **Hétérogénéité composite** : La table `pscomppars` fusionne les meilleures mesures issues de plusieurs publications pour maximiser la complétude.

### Nettoyage effectué
1. **Déduplication sur `pl_name`** : garantit l'unicité de chaque planète.
2. **Filtrage des valeurs nulles critiques (`pl_name`, `discoverymethod`)** : assure l'intégrité des agrégations par méthode.
3. **Typage numérique et filtrage positif (`pl_rade > 0`, `pl_orbper > 0`)** : indispensable pour les graphiques en échelle logarithmique dans Plotly.

---

## 3. Questions d'analyse permises par ce jeu de données

1. *Comment les découvertes d'exoplanètes et leurs méthodes de détection ont-elles évolué au fil des années ?*
2. *Quelles sont les exoplanètes les plus extrêmes (rayon, masse, température, période) selon chaque méthode ?*
3. *Quelles exoplanètes potentiellement rocheuses et tempérées ($180\text{–}320\text{ K}$, $R \le 2{,}5\,R_\oplus$) sont les plus proches de la Terre ?*
