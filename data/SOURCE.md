# Source des données — NASA Exoplanet Archive

- **Jeu de données** : Planetary Systems Composite Parameters (`pscomppars`) — Exoplanètes confirmées
- **Source officielle** : NASA Exoplanet Archive (Caltech / IPAC)
- **URL d'origine** : https://exoplanetarchive.ipac.caltech.edu/
- **URL de requête TAP utilisée** : `https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+pl_name,hostname,discoverymethod,disc_year,disc_facility,pl_orbper,pl_rade,pl_bmasse,pl_eqt,st_teff,st_rad,st_mass,sy_dist,sy_snum,sy_pnum+from+pscomppars&format=csv`
- **Date de récupération** : 2026-12-11
- **Licence** : Domaine public (données scientifiques NASA / Caltech, citation recommandée : NASA Exoplanet Archive)
- **Données personnelles** : Aucune (données purement astrophysiques)

## Description des colonnes

| Colonne | Description | Unité |
|---|---|---|
| `pl_name` | Nom de l'exoplanète | - |
| `hostname` | Nom de l'étoile hôte | - |
| `discoverymethod` | Méthode de découverte (Transit, Radial Velocity, Imaging, etc.) | - |
| `disc_year` | Année de publication de la découverte | année |
| `disc_facility` | Observatoire ou télescope de découverte (Kepler, TESS, etc.) | - |
| `pl_orbper` | Période orbitale de la planète | jours |
| `pl_rade` | Rayon de la planète (en rayons terrestres) | $R_\oplus$ |
| `pl_bmasse` | Masse de la planète (en masses terrestres) | $M_\oplus$ |
| `pl_eqt` | Température d'équilibre estimée | K |
| `st_teff` | Température effective de l'étoile hôte | K |
| `st_rad` | Rayon de l'étoile hôte (en rayons solaires) | $R_\odot$ |
| `st_mass` | Masse de l'étoile hôte (en masses solaires) | $M_\odot$ |
| `sy_dist` | Distance du système stellaire par rapport à la Terre | parsec (pc) |
| `sy_snum` | Nombre d'étoiles dans le système | - |
| `sy_pnum` | Nombre de planètes confirmées dans le système | - |

## Limites et biais connus

1. **Biais observationnel** : La méthode du *Transit* (Kepler, TESS) favorise la détection de planètes proches de leur étoile (courte période orbitale) et de grande taille, tandis que la *Vitesse Radiale* favorise les planètes massives.
2. **Valeurs manquantes** : Certaines grandeurs physiques (`pl_eqt`, `pl_bmasse`, `pl_rade`, `sy_dist`) ne sont pas mesurables pour toutes les planètes selon la méthode de détection utilisée.
3. **Paramètres composites** : La table `pscomppars` combine les meilleurs paramètres disponibles issus de différentes études pour obtenir un catalogue aussi complet que possible, ce qui peut introduire de légères hétérogénéités de mesure.
