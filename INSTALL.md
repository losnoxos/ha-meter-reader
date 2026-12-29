# Meter Reader · Installation

[Deutsch](#deutsch) · [English](#english)

## Deutsch

### Vorbereitung

Du brauchst Home Assistant ab 2026.12.3, Administratorrechte, eine Sicherung und einen Browser, der einen zweiten Tab öffnen kann. Die Installation kann Internetzugang zum Nachladen von NumPy erfordern. Lies die [Sicherheitshinweise](SECURITY.md#deutsch).

Prüfe, ob die registrierte Kamera aktuelle, aufrechte JPEGs mit 640 × 480 Pixeln und höchstens 2 MiB liefert. Alle fünf Rollen und vier roten Zeiger des Heitland M100 müssen gut ausgeleuchtet und vollständig sichtbar sein. Schließe Liveansichten und pausiere andere Aufnahmepläne für diese Kamera.

### Installation wählen

- **Marketplace (vormals HACS)** · Sobald der Eintrag verfügbar ist, öffne **Einstellungen → Marketplace**, suche nach **Meter Reader** von **losnoxos**, wähle **Installieren** und bestätige. Vor der Katalogaufnahme kann ein Administrator mit verbundenem GitHub-Konto ein öffentliches Repository mit gültigem Release über den Link als **Integration** hinzufügen.
- **Manuell aus dem Quellcode** · Kopiere den vollständigen Ordner `custom_components/meter_reader` nach `/config/custom_components/`. Lass alle anderen Integrationen unverändert.
- **Manuell aus einem Release** · Entpacke den Inhalt von `meter_reader.zip` direkt nach `/config/custom_components/meter_reader/`. Das Archiv enthält die Dateien der Integration ohne übergeordneten Ordner.

Bei einer manuellen Installation steht `/config` für das Verzeichnis mit `configuration.yaml`. Prüfe, dass `manifest.json` und `wizard.js` direkt in `custom_components/meter_reader` liegen. **Starte Home Assistant vollständig neu.** Fehlt die Integration danach, lade die Browserseite neu und prüfe das Home-Assistant-Protokoll.

### Erste Einrichtung

Die Abbildungen zeigen einen simulierten Zähler.

1. **Kamera auswählen.** Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → Meter Reader**. Gib dem Zähler einen Namen und wähle die Kamera und das Profil **Heitland M100**.

   ![Schritt 1 mit Kamerawahl und Zählerprofil](docs/images/camera.png)

2. **Kalibrieren.** Lass den ersten Tab offen. Der Assistent öffnet sich in deinem eigenen Home Assistant. Falls der Browser das Fenster blockiert, nutze **Website öffnen** in Schritt 2. Nimm das Referenzfoto auf, markiere die neun Punkte und prüfe das Kontrollbild. Bestätige es und entnimm dann etwa einen Liter Wasser. Nimm die Gegenprobe auf, vergleiche sie mit der Wasseruhr und wähle nach der zweiten Bestätigung **Zählerstand setzen**. Ab dem ersten Foto hast du 15 Minuten Zeit. [Markierungen und Gegenprobe](GUIDE.de.md)

   ![Schritt 2 mit markierten Rollen und Zeigern](docs/images/calibration.png)

3. **Ablesung planen.** Im ersten Tab steht bereits der zweite Wert in ganzen Litern. Aus 333,3635 m³ werden 333,363 m³. Wähle die Verbrauchssensoren und prüfe die Automatik. Voreingestellt sind fünf Minuten. Möglich sind 1 bis 1.440 ganze Minuten.

   ![Schritt 3 mit Startwert und Zeitplan](docs/images/confirm.png)

4. **Angaben prüfen.** Bestätige die Zusammenfassung. Drücke am Gerät **Jetzt ablesen** oder warte ein Intervall. Die nächste gültige Messung zeigt den ersten Verbrauch. Wähle im Energie-Dashboard unter **Wasser** nur **Gesamtzählerstand** für diese Wasseruhr.

   ![Schritt 4 mit Kamera, Startwert und Intervall](docs/images/summary.png)

**Kamera bereits zugeordnet?** Blende unter **Geräte & Dienste** die deaktivierten Integrationen ein. Aktiviere den vorhandenen Eintrag wieder. Zum Wechsel der Kamera am selben Zähler nutze **Konfigurieren → Kamera und Profil**.

### Aktualisieren oder entfernen

**Update.** Sichere Home Assistant und schließe offene Einrichtungsdialoge. Behalte den vorhandenen Eintrag. Aktualisiere über den Marketplace oder ersetze bei manueller Installation nur den vollständigen Ordner `custom_components/meter_reader`. Starte Home Assistant neu, lade die Browserseite neu und prüfe die Version. Kalibrierung, Einstellungen und Messwerte bleiben erhalten. [Fehlender Startwert oder Korrekturen](GUIDE.de.md)

**Entfernen.** Lösche unter **Einstellungen → Geräte & Dienste → Meter Reader** nur die nicht mehr benötigten Einträge. Dabei gehen die Kalibrierung und lokalen Messwerte des jeweiligen Zählers verloren. Entferne nach dem letzten Eintrag die Integration über den Marketplace oder bei manueller Installation den Ordner `custom_components/meter_reader`. Starte Home Assistant neu. Die Kamera, Recorder-Daten und Sicherungen werden separat verwaltet.

## English

### Before you start

Use Home Assistant 2026.12.3 or later, an administrator account and a browser that can open a second tab. Make a backup and read the [security notes](SECURITY.md#english). Home Assistant may need internet access to download NumPy.

Check that the registered camera supplies fresh, upright 640 × 480 JPEGs of up to 2 MiB. All five wheels and four red pointers of the Heitland M100 must be well lit and fully visible. Close live views and pause other capture schedules for this camera.

### Choose an installation method

- **Marketplace (formerly HACS)** · Once listed, open **Settings → Marketplace**, find **Meter Reader** by **losnoxos**, select **Install** and confirm. Before catalog inclusion, an administrator with GitHub connected can add a public repository with a valid release by link as an **Integration**.
- **Manual installation from source** · Copy the entire `custom_components/meter_reader` folder into `/config/custom_components/`. Leave all other integrations in place.
- **Manual installation from a release** · Extract the contents of `meter_reader.zip` directly into `/config/custom_components/meter_reader/`. The integration files are at the root of the archive.

For manual installation, `/config` represents the directory containing `configuration.yaml`. Check that `manifest.json` and `wizard.js` are directly inside `custom_components/meter_reader`. **Restart Home Assistant.** If the integration is missing, refresh the browser and check the Home Assistant logs.

### First setup

The screenshots show a simulated meter.

1. **Choose a camera.** Open **Settings → Devices & services → Add integration → Meter Reader**. Enter a meter name, select the camera and choose the **Heitland M100** profile.

   ![Step 1 with camera selection and meter profile](docs/images/camera-en.png)

2. **Calibrate the meter.** Leave the first tab open. The wizard runs in your own Home Assistant. If the browser blocks it, use **Open website** in step 2. Take a reference photo, mark all nine points and check the annotated image. Confirm it, then use about one litre of water. Take a second photo, compare it with the physical meter and select **Set meter reading** after the second confirmation. You have 15 minutes from the first photo. [Placement and verification](GUIDE.md)

   ![Step 2 with the marked wheels and pointers](docs/images/calibration-en.png)

3. **Schedule readings.** The first tab now shows the second reading in whole litres. For example, 333.3635 m³ becomes 333.363 m³. Select your usage sensors and check the schedule. Automatic readings default to every five minutes. Choose any whole number of minutes from 1 to 1440.

   ![Step 3 with starting value and schedule](docs/images/confirm-en.png)

4. **Review settings.** Confirm the summary. On the device, press **Read now** or wait one interval. The next accepted measurement shows the first usage figure. In the Energy dashboard, under **Water**, select only **Total water meter reading** for this meter.

   ![Step 4 with camera, starting value and interval](docs/images/summary-en.png)

**Camera already assigned?** Show disabled integrations under **Devices & services** and re-enable the existing entry. To replace the camera on the same meter, use **Configure → Camera and profile**.

### Updates and removal

**Update.** Back up Home Assistant and close unfinished setup dialogs. Keep the existing entry. Update through the Marketplace or, for manual installations, replace only the complete `custom_components/meter_reader` folder. Restart Home Assistant, refresh the browser and check the version. Calibration, settings and readings are preserved. [Missing starting values and corrections](GUIDE.md)

**Removal.** Under **Settings → Devices & services → Meter Reader**, delete only the entries you no longer need. This deletes the calibration and local readings of each removed meter. After the last entry, remove the integration through the Marketplace or, for manual installations, remove the `custom_components/meter_reader` folder. Restart Home Assistant. The camera, Recorder data and backups are managed separately.
