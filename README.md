# TimeSaver

Scannt deinen PC, exportiert eine Liste mit Programmen und Windows-Einstellungen und richtet sie nach dem Neuaufsetzen automatisch wieder ein. Was schon da ist, wird erkannt und nicht doppelt installiert. Verfügbar auf Deutsch, Englisch und Russisch.

## Installation (für Anwender)

1. `TimeSaver_Installer.exe` aus dem aktuellen Release herunterladen.
2. Doppelklick, Sprache wählen, Haftungshinweis lesen und akzeptieren.
3. Fertig. Desktop-Icon und Startmenü-Eintrag werden angelegt, der Deinstaller ist dabei.

## Was in der Liste landen kann

- **winget-Pakete:** werden still über winget installiert.
- **Programme ohne winget:** werden im Scan als "ohne winget" angezeigt. Beim Import weist du ihnen einen lokalen Installer (.exe oder .msi) zu. Für .exe fragt TimeSaver nach den Parametern für die stille Installation, vorbelegt mit `/S`. Die Datei speichert nur den Namen, den Installerpfad musst du nach dem Import neu zuweisen.
- **Windows-Einstellungen:** Dateiendungen und versteckte Dateien anzeigen, dunkler Modus. Die Liste steht in `SETTINGS` in `core.py` und lässt sich dort erweitern.

## Ablauf

1. **Vor dem Neuaufsetzen:** "Scan PC", Einträge anhaken, "Export selection" bzw. "Auswahl exportieren …" → `timesaver-profil.json` auf einen USB-Stick.
2. **Nach dem Neuaufsetzen:** "Import list" → Datei wählen. Vorhandenes ist ausgegraut. Bei Programmen ohne winget den Eintrag auswählen und "Assign installer" klicken.
3. Gewünschte Einträge anhaken und installieren. Der Status zeigt pro Zeile den Fortschritt.

## Was nicht vorgeschlagen wird

Windows-Standardapps (App Installer, Edge und seine Komponenten, Notepad, Rechner, Fotos, Video-Erweiterungen und ähnliche) sowie Apple Bonjour und Xbox-Apps erscheinen im Scan nicht. Erkannt werden sie über eine feste Liste und, wenn TimeSaver mit Adminrechten läuft, über die vom System mitgelieferten Appx-Pakete. Ohne Adminrechte greift die feste Liste.

## Duplikat-Schutz

Vor dem Start einer Installationsreihe wird der PC einmal neu geprüft (nicht vor jedem einzelnen Programm). Verglichen werden winget-IDs, Anzeigenamen aus der Registry und Einstellungswerte. Namen werden normalisiert: Klammern, Versionsnummern, "x64" und Ähnliches werden entfernt. Ein Name gilt als gleich, wenn er gleich ist oder als ganzes Wort im anderen vorkommt (ab 5 Zeichen).

## Entwicklung

```
pip install -r requirements.txt
python main.py
```

Voraussetzung: Windows 10 (ab 1809) oder Windows 11 mit **winget** (App-Installer aus dem Microsoft Store).

## Installer bauen

Das komplette Projekt als Ordner entpacken (nicht nur `build.bat` kopieren), dann `build.bat` doppelklicken. Das Skript baut `dist\TimeSaver.exe` mit PyInstaller und danach `installer_output\TimeSaver_Installer.exe` mit Inno Setup (https://jrsoftware.org/isdl.php).

## Release auf GitHub

Der Workflow `.github/workflows/release.yml` baut EXE und Installer automatisch. Er läuft bei jedem Tag `v*`:

```
git tag v0.1
git push origin v0.1
```

Danach erscheint unter "Releases" ein neues Release mit `TimeSaver_Installer.exe` und `TimeSaver.exe`. Die Patch Notes kommen aus dem Abschnitt `## V0.1` in `CHANGELOG.md`.

## Bekannte Grenzen

- Die Namensprüfung ist eine Heuristik. "Python" und "Python Launcher" gelten zum Beispiel als gleich, sodass der Launcher nicht separat auftaucht.
- Installer ohne Standard-Parameter müssen von dir eingetragen werden. Falsche Parameter können dazu führen, dass ein Installer eine Oberfläche zeigt.
- Die Einstellungen wirken nur für den aktuellen Benutzer. Manche brauchen einen Explorer-Neustart oder eine Abmeldung.
