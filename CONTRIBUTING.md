# Hilf beim nächsten Zählerprofil / Help with the next meter profile

## Deutsch

### Ablesung vor dem Speichern prüfen

Die Vorschau ist ein optionales Werkzeug zum Prüfen von Zählerprofilen. Für den normalen Betrieb genügt die [Kalibrierung in Home Assistant](GUIDE.de.md). Für die lokale Vorschau brauchst du Python, Pillow und NumPy. Führe im Hauptverzeichnis des Projekts `python tools/preview.py` aus und öffne die [Vorschau im Browser](http://127.0.0.1:8766/). Dein Rechner verarbeitet das ausgewählte Foto im Arbeitsspeicher. Der lokale Dienst benötigt keine Zugangsdaten zu Home Assistant und speichert keine Bilder auf der Festplatte. Du beendest ihn im Terminal mit **Strg+C**.

Verwende ein JPEG mit **640 × 480 Pixeln und höchstens 2 MiB**. Diese Vorgabe gilt auch für das direkt im Browser geöffnete Skizzenwerkzeug.

Markiere die fünf Rollenmitten Z1 bis Z5 von links nach rechts. Setze anschließend die vier Punkte auf die Drehachsen der Zeiger. Beginne rechts oben beim 100-Liter-Zeiger und gehe über 10 und 1 Liter bis zum 0,1-Liter-Zeiger links unten. Falls du die Zeiger in der anderen Richtung markiert hast, wähle **Zeigerreihenfolge umkehren**.

Nach dem letzten Punkt und nach jeder Korrektur erscheint die Auswertung automatisch. Bei unsicherer Erkennung zeigt das Werkzeug je nach Ergebnis nur ganze Liter oder keinen Wert an. Vergleiche das Kontrollbild und den erkannten Stand mit dem mechanischen Zähler. Bestätige das Ergebnis erst danach und wähle **M100-Testprofil speichern**. Wenn du einen Punkt verschiebst, musst du das Ergebnis erneut bestätigen.

**Was wird exportiert?** In der lokalen Vorschau speichert **Rohpunkte exportieren** die Datei `meter-layout.json`. Beim direkten Öffnen von `layout.html` heißt die gleiche Schaltfläche **Skizze speichern**. Nach dem Prüfen und Bestätigen der Vorschau speichert **M100-Testprofil speichern** das normalisierte Profil als `m100-testprofil.json`. Beide Dateien enthalten ausschließlich Geometriedaten. Keiner der Exporte ändert Home Assistant.

Das Testprofil verwendet dieselbe Erkennung wie die Integration. Die Umrechnung ist auf einen Skalenradius von etwa 50 Pixeln abgestimmt. Prüfe andere Montagen gesondert. Beim Export wird nichts installiert. Für eine Modellanfrage kannst du über **Rohpunkte exportieren** die ursprünglichen Bildkoordinaten speichern. Wenn du die HTML-Datei direkt im Browser öffnest, kannst du auch ohne Auswertung eine Skizze erstellen.

**Punkte bearbeiten.** Ziehe einen Kreis oder seine Nummer an die gewünschte Stelle. Mit den Pfeiltasten kannst du den ausgewählten Punkt pixelgenau verschieben. Mit **Punkt löschen** oder der Taste **Entf** entfernst du nur diesen Punkt. Klicke ins Bild, um ihn neu zu setzen. Die übrigen Nummern bleiben erhalten. Mit **Rückgängig** kannst du auch eine vollständig gelöschte Skizze wiederherstellen. Sobald alle neun Punkte gültig sind, kannst du die Skizze speichern.

### Ein neues Zählerprofil vorschlagen

1. **Modell beschreiben.** Gib in der [Modellanfrage](https://github.com/losnoxos/ha-meter-reader/issues/new?template=meter-profile.yml) Hersteller, Modell, Anzahl der Rollen, Zeigerfarben, Stellenwerte und Drehrichtung an. Lass Kennnummern, Anschrift und Fotos aus dem öffentlichen Beitrag heraus.
2. **Bei Bedarf eine Skizze erstellen.** Hat dein Zähler fünf Rollen und vier Zeiger, lade [layout.html](tools/layout.html) herunter und öffne die Datei lokal im Browser. Wähle ein JPEG mit 640 × 480 Pixeln bis 2 MiB aus und markiere die fünf Rollenmitten und die vier Drehpunkte. Prüfe die JSON-Datei und kopiere ihren Inhalt als Text in die Modellanfrage. Das Werkzeug versendet keine Daten und exportiert weder Bilder noch Messwerte. Bei einem anderen Aufbau genügt die Modellbeschreibung.
3. **Beispiele vorbereiten.** Für eine erste Einschätzung helfen drei bis fünf Originalaufnahmen aus derselben Position über einige Minuten. Ideal sind Bilder vor, während und nach einem normalen Wasserverbrauch. Ein Rollenwechsel ist besonders hilfreich. Verbrauche dafür kein zusätzliches Wasser. Notiere je Bild die laufende Nummer, die Sekunden seit der ersten Aufnahme und den am Zähler abgelesenen Wert mit Einheit. Kennzeichne unsichere Stellen mit `?`. Ein Beispiel für den zweiten Eintrag ist `02.jpg | +45 s | 333,364 m³ | Verbrauch`.
4. **Fotos zunächst bei dir behalten.** Gib in der Anfrage nur an, ob du beim Testen helfen möchtest. Vereinbare bei Bedarf vorab privat den Übertragungsweg, Verwendungszweck und die Aufbewahrungsdauer. Teile nur eigene Bilder, die du weitergeben darfst. Entferne Metadaten und mache Seriennummern, QR-Codes, Spiegelungen und die Umgebung unkenntlich. Lass das Zifferblatt unverändert. Auch Verbrauchsdaten können persönliche Informationen verraten. Das Werkzeug lädt keine Fotos hoch. Mit der Weitergabe erlaubst du keine Veröffentlichung.
5. **Vorlage prüfen.** Die Skizze enthält die Pixelkoordinaten im Originalbild. Die geprüfte [M100-Vorlage](custom_components/meter_reader/profiles/heitland_m100.json) verwendet eine normierte Bildfläche von 920 × 1080 Pixeln. Eine Skizze lässt sich daher nicht direkt als Profil installieren. Die aktuelle Erkennung setzt fünf schwarze Rollen und vier rote Zeiger für 100, 10, 1 und 0,1 Liter voraus. Die Zeiger drehen sich im Uhrzeigersinn, die Null liegt jeweils oben. Prüfe abweichende Anordnungen, Durchmesser, Schriften oder Farben gesondert. Eine kurze Bildserie reicht nicht aus, um die Erkennung aller Ziffern zu beurteilen.
6. **Änderungen testen.** Reiche Änderungen mit geprüften Daten und reproduzierbaren Tests ein. Führe die vorhandenen Tests mit `python -B -m unittest discover -s tests -v` aus. Besprich bei anderen Bauarten zuerst das Modell und die Beispiele in der Modellanfrage. Führe in Home Assistant keine fremden Skripte aus und installiere keine Firmware aus unbekannter Quelle.

**Testumgebung.** Die komplette Testsuite braucht zusätzlich zur lokalen Vorschau Home Assistant und dessen Frontend. Nutze eine separate Python-3.14-Umgebung. Die genauen Paketversionen, das native TurboJPEG-Paket für Ubuntu und die Prüfbefehle stehen im [Validierungsworkflow](.github/workflows/validate.yml). Installiere diese Testabhängigkeiten nur in der Entwicklungsumgebung.

## English

### Suggest a meter model

1. **Describe your meter.** Open a [model request](https://github.com/losnoxos/ha-meter-reader/issues/new?template=meter-profile.yml). Include the make, model, number of wheels, pointer colours, scale values and direction of rotation. Omit serial numbers, addresses and photos.
2. **Add an optional sketch.** For a meter with five wheels and four pointers, download [layout.html](tools/layout.html) and open the file in your browser. Select a 640 × 480 JPEG of up to 2 MiB and mark the five wheel centres and four pointer pivots. Review the exported JSON and paste it into the issue. The sketch contains coordinates only. For other layouts, a description is enough.
3. **Prepare examples locally.** Keep the camera fixed and take three to five photos over a few minutes before, during and after normal use. A photo of a wheel moving between digits is particularly helpful. You do not need to use extra water. For each photo, record its sequence number, elapsed time, manual reading and unit. Mark uncertain digits with `?`. A sample entry looks like `02.jpg | +45 s | 333.364 m³ | in use`.
4. **Keep the photos private.** In the issue, simply indicate that you are willing to test. If photos are needed, agree privately on how to transfer them, what they will be used for and how long they will be kept. Share only images you have permission to use. Remove metadata and obscure identifiers, QR codes, reflections and surroundings without changing the meter face. Water usage can also reveal private information. Sharing an image does not grant permission to publish it.

### Check the M100 layout

A sketch stores coordinates in pixels from the original image. The [M100 template](custom_components/meter_reader/profiles/heitland_m100.json) uses a standardised 920 × 1080 coordinate system. You cannot install a raw sketch as a meter profile.

The current reader expects five black wheels and four red pointers that turn clockwise, with zero at the top. Their scales represent 100, 10, 1 and 0.1 litres. Different layouts, dial sizes, fonts or colours require separate testing. A short sequence of photos cannot establish whether the reader recognises every digit reliably.

### Preview a reading on your computer

This optional tool is for testing layouts. Use a 640 × 480 JPEG of up to 2 MiB. For normal use, [calibrate the meter in Home Assistant](GUIDE.md).

1. With Python, Pillow and NumPy installed, run `python tools/preview.py` from the source directory. Open [the local preview](http://127.0.0.1:8766/#en). The preview service processes the selected image on your computer without saving the image to disk or requiring Home Assistant credentials.
2. Mark wheels Z1–Z5 from left to right. Then mark the pointer pivots from top right to bottom left in the order 100 L, 10 L, 1 L and 0.1 L. If you marked the pivots in the opposite order, reverse their order in the tool.
3. Drag a circle or its number to move a point. Use the arrow keys for fine adjustments. Press **Delete** or select **Delete point** to remove the selected point. Click the image to replace it. The other points keep their numbers. **Undo** also restores a cleared sketch.
4. The preview updates when you place the ninth point and after each edit. If the reader is uncertain, it may show only whole litres or no reading at all. Compare the annotated image with the actual meter before confirming and exporting the M100 test profile. Moving a point clears your confirmation.
5. Stop the service by pressing **Ctrl+C** in the terminal. Exporting a profile does not install it in Home Assistant.

**What gets exported?** Select **Export raw points** in the local preview or **Save sketch** when opening `layout.html` directly. Both save `meter-layout.json`. After checking and confirming the preview, select **Save M100 test profile** to export the normalised layout as `m100-testprofil.json`. Both files contain geometry only. Neither export changes Home Assistant.

The preview uses the same recognition code as the integration. The M100 layout assumes a dial radius of about 50 pixels. Check each camera mount separately. Opening the HTML file directly allows sketching without running the recognition service.

### Contribute code

Discuss other types of meters and sample layouts before submitting code. Include reproducible tests and use only reviewed data. Run `python -B -m unittest discover -s tests -v` from the repository root in an isolated Python 3.14 environment. The full test suite also needs Home Assistant and its frontend. The [validation workflow](.github/workflows/validate.yml) lists the pinned dependencies, the native TurboJPEG package for Ubuntu and the commands to run. Install these dependencies only in your development environment. Never run untrusted scripts or firmware in Home Assistant.
