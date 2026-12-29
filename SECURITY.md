# Sicherheit und Datenschutz / Security and privacy

## Deutsch

### Zugriff auf den Kalibrierungsassistenten

Der Assistent nutzt deine bestehende Sitzung in Home Assistant. Bei einem geladenen Zähler öffnet **Besuchen** den Assistenten direkt. Über die Optionen und bei der Einrichtung ist ein offener Dialog erforderlich. Sowohl der Assistent als auch die zugehörigen WebSocket-Befehle erfordern Administratorrechte. Die Integration ruft ausschließlich Bilder der zugeordneten Kamera ab. Melde dich auf gemeinsam genutzten Geräten nach Abschluss der Kalibrierung von Home Assistant ab.

Das Referenzbild bleibt während der Kalibrierung höchstens 15 Minuten im Arbeitsspeicher. Zur Gegenprobe erhält dein Browser ein zweites Bild. Bei bereits eingerichteten Geräten zählt der Sensor für den Bildspeicher das zusätzliche Referenzbild mit. Kopien im Browser erfasst er nicht. Im Konfigurationseintrag bleiben die bestätigten Positionen der Rollen und Zeiger sowie deren Zuordnung gespeichert. Bei der Ersteinrichtung übergibt die Integration den geprüften zweiten Stand und dessen Zeitpunkt über diesen Eintrag an den lokalen Messwertspeicher und entfernt die Übergabedaten anschließend aus dem Eintrag. Bei einer Nachkalibrierung bleiben die Messwerte unverändert.

### Installation und Berechtigungen

Meter Reader läuft als benutzerdefinierte Integration im selben Prozess wie Home Assistant. Dadurch hat der Code auch nach Updates weitreichende Zugriffsrechte. Installiere nur geprüfte Versionen aus einer vertrauenswürdigen Quelle und erstelle vor jedem Update eine Sicherung.

- **Verbindungen.** Meter Reader fragt keine Zugangsdaten oder Tokens ab. Die Integration nutzt die Kameraschnittstelle von Home Assistant. Sie betreibt keinen eigenen Webserver, verbindet sich nicht direkt mit dem Gerät und sendet keine Telemetriedaten. Die Kamera, Home Assistant und der Marketplace verwalten ihre Verbindungen und Berechtigungen jeweils selbst.
- **Kamerazugriff.** Wähle eine lokale Kamera. Prüfe, wer auf die Kamera, die Bilder, die Ablesetaste und die Einstellungen zugreifen darf. Wer **Jetzt ablesen** drücken darf, kann Aufnahmen auslösen und je nach Kamera die Beleuchtung einschalten. Meter Reader sperrt bestehende Livestreams nicht. Auch wenn du die Kamerakarte vom Dashboard entfernst, bleiben die Zugriffsrechte bestehen.
- **Aufnahmen.** Nach dem Abruf prüft die Integration das Bild. Sie verarbeitet ausschließlich JPEG-Dateien mit 640 × 480 Pixeln und höchstens 2 MiB. Pro Gerät läuft höchstens eine Ablesung gleichzeitig. Sobald sie abgeschlossen ist, kann die nächste ausgelöst werden. Achte darauf, dass Automationen keine endlosen Aufnahmeschleifen auslösen.

### Speicherung und Datenschutz

- **Bilder.** Die Integration hält Bilder höchstens 15 Minuten im Arbeitsspeicher. Im Browser, auf der Kamera oder in anderen Integrationen können Kopien verbleiben. Der Ablauf der Frist garantiert keine sichere Löschung aller Kopien.
- **Verbrauchsdaten.** Home Assistant speichert für jeden Eintrag lokal den aktuellen und höchstens einen vorherigen Vergleichsstand. Zusätzlich bleiben Zyklusdiagnosen, Tagesgrenzen und bis zu drei Zeitpunkte unveränderter Stände für Korrekturen gespeichert. Dazu gehören Zeitpunkt, Differenz und Verbrauchssummen für die einzelnen Zeiträume. Ab dem ersten gespeicherten Stand speichert die Integration den Zeitpunkt der letzten erfolgreichen Beobachtung auch bei gleichbleibendem Stand. Ein Prüfwert für das zuletzt akzeptierte JPEG bleibt bis zum Neuladen der Integration oder Neustart ausschließlich im Arbeitsspeicher. Er wird beim Bildablauf nicht entfernt. Aus dem Verbrauch lässt sich unter Umständen ableiten, wann jemand zu Hause ist. Berücksichtige deshalb auch die Aufbewahrung im Recorder, in den Langzeitstatistiken und in Sicherungen. Diagnoseexporte enthalten keine Fotos, Kamerakennungen oder Zählerstände.

### Sicherheitsprobleme melden

Melde Sicherheitsprobleme auf privatem Weg an die Projektverantwortlichen. Verwende auf GitHub **Report a vulnerability**, sofern die Funktion aktiviert ist. Veröffentliche keine Tokens, Bilder, Sicherungen oder ungefilterten Protokolle.

## English

Meter Reader runs as custom code inside Home Assistant. The integration and its updates have broad access to your system. Install reviewed versions from a trusted source and make a backup before updating.

### Access and camera controls

- Calibration uses your existing Home Assistant session. Use **Visit** for direct access on a loaded device. Setup and options links require an open dialog. Both the wizard and its WebSocket commands require administrator access.
- Meter Reader uses the configured camera through Home Assistant. It does not request credentials or tokens, run its own web server, connect directly to the camera or send telemetry. The camera, Home Assistant and the Marketplace manage their own connections and permissions.
- Use a local camera. Review who can access the camera, images, **Read now** button and settings. Anyone with access to the button can trigger a capture and, depending on the camera, turn on its light. Meter Reader cannot disable an existing stream. Hiding a dashboard card does not restrict access.
- After retrieving an image, Meter Reader accepts only 640 × 480 JPEGs of up to 2 MiB. Each device processes one reading at a time. Avoid automation loops that repeatedly request readings.

### Images and stored readings

- The integration keeps images in memory for up to 15 minutes. During calibration, it sends the reference and second image to your browser for review. On an existing device, **Image memory** includes the temporary reference JPEG and excludes browser copies. The integration entry keeps the confirmed calibration points and their mapping. During initial setup, Meter Reader uses the entry to transfer the verified second reading and its timestamp to local storage, then removes the temporary reading data from the entry. Recalibration leaves readings unchanged.
- Browsers, cameras and other integrations may retain copies. Expiration does not guarantee secure erasure. Sign out after use on shared devices.
- Home Assistant stores the current reading and up to one previous checkpoint per meter, including timestamps, differences and period totals. Cycle diagnostics, day boundaries and up to three timestamps of unchanged readings are also stored for corrections. Once a starting value is stored, the integration stores the time of the last successful observation even if the reading has not changed. A fingerprint of the last accepted JPEG remains in memory after the images expire. It is never written to disk by the integration and is discarded on reload or restart. Water use can reveal when someone is home. Review how long you keep Recorder data, statistics and backups. The integration's diagnostics omit photos, camera identifiers and meter readings.

### Reporting a security issue

Contact the maintainer privately. Use GitHub's **Report a vulnerability** option if available. Never publish tokens, photos, backups or unfiltered logs.
