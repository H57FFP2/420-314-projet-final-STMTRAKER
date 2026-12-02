"""Filtre les fichiers GTFS de la STM pour garder seulement nos arrêts.
À rouler sur le PC (pas sur l'ESP32), depuis la racine du projet :
    python outils/filtrer_gtfs.py
"""
import csv
import os
from datetime import date

ARRETS_VOULUS = ["51464", "54151", "60304"]  # numéros écrits sur le poteau de l'arrêt
GTFS = "data/gtfs/"
SORTIE = "data/filtre/"


def lire(nom_fichier):
    """Lit un fichier GTFS ligne par ligne (chaque ligne = un dictionnaire)."""
    with open(GTFS + nom_fichier, encoding="utf-8-sig") as fichier:
        yield from csv.DictReader(fichier)


# 1. Nos arrêts : stop_id -> (code, nom)
arrets = {}
for a in lire("stops.txt"):
    if a["stop_code"] in ARRETS_VOULUS:
        arrets[a["stop_id"]] = (a["stop_code"], a["stop_name"])

# 2. Numéro affiché de chaque ligne de bus
lignes = {r["route_id"]: r["route_short_name"] for r in lire("routes.txt")}

# 3. Jours où roule chaque service valide aujourd'hui : S = semaine, A = samedi, D = dimanche
aujourdhui = date.today().strftime("%Y%m%d")
jours = {}
for c in lire("calendar.txt"):
    if c["start_date"] <= aujourdhui <= c["end_date"]:
        jours[c["service_id"]] = (
            ("S" if c["monday"] == "1" else "")
            + ("A" if c["saturday"] == "1" else "")
            + ("D" if c["sunday"] == "1" else "")
        )

# 4. Chaque trajet : trip_id -> (ligne, jours)
trajets = {}
for t in lire("trips.txt"):
    if t["service_id"] in jours:
        trajets[t["trip_id"]] = (lignes[t["route_id"]], jours[t["service_id"]])

# 5. Heures de passage à nos arrêts, en minutes depuis minuit
horaires = {}  # (code, ligne, jour) -> [minutes]
for p in lire("stop_times.txt"):
    if p["stop_id"] in arrets and p["trip_id"] in trajets:
        code = arrets[p["stop_id"]][0]
        ligne, jours_trajet = trajets[p["trip_id"]]
        heures, minutes = p["departure_time"].split(":")[:2]
        for jour in jours_trajet:
            horaires.setdefault((code, ligne, jour), []).append(int(heures) * 60 + int(minutes))

# 6. Écriture des petits fichiers pour l'ESP32
os.makedirs(SORTIE, exist_ok=True)

with open(SORTIE + "arrets.txt", "w", encoding="utf-8") as f:  # code;nom;lignes
    for code, nom in arrets.values():
        lignes_arret = sorted({l for (c, l, j) in horaires if c == code})
        f.write(f"{code};{nom};{','.join(lignes_arret)}\n")

with open(SORTIE + "horaires.txt", "w", encoding="utf-8") as f:  # code;ligne;jour;minutes
    for (code, ligne, jour), liste in sorted(horaires.items()):
        f.write(f"{code};{ligne};{jour};{' '.join(str(m) for m in sorted(liste))}\n")

print("OK :", len(arrets), "arrêt(s) écrits dans", SORTIE)