"""STM Tracker : affiche le prochain bus à un arrêt de la STM.
Fichiers à mettre à la racine de l'ESP32 :
    main.py, ssd1306.py, arrets.txt, horaires.txt, wifi_config.py
"""
from machine import Pin, I2C, ADC
import time
import network
import ntptime
from ssd1306 import SSD1306_I2C

# ---------- Réglages ----------
BROCHE_SDA = 11           # A4 : écran
BROCHE_SCL = 12           # A5 : écran
BROCHE_POT = 1            # A0 : potentiomètre
BROCHE_BOUTON = 5         # D2 : bouton
BOUTON_APPUYE = 0         # valeur lue quand le bouton est enfoncé (mettre 1 si c'est l'inverse)
BROCHE_ROUGE = 6          # D3 : module RGB, R
BROCHE_VERT = 7           # D4 : module RGB, G
BROCHE_BLEU = 9           # D6 : module RGB, B
ANODE_COMMUNE = False     # mettre True si la DEL RGB s'allume à l'envers
DELAI_DOUBLE_CLIC = 400   # ms : 2 clics plus rapprochés que ça = double clic
DELAI_ANTI_REBOND = 30    # ms : on ignore les rebonds du bouton pendant ce temps
LARGEUR = 128
HAUTEUR = 32
CARACTERES_MAX = 16       # 128 pixels / 8 pixels par lettre
NOMBRE_LECTURES = 16      # lectures du potentiomètre pour faire une moyenne
DECALAGE_MONTREAL = -5    # heures par rapport à l'heure UTC : -5 en hiver, -4 en été
DELAI_WIFI = 15000        # ms max pour se connecter au WiFi
DELAI_SUIVI = 5000        # ms entre 2 calculs du temps restant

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
                liste = sorted(lignes_bus.split(","), key=int)   # "380,43,49" -> ["43", "49", "380"]
                arrets.append((code, nom, ",".join(liste)))       # -> "43,49,380"
    return arrets


def afficher_arret(index):
    """Affiche l'arrêt numéro index (0 = le premier de la liste)."""
    code, nom, lignes_bus = arrets[index]
    direction = DIRECTIONS.get(code, "?")    # "?" si l'arrêt est pas dans DIRECTIONS
    position = "Arret " + str(index + 1) + "/" + str(len(arrets))
    afficher(position, code, "Bus " + lignes_bus, "Direction " + direction)
    print(position, ":", nom)                # le nom va juste dans le terminal


def afficher_bus(code, liste_bus, index):
    """Affiche le bus numéro index parmi les bus de l'arrêt choisi."""
    direction = DIRECTIONS.get(code, "?")
    position = "Bus " + str(index + 1) + "/" + str(len(liste_bus))
    afficher("Arret " + code, position, "Ligne " + liste_bus[index], "Direction " + direction)
    print(position, ":", liste_bus[index])


# ---------- Horaires ----------
def lire_horaires():
    """Lit horaires.txt. Retourne un dictionnaire : (code, ligne, jour) -> liste de passages.
    Chaque passage est en minutes depuis minuit (ex. 14h32 -> 872)."""
    horaires = {}
    with open("horaires.txt") as fichier:
        for texte in fichier:
            morceaux = texte.strip().split(";")
            if len(morceaux) == 4:
                code, ligne, jour, passages = morceaux
                horaires[(code, ligne, jour)] = [int(m) for m in passages.split()]
    return horaires


def type_de_jour(jour_semaine):
    """Jour de la semaine (0 = lundi ... 6 = dimanche) -> "S" semaine, "A" samedi, "D" dimanche."""
    if jour_semaine == 5:
        return "A"
    if jour_semaine == 6:
        return "D"
    return "S"


def minutes_avant_prochain_bus(code, ligne, jour, maintenant):
    """Retourne le nombre de minutes avant le prochain bus, ou None s'il y en a pas.
    jour = jour de la semaine (0 = lundi), maintenant = minutes depuis minuit."""
    hier = horaires.get((code, ligne, type_de_jour((jour - 1) % 7)), [])
    aujourdhui = horaires.get((code, ligne, type_de_jour(jour)), [])
    demain = horaires.get((code, ligne, type_de_jour((jour + 1) % 7)), [])

    attentes = []
    for passage in hier:          # bus d'hier qui roulent après minuit (1599 = 26h39 = 2h39 ce matin)
        if passage - 1440 >= maintenant:
            attentes.append(passage - 1440 - maintenant)
    for passage in aujourdhui:    # bus d'aujourd'hui pas encore passés
        if passage >= maintenant:
            attentes.append(passage - maintenant)
    for passage in demain:        # s'il en reste plus aujourd'hui : ceux de demain
        attentes.append(passage + 1440 - maintenant)

    if len(attentes) == 0:
        return None
    return min(attentes)          # le plus petit temps d'attente = le prochain bus


# ---------- Heure ----------
def regler_heure():
    """Se connecte au WiFi et met l'horloge de l'ESP32 à l'heure. Retourne True si ça marche."""
    try:
        from wifi_config import WIFI_NOM, WIFI_MOT_DE_PASSE
    except ImportError:
        print("[ERREUR] wifi_config.py absent sur l'ESP32")
        return False

    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)
    if not wifi.isconnected():
        wifi.connect(WIFI_NOM, WIFI_MOT_DE_PASSE)
        debut = time.ticks_ms()
        while not wifi.isconnected():
            if time.ticks_diff(time.ticks_ms(), debut) > DELAI_WIFI:
                print("[ERREUR] WiFi : connexion impossible a", WIFI_NOM)
                return False
            time.sleep_ms(200)
    print("[OK] WiFi connecté")

    for essai in range(3):        # le serveur d'heure répond pas toujours du 1er coup
        try:
            ntptime.settime()     # demande l'heure (UTC) à un serveur sur Internet
            return True
        except OSError:
            time.sleep(1)
    print("[ERREUR] Impossible d'avoir l'heure sur Internet")
    return False


def heure_montreal():
    """Retourne (jour de la semaine, minutes depuis minuit) à Montréal. Jour : 0 = lundi."""
    secondes = time.time() + DECALAGE_MONTREAL * 3600
    t = time.localtime(secondes)  # (année, mois, jour, heure, minute, seconde, jour_semaine, ...)
    return t[6], t[3] * 60 + t[4]


def texte_heure(minutes):
    """Minutes depuis minuit -> texte. Exemple : 872 -> 14:32"""
    minutes = minutes % 1440
    return "%02d:%02d" % (minutes // 60, minutes % 60)


def afficher_suivi(code, ligne):
    """Affiche le temps avant le prochain bus. Redessine seulement si le texte a changé."""
    global dernier_suivi
    titre = "Ligne " + ligne + " " + DIRECTIONS.get(code, "?")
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

    if lignes != dernier_suivi:
        dernier_suivi = lignes
        afficher(*lignes)
        print(" | ".join(lignes))


# ---------- DEL RGB ----------
# Couleur de la DEL selon le mode : (rouge, vert, bleu), 1 = allumé, 0 = éteint
COULEURS_MODE = {
    "choix_arret": (0, 0, 0),     # éteinte
    "choix_bus": (0, 0, 1),       # bleu
    "suivi": (0, 1, 0),           # vert
}
ROUGE = (1, 0, 0)                 # erreur


def allumer_rgb(couleur):
    """Allume la DEL RGB. couleur = (rouge, vert, bleu), ex. (0, 1, 0) = vert."""
    rouge, vert, bleu = couleur
    if ANODE_COMMUNE:             # anode commune : 0 = allumé, donc on inverse
        rouge, vert, bleu = 1 - rouge, 1 - vert, 1 - bleu
    del_rouge.value(rouge)
    del_verte.value(vert)
    del_bleue.value(bleu)


def changer_mode(nouveau_mode):
    """Change de mode et met la DEL RGB de la bonne couleur."""
    global mode
    mode = nouveau_mode
    allumer_rgb(COULEURS_MODE[mode])


def erreur_fatale(ligne1, ligne2="", ligne3="", ligne4=""):
    """Erreur qui empêche le programme de continuer : message + DEL rouge."""
    afficher(ligne1, ligne2, ligne3, ligne4)
    print("[ERREUR]", ligne1, ligne2, ligne3, ligne4)
    allumer_rgb(ROUGE)
    while True:                   # on reste là, sans planter
        time.sleep(1)


# ---------- Potentiomètre ----------
def lire_potentiometre():
    """Retourne la position du potentiomètre, de 0 à 4095 (moyenne de plusieurs lectures)."""
    somme = 0
    for _ in range(NOMBRE_LECTURES):
        somme += potentiometre.read()
    return somme // NOMBRE_LECTURES


def zone_potentiometre(nombre_choix):
    """Coupe le tour du potentiomètre en zones égales, une par choix.
    Retourne le numéro de la zone : de 0 à nombre_choix - 1."""
    valeur = lire_potentiometre()
    return valeur * nombre_choix // 4096     # 3 choix -> 0, 1 ou 2


# ---------- Bouton ----------
def bouton_clique():
    """Retourne True une seule fois par appui, au moment où on enfonce le bouton."""
    global dernier_etat_bouton, moment_dernier_changement
    etat_bouton = bouton.value()
    maintenant = time.ticks_ms()
    if etat_bouton == dernier_etat_bouton:
        return False                    # le bouton a pas bougé
    if time.ticks_diff(maintenant, moment_dernier_changement) < DELAI_ANTI_REBOND:
        return False                    # changement trop rapide : c'est un rebond, on l'ignore
    dernier_etat_bouton = etat_bouton
    moment_dernier_changement = maintenant
    return etat_bouton == BOUTON_APPUYE # True seulement quand on enfonce


def lire_clics():
    """Retourne 1 pour un clic simple, 2 pour un double clic, 0 s'il y a rien.
    Après un 1er clic, on attend DELAI_DOUBLE_CLIC pour voir si un 2e arrive."""
    global clics_en_attente, moment_premier_clic
    clic = bouton_clique()
    maintenant = time.ticks_ms()
    resultat = 0

    # 1. Un clic attend depuis trop longtemps sans 2e clic : c'était un clic simple
    if clics_en_attente == 1 and time.ticks_diff(maintenant, moment_premier_clic) > DELAI_DOUBLE_CLIC:
        clics_en_attente = 0
        resultat = 1

    # 2. Nouveau clic
    if clic:
        if clics_en_attente == 0:       # 1er clic : on attend de voir s'il y en a un 2e
            clics_en_attente = 1
            moment_premier_clic = maintenant
        else:                           # 2e clic assez vite : double clic
            clics_en_attente = 0
            resultat = 2

    return resultat


# ---------- Programme principal ----------
del_rouge = Pin(BROCHE_ROUGE, Pin.OUT)
del_verte = Pin(BROCHE_VERT, Pin.OUT)
del_bleue = Pin(BROCHE_BLEU, Pin.OUT)
allumer_rgb((0, 0, 0))
potentiometre = ADC(Pin(BROCHE_POT))
potentiometre.atten(ADC.ATTN_11DB)          # pour lire de 0 à 3,3 V
bouton = Pin(BROCHE_BOUTON, Pin.IN, Pin.PULL_UP)
dernier_etat_bouton = bouton.value()
moment_dernier_changement = 0
clics_en_attente = 0          # 1 = un clic attend de savoir s'il est simple ou double
moment_premier_clic = 0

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
    erreur_fatale("ERREUR", "arrets.txt", "absent ou vide")

try:
    horaires = lire_horaires()
except OSError:
    horaires = {}

if len(horaires) == 0:
    erreur_fatale("ERREUR", "horaires.txt", "absent ou vide")

afficher("STM Tracker", "Connexion WiFi..")
heure_ok = regler_heure()
if heure_ok:
    jour, maintenant = heure_montreal()
    print("[OK] Heure à Montréal :", texte_heure(maintenant))
    afficher("STM Tracker", "Heure: " + texte_heure(maintenant))
    time.sleep(2)
else:
    afficher("STM Tracker", "ERREUR WiFi", "Heure inconnue")
    allumer_rgb(ROUGE)
    time.sleep(3)                 # on continue quand même : le choix d'arrêt marche sans l'heure
dernier_suivi = None

print("Arrêts disponibles :")
for code, nom, lignes_bus in arrets:
    print(" ", code, "- bus", lignes_bus, "-", DIRECTIONS.get(code, "?"))

# Les 3 modes du programme :
#   "choix_arret" : le potentiomètre change l'arrêt, clic simple = choisir l'arrêt
#   "choix_bus"   : le potentiomètre change le bus, clic simple = choisir le bus,
#                   double clic = retour au choix de l'arrêt
#   "suivi"       : temps avant le prochain bus, clic simple = retour au choix du bus,
#                   double clic = retour au choix de l'arrêt
changer_mode("choix_arret")
index_arret = zone_potentiometre(len(arrets))
afficher_arret(index_arret)

while True:
    clics = lire_clics()            # 0 = rien, 1 = clic simple, 2 = double clic
    if clics == 1:
        print("[BOUTON] Clic simple")
    elif clics == 2:
        print("[BOUTON] Double clic")

    if mode == "choix_arret":
        nouvel_index = zone_potentiometre(len(arrets))
        if nouvel_index != index_arret:
            index_arret = nouvel_index
            afficher_arret(index_arret)

        if clics == 1:              # clic simple : on choisit l'arrêt affiché
            code_choisi, nom, lignes_bus = arrets[index_arret]
            liste_bus = lignes_bus.split(",")       # "43,49,380" -> ["43", "49", "380"]
            print("[OK] Arrêt choisi :", code_choisi, "-", nom)
            changer_mode("choix_bus")
            index_bus = zone_potentiometre(len(liste_bus))
            afficher_bus(code_choisi, liste_bus, index_bus)

    elif mode == "choix_bus":
        nouvel_index = zone_potentiometre(len(liste_bus))
        if nouvel_index != index_bus:
            index_bus = nouvel_index
            afficher_bus(code_choisi, liste_bus, index_bus)

        if clics == 1:              # clic simple : on choisit le bus affiché
            ligne_choisie = liste_bus[index_bus]
            print("[OK] Bus choisi :", ligne_choisie)
            changer_mode("suivi")
            if not heure_ok:
                allumer_rgb(ROUGE)  # erreur : heure inconnue
            dernier_suivi = None    # pour forcer le 1er affichage
            afficher_suivi(code_choisi, ligne_choisie)
            dernier_calcul = time.ticks_ms()
        elif clics == 2:            # double clic : retour au choix de l'arrêt
            print("[RETOUR] Choix de l'arrêt")
            changer_mode("choix_arret")
            index_arret = zone_potentiometre(len(arrets))
            afficher_arret(index_arret)

    elif mode == "suivi":
        if time.ticks_diff(time.ticks_ms(), dernier_calcul) >= DELAI_SUIVI:
            dernier_calcul = time.ticks_ms()
            afficher_suivi(code_choisi, ligne_choisie)   # recalcule le temps restant

        if clics == 1:              # clic simple : retour au choix du bus
            print("[RETOUR] Choix du bus")
            changer_mode("choix_bus")
            index_bus = zone_potentiometre(len(liste_bus))
            afficher_bus(code_choisi, liste_bus, index_bus)
        elif clics == 2:            # double clic : retour au choix de l'arrêt
            print("[RETOUR] Choix de l'arrêt")
            changer_mode("choix_arret")
            index_arret = zone_potentiometre(len(arrets))
            afficher_arret(index_arret)

    time.sleep_ms(10)               # tour rapide pour pas manquer un clic court