"""STM Tracker : affiche le prochain bus à un arrêt de la STM.
Fichiers à mettre à la racine de l'ESP32 : main.py, ssd1306.py, arrets.txt
"""
from machine import Pin, I2C, ADC
import time
from ssd1306 import SSD1306_I2C

# ---------- Réglages ----------
BROCHE_SDA = 11           # A4 : écran
BROCHE_SCL = 12           # A5 : écran
BROCHE_POT = 1            # A0 : potentiomètre
LARGEUR = 128
HAUTEUR = 32
CARACTERES_MAX = 16       # 128 pixels / 8 pixels par lettre
NOMBRE_LECTURES = 16      # lectures du potentiomètre pour faire une moyenne

# Direction des bus à chaque arrêt (code de l'arrêt -> direction)
DIRECTIONS = {
    "51464": "Est",
    "54151": "Ouest",
    "60304": "Ouest",
}


# ---------- Écran ----------
def initialiser_ecran():
    """Cherche l'écran sur le bus I2C. Retourne l'écran, ou None s'il est absent."""
    i2c = I2C(0, sda=Pin(BROCHE_SDA), scl=Pin(BROCHE_SCL), freq=100000)
    adresses = i2c.scan()
    for adresse in (0x3C, 0x3D):
        if adresse in adresses:
            return SSD1306_I2C(LARGEUR, HAUTEUR, i2c, adresse)
    return None


def afficher(ligne1, ligne2="", ligne3="", ligne4=""):
    """Écrit 4 lignes à l'écran. Si l'écran est absent, écrit dans le terminal."""
    lignes = (ligne1, ligne2, ligne3, ligne4)
    if ecran is None:
        print(" | ".join(lignes))
        return
    try:
        ecran.fill(0)                                   # tout effacer
        for numero, texte in enumerate(lignes):         # numero = 0, 1, 2, 3
            ecran.text(texte[:CARACTERES_MAX], 0, numero * 8)   # 8 pixels par ligne
        ecran.show()
    except OSError:
        print("[ERREUR] L'écran ne répond plus : vérifier les fils")


# ---------- Arrêts ----------
def lire_arrets():
    """Lit arrets.txt. Retourne une liste de (code, nom, lignes de bus)."""
    arrets = []
    with open("arrets.txt") as fichier:
        for ligne in fichier:
            morceaux = ligne.strip().split(";")
            if len(morceaux) == 3:
                code, nom, lignes_bus = morceaux
                arrets.append((code, nom, lignes_bus))
    return arrets


def afficher_arret(index):
    """Affiche l'arrêt numéro index (0 = le premier de la liste)."""
    code, nom, lignes_bus = arrets[index]
    direction = DIRECTIONS.get(code, "?")    # "?" si l'arrêt est pas dans DIRECTIONS
    position = "Arret " + str(index + 1) + "/" + str(len(arrets))
    afficher(position, code, "Bus " + lignes_bus, "Direction " + direction)
    print(position, ":", nom)                # le nom va juste dans le terminal


# ---------- Potentiomètre ----------
def lire_potentiometre():
    """Retourne la position du potentiomètre, de 0 à 4095 (moyenne de plusieurs lectures)."""
    somme = 0
    for _ in range(NOMBRE_LECTURES):
        somme += potentiometre.read()
    return somme // NOMBRE_LECTURES


def arret_selon_potentiometre():
    """Coupe le tour du potentiomètre en zones égales : une zone par arrêt."""
    valeur = lire_potentiometre()
    return valeur * len(arrets) // 4096      # 3 arrêts -> 0, 1 ou 2


# ---------- Programme principal ----------
potentiometre = ADC(Pin(BROCHE_POT))
potentiometre.atten(ADC.ATTN_11DB)          # pour lire de 0 à 3,3 V

ecran = initialiser_ecran()
if ecran is None:
    print("[ERREUR] Écran introuvable : vérifier VCC, GND, SDA, SCK")

afficher("STM Tracker", "Demarrage...")
time.sleep(1)

try:
    arrets = lire_arrets()
except OSError:               # le fichier est pas sur l'ESP32
    arrets = []

if len(arrets) == 0:
    afficher("ERREUR", "arrets.txt", "absent ou vide")
    raise SystemExit

print("Arrêts disponibles :")
for code, nom, lignes_bus in arrets:
    print(" ", code, "- bus", lignes_bus, "-", DIRECTIONS.get(code, "?"))

index = arret_selon_potentiometre()
afficher_arret(index)

while True:
    nouvel_index = arret_selon_potentiometre()
    if nouvel_index != index:        # on redessine seulement si l'arrêt a changé
        index = nouvel_index
        afficher_arret(index)
    time.sleep_ms(50)