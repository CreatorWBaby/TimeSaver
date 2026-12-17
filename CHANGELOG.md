# Changelog

## V0.2
- Pakete, die nach einem Installationsordner fragen (z. B. Battle.net), werden jetzt mit festem Ordner installiert statt mit Fehler 0x8a150042 abzubrechen
- Stürzt ein Installer ab, steht "Installer abgestürzt" im Status statt einer langen Fehlernummer
- Programme mit langen Namen (z. B. Visual C++ 2012 Redistributable) werden beim Scan richtig erkannt; vorher landete die winget-ID im Namen
- Visual C++ 2015+ Redistributables (IDs mit "+") werden beim Scan erkannt
- Zeitlimit bei lokalen Installern führt nicht mehr zu einem Absturz von TimeSaver

## V0.1
- Erste Version: Scan des PCs (winget-Pakete, Programme ohne winget, Windows-Einstellungen)
- Export und Import der Liste als `timesaver-profil.json`
- Duplikat-Schutz vor jeder Installation
- Installation von winget-Paketen und lokalen Installern (.exe/.msi, Parameter frei wählbar)
- Windows-Einstellungen: Dateiendungen, versteckte Dateien, dunkler Modus
- Design wie TimeTaskTweak, Oberfläche auf Deutsch, Englisch und Russisch
- Installer mit Sprachwahl und Haftungshinweis
- Startanimation: eine schnelle Uhr erscheint, das Fenster baut sich um sie herum auf, dann blendet der Inhalt ein
- Neues Icon: schlichte Uhr mit Bewegungsbögen
- Windows-Standardapps (z. B. App Installer, Edge, Notepad, Video-Erweiterungen) werden nicht vorgeschlagen
- Nur echte winget-IDs werden als winget-Pakete erkannt, Registry-Schlüssel nicht mehr
- Profil-Import übernimmt nur gültige winget-IDs
- Scan funktioniert auch ohne winget (dann nur Registry-Liste)
- Installation mit Zeitlimit von 15 Minuten; bei Überschreitung klare Meldung
- Apple Bonjour und Xbox-Apps (Xbox Service, Game Bar, Gaming Services) werden nicht vorgeschlagen
