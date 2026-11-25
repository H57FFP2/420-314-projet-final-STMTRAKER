# Livrable 1 — Borne d'arrêt d'autobus intelligente (« BusLock »)



**Cours :** 420-314 — Systèmes embarqués (Automne 2026)
**Équipe :** Ilyas Imerzoukene et Juba Sadoudi



---



## 1. Description du problème et fonction du prototype



### Problème choisi

À un arrêt d'autobus fréquenté par plusieurs lignes, les usagers souhaitent connaître rapidement le temps d'attente de leur ligne spécifique et recevoir un indicateur visuel et sonore clair lorsque leur autobus approche, sans devoir garder les yeux fixés sur un horaire papier et tout en évitant la consommation inutile d'énergie lorsqu'il n'y a personne à l'arrêt.



### Fonction du prototype

Le prototype est une **borne d'information autonome pour arrêt d'autobus** intégrée dans une maquette de poteau/abribus miniature :

**Détection de présence (Économie d'énergie) :** Un **capteur PIR** détecte si un usager s'approche de la borne. En l'absence de mouvement pendant un délai défini, le système passe en **mode Veille** (écran réduit et éclairage coupé).
**Sélection de ligne (Mode Sélection) :** Dès qu'un usager est présent, il tourne un **potentiomètre** (*Analog Rotation Sensor*) pour faire défiler les différentes lignes d'autobus desservant l'arrêt (ex. Lignes `18`, `33`, `45`, `139`) sur un **écran OLED I2C 128×32**, avec le temps d'attente estimé avant le prochain passage.
**Verrouillage d'un autobus (Mode Suivi / Lock) :** En appuyant sur le **bouton-poussoir** (*Push Button*), l'usager verrouille (« lock ») la ligne souhaitée. L'écran affiche la confirmation (*« OK - Bus XX lock / Dans X min »*) et suit le décompte en temps réel (gestion non bloquante via `ticks_ms()`). Un nouvel appui permet de déverrouiller et revenir à la sélection.
**Signalisation progressive et alerte d'arrivée (Mode Alerte) :**
Plus l'autobus verrouillé approche, plus l'intensité d'une **DEL (PWM)** augmente graduellement.
Lorsque le bus arrive (`0 min` ou seuil imminent), la DEL clignote rapidement et un **avertisseur sonore (Buzzer)** émet un bref bip de notification.
**Gestion des anomalies (Mode Erreur) :** Si une lecture capteur est incohérente ou hors plage (ex. potentiomètre débranché donnant une valeur ADC instable ou hors limites), le système affiche un message d'alerte clair à l'écran et passe en mode sécuritaire sans planter.


---



## 2. Diagramme fonctionnel du système



```text

+-------------------------------------------------------------------------+

| ENTRÉES & CAPTEURS |

| |

| [Analog Rotation Sensor] ---> (ADC) Sélection de la ligne de bus |

| [PIR Motion Sensor] ---> (GPIO IN) Détection présence usager |

| [Push Button] ---> (GPIO IN) Verrouillage ("Lock") du bus |

+------------------------------------+------------------------------------+

|

v

+-------------------------------------------------------------------------+

| TRAITEMENT & LOGIQUE (Arduino Nano ESP32) |

| |

| - Gestion temporelle non bloquante (time.ticks_ms() / ticks_diff()) |

| - Filtrage ADC (moyenne glissante) + mappage vers la liste des bus |

| - Machine à états (4 modes) : |

| 1. VEILLE : Aucun mouvement PIR -> écran réduit, LED à 0 % |

| 2. SÉLECTION : Défilement des lignes au potentiomètre |

| 3. SUIVI LOCK : Bus verrouillé -> décompte + PWM proportionnel |

| 4. ALERTE : Bus arrivé -> clignotement LED + bip Buzzer |

| ( + ÉTAT ERREUR : capteur débranché / lecture hors plage ) |

+------------------------------------+------------------------------------+

|

v

+-------------------------------------------------------------------------+

| SORTIES & ACTIONNEURS |

| |

| [128x32 OLED Display] <--- (I2C) Affichage ligne, statut & décompte |

| [White LED Module] <--- (PWM) Intensité graduelle + clignotement |

| [Buzzer active] <--- (GPIO OUT) Bip d'arrivée & confirmation |

+-------------------------------------------------------------------------+

```



---



## 3. Liste préliminaire des composants



| Rôle dans le projet | Composant | Catégorie technique | Emplacement / Stock |

| :--- | :--- | :--- | :--- |

| **Microcontrôleur** | 1× **Arduino Nano ESP32** (`ABX00083`) | Plateforme MicroPython | Local A2 (2 dispo.) |

| **Composant nouveau** | 1× **128x32 OLED Display with I2C** | Afficheur I2C (SSD1306) | Local #2 (25 dispo.) |

| **Capteur analogique** | 1× **Analog Rotation Sensor** (potentiomètre) | Entrée analogique (ADC) | Armoire (21 dispo.) |

| **Capteur numérique** | 1× **PIR Motion Sensor** | Entrée numérique (présence) | Armoire (59 dispo.) |

| **Interaction locale** | 1× **Push Button** | Entrée numérique (anti-rebond) | Armoire / A2 (22+ dispo.) |

| **Sortie analogique** | 1× **White LED Module** (ou *RGB LED Module*) | Sortie PWM (intensité variable) | Armoire (23 dispo.) |

| **Sortie numérique** | 1× **Buzzer active** | Sortie numérique ON/OFF | Armoire (51 dispo.) |

| **Prototypage & Maquette** | 1× **Breadboard**, fils Dupont, boîtier maquette | Structure physique esthétique | Local A2 + matériaux |



---



## 4. Attribution préliminaire des broches (Arduino Nano ESP32)



| Composant | Signal / Protocole | Broche carte (Nano ESP32) | GPIO ESP32 | Configuration MicroPython |

| :--- | :--- | :---: | :---: | :--- |

| **128x32 OLED Display** | I2C `SDA` | `A4` | `GPIO11` | `SoftI2C` / `I2C` (`3.3V`) |

| **128x32 OLED Display** | I2C `SCL` | `A5` | `GPIO12` | `SoftI2C` / `I2C` (`3.3V`) |

| **Analog Rotation Sensor** | Entrée Analogique (`ADC`) | `A0` | `GPIO1` | `ADC(Pin(1))`, `ATTN_11DB` (`0–3.3V`) |

| **PIR Motion Sensor** | Entrée Numérique | `D2` | `GPIO5` | `Pin(5, Pin.IN)` |

| **Push Button** | Entrée Numérique | `D3` | `GPIO6` | `Pin(6, Pin.IN, Pin.PULL_UP)` |

| **White LED Module** | Sortie Analogique (`PWM`) | `D5` | `GPIO8` | `PWM(Pin(8), freq=1000)` |

| **Buzzer active** | Sortie Numérique (`ON/OFF`) | `D6` | `GPIO9` | `Pin(9, Pin.OUT)` |



---



## 5. Répartition initiale du travail (Équipe de 2)



**Juba Sadoudi — Dépôt GitHub, Affichage I2C, Machine à états et Logique :**
Création et configuration du dépôt GitHub (`README.md`, structure du projet `src/` et `docs/`).
Intégration de l'écran **OLED I2C 128×32** et des écrans d'information (sélection, *Lock*, alerte, erreur).
Lecture et filtrage du **potentiomètre (ADC)** pour défiler les lignes, gestion anti-rebond du **bouton-poussoir**, temporisation non bloquante (`ticks_ms()`) et gestion des erreurs/valeurs hors plage.


**Ilyas Imerzoukene — Câblage, Capteur PIR, Sorties LED/Buzzer et Maquette :**
Raccordement des composants sur la breadboard selon le plan des broches (`3.3V`) et vérification des branchements.
Programmation du **capteur PIR** (détection de présence / mise en veille) et commande de la **DEL (PWM)** ainsi que du **Buzzer**.
Fabrication et assemblage de la **maquette esthétique** (arrêt de bus), tests sur le montage.


---



## 6. Utilisation de l'IA



**Outil utilisé :** Claude, Gemini
**Usages sur l'ensemble du projet :** Aide à structurer le projet et les livrables, générer des tests et améliorer la qualité du code.
**Supervision et validation :** Chaque code et chaque élément produit ou suggéré par l'IA est supervisé, vérifié et validé par les membres de l'équipe, qui s'assurent de bien le comprendre.