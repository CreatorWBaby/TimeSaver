; Installer für TimeSaver - Coded by W-BABY
; Ablauf: Doppelklick -> Sprache wählen (Deutsch / English / Русский) -> Haftungshinweis akzeptieren
;         -> Installation -> Desktop-Icon (TimeSaver). Deinstaller ist automatisch dabei.
#ifndef MyAppVersion
  #define MyAppVersion "0.1"
#endif
#define MyAppName "TimeSaver"
#define MyAppExeName "TimeSaver.exe"

[Setup]
AppId={{6C2E0B7A-3F1D-4A9B-8E52-1D7C9A4F0B21}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=W-BABY
DefaultDirName={autopf}\{#MyAppName}
DisableWelcomePage=yes
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
ShowLanguageDialog=yes
SetupIconFile=timesaver.ico
UninstallDisplayIcon={app}\timesaver.ico
UninstallDisplayName={#MyAppName}
OutputDir=installer_output
OutputBaseFilename=TimeSaver_Installer
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
CloseApplications=yes

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"; LicenseFile: "HAFTUNG_de.txt"
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "HAFTUNG_en.txt"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"; LicenseFile: "HAFTUNG_ru.txt"

[Messages]
german.WizardLicense=WARNUNG - Haftungsausschluss
german.LicenseLabel=Bitte lies diese Warnung, bevor du fortfährst.
german.LicenseLabel3=Bitte lies den folgenden Haftungsausschluss. Du musst ihm zustimmen, um TimeSaver zu installieren.
german.LicenseAccepted=Ich habe die Warnung gelesen und &akzeptiere sie
german.LicenseNotAccepted=Ich &lehne ab (Installation abbrechen)
english.WizardLicense=WARNING - Disclaimer
english.LicenseLabel=Please read this warning before you continue.
english.LicenseLabel3=Please read the following disclaimer. You must accept it to install TimeSaver.
english.LicenseAccepted=I have read the warning and &accept it
english.LicenseNotAccepted=I &decline (cancel installation)
russian.WizardLicense=ПРЕДУПРЕЖДЕНИЕ - Отказ от ответственности
russian.LicenseLabel=Пожалуйста, прочитайте это предупреждение, прежде чем продолжить.
russian.LicenseLabel3=Пожалуйста, прочитайте следующий отказ от ответственности. Чтобы установить TimeSaver, необходимо его принять.
russian.LicenseAccepted=Я прочитал(а) предупреждение и &принимаю его
russian.LicenseNotAccepted=Я &отказываюсь (отменить установку)

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "timesaver.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\timesaver.ico"
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\timesaver.ico"
Name: "{autoprograms}\{#MyAppName} (deinstallieren)"; Filename: "{uninstallexe}"; IconFilename: "{app}\timesaver.ico"

[Registry]
; Gewählte Sprache -> TimeSaver startet in derselben Sprache (wird in i18n.py gelesen)
Root: HKCU; Subkey: "Software\TimeSaver"; ValueType: string; ValueName: "Language"; ValueData: "{language}"; Flags: uninsdeletekey

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

[Code]
const
  UninstKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{6C2E0B7A-3F1D-4A9B-8E52-1D7C9A4F0B21}_is1';

// Uninstall-Befehl einer bereits installierten Version suchen (Benutzer- oder Systeminstallation)
function GetOldUninstaller(var Cmd: String): Boolean;
begin
  Cmd := '';
  if not RegQueryStringValue(HKCU, UninstKey, 'UninstallString', Cmd) then
    RegQueryStringValue(HKLM, UninstKey, 'UninstallString', Cmd);
  Cmd := RemoveQuotes(Cmd);
  Result := (Cmd <> '') and FileExists(Cmd);
end;

// Vor der Installation eine vorhandene Version zuerst still deinstallieren (Update)
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Cmd: String;
  rc: Integer;
begin
  Result := '';
  if GetOldUninstaller(Cmd) then
  begin
    Exec('taskkill', '/IM {#MyAppExeName} /F /T', '', SW_HIDE, ewWaitUntilTerminated, rc);
    Exec(Cmd, '/VERYSILENT /NORESTART', '', SW_HIDE, ewWaitUntilTerminated, rc);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  rc: Integer;
begin
  if CurUninstallStep = usUninstall then
    Exec('taskkill', '/IM {#MyAppExeName} /F /T', '', SW_HIDE, ewWaitUntilTerminated, rc);
end;
