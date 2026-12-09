"""Test DEL blanche (sortie PWM) : 0 %, 33 %, 67 %, puis 100 %."""
from machine import Pin, PWM
import time

del_blanche = PWM(Pin(8), freq=1000)  # D5

for pourcentage in (0, 33, 67, 100):
    print("Intensité :", pourcentage, "%")
    del_blanche.duty_u16(pourcentage * 65535 // 100)  # 0 à 65535
    time.sleep(2)

del_blanche.duty_u16(0)  # éteint
print("Fin")