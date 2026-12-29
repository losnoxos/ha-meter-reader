# Meter Reader einrichten und prüfen

[English](GUIDE.md) · [Installation](INSTALL.md#deutsch) · [Sicherheit](SECURITY.md#deutsch)

## Kalibrierung in Home Assistant

Öffne als Administrator **Einstellungen → Geräte & Dienste → Integration hinzufügen → Meter Reader**. Gib dem Zähler einen Namen und wähle Kamera und Profil aus. Wenn du einen vorhandenen Zähler neu kalibrieren möchtest, wähle stattdessen **Konfigurieren → Kalibrierungsassistent**.

Bei der Ersteinrichtung öffnet Home Assistant den Assistenten nach der Kameraauswahl automatisch in einem zweiten Tab oder Fenster. Falls der Browser das Öffnen blockiert, nutze die Schaltfläche in Schritt 2 von 4 des Home-Assistant-Dialogs. Bei einer Nachkalibrierung öffnest du den Link im Dialog. **Lass den ersten Tab bis zum Speichern offen.** Falls du den Dialog versehentlich geschlossen hast, starte die Kalibrierung erneut über die Integration.

Pro Zähler kann nur eine Kalibrierung laufen. Die HA-Dialoge enden nach 15 Minuten ohne Aktivität. Bei **Besuchen** beginnt die Frist erst mit dem Referenzfoto. Ab diesem Foto hast du bei der Einrichtung 15 Minuten Zeit, bei der Nachkalibrierung gilt die eingestellte Bildaufbewahrung von 1 bis 15 Minuten.

1. **Nimm das Referenzbild auf.** Schließe vorher offene Liveansichten der Kamera und pausiere andere Aufnahmepläne. Währenddessen setzt Meter Reader die regulären Ablesungen dieses Zählers aus.
2. **Markiere die Rollen und Zeiger.** Klicke von links nach rechts in die Mitte der fünf Ziffernrollen. Markiere anschließend die vier Drehpunkte der Zeiger von rechts oben nach links unten. Beginne mit 100 Litern. Danach folgen 10 Liter, 1 Liter und 0,1 Liter. Bei einer erneuten Kalibrierung siehst du die zuletzt gespeicherten Punkte.
3. **Prüfe das Kontrollbild.** Stimmen die erkannten Ziffern und Zeigerrichtungen mit dem Foto überein? Ziehe falsch gesetzte Punkte an die richtige Stelle oder verwende die Pfeiltasten. Mit **Punkt löschen** oder der Taste **Entf** kannst du einen ausgewählten Punkt entfernen und neu setzen. Der Assistent wertet dasselbe Bild erneut aus. Wenn alles stimmt, setze das erste Häkchen.
4. **Lass jetzt etwa einen Liter Wasser durch den Zähler laufen.** Fülle zum Beispiel eine Gießkanne. Drücke anschließend **Gegenprobe aufnehmen**. Wasser, das du schon vor dem ersten Foto verbraucht hast, zählt für die Gegenprobe nicht.
5. **Vergleiche das zweite Ergebnis mit dem neuen Foto und der Wasseruhr.** Wenn die Ablesung stimmt, setze das zweite Häkchen. Wähle bei der Ersteinrichtung **Zählerstand setzen**. Bei einer Nachkalibrierung wählst du **Kalibrierung speichern**. Änderst du einen Punkt, musst du die Gegenprobe wiederholen.
6. **Kehre zum ersten Tab zurück.** Aus 333,3635 m³ werden 333,363 m³. Prüfe **Automatisch ablesen** und das Intervall von 1 bis 1.440 ganzen Minuten. Bei neuen Zählern sind fünf Minuten und eingeschaltete Automatik vorgeschlagen. Wähle die Verbrauchssensoren und bestätige in Schritt 4 die Zusammenfassung.

![Markierungen der Ziffernrollen und Zeiger bei der Ersteinrichtung.](docs/images/calibration.png)

### Warum bleibt das zweite Häkchen grau?

Der Assistent vergleicht die beiden Zählerstände auf ganze Liter genau. Bei 333,3714 m³ auf dem ersten Foto muss der Zähler für die Gegenprobe mindestens 333,372 m³ anzeigen. Bei 333,3719 m³ hat sich nur die vierte Nachkommastelle geändert. Warte, bis der Zähler die angezeigte Grenze erreicht hat, und drücke erneut **Gegenprobe aufnehmen**. Das erste Foto und die Markierungen bleiben erhalten.

Auch bei einem identischen Foto, einem niedrigeren Stand, einem zu großen Sprung oder einem unsicheren Literwert bleibt die Bestätigung gesperrt. Prüfe, ob die Kamera tatsächlich ein neues Bild liefert. Steht der kleinste Zeiger nahe einem Teilstrich, kann die vierte Nachkommastelle fehlen. Bei unklarer Litergrenze nahe 0 oder 10 wird der gesamte Wert verworfen. Entnimm bei Bedarf etwas Wasser und wiederhole die Aufnahme.

## Vom ersten Foto zum Verbrauch

**Der Gesamtzählerstand erscheint sofort nach der Einrichtung.** Der Stand der bestätigten Gegenprobe ist der Startwert. Die Differenz zwischen den Kalibrierungsfotos zählt nicht zum Verbrauch. Bei einer späteren Nachkalibrierung bleiben alle Messwerte erhalten. Die nächste reguläre Ablesung berücksichtigt dann auch den Verbrauch während der Nachkalibrierung.

1. Öffne das Gerät unter **Einstellungen → Geräte & Dienste → Meter Reader** und prüfe den Gesamtzählerstand. Drücke **Jetzt ablesen** oder warte auf den nächsten geplanten Abruf.
2. Die nächste gültige Ablesung aktualisiert den Gesamtstand automatisch und zeigt die erste Verbrauchsdifferenz. Steigt der Stand von 333,363 auf 333,365 m³, sind das 2 Liter. Bleibt der Stand auf ganze Liter genau gleich, siehst du 0 Liter.
3. Vergleiche die Ablesung mit dem mechanischen Zähler. Prüfe bei Abweichungen die Beleuchtung, mögliche Spiegelungen und die Kameraposition. Eine manuelle Korrektur ist unter **Konfigurieren → Zählerstand bestätigen oder korrigieren** möglich.
4. Aktiviere bei Bedarf unter **Konfigurieren → Ablesung planen** die Automatik. Das voreingestellte Intervall beträgt fünf Minuten. Bei ausgeschalteter Automatik kannst du weiterhin manuell ablesen.
5. Wähle im Energie-Dashboard unter **Wasser** ausschließlich den **Gesamtzählerstand**. Dieser Sensor verwendet die Einheit m³, die Geräteklasse `water` und die Zustandsklasse `total`. Neue Statistikwerte können zeitversetzt erscheinen.

**Nach einem Update** · Einstellungen und bestehende Messwerte bleiben erhalten. Bei einem älteren Eintrag ohne Startwert setzt die erste gültige reguläre Ablesung den Gesamtstand automatisch, egal ob du **Jetzt ablesen** drückst oder der Zeitplan die Aufnahme auslöst. Erst die folgende gültige Ablesung liefert eine Differenz. Fehlt die Kalibrierung, öffne zuerst **Konfigurieren → Kalibrierungsassistent**.

Eine umbenannte Kamera bleibt zugeordnet. Beim Austausch der Kamera am selben Zähler wählst du **Konfigurieren → Kamera und Profil**. Erst nach der neuen Gegenprobe und **Kalibrierung speichern** wechselt die Zuordnung. Für einen anderen mechanischen Zähler richte einen eigenen Eintrag ein.

## Welche Entitäten gibt es?

Unter **Steuerung** kannst du sofort ablesen, die Automatik umschalten und das Intervall ändern. Unter **Sensoren** siehst du Gesamtstand, Verbrauch, Status und letzte gültige Ablesung. Home Assistant zeigt den Zeitpunkt relativ an. Öffne die Entität für Details. **Diagnose** enthält die Bilder, den optisch erkannten Stand, weitere Zeitangaben und Fehlerdaten.

[Gerät](docs/images/device.png) · [Diagnose](docs/images/diagnosis.png) · [Mobilansicht](docs/images/mobile.png)

| Entität | Funktion |
|---|---|
| Jetzt ablesen | Startet eine Messung mit höchstens drei Aufnahmen. |
| Optisch erkannter Stand | Zeigt den optisch erkannten Stand mit bis zu vier Nachkommastellen. |
| Ablesestatus | Zeigt das Ergebnis der letzten Prüfung oder die Ursache eines Fehlers. |
| Gesamtzählerstand | Zeigt den Startwert und danach den zuletzt akzeptierten Stand in m³. |
| Verbrauch seit letzter Ablesung | Zeigt die Differenz zum vorherigen Stand in Litern. |
| Originalbild und Kontrollbild | Zeigen das Kamerafoto und die erkannten Markierungen für höchstens 15 Minuten. |
| Letzte gültige Ablesung | Zeigt, wann die Integration zuletzt einen Wert akzeptiert hat. |
| Bildspeicher | Zeigt, wie viele KiB die gespeicherten Bilddaten im Arbeitsspeicher der Integration belegen. |
| Letzte Messung · Auswertung | Gibt an, wie lange die letzte Bildauswertung der abgeschlossenen Messung dauerte, ohne Wartezeit auf die Kamera. |
| Letzte Messung · Aufnahmen | Zeigt, wie viele Bilder die Integration bei der letzten abgeschlossenen Messung angefordert hat. |
| Automatisch ablesen und Ableseintervall | Direkt am Gerät einstellbar. Ein geänderter Zeitplan beginnt sofort mit einem neuen Intervall. |
| Letzter Versuch, Nächste Ablesung | Beginn des letzten Versuchs und nächster Termin bei eingeschalteter Automatik. |
| Messbeginn, Stand zu Tagesbeginn und Messzeit des Anfangsstands | Beginn der Aufzeichnung und letzte bekannte Beobachtung vor dem heutigen Tag. Bei älteren Installationen können diese Angaben fehlen. |
| Verbrauchssensoren | Laufende Stunde, heute, gestern, Woche, Monat und Jahr in Litern. |
| Messungen heute | Alle heute abgeschlossenen Messungen, erfolgreiche und fehlgeschlagene zusammen. Auch bei bis zu drei Aufnahmeversuchen zählt jede Messung nur einmal. Der Tageszähler beginnt um Mitternacht bei null. |
| Erfolgreich heute, Fehlgeschlagen heute, Erfolgsquote heute | Je Messzyklus ein Ergebnis, auch bei drei Fotos. Ohne abgeschlossenen Zyklus gibt es keine Quote. |
| Fehler in Folge, Letzter Fehler und Zeitpunkt | Eine erfolgreiche Messung beendet die Fehlerfolge. Die letzte Ursache bleibt sichtbar. |

**Besuchen** unter Geräte-Informationen führt direkt zur Kalibrierung. Alternativ nutze **Konfigurieren → Kalibrierungsassistent**. Der Start über Konfigurieren benötigt den geöffneten Dialog. **Bildaufbewahrung** gilt für 1 bis 15 Minuten, auch für die Gegenprobe. **Diagnose und Funktionstest** fordert nach Bestätigung ein Testbild an. Der Test und die Kalibrierung zählen nicht als Messzyklen.

Unter **Konfigurieren → Verbrauchssensoren** wählst du aus sechs Zeiträumen die gewünschten Verbrauchssensoren aus. Die Berechnung läuft unabhängig davon. Selbst deaktivierte Entitäten aktivierst du in Home Assistant einzeln. Nach Änderungen kann HA den Eintrag neu laden.

### Wie prüfe ich die Werte im Energie-Dashboard?

Vergleiche für denselben Kalendertag in der HA-Zeitzone die Stände um Mitternacht und am Ende des Zeitraums. 333,388 → 333,488 → 333,518 m³ entsprechen 100 und 30 Litern. Das ist ein Rechenbeispiel. Prüfe Quelle, Einheit und weitere addierte Zähler sowie den Verlauf nach Umbenennungen. Der Recorder setzt mit dem ersten gültigen Gesamtstand den Nullpunkt seiner Statistik. Das Dashboard summiert Änderungen, auch negative. Fünf-Minuten- und Stundenstatistiken können noch unvollständig sein. Eine Korrektur wirkt in HA bei der Veröffentlichung, während Meter Reader den ursprünglichen Zeitpunkt berichtigt.

Im Beispiel folgen auf 32 Liter Verbrauch eine Korrektur um −2 Liter und damit eine Summe von 30 Litern (0,03 m³). Beide Balken fließen in die Summe ein.

![Wasserverbrauch mit positivem Balken und negativer Korrektur anhand von Beispielwerten](docs/images/energy.png)

Bis zur ersten Differenz und in neuen Zeiträumen ohne Ablesung bleibt der Verbrauch unbekannt. Für gestern braucht es eine Beobachtung vor dem Vortag und mindestens eine am Vortag. Der Stand zu Tagesbeginn kann älter als Mitternacht sein. Prüfe seine Messzeit und den letzten Erfolg. Summen enden bei der letzten erfolgreichen Beobachtung, auch bei einem Ausfall.

Die Zeiträume richten sich nach der Zeitzone von Home Assistant. Die Woche beginnt am Montag. Bei der Umstellung auf Winterzeit zählt jede der beiden gleich benannten Stunden für sich. Die erste Summe deckt nur die Zeit seit dem ersten gespeicherten Stand ab.

**Was passiert um Mitternacht?** Liest du um 23:58 Uhr und dann um 00:03 Uhr ab, zählt die gesamte Differenz zum neuen Tag. Anhand der beiden Fotos lässt sich der Verbrauch nicht genauer aufteilen. Das gilt auch für längere Ausfälle.

## Fehler beheben

- **Der letzte Stand ist falsch.** Pausiere die Automatik. Gib unter **Konfigurieren → Zählerstand bestätigen oder korrigieren** den richtigen Wert für den ursprünglichen Messzeitpunkt ein. Erlaubt sind 0 bis 99999,999 m³ mit Komma oder Punkt und ohne Tausendertrennzeichen. Lass weitere Nachkommastellen weg und bestätige den Vergleich mit der Wasseruhr. Die **Untergrenze für Korrekturen** ist der vorherige abweichende Stand. Gib genau diesen Wert ein, um einen falschen Anstieg zurückzunehmen. Steht dort ein Strich, fehlt ein vorheriger Vergleichswert und die Untergrenze ist 0 m³. Meter Reader berechnet die betroffenen Summen neu. Eine Bestätigung des unveränderten Gesamtstands lässt die Differenz und die Summen unverändert.
- **Literstand nicht bestätigt.** Während Wasser fließt, können alle drei Aufnahmen verschiedene Literstände zeigen. Warte, bis die Wasserentnahme endet, und drücke erneut **Jetzt ablesen**. Für einen neuen Stand müssen zwei unterschiedliche Fotos denselben ganzen Literwert ergeben.
- **Identisches Foto – Aktualität unklar.** Prüfe, ob die Kamera ein frisches Bild liefert. Auch bei Stillstand können identische JPEGs entstehen. Die Integration verwirft den Abruf, wenn der Prüfwert dem des letzten akzeptierten Fotos entspricht. Nach einem Neuladen oder Neustart fehlt dieser Vergleichswert zunächst. Ein neues Bild mit unverändertem Stand kann 0 L Verbrauch bestätigen.
- **Ältere Werte sind falsch.** Die Integration kann nur den letzten Stand korrigieren. Prüfe ältere Werte und mögliche negative Differenzen nach einer Korrektur in der Statistik von Home Assistant. Bearbeite keine Datenbankdateien. Bei mehreren falschen Ständen, einem Zählerwechsel oder einem Überlauf solltest du die Automatik ausgeschaltet lassen.
- **Das Kamerabild fehlt oder ist zu dunkel.** Prüfe Kamera, Beleuchtung und Bildformat. Beim Start einer Messung verschwinden die bisherigen Bilder und der alte Vorschlag. Der letzte bestätigte Gesamtstand bleibt erhalten.
- **Ein Zeiger wird nicht zuverlässig erkannt.** Prüfe die Kameraposition und die Markierungen. Das M100-Profil ist auf einen Radius von etwa 50 Pixeln pro Zeigerskala bei 640 × 480 Pixeln ausgelegt. Liegen die Punkte zu weit auseinander, richte die Kamera mittig aus und vergrößere den Abstand zum Zähler. Kalibriere anschließend erneut.
- **Der Sensor fehlt im Energie-Dashboard.** Prüfe, ob bereits ein Gesamtzählerstand vorliegt und ob der Recorder ihn erfasst. Kontrolliere die Statistik auf Fehler. Wenn du Gesamtverbrauch und Teilverbräuche gemeinsam addierst, zählst du das Wasser doppelt.
- **Nach einem Neustart fehlen die Bilder.** Die Bilder und der letzte Ablesevorschlag liegen nur im Arbeitsspeicher. Gesamtzählerstand und Verbrauchssummen bleiben erhalten. Beim Löschen des Eintrags entfernt Meter Reader auch diese gespeicherten Werte. Für den Recorder und Sicherungen gelten eigene Aufbewahrungsregeln.

[Häufige Fragen zum Energie-Dashboard](https://www.home-assistant.io/docs/energy/faq/) · [Wasserverbrauch in Home Assistant](https://www.home-assistant.io/docs/energy/water/)
