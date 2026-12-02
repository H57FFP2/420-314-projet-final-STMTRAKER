"""Test livrable 2 : saisie et validation du numéro d'arrêt (MicroPython).
Avant de lancer : copier data/filtre/arrets.txt à la racine de l'ESP32.
"""


def chercher_arret(code):
    """Retourne (nom, lignes) si l'arrêt existe, sinon None."""
    with open("arrets.txt") as fichier:
        for ligne in fichier:
            morceaux = ligne.strip().split(";")
            if len(morceaux) == 3 and morceaux[0] == code:
                return morceaux[1], morceaux[2]
    return None


while True:
    code = input("Numéro de l'arrêt : ").strip()

    if not code.isdigit():
        print("[ERREUR] Chiffres seulement (ex. 52384)")
        continue

    try:
        arret = chercher_arret(code)
    except OSError:
        print("[ERREUR] arrets.txt absent sur l'ESP32")
        continue

    if arret is None:
        print("[ERREUR] Arrêt inconnu :", code)
    else:
        print("[OK]", arret[0], "- lignes :", arret[1])