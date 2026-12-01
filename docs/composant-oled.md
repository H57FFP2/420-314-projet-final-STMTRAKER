# Composant nouveau : Écran I2C OLED 128×32 (SSD1306)

## Spécifications consultées
- **Contrôleur / Résolution :** SSD1306, matrice monochrome `128 × 32` pixels.
- **Alimentation :** `3,3 V` (compatible avec l'alimentation 3,3 V de l'Arduino Nano ESP32).
- **Interface :** Bus I2C (`SDA` sur `A4` / `GPIO11`, `SCL` sur `A5` / `GPIO12`), adresse I2C typique `0x3C` (ou `0x3D`).
- **Pilotage MicroPython :** Utilisation de `SoftI2C` (ou `I2C`) et du pilote `ssd1306.py` (`SSD1306_I2C(128, 32, i2c)`).

## Points d'attention pour le prototype
- Vérifier l'adresse détectée par `i2c.scan()` avant d'initialiser l'affichage.
- Limiter les appels d'affichage dans la boucle principale (mise à jour ciblée / non bloquante) afin de ne pas ralentir la lecture du bouton et du potentiomètre.