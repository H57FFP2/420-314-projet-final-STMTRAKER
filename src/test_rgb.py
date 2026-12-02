"""Test livrable 2 : sortie numérique marche/arrêt avec une DEL RGB (MicroPython).
Chaque couleur est une sortie numérique : allumée (1) ou éteinte (0).
"""
from machine import Pin
import time

ANODE_COMMUNE = False  # mettre True si la DEL s'allume à l'envers

rouge = Pin(6, Pin.OUT)  # D3
vert = Pin(7, Pin.OUT)   # D4
bleu = Pin(9, Pin.OUT)   # D6


def allumer(r, v, b):
    """Allume chaque couleur (1) ou l'éteint (0)."""
    if ANODE_COMMUNE:  # anode commune : 0 = allumé
        r, v, b = 1 - r, 1 - v, 1 - b
    rouge.value(r)
    vert.value(v)
    bleu.value(b)


ETATS = (
    ("Rouge : erreur", 1, 0, 0),
    ("Vert : suivi, tout va bien", 0, 1, 0),
    ("Bleu : sélection du bus", 0, 0, 1),
    ("Éteinte", 0, 0, 0),
)

for nom, r, v, b in ETATS:
    print(nom)
    allumer(r, v, b)
    time.sleep(1)