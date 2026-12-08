"""Test simple de l'écran OLED 128x32 (SSD1306) en I2C.
Avant de lancer : copier ssd1306.py à la racine de l'ESP32.
Branchement : VCC -> 3.3V, GND -> GND, SDA -> A4 (GPIO11), SCL -> A5 (GPIO12)
"""
from machine import Pin, I2C
import time
from ssd1306 import SSD1306_I2C

LARGEUR = 128
HAUTEUR = 32

# 1. Recherche de l'écran sur le bus I2C
i2c = I2C(0, sda=Pin(11), scl=Pin(12), freq=100000)
adresses = i2c.scan()
print("Adresses I2C trouvées :", [hex(a) for a in adresses])

if 0x3C in adresses:
    adresse = 0x3C
elif 0x3D in adresses:
    adresse = 0x3D
else:
    raise SystemExit("[ERREUR] Écran introuvable : vérifier VCC, GND, SDA, SCL")

ecran = SSD1306_I2C(LARGEUR, HAUTEUR, i2c, adresse)
print("[OK] Écran trouvé à", hex(adresse))

# 2. Texte : police 8x8 pixels -> 16 caracteres par ligne, 4 lignes
#    Attention : pas d'accents (é, à...), la police est ASCII seulement
ecran.fill(0)                      # tout effacer (0 = noir)
ecran.text("STM Tracker", 0, 0)    # (texte, x, y)
ecran.text("Ligne 2", 0, 8)
ecran.text("Ligne 3", 0, 16)
ecran.text("Ligne 4", 0, 24)
ecran.show()                       # rien n'apparait tant qu'on n'appelle pas show()
print("Test texte")
time.sleep(3)

# 3. Formes : contour, rectangle plein, ligne
ecran.fill(0)
ecran.rect(0, 0, LARGEUR, HAUTEUR, 1)   # contour de l'écran
ecran.fill_rect(4, 4, 20, 24, 1)        # rectangle plein
ecran.line(30, 4, 120, 28, 1)           # ligne en diagonale
ecran.show()
print("Test formes")
time.sleep(3)

# 4. Couleurs inversées puis retour normal
ecran.invert(1)
print("Test inversion")
time.sleep(2)
ecran.invert(0)

# 5. Compteur mis à jour chaque seconde, sans bloquer (ticks_ms)
print("Compteur (Ctrl+C pour arrêter)")
debut = time.ticks_ms()
dernier_affichage = 0
while True:
    maintenant = time.ticks_ms()
    if time.ticks_diff(maintenant, dernier_affichage) >= 1000:
        dernier_affichage = maintenant
        secondes = time.ticks_diff(maintenant, debut) // 1000
        ecran.fill(0)
        ecran.text("Bus 43", 0, 0)
        ecran.text("Dans " + str(secondes) + " s", 0, 16)
        ecran.show()
    time.sleep_ms(10)