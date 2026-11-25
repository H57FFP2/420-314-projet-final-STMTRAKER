<div align="center">

# 🚌 BusLock — Borne d'arrêt d'autobus intelligente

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

> À un arrêt d'autobus desservi par plusieurs lignes, les usagers veulent connaître rapidement le temps d'attente de **leur** ligne et être avertis clairement (lumière + son) quand leur autobus approche, sans fixer un horaire papier. La borne doit aussi éviter de consommer de l'énergie inutilement quand personne n'est à l'arrêt.

### Fonction du prototype

Une **borne d'information autonome** intégrée dans une maquette de poteau / abribus miniature.

| Mode | Déclencheur | Ce que fait la borne |
| :--- | :--- | :--- |
| 💤 **Veille** | Aucun mouvement détecté par le **PIR** pendant un délai défini | Écran réduit, DEL éteinte (économie d'énergie) |
| 🔄 **Sélection** | Un usager s'approche | Le **potentiomètre** fait défiler les lignes (`18`, `33`, `45`, `139`) sur l'**OLED** avec le temps d'attente estimé |
| 🔒 **Suivi (Lock)** | Appui sur le **bouton** | Confirmation *« OK - Bus XX lock / Dans X min »*, décompte en temps réel (non bloquant, `ticks_ms()`), la **DEL (PWM)** s'intensifie à mesure que le bus approche. Un nouvel appui déverrouille |
| 🚨 **Alerte** | Bus arrivé (`0 min` ou seuil imminent) | DEL qui clignote rapidement + bip du **buzzer** |
| ⚠️ **Erreur** | Lecture incohérente ou hors plage (ex. potentiomètre débranché) | Message clair à l'écran, retour à un mode sûr sans planter |

---

## 2. 🧩 Diagramme fonctionnel du système

### Vue d'ensemble : entrées → traitement → sorties

```mermaid
flowchart LR
    subgraph IN["🎛️ ENTRÉES"]
        direction TB
        POT["🔄 Potentiomètre<br/><i>Analog Rotation Sensor</i>"]
        PIR["👤 Capteur PIR<br/><i>Motion Sensor</i>"]
        BTN["🔘 Bouton-poussoir"]
    end

    subgraph CPU["🧠 ARDUINO NANO ESP32"]
        direction TB
        FILT["Filtrage ADC<br/>moyenne glissante"]
        FSM["Machine à états<br/>Veille · Sélection · Lock · Alerte · Erreur"]
        TIME["Temporisation non bloquante<br/>ticks_ms() / ticks_diff()"]
        FILT --> FSM
        TIME --> FSM
    end

    subgraph OUT["💡 SORTIES"]
        direction TB
        OLED["🖥️ Écran OLED 128×32<br/>ligne, statut, décompte"]
        LED["💡 DEL blanche<br/>intensité graduelle"]
        BUZ["🔊 Buzzer actif<br/>bip d'arrivée"]
    end

    POT -- "ADC (analogique)" --> FILT
    PIR -- "GPIO IN (numérique)" --> FSM
    BTN -- "GPIO IN (numérique)" --> FSM

    FSM -- "I2C" --> OLED
    FSM -- "PWM (analogique)" --> LED
    FSM -- "GPIO OUT (numérique)" --> BUZ

    classDef inp fill:#E3F2FD,stroke:#1565C0,color:#0D47A1
    classDef cpu fill:#FFF8E1,stroke:#F9A825,color:#5D4037
    classDef out fill:#E8F5E9,stroke:#2E7D32,color:#1B5E20
    class POT,PIR,BTN inp
    class FILT,FSM,TIME cpu
    class OLED,LED,BUZ out
```

### Machine à états

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Veille

    Veille --> Selection : PIR détecte un mouvement
    Selection --> Veille : aucun mouvement (délai écoulé)
    Selection --> Lock : appui bouton
    Lock --> Selection : nouvel appui bouton
    Lock --> Alerte : bus arrivé (0 min)
    Alerte --> Selection : fin de l'alerte

    Selection --> Erreur : lecture hors plage
    Lock --> Erreur : lecture hors plage
    Erreur --> Selection : lecture redevenue valide

    Selection : 🔄 Sélection
    Selection : défilement des lignes au potentiomètre
    Lock : 🔒 Suivi (Lock)
    Lock : décompte + DEL PWM proportionnelle
    Alerte : 🚨 Alerte
    Alerte : DEL clignote + bip buzzer
    Veille : 💤 Veille
    Veille : écran réduit, DEL à 0 %
    Erreur : ⚠️ Erreur
    Erreur : message à l'écran, mode sûr
```

---

## 3. 🧰 Liste préliminaire des composants

| Rôle dans le projet | Composant | Catégorie technique | Emplacement / Stock |
| :--- | :--- | :--- | :--- |
| 🧠 **Microcontrôleur** | 1× Arduino Nano ESP32 (`ABX00083`) | Plateforme MicroPython | Local A2 (2 dispo.) |
| ⭐ **Composant nouveau** | 1× 128×32 OLED Display with I2C | Afficheur I2C (SSD1306) | Local #2 (25 dispo.) |
| 📈 **Capteur analogique** | 1× Analog Rotation Sensor (potentiomètre) | Entrée analogique (ADC) | Armoire (21 dispo.) |
| 👤 **Capteur numérique** | 1× PIR Motion Sensor | Entrée numérique (présence) | Armoire (59 dispo.) |
| 🔘 **Interaction locale** | 1× Push Button | Entrée numérique (anti-rebond) | Armoire / A2 (22+ dispo.) |
| 💡 **Sortie analogique** | 1× White LED Module (ou RGB LED Module) | Sortie PWM (intensité variable) | Armoire (23 dispo.) |
| 🔊 **Sortie numérique** | 1× Buzzer actif | Sortie numérique ON/OFF | Armoire (51 dispo.) |
| 🏗️ **Prototypage & maquette** | Breadboard, fils Dupont, boîtier maquette | Structure physique | Local A2 + matériaux |

---

## 4. 📌 Attribution préliminaire des broches

> Toutes les alimentations des modules sont en **3,3 V**.

| Composant | Signal / Protocole | Broche Nano ESP32 | GPIO | Configuration MicroPython |
| :--- | :--- | :---: | :---: | :--- |
| 🖥️ OLED 128×32 | I2C `SDA` | `A4` | `GPIO11` | `I2C` / `SoftI2C` |
| 🖥️ OLED 128×32 | I2C `SCL` | `A5` | `GPIO12` | `I2C` / `SoftI2C` |
| 🔄 Potentiomètre | Entrée analogique (ADC) | `A0` | `GPIO1` | `ADC(Pin(1))`, `ATTN_11DB` (0–3,3 V) |
| 👤 Capteur PIR | Entrée numérique | `D2` | `GPIO5` | `Pin(5, Pin.IN)` |
| 🔘 Bouton-poussoir | Entrée numérique | `D3` | `GPIO6` | `Pin(6, Pin.IN, Pin.PULL_UP)` |
| 💡 DEL blanche | Sortie analogique (PWM) | `D5` | `GPIO8` | `PWM(Pin(8), freq=1000)` |
| 🔊 Buzzer actif | Sortie numérique (ON/OFF) | `D6` | `GPIO9` | `Pin(9, Pin.OUT)` |

---

## 5. 👥 Répartition initiale du travail

<table>
<tr>
<th width="50%">🧑‍💻 Juba Sadoudi</th>
<th width="50%">🔧 Ilyas Imerzoukene</th>
</tr>
<tr>
<td valign="top">

**Dépôt GitHub, affichage I2C, machine à états et logique**

- Création et configuration du dépôt (`README.md`, dossiers `src/` et `docs/`)
- Intégration de l'écran **OLED I2C** et des écrans (sélection, Lock, alerte, erreur)
- Lecture et filtrage du **potentiomètre (ADC)**
- Anti-rebond du **bouton-poussoir**
- Temporisation non bloquante (`ticks_ms()`)
- Gestion des erreurs et valeurs hors plage

</td>
<td valign="top">

**Câblage, capteur PIR, sorties DEL/buzzer et maquette**

- Raccordement sur breadboard selon le plan des broches (3,3 V)
- Vérification des branchements
- Programmation du **capteur PIR** (présence / mise en veille)
- Commande de la **DEL (PWM)** et du **buzzer**
- Fabrication et assemblage de la **maquette** (arrêt de bus)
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