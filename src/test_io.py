from machine import Pin, ADC, PWM, SoftI2C
import time

potentiometre = ADC(Pin(1))
potentiometre.atten(ADC.ATTN_11DB)

bouton = Pin(5, Pin.IN, Pin.PULL_UP)

lumiere_del = PWM(Pin(8), freq=1000)
bus_i2c = SoftI2C(sda=Pin(11), scl=Pin(12), freq=400000)

DELAI_ANTI_REBOND = 40
DELAI_DOUBLE_APPUIS = 350

dernier_etat_bouton = 1
moment_dernier_rebond = 0
moment_dernier_clic = 0
compteur_clics = 0


def lire_potentiometre_moyenne(nombre_mesures=8):
    somme = 0
    for _ in range(nombre_mesures):
        somme += potentiometre.read()
    return somme // nombre_mesures


def regler_intensite_pourcentage(pourcentage):
    pourcentage = max(0, min(100, pourcentage))
    valeur_pwm = int((pourcentage / 100) * 65535)
    lumiere_del.duty_u16(valeur_pwm)


def tester_sorties_une_fois():
    print("=== Test sorties ===")
    adresses_detectees = [hex(adresse) for adresse in bus_i2c.scan()]
    print("Adresses détectées sur le bus :", adresses_detectees)
    for niveau in (0, 33, 67, 100, 0):
        regler_intensite_pourcentage(niveau)
        print(f"Intensité lumineuse : {niveau}%")
        time.sleep_ms(300)


def executer_boucle_entrees_sorties():
    global dernier_etat_bouton, moment_dernier_rebond, moment_dernier_clic, compteur_clics
    print("=== Boucle entrées / sorties (Ctrl+C pour arrêter) ===")
    moment_dernier_affichage = time.ticks_ms()

    while True:
        maintenant = time.ticks_ms()
        valeur_potentiometre = lire_potentiometre_moyenne()

        etat_actuel_bouton = bouton.value()
        temps_depuis_rebond = time.ticks_diff(maintenant, moment_dernier_rebond)
        if (
            etat_actuel_bouton != dernier_etat_bouton
            and temps_depuis_rebond > DELAI_ANTI_REBOND
        ):
            moment_dernier_rebond = maintenant
            dernier_etat_bouton = etat_actuel_bouton
            if etat_actuel_bouton == 0:
                temps_depuis_clic = time.ticks_diff(maintenant, moment_dernier_clic)
                if compteur_clics == 0 or temps_depuis_clic > DELAI_DOUBLE_APPUIS:
                    compteur_clics = 1
                    moment_dernier_clic = maintenant
                else:
                    compteur_clics = 2

        temps_depuis_attente_clic = time.ticks_diff(maintenant, moment_dernier_clic)
        if compteur_clics == 1 and temps_depuis_attente_clic > DELAI_DOUBLE_APPUIS:
            print(f"[BOUTON] Appui simple | Potentiomètre : {valeur_potentiometre}")
            compteur_clics = 0
        elif compteur_clics == 2:
            print(
                f"[BOUTON] Double appui rapide | Potentiomètre : {valeur_potentiometre}"
            )
            compteur_clics = 0

        temps_depuis_affichage = time.ticks_diff(maintenant, moment_dernier_affichage)
        if temps_depuis_affichage >= 500:
            moment_dernier_affichage = maintenant
            pourcentage_estime = (valeur_potentiometre / 4095) * 100
            regler_intensite_pourcentage(pourcentage_estime)
            print(
                f"[POTENTIOMÈTRE] Valeur={valeur_potentiometre} (~{pourcentage_estime:.0f}%)"
            )

        time.sleep_ms(10)


if __name__ == "__main__":
    tester_sorties_une_fois()
    executer_boucle_entrees_sorties()
