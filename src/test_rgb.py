"""Test DEL RGB : bleu seulement."""
from machine import Pin
import time

bleu = Pin(7, Pin.OUT)  # D4

print("Bleu")
bleu.value(1)   # allume
time.sleep(3)
bleu.value(0)   # éteint

print("Fin")