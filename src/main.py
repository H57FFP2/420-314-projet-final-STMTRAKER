# STM Tracker : affiche le temps avant le prochain bus à un arrêt de la STM.
# Fichiers à mettre sur l'ESP32 : main.py, ssd1306.py, arrets.txt, horaires.txt, wifi_config.py
from machine import Pin, I2C, ADC, PWM
import time
import network
import ntptime
from ssd1306 import SSD1306_I2C

# ---------- Réglages ----------
DECALAGE_MONTREAL = -5   # heures par rapport à l'heure UTC : -5 en hiver, -4 en été
ANODE_COMMUNE = True     # notre module RGB : 0 = allumé, 1 = éteint (mettre False si c'est l'inverse)

# Type d'horaire de chaque jour : lundi à vendredi = "S", samedi = "A", dimanche = "D"
JOURS = "SSSSSAD"

# Direction des bus à chaque arrêt
DIRECTIONS = {"51464": "Est", "54151": "Ouest", "60304": "Ouest"}

# Couleur de la DEL RGB dans chaque mode : (rouge, vert, bleu), 1 = allumé
COULEURS = {
    "choix_arret": (0, 0, 0),   # éteinte
    "choix_bus": (1, 1, 0),     # orange (rouge + vert)
    "suivi": (0, 0, 1),         # bleu
}

# ---------- Branchements ----------
del_rouge = Pin(6, Pin.OUT)                        # D3
del_verte = Pin(7, Pin.OUT)                        # D4
del_bleue = Pin(9, Pin.OUT)                        # D6
del_blanche = PWM(Pin(8), freq=1000, duty_u16=0)   # D5
potentiometre = ADC(Pin(1))                        # A0
potentiometre.atten(ADC.ATTN_11DB)                 # pour lire de 0 à 3,3 V
bouton = Pin(5, Pin.IN, Pin.PULL_UP)               # D2 (0 = enfoncé)

# Écran : SDA sur A4, SCK sur A5
i2c = I2C(0, sda=Pin(11), scl=Pin(12), freq=100000)
adresses = i2c.scan()
if 0x3C in adresses:
    ecran = SSD1306_I2C(128, 32, i2c, 0x3C)
elif 0x3D in adresses:
    ecran = SSD1306_I2C(128, 32, i2c, 0x3D)
else:
    ecran = None
    print("[ERREUR] Écran introuvable : vérifier VCC, GND, SDA, SCK")


# ---------- Écran ----------
def afficher(ligne1, ligne2="", ligne3="", ligne4=""):
    # Écrit 4 lignes à l'écran (16 lettres max par ligne)
    lignes = (ligne1, ligne2, ligne3, ligne4)
    if ecran is None:                          # pas d'écran : on écrit dans le terminal
        print(" | ".join(lignes))
        return
    try:
        ecran.fill(0)                          # tout effacer
        for i in range(4):
            ecran.text(lignes[i][:16], 0, i * 8)   # une ligne = 8 pixels de haut
        ecran.show()
    except OSError:
        print("[ERREUR] L'écran ne répond plus : vérifier les fils")


def afficher_arret(index):
    code, nom, lignes_bus = arrets[index]
    position = "Arret " + str(index + 1) + "/" + str(len(arrets))
    afficher(position, code, "Bus " + lignes_bus, "Direction " + DIRECTIONS.get(code, "?"))
    print(position, ":", nom)                  # le nom va juste dans le terminal


def afficher_bus(index):
    position = "Bus " + str(index + 1) + "/" + str(len(liste_bus))
    afficher("Arret " + code_choisi, position, "Ligne " + liste_bus[index],
             "Direction " + DIRECTIONS.get(code_choisi, "?"))
    print(position, ":", liste_bus[index])


def afficher_suivi(code, ligne):
    # Affiche le temps avant le prochain bus et le retourne (None = inconnu)
    global dernier_suivi
    titre = "Ligne " + ligne + " " + DIRECTIONS.get(code, "?")
    attente = None
    if not heure_ok:
        lignes = (titre, "Arret " + code, "ERREUR", "Heure inconnue")
    else:
        jour, maintenant = heure_montreal()
        attente = minutes_avant_prochain_bus(code, ligne, jour, maintenant)
        if attente is None:
            lignes = (titre, "Arret " + code, "Aucun bus", "aujourd'hui")
        else:
            lignes = (titre, "Arret " + code,
                      "Prochain: " + texte_heure(maintenant + attente),
                      "Dans " + str(attente) + " min")
    if lignes != dernier_suivi:                # on redessine juste si le texte a changé
        dernier_suivi = lignes
        afficher(lignes[0], lignes[1], lignes[2], lignes[3])
        print(" | ".join(lignes), "| DEL blanche", intensite(attente), "%")
    return attente


# ---------- DEL ----------
def allumer_rgb(rouge, vert, bleu):
    if ANODE_COMMUNE:                          # module inversé : on inverse chaque couleur
        rouge, vert, bleu = 1 - rouge, 1 - vert, 1 - bleu
    del_rouge.value(rouge)
    del_verte.value(vert)
    del_bleue.value(bleu)


def regler_del_blanche(pourcentage):
    del_blanche.duty_u16(pourcentage * 65535 // 100)   # le PWM va de 0 à 65535


def intensite(minutes):
    # % de la DEL blanche selon le temps restant (tableau du README)
    if minutes is None or minutes >= 15:
        return 0
    if minutes <= 1:
        return 100
    return round((15 - minutes) * 100 / 15)    # 10 min -> 33 %, 5 min -> 67 %


def changer_mode(nouveau_mode):
    global mode
    mode = nouveau_mode
    rouge, vert, bleu = COULEURS[mode]
    allumer_rgb(rouge, vert, bleu)
    regler_del_blanche(0)                      # la DEL blanche s'allume juste en suivi


def erreur_fichier(nom_fichier):
    # Fichier absent ou vide : message + DEL rouge, et on reste là sans planter
    afficher("ERREUR", nom_fichier, "absent ou vide")
    print("[ERREUR]", nom_fichier, "absent ou vide")
    allumer_rgb(1, 0, 0)
    while True:
        time.sleep(1)


# ---------- Potentiomètre et bouton ----------
def zone_potentiometre(nombre_choix):
    # Coupe le tour du potentiomètre en zones égales : retourne 0, 1, 2...
    somme = 0
    for i in range(16):                        # moyenne de 16 lectures = valeur stable
        somme += potentiometre.read()
    return (somme // 16) * nombre_choix // 4096


dernier_etat = bouton.value()   # état du bouton au dernier tour
moment_changement = 0           # quand le bouton a changé d'état la dernière fois
clic_en_attente = False         # True = un 1er clic attend de savoir s'il est simple ou double
moment_clic = 0                 # quand le 1er clic a eu lieu


def lire_bouton():
    # Retourne 0 = rien, 1 = clic simple, 2 = double clic
    global dernier_etat, moment_changement, clic_en_attente, moment_clic
    maintenant = time.ticks_ms()
    resultat = 0

    # Un 1er clic attend depuis plus de 400 ms sans 2e clic : c'est un clic simple
    if clic_en_attente and time.ticks_diff(maintenant, moment_clic) > 400:
        clic_en_attente = False
        resultat = 1

    # Le bouton a changé d'état (on ignore les rebonds de moins de 30 ms)
    etat = bouton.value()
    if etat != dernier_etat and time.ticks_diff(maintenant, moment_changement) >= 30:
        dernier_etat = etat
        moment_changement = maintenant
        if etat == 0:                          # le bouton vient d'être enfoncé
            if clic_en_attente:                # 2e clic assez vite : double clic
                clic_en_attente = False
                resultat = 2
            else:                              # 1er clic : on attend de voir s'il y en a un 2e
                clic_en_attente = True
                moment_clic = maintenant
    return resultat


# ---------- Fichiers ----------
def lire_arrets():
    # arrets.txt : "code;nom;lignes" -> liste de (code, nom, "43,49,380")
    arrets = []
    with open("arrets.txt") as fichier:
        for ligne in fichier:
            morceaux = ligne.strip().split(";")
            if len(morceaux) == 3:
                code, nom, lignes_bus = morceaux
                liste = sorted(lignes_bus.split(","), key=int)   # bus en ordre : 43, 49, 380
                arrets.append((code, nom, ",".join(liste)))
    return arrets


def lire_horaires():
    # horaires.txt : "code;ligne;jour;passages" -> {(code, ligne, jour): [passages]}
    # Un passage = minutes depuis minuit (14h32 -> 872)
    horaires = {}
    with open("horaires.txt") as fichier:
        for texte in fichier:
            morceaux = texte.strip().split(";")
            if len(morceaux) == 4:
                code, ligne, jour, passages = morceaux
                horaires[(code, ligne, jour)] = [int(m) for m in passages.split()]
    return horaires


# ---------- Heure et prochain bus ----------
def regler_heure():
    # Se connecte au WiFi et met l'ESP32 à l'heure. Retourne True si ça marche.
    try:
        from wifi_config import WIFI_NOM, WIFI_MOT_DE_PASSE
    except ImportError:
        print("[ERREUR] wifi_config.py absent sur l'ESP32")
        return False

    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)
    if not wifi.isconnected():
        try:
            wifi.disconnect()                  # arrête un ancien essai (il continue après un Ctrl+D)
            wifi.connect(WIFI_NOM, WIFI_MOT_DE_PASSE)
        except OSError as erreur:
            print("[ERREUR] WiFi :", erreur)
            return False
        debut = time.ticks_ms()
        while not wifi.isconnected():          # on attend 15 secondes max
            if time.ticks_diff(time.ticks_ms(), debut) > 15000:
                print("[ERREUR] WiFi : connexion impossible a", WIFI_NOM)
                return False
            time.sleep_ms(200)
    print("[OK] WiFi connecté")

    for essai in range(3):                     # le serveur d'heure répond pas toujours du 1er coup
        try:
            ntptime.settime()                  # demande l'heure (UTC) sur Internet
            return True
        except OSError:
            time.sleep(1)
    print("[ERREUR] Impossible d'avoir l'heure sur Internet")
    return False


def heure_montreal():
    # Retourne (jour de la semaine, minutes depuis minuit). Jour : 0 = lundi ... 6 = dimanche
    t = time.localtime(time.time() + DECALAGE_MONTREAL * 3600)
    return t[6], t[3] * 60 + t[4]              # t[3] = heure, t[4] = minute


def texte_heure(minutes):
    # 872 -> "14:32"
    minutes = minutes % 1440
    return "%02d:%02d" % (minutes // 60, minutes % 60)


def minutes_avant_prochain_bus(code, ligne, jour, maintenant):
    # Retourne les minutes avant le prochain bus, ou None s'il y en a pas
    # % 7 : la veille d'un lundi (-1) devient dimanche (6), le lendemain d'un dimanche (7) devient lundi (0)
    hier = horaires.get((code, ligne, JOURS[(jour - 1) % 7]), [])
    aujourdhui = horaires.get((code, ligne, JOURS[jour]), [])
    demain = horaires.get((code, ligne, JOURS[(jour + 1) % 7]), [])
    # Tout sur la même échelle qu'aujourd'hui : hier = -1440 min, demain = +1440 min
    # (ex. un bus d'hier à 1599 = 26h39 = 2h39 ce matin)
    passages = [p - 1440 for p in hier] + aujourdhui + [p + 1440 for p in demain]
    attentes = [p - maintenant for p in passages if p >= maintenant]   # bus pas encore passés
    if len(attentes) == 0:
        return None
    return min(attentes)                       # la plus petite attente = le prochain bus


# ---------- Démarrage ----------
allumer_rgb(0, 0, 0)                           # DEL RGB éteinte au départ
afficher("STM Tracker", "Demarrage...")
time.sleep(1)

try:
    arrets = lire_arrets()
except OSError:                                # fichier absent
    arrets = []
if len(arrets) == 0:
    erreur_fichier("arrets.txt")

try:
    horaires = lire_horaires()
except OSError:
    horaires = {}
if len(horaires) == 0:
    erreur_fichier("horaires.txt")

afficher("STM Tracker", "Connexion WiFi..")
heure_ok = regler_heure()
if heure_ok:
    jour, maintenant = heure_montreal()
    print("[OK] Heure à Montréal :", texte_heure(maintenant))
    afficher("STM Tracker", "Heure: " + texte_heure(maintenant))
    time.sleep(2)
else:
    afficher("STM Tracker", "ERREUR WiFi", "Heure inconnue")
    allumer_rgb(1, 0, 0)
    time.sleep(3)                              # on continue quand même, sans l'heure

print("Arrêts disponibles :")
for code, nom, lignes_bus in arrets:
    print(" ", code, "- bus", lignes_bus, "-", DIRECTIONS.get(code, "?"))

# ---------- Boucle principale ----------
# 3 modes :
#   "choix_arret" : le pot change l'arrêt, clic simple = choisir l'arrêt
#   "choix_bus"   : le pot change le bus,  clic simple = choisir le bus
#   "suivi"       : temps avant le bus,    clic simple = retour au choix du bus
#   Double clic (choix du bus ou suivi) = retour au choix de l'arrêt
changer_mode("choix_arret")
index_arret = -1        # -1 = rien d'affiché encore, ça force l'affichage
dernier_suivi = None
attente = None          # minutes avant le bus suivi

while True:
    clic = lire_bouton()
    if clic == 1:
        print("[BOUTON] Clic simple")
    elif clic == 2:
        print("[BOUTON] Double clic")

    # Double clic : retour au choix de l'arrêt
    if clic == 2 and mode != "choix_arret":
        print("[RETOUR] Choix de l'arrêt")
        changer_mode("choix_arret")
        index_arret = -1

    if mode == "choix_arret":
        index = zone_potentiometre(len(arrets))
        if index != index_arret:               # le pot a bougé : on affiche le nouvel arrêt
            index_arret = index
            afficher_arret(index_arret)
        if clic == 1:                          # on choisit l'arrêt affiché
            code_choisi, nom, lignes_bus = arrets[index_arret]
            liste_bus = lignes_bus.split(",")  # "43,49,380" -> ["43", "49", "380"]
            print("[OK] Arrêt choisi :", code_choisi, "-", nom)
            changer_mode("choix_bus")
            index_bus = -1

    elif mode == "choix_bus":
        index = zone_potentiometre(len(liste_bus))
        if index != index_bus:                 # le pot a bougé : on affiche le nouveau bus
            index_bus = index
            afficher_bus(index_bus)
        if clic == 1:                          # on choisit le bus affiché
            ligne_choisie = liste_bus[index_bus]
            print("[OK] Bus choisi :", ligne_choisie)
            changer_mode("suivi")
            if not heure_ok:
                allumer_rgb(1, 0, 0)           # erreur : heure inconnue
            dernier_suivi = None               # force le 1er affichage
            attente = afficher_suivi(code_choisi, ligne_choisie)
            dernier_calcul = time.ticks_ms()

    elif mode == "suivi":
        if time.ticks_diff(time.ticks_ms(), dernier_calcul) >= 5000:   # aux 5 secondes
            dernier_calcul = time.ticks_ms()
            attente = afficher_suivi(code_choisi, ligne_choisie)
        if attente is not None and attente <= 1:
            clignote = (time.ticks_ms() // 250) % 2          # 0, 1, 0, 1... aux 250 ms
            regler_del_blanche(100 * clignote)               # 1 min ou moins : clignote
        else:
            regler_del_blanche(intensite(attente))
        if clic == 1:                          # retour au choix du bus
            print("[RETOUR] Choix du bus")
            changer_mode("choix_bus")
            index_bus = -1

    time.sleep_ms(10)                          # tour rapide pour pas manquer un clic court