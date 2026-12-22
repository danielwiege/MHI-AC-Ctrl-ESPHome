# MHI Climate für Home Assistant

Version 0.1.0 (Entwicklungsstand). Mindestversion Home Assistant Core 2026.7.0.
Für MHI-Geräte mit Frame Size 33 und der ESPHome-Konfiguration aus
[`examples/native-climate.yaml`](../examples/native-climate.yaml).

## Ergebnis

| Native Climate-Funktion | Quelle |
| --- | --- |
| Soll-/Isttemperatur und Betriebsart | ESPHome Climate |
| Lüftermodus | ESPHome Climate |
| Voreinstellung (3D Auto / None) | ESPHome Climate |
| Oszillationsart / vertikale Lamellen | ESPHome Fan Control Up Down |
| Horizontale Oszillationsart / Lamellen | ESPHome Fan Control Left Right |

Die Integration ist ein lokaler HA-Helper, der eine neue Climate-Entität am
vorhandenen ESPHome-Gerät registriert. Die beiden Swing-Attribute enthalten die
vollständigen fünf bzw. acht Positionen. Damit zeigt Home Assistant seine
nativen Auswahlmenüs an. Die Beschriftung der Swing-Menüs wird von Home Assistant
übersetzt und kann je nach HA-Version und Sprache variieren. Es wird keine
eigene Karte und kein Frontend-Patch installiert.

## 1. ESPHome vorbereiten

Die bereits angepassten YAML-Dateien für Flur und Paula müssen weiterhin beide
Lamellen-Selects und die Climate-Entität enthalten. Die beiden Selects dürfen
**nicht** entfernt, deaktiviert oder mit `internal: true` versehen werden.
Die Integration benötigt deren HA-Zustände und Dienste.

```yaml
external_components:
  - source: github://danielwiege/MHI-AC-Ctrl-ESPHome@codex/native-climate-controls
    components: [MhiAcCtrl]
    refresh: 0s

select:
  - platform: MhiAcCtrl
    vertical_vanes:
      name: Fan Control Up Down
    horizontal_vanes:
      name: Fan Control Left Right
```

Der separate Fan-Speed-Select sowie 3D-Auto-Switch und -Binary-Sensor entfallen
bei dieser Firmware. Alle übrigen Sensoren, insbesondere Defrost,
Leistungs-/Energie- und Diagnosedaten, bleiben bestehen.

Vor der Einrichtung in HA kontrollieren:

- In der bestehenden Climate-Entität muss `preset_modes` den Wert `3D Auto` enthalten.
- Beide Lamellen-Selects müssen erreichbar sein und ihre vollständigen Optionen
  bereitstellen (auch im ausgeschalteten Zustand der Klimaanlage).
- Die drei Entitäten müssen demselben ESPHome-Gerät zugeordnet sein.

## 2. Integration installieren

### Entwicklungsbranch (jetzt)

1. Das [Branch-ZIP](https://github.com/danielwiege/MHI-AC-Ctrl-ESPHome/archive/refs/heads/codex/native-climate-controls.zip)
   herunterladen und entpacken.
2. Den Ordner `custom_components/mhi_climate` aus dem Archiv nach
   `/config/custom_components/mhi_climate` im Home-Assistant-Konfigurationsordner
   kopieren. Der Pfad muss direkt die Datei `manifest.json` enthalten.
3. Home Assistant Core neu starten.

Zum Aktualisieren den Ordner aus einer neueren Version des Branches ersetzen
und Home Assistant erneut starten. Die Integration benötigt keine zusätzlichen
Python-Pakete.

### HACS / Marketplace (nach Freigabe)

Das Repository enthält eine HACS-kompatible Struktur mit `hacs.json` und dem
versionierten Integration-Manifest. HACS prüft beim Hinzufügen eines
benutzerdefinierten Repositorys den verfügbaren Download-Stand. Solange die
Integration ausschließlich auf dem Entwicklungsbranch liegt und keine passende
Release verfügbar ist, kann der Repository-Dialog die Erstinstallation
ablehnen.

[![MHI Climate in HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=danielwiege&repository=MHI-AC-Ctrl-ESPHome&category=integration)

Nach Übernahme in den Default-Branch oder Veröffentlichung einer passenden Release:

1. Auf den Button klicken, um das Repository in der eigenen HA-Instanz zu öffnen.
2. Falls erforderlich das Hinzufügen bestätigen und die Integration herunterladen.
3. Home Assistant Core neu starten.

Alternativ kann `https://github.com/danielwiege/MHI-AC-Ctrl-ESPHome` weiterhin
manuell als benutzerdefiniertes Repository der Kategorie **Integration**
hinzugefügt werden.

Kein Wechsel des Default-Branches erforderlich für die manuelle Testinstallation.
Keine Veröffentlichung im öffentlichen HACS-Katalog erforderlich. Eine
Katalogaufnahme ist nicht Teil dieser Entwicklungsversion.

## 3. Pro Klimaanlage einrichten

1. **Einstellungen → Geräte & Dienste → Integration hinzufügen**.
2. Nach **MHI Climate** suchen.
3. Vorhandenes ESPHome-Gerät auswählen, z. B. „OG - Flur Klimaanlage“.
4. Als Name z. B. „MHI Air Conditioner“ eintragen. Das physische Gerät und seine
   Raumzuordnung werden übernommen.
5. „Die drei ursprünglichen Steuerungsentitäten ausblenden“ aktiviert lassen.
6. Speichern. Für „OG - Paula Klimaanlage“ dieselben Schritte wiederholen.

Die Zuordnung erfolgt nach den bestehenden Registry-IDs, nicht anhand
fest codierter Entity-IDs. Bei der Erkennung werden die Lamellen-Optionen und
die 3D-Auto-Unterstützung geprüft. Eine Klimaanlage kann nur einmal hinzugefügt
werden.

## 4. Ergebnis prüfen

Öffne das ursprüngliche ESPHome-Gerät. Im Bereich Steuerung soll jetzt eine
sichtbare Climate-Entität stehen. Die drei Quell-Entitäten bleiben aktiviert,
werden aber in der Entity Registry ausgeblendet. Da die HA-Geräteseite selbst
ausgeblendete Entitäten weiterhin anzeigen kann, werden nur die drei
ursprünglichen Steuerungsentitäten zusätzlich als Konfigurationsentitäten
gruppiert. Sie können dort weiterhin mit dem Zusatz „Versteckt“ angezeigt
werden, bleiben aber aus dem Bereich Steuerung heraus. Die Diagnose- und
Messentitäten bleiben unverändert.

| Lamellen vertikal | Lamellen horizontal |
| --- | --- |
| Up | Left |
| Up/Center | Left/Center |
| Center/Down | Center |
| Down | Center/Right |
| Swing | Right |
| | Wide |
| | Spot |
| | Swing |

Abnahmetest am Gerät:

1. Öffne den nativen Klimadialog. Temperatur, Modus, Lüfter, Voreinstellung und
   zwei getrennte Swing-Auswahlen müssen sichtbar sein (die alte gemeinsame
   Swing-Auswahl entfällt).
2. Wähle eine vertikale und anschließend eine horizontale Position. Prüfe, dass
   die andere Achse nicht durch den Bridge-Befehl verändert wird.
3. Aktiviere 3D Auto und schalte es mit der Voreinstellung None wieder aus.
   Für manuelle Positionen ggf. zuerst 3D Auto ausschalten.
4. Ändere einen Wert an der physischen Fernbedienung und prüfe die Rückmeldung.
5. Ändere eine Einstellung bei Paula und kontrolliere, dass Flur unverändert
   bleibt.
6. Prüfe die Messwerte und Diagnoseentitäten. Die alte ESPHome Climate-Entität
   bleibt für bestehende Automationen benutzbar. Neue Automationen und Cards
   dürfen auf die neue Entität umgestellt werden.
7. Bei Offline-Zustand einer der Quell-Entitäten zeigt die neue Climate-Entität
   „nicht verfügbar“ an. Sobald die Quellen wieder erreichbar sind, wird der
   Status automatisch wieder aktualisiert.

Die Bedienbefehle werden ohne zusätzliche optimistische Zustände an ESPHome
weitergeleitet. Die tatsächliche Rückmeldung hängt weiterhin vom ESPHome-Treiber
und der MHI-Kommunikation ab.

## Rückgängig machen

Die MHI-Climate-Konfiguration unter Geräte & Dienste entfernen oder entladen,
bevor der Integrationsordner gelöscht wird. Die von dieser Integration
ausgeblendeten Quellen werden wieder sichtbar und die ursprüngliche
Gruppierung wird wiederhergestellt. Bereits vorher vom Benutzer
ausgeblendete Entitäten werden nicht verändert. ESPHome bleibt installiert;
die ursprünglichen Entitäts-IDs bleiben bestehen. Falls die Integration
außerhalb von HA gelöscht wurde, können die Quellen über deren
Entitätseinstellungen manuell wieder eingeblendet werden.

## Entwicklung und Tests

```sh
python -m unittest discover -s tests -v
```

Ohne Home Assistant nutzt die Unit-Test-Suite minimale Test-Doubles.
Die GitHub-Actions-Matrix verwendet echte Home-Assistant-Pakete 2026.7.0 und
2026.12.0 unter Python 3.14, mit simulierten Zuständen und Diensten. Das ersetzt
keinen End-to-End-Test auf einer laufenden HA-Installation mit MHI-Hardware.
