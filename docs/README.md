<div align="center">

# 🚌 STM Tracker — Afficheur de prochain passage

**Livrable 1 — Choix de projet et plan de projet**

![Cours](https://img.shields.io/badge/Cours-420--314-0072CE?style=for-the-badge)
![Plateforme](https://img.shields.io/badge/Arduino-Nano%20ESP32-00979D?style=for-the-badge&logo=arduino&logoColor=white)
![Langage](https://img.shields.io/badge/MicroPython-2B2728?style=for-the-badge&logo=micropython&logoColor=white)
![Session](https://img.shields.io/badge/Automne-2026-F2A900?style=for-the-badge)

**Équipe :** Ilyas Imerzoukene · Juba Sadoudi

</div>

---

## 📑 Table des matières

1. [Description du problème et fonction du prototype](#1--description-du-problème-et-fonction-du-prototype)
2. [Diagramme fonctionnel du système](#2--diagramme-fonctionnel-du-système)
3. [Liste préliminaire des composants](#3--liste-préliminaire-des-composants)
4. [Attribution préliminaire des broches](#4--attribution-préliminaire-des-broches)
5. [Répartition initiale du travail](#5--répartition-initiale-du-travail)
6. [Utilisation de l'IA](#6--utilisation-de-lia)

---

## 1. 🎯 Description du problème et fonction du prototype

### Problème choisi

> Avant de sortir de chez soi, on veut savoir d'un coup d'œil dans combien de temps passe **son** autobus, sans sortir son téléphone ni ouvrir une application. Une lumière qui s'intensifie à l'approche du bus permet de savoir quand partir, même sans lire l'écran.

### Fonction du prototype

Un **petit boîtier** contenant l'Arduino, avec l'écran qui ressort sur la face avant. On peut le poser sur une table de chevet, le fixer au mur à l'entrée de la maison ou dans tout autre endroit pratique.

Le boîtier récupère par **WiFi** les prochains passages de la **STM** pour un arrêt choisi, et les affiche à l'écran.

### Fonctionnement pas à pas

| Étape | Action de l'usager | Ce que fait le boîtier |
| :---: | :--- | :--- |
| **1** | Au démarrage, il écrit dans le terminal le **numéro de l'arrêt** à surveiller | Récupère la liste des lignes qui passent à cet arrêt |
| **2** | Il **tourne le potentiomètre** | L'écran affiche un numéro de bus. Dans un sens : bus suivants de l'arrêt. Dans l'autre sens : retour aux bus déjà affichés |
| **3** | Il **appuie une fois** sur le bouton | Confirme le bus choisi et affiche le **temps avant le prochain passage** |
| **4** | — | La **DEL blanche s'intensifie** à mesure que le bus approche : plus le temps restant est court, plus la lumière est forte |
| **5** | Il **appuie une fois** sur le bouton | Retour à l'étape 2 pour choisir un autre bus du même arrêt |
| **6** | Il **appuie deux fois rapidement** | Retour au tout début (étape 1) pour changer d'arrêt |

### Modes de fonctionnement

| Mode | Description |
| :--- | :--- |
| 📝 **Saisie de l'arrêt** | Attend le numéro de l'arrêt dans le terminal. L'écran affiche *« Entrez l'arrêt »* |
| 🔄 **Sélection du bus** | Le potentiomètre fait défiler les lignes de l'arrêt. DEL éteinte |
| ⏱️ **Suivi** | Affiche le temps restant, mis à jour régulièrement (non bloquant, `ticks_ms()`). DEL en PWM selon le temps restant |
| ⚠️ **Erreur** | Arrêt invalide, WiFi perdu, réponse de la STM absente ou lecture du potentiomètre hors plage : message clair à l'écran, nouvel essai automatique ou retour à la saisie, sans planter |

---

## 2. 🧩 Diagramme fonctionnel du système

### Vue d'ensemble : entrées → traitement → sorties

```mermaid
flowchart LR
    subgraph IN["🎛️ ENTRÉES"]
        direction TB
        POT["🔄 Potentiomètre<br/><i>Analog Rotation Sensor</i>"]
        BTN["🔘 Bouton-poussoir"]
        TERM["⌨️ Terminal<br/><i>numéro de l'arrêt</i>"]
        STM["📡 Données STM<br/><i>via WiFi</i>"]
    end

    subgraph CPU["🧠 ARDUINO NANO ESP32"]
        direction TB
        FILT["Filtrage ADC<br/>moyenne glissante"]
        PRESS["Détection appui simple / double<br/>anti-rebond"]
        FSM["Machine à états<br/>Saisie · Sélection · Suivi · Erreur"]
        CALC["Calcul de l'intensité<br/>temps restant → PWM"]
        TIME["Temporisation non bloquante<br/>ticks_ms() / ticks_diff()"]
        FILT --> FSM
        PRESS --> FSM
        TIME --> FSM
        FSM --> CALC
    end

    subgraph OUT["💡 SORTIES"]
        direction TB
        SCR["🖥️ Écran I2C<br/>arrêt, n° de bus, temps restant"]
        LED["💡 DEL blanche<br/>intensité graduelle"]
    end

    POT -- "ADC (analogique)" --> FILT
    BTN -- "GPIO IN (numérique)" --> PRESS
    TERM -- "USB série" --> FSM
    STM -- "HTTP" --> FSM

    FSM -- "I2C" --> SCR
    CALC -- "PWM (analogique)" --> LED

    classDef inp fill:#E3F2FD,stroke:#1565C0,color:#0D47A1
    classDef cpu fill:#FFF8E1,stroke:#F9A825,color:#5D4037
    classDef out fill:#E8F5E9,stroke:#2E7D32,color:#1B5E20
    class POT,BTN,TERM,STM inp
    class FILT,PRESS,FSM,CALC,TIME cpu
    class SCR,LED out
```

### Machine à états

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Saisie

    Saisie --> Selection : arrêt valide entré
    Selection --> Suivi : 1 appui (confirmer le bus)
    Suivi --> Selection : 1 appui (changer de bus)
    Selection --> Saisie : 2 appuis rapides
    Suivi --> Saisie : 2 appuis rapides

    Saisie --> Erreur : arrêt invalide
    Selection --> Erreur : WiFi / STM indisponible
    Suivi --> Erreur : WiFi / STM indisponible
    Erreur --> Saisie : arrêt à corriger
    Erreur --> Suivi : connexion rétablie

    Saisie : 📝 Saisie de l'arrêt
    Saisie : numéro entré dans le terminal
    Selection : 🔄 Sélection du bus
    Selection : potentiomètre = bus suivant / précédent
    Suivi : ⏱️ Suivi
    Suivi : temps restant + DEL PWM
    Erreur : ⚠️ Erreur
    Erreur : message à l'écran, nouvel essai
```

### Intensité de la DEL selon le temps restant

| Temps avant le passage | Intensité de la DEL |
| :---: | :---: |
| 15 min et plus | 0 % (éteinte) |
| 10 min | ≈ 33 % |
| 5 min | ≈ 67 % |
| 1 min ou moins | 100 % |

> Seuils préliminaires, à ajuster lors des tests. Entre 15 min et 1 min, l'intensité varie de façon linéaire.

---

## 3. 🧰 Liste préliminaire des composants

| Rôle dans le projet | Composant | Catégorie technique | Emplacement / Stock |
| :--- | :--- | :--- | :--- |
| 🧠 **Microcontrôleur** | 1× Arduino Nano ESP32 (`ABX00083`) | Plateforme MicroPython + WiFi | Local A2 (2 dispo.) |
| ⭐ **Composant nouveau** | 1× Écran I2C (128×32 OLED, SSD1306) | Sortie : affichage I2C | Local #2 (25 dispo.) |
| 📈 **Entrée analogique** | 1× Analog Rotation Sensor (potentiomètre) | Entrée ADC : choix du bus | Armoire (21 dispo.) |
| 🔘 **Entrée numérique** | 1× Push Button | Entrée numérique : confirmer / retour | Armoire / A2 (22+ dispo.) |
| 💡 **Sortie analogique** | 1× White LED Module | Sortie PWM : intensité variable | Armoire (23 dispo.) |
| 📦 **Maquette** | Boîtier (table de chevet / mural), fils Dupont | Structure physique, écran visible en façade | Local A2 + matériaux |

---

## 4. 📌 Attribution préliminaire des broches

> Toutes les alimentations des modules sont en **3,3 V**.

| Composant | Signal / Protocole | Broche Nano ESP32 | GPIO | Configuration MicroPython |
| :--- | :--- | :---: | :---: | :--- |
| 🖥️ Écran I2C | I2C `SDA` | `A4` | `GPIO11` | `I2C` / `SoftI2C` |
| 🖥️ Écran I2C | I2C `SCL` | `A5` | `GPIO12` | `I2C` / `SoftI2C` |
| 🔄 Potentiomètre | Entrée analogique (ADC) | `A0` | `GPIO1` | `ADC(Pin(1))`, `ATTN_11DB` (0–3,3 V) |
| 🔘 Bouton-poussoir | Entrée numérique | `D2` | `GPIO5` | `Pin(5, Pin.IN, Pin.PULL_UP)` |
| 💡 DEL blanche | Sortie analogique (PWM) | `D5` | `GPIO8` | `PWM(Pin(8), freq=1000)` |

---

## 5. 👥 Répartition initiale du travail

<table>
<tr>
<th width="50%">🧑‍💻 Juba Sadoudi</th>
<th width="50%">🔧 Ilyas Imerzoukene</th>
</tr>
<tr>
<td valign="top">

**Dépôt GitHub, données STM, affichage et machine à états**

- Création et configuration du dépôt (`README.md`, dossiers `src/` et `docs/`)
- Connexion WiFi et récupération des passages de la STM
- Saisie et validation du numéro d'arrêt dans le terminal
- Intégration de l'**écran I2C** et des écrans (saisie, sélection, suivi, erreur)
- Machine à états et gestion des erreurs (WiFi, arrêt invalide)

</td>
<td valign="top">

**Câblage, entrées, DEL et maquette**

- Raccordement des composants selon le plan des broches (3,3 V)
- Lecture et filtrage du **potentiomètre** (défilement avant / arrière)
- **Bouton** : anti-rebond, appui simple vs double appui rapide
- Commande de la **DEL en PWM** selon le temps restant
- Fabrication du **boîtier** (écran en façade, pose sur table ou au mur)
- Tests sur le montage

</td>
</tr>
</table>

---

## 6. 🤖 Utilisation de l'IA

| | |
| :--- | :--- |
| **Outils utilisés** | Claude, Gemini |
| **Usages** | Structurer le projet et les livrables, générer des tests, améliorer la qualité du code, mise en forme du README et des diagrammes |
| **Supervision** | Tout code ou élément suggéré par l'IA est vérifié, compris et validé par les membres de l'équipe |