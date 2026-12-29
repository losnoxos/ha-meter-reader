![Meter Reader](docs/images/icon.png)

# Meter Reader · 0.2.1

[English](README.md) · [Installation](INSTALL.md#deutsch) · [Anleitung](GUIDE.de.md) · [Sicherheit](SECURITY.md#deutsch)

Meter Reader liest den **Wasserzähler Ernst Heitland M100** anhand von Fotos in Home Assistant ab. Das Kontrollbild zeigt die erkannten Ziffern und Zeiger. So kannst du die Ablesung direkt mit der Wasseruhr vergleichen. Home Assistant wertet die Bilder lokal aus. Die Kamera übernimmt Aufnahme und Beleuchtung.

**Die Erkennung ist experimentell.** Prüfe die Werte regelmäßig, besonders nach Änderungen an der Kameraposition. Verwende die Ablesungen weder für Abrechnungen noch für den Leckschutz oder eine automatische Absperrung.

![Geräteseite mit Gesamtstand, Verbrauch und Steuerung anhand von Beispielwerten](docs/images/device.png)

## Was du brauchst

- Home Assistant **ab 2026.12.3**, Administratorrechte und einen Browser, der einen zweiten Tab öffnen kann.
- Einen M100 mit fünf schwarzen Ziffernrollen und vier roten Zeigern. [Ein anderes Zählermodell vorschlagen](CONTRIBUTING.md#deutsch).
- Eine fest montierte, in Home Assistant registrierte Kamera, die auf Anfrage ein aktuelles, aufrechtes **JPEG mit 640 × 480 Pixeln und höchstens 2 MiB** liefert. Das gesamte Zifferblatt muss sichtbar und gleichmäßig ausgeleuchtet sein. Verwende pro Zähler eine eigene Kamera.

Eine geeignete Kamera kann ihre Firmware behalten. Falls du eine Kamera für Einzelbilder einrichten möchtest, hilft die [Anleitung zum Wechsel auf ESPHome](MIGRATION.md#deutsch). Meter Reader benötigt keinen zusätzlichen Rechner, MQTT-Broker oder Cloud-Dienst. Home Assistant enthält Pillow und lädt bei Bedarf während der Installation NumPy nach.

## Zähler einrichten

1. Sichere Home Assistant, [installiere die Integration](INSTALL.md#deutsch) und starte Home Assistant neu. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → Meter Reader**.
2. Wähle Kamera und Profil. Lass den Einrichtungsdialog offen. Falls der Kalibrierungsassistent nicht automatisch startet, nutze die Schaltfläche in Schritt 2.
3. Nimm das Referenzfoto auf, markiere die fünf Rollenmitten und vier Zeigerdrehpunkte und prüfe das Ergebnis. **Entnimm erst jetzt etwa einen Liter Wasser.** Nimm die Gegenprobe auf, vergleiche sie mit der Wasseruhr und wähle innerhalb von 15 Minuten nach dem ersten Foto **Zählerstand setzen**.
4. Kehre zum ersten Tab zurück. Prüfe Startwert, Zeitplan und Verbrauchssensoren und bestätige die Einrichtung. Bei neuen Zählern ist eine automatische Ablesung alle fünf Minuten voreingestellt. Du kannst zwischen 1 und 1.440 ganzen Minuten wählen.

![Kalibrierungsassistent mit fünf markierten Ziffernrollen und vier Zeigerdrehpunkten an einem simulierten Zähler](docs/images/calibration.png)

## Den ersten Verbrauch verstehen

Das zweite Foto liefert den Startwert. Aus 333,3635 m³ werden zum Beispiel 333,363 m³. Die Entnahme zwischen beiden Aufnahmen zählt nicht zum Verbrauch. Drücke **Jetzt ablesen** oder warte ein Intervall. Bei 333,364 m³ ergibt sich ein Verbrauch von **1 Liter**. Bleibt der Stand auf ganze Liter genau gleich, siehst du **0 Liter**.

Wähle im Energie-Dashboard für diesen Zähler ausschließlich **Gesamtzählerstand** als Wasserquelle. Separate Sensoren zeigen den Verbrauch der laufenden Stunde, für heute, gestern, die laufende Woche, den Monat und das Jahr.

Über **Besuchen** am Gerät oder **Konfigurieren → Kalibrierungsassistent** kannst du neu kalibrieren, ohne den Gesamtstand zu ändern. Unter **Konfigurieren** kannst du Kamera, Zeitplan, Bildaufbewahrung und Verbrauchssensoren ändern, einen Funktionstest starten oder den letzten Stand korrigieren. [Messlücken, Korrekturen und Diagnose](GUIDE.de.md)

## Daten und Datenschutz

Eine Messung fordert bis zu drei Bilder an. Für einen geänderten Stand müssen zwei unterschiedliche Fotos denselben ganzen Literwert ergeben. Meter Reader prüft auf wiederholte Bilder und hält Original und Kontrollbild bis zu 15 Minuten im Arbeitsspeicher. Beim Öffnen eines Bildes entsteht keine neue Aufnahme.

Kalibrierung, bestätigter Gesamtstand, Verbrauchssummen und Zeitpunkt der letzten Beobachtung bleiben nach einem Neustart erhalten. Home Assistant kann zusätzlich den Sensorverlauf speichern. Meter Reader lädt keine Bilder ins Internet hoch und schränkt den Kamerazugriff anderer Anwendungen nicht ein. [Speicherung und Berechtigungen](SECURITY.md#deutsch) · [Änderungen](CHANGELOG.md)
