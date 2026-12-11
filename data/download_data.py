"""Script reproductible pour télécharger le catalogue NASA Exoplanet Archive (pscomppars)."""

import os
import urllib.request

URL = (
    "https://exoplanetarchive.ipac.caltech.edu/TAP/sync?"
    "query=select+pl_name,hostname,discoverymethod,disc_year,disc_facility,"
    "pl_orbper,pl_rade,pl_bmasse,pl_eqt,st_teff,st_rad,st_mass,"
    "sy_dist,sy_snum,sy_pnum+from+pscomppars&format=csv"
)

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(DATA_DIR, "exoplanets.csv")


def main() -> None:
    print(f"Téléchargement depuis NASA Exoplanet Archive vers {OUTPUT_PATH}...")
    urllib.request.urlretrieve(URL, OUTPUT_PATH)
    size_kb = os.path.getsize(OUTPUT_PATH) / 1024
    print(f"Téléchargement terminé ({size_kb:.1f} Ko).")


if __name__ == "__main__":
    main()
