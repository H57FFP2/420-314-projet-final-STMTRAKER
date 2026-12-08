"""Test livrable 2 : sortie numérique marche/arrêt avec une DEL RGB (MicroPython).
Chaque couleur est une sortie numérique : allumée (1) ou éteinte (0).
Le rouge de la DEL est brisé : on utilise seulement le vert et le bleu.
"""
from machine import Pin
import time

ANODE_COMMUNE = False  # mettre True si la DEL s'allume à l'envers

bleu = Pin(7, Pin.OUT)  # D4
vert = Pin(6, Pin.OUT)  # D3


def allumer(v, b):
    """Allume chaque couleur (1) ou l'éteint (0)."""
    if ANODE_COMMUNE:  # anode commune : 0 = allumé
        v, b = 1 - v, 1 - b
    vert.value(v)
    bleu.value(b)


ETATS = (
    ("Bleu : sélection du bus", 0, 1),
    ("Vert : suivi, tout va bien", 1, 0),
    ("Bleu + vert : erreur", 1, 1),
)

try:
    for nom, v, b in ETATS:
        print(nom)
        allumer(v, b)
        time.sleep(1)
finally:
    allumer(0, 0)  # toujours éteinte à la fin, même avec Ctrl+C
    print("Éteinte")