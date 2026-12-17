"""TimeSaver: Logik für Scan, Profil, Duplikat-Schutz, Installation und Einstellungen."""
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass

try:
    import winreg
except ImportError:  # kein Windows (z. B. beim Testen unter Linux)
    winreg = None

NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
WINGET_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_+-]*(\.[A-Za-z0-9_+-]+)+")  # "+" z. B. in Microsoft.VCRedist.2015+.x64
PROFILE_VERSION = 2
UNINSTALL_PATHS = [
    ("HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ("HKLM", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
    ("HKCU", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
]

# Bekannte Windows-Einstellungen (Anzeigename, Registry-Pfad unter HKCU, Wertname, Zielwert).
# Nur diese werden aus Profilen übernommen, damit keine beliebigen Registry-Werte gesetzt werden.
SETTINGS = [
    ("Dateiendungen anzeigen", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
     "HideFileExt", 0),
    ("Versteckte Dateien anzeigen", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
     "Hidden", 1),
    ("Dunkler Modus für Apps", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Themes\Personalize",
     "AppsUseLightTheme", 0),
    ("Dunkler Modus für Windows", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Themes\Personalize",
     "SystemUsesLightTheme", 0),
]


@dataclass
class App:
    name: str
    kind: str = "app"        # "app" = winget-Paket, "manual" = kein winget-Paket, "setting" = Windows-Einstellung
    id: str = ""             # winget-ID bei "app", Registry-Wertname bei "setting"
    version: str = ""
    installed: bool = False
    installer: str = ""      # lokaler Installer-Pfad (nur "manual", wird beim Import zugewiesen)
    switches: str = ""       # Parameter für die stille Installation (nur "manual")
    value: object = None     # Zielwert (nur "setting")
    reg_path: str = ""       # Registry-Pfad (nur "setting")


# ---------- Namensvergleich (Duplikat-Schutz) ----------
def normalize(name):
    """'Git (x64) 2.45.1' -> 'git'; 'Microsoft Visual C++ 2015-2022 Redistributable' -> '... redistributable'."""
    s = name.lower()
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", s)
    s = re.sub(r"\b\d+\.\d+(\.\d+)*\b", " ", s)
    s = re.sub(r"\b(x64|x86|64-bit|32-bit|version|edition|the)\b", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def same_app(a, b):
    """True, wenn zwei Namen dasselbe Programm meinen. Teilwort-Treffer nur ab 5 Zeichen."""
    na, nb = normalize(a), normalize(b)
    if not na or not nb:
        return False
    if na == nb:
        return True
    short, long_ = sorted((na, nb), key=len)
    return len(short) >= 5 and f" {short} " in f" {long_} "


# ---------- winget und Registry lesen ----------
def _run(args, timeout=900):
    p = subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout, creationflags=NO_WINDOW)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def _table_rows(out):
    """Zerlegt die Tabelle von 'winget list' anhand der Spaltenpositionen der Kopfzeile.
    Lange Namen füllen ihre Spalte manchmal ganz aus, dann steht zwischen Name und ID nur
    ein Leerzeichen. Deshalb wird nicht an Leerzeichen getrennt, sondern an den Positionen."""
    starts = None
    for raw in out.splitlines():
        line = raw.split("\r")[-1].rstrip()   # Fortschrittsanzeige von winget abschneiden
        if starts is None:
            if line.strip().lower().startswith("name"):
                head = line.lstrip()
                starts = [m.start() for m in re.finditer(r"\S+", head)]
                offset = len(line) - len(head)
            continue
        if not line.strip() or set(line.strip()) <= {"-"}:
            continue
        line = line[offset:] if line[:offset].isspace() else line
        if len(starts) < 3:
            yield re.split(r"\s{2,}", line.strip())
            continue
        bounds = starts + [None]
        yield [line[bounds[i]:bounds[i + 1]].strip() for i in range(len(starts))]


def winget_installed():
    """{winget-ID: (Name, Version)} aller Programme, die winget auf diesem PC erkennt."""
    _, out = _run(["winget", "list", "--accept-source-agreements"])
    result = {}
    for cols in _table_rows(out):
        # echte winget-IDs: Punkt-getrennt, ohne Leerzeichen/Backslash, z. B. Git.Git.
        # Ausgeschlossen werden Registry-Schlüssel wie "ARP\Machine\X64\{…}", "MSIX\…"
        # und von winget gekürzte IDs ("…").
        if len(cols) >= 3 and cols[0] and WINGET_ID.fullmatch(cols[1]):
            # von winget gekürzte Namen enden auf "…" (je nach Codepage als "\ufffd")
            result[cols[1]] = (cols[0].rstrip("…\ufffd").rstrip(), cols[2])
    return result


def _reg_value(key, name):
    try:
        return winreg.QueryValueEx(key, name)[0]
    except OSError:
        return None


def registry_apps():
    """{Anzeigename: Version} aller Programme aus der Windows-Uninstall-Registry."""
    apps = {}
    if winreg is None:
        return apps
    hives = {"HKLM": winreg.HKEY_LOCAL_MACHINE, "HKCU": winreg.HKEY_CURRENT_USER}
    for hive, path in UNINSTALL_PATHS:
        try:
            root = winreg.OpenKey(hives[hive], path)
        except OSError:
            continue
        with root:
            for i in range(winreg.QueryInfoKey(root)[0]):
                try:
                    with winreg.OpenKey(root, winreg.EnumKey(root, i)) as k:
                        name = _reg_value(k, "DisplayName")
                        if not name or _reg_value(k, "SystemComponent") == 1 or _reg_value(k, "ParentKeyName"):
                            continue
                        apps.setdefault(name, _reg_value(k, "DisplayVersion") or "")
                except OSError:
                    continue
    return apps


def read_setting(path, name):
    if winreg is None:
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def apply_setting(path, name, value):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, int(value))


# ---------- Windows-Standardapps erkennen ----------
# Programme, die Windows von Haus aus mitbringt. Sie sollen nie vorgeschlagen werden.
BUILTIN_IDS = {
    "microsoft.appinstaller", "microsoft.windowscalculator", "microsoft.windowscamera",
    "microsoft.windowsnotepad", "microsoft.paint", "microsoft.windows.photos", "microsoft.screensketch",
    "microsoft.windowsstore", "microsoft.windowsterminal", "microsoft.edge", "microsoft.edgewebview2runtime",
    "microsoft.av1videoextension", "microsoft.hevcvideoextensions", "microsoft.webmediaextensions",
    "microsoft.vp9videoextensions", "microsoft.heifimageextension", "microsoft.rawimageextension",
    "microsoft.webpimageextension", "microsoft.gethelp", "microsoft.getstarted",
    "microsoft.microsoftstickynotes", "microsoft.microsoftsolitairecollection", "microsoft.bingweather",
    "microsoft.windowsmaps", "microsoft.windowssoundrecorder", "microsoft.windowsfeedbackhub",
    "microsoft.zunemusic", "microsoft.zunevideo", "microsoft.people", "microsoft.todos", "apple.bonjour", "microsoft.xboxapp", "microsoft.xboxidentityprovider",
    "microsoft.xboxgamingoverlay", "microsoft.xboxspeechtotextoverlay", "microsoft.gamingservices",
}
BUILTIN_NAME_PARTS = [
    "app installer", "video extension", "image extension", "webview2", "microsoft edge",
    "update health", "windows calculator", "windows camera", "windows notepad", "windows terminal",
    "microsoft paint", "windows photos", "sticky notes", "windows store", "solitaire", "bing weather",
    "windows maps", "sound recorder", "feedback hub", "get help", "get started", "bonjour",
    "xbox", "gaming services",
]


def provisioned_names():
    """Vom System mitgelieferte Appx-Pakete (braucht Adminrechte; ohne Rechte leer)."""
    if sys.platform != "win32":
        return set()
    try:
        code, out = _run(["powershell", "-NoProfile", "-Command",
                          "Get-AppxProvisionedPackage -Online | ForEach-Object { $_.DisplayName }"],
                         timeout=60)
    except (OSError, subprocess.SubprocessError):
        return set()
    if code != 0:
        return set()
    return {l.strip().lower() for l in out.splitlines() if l.strip() and " " not in l.strip()}


def builtin_check():
    """Gibt eine Funktion zurück, die True liefert, wenn ein Eintrag eine Windows-Standardapp ist."""
    provisioned = provisioned_names()

    def is_builtin(app):
        if app.id and app.id.lower() in BUILTIN_IDS:
            return True
        name = normalize(app.name)
        if any(part in name for part in BUILTIN_NAME_PARTS):
            return True
        last = app.id.split(".")[-1].lower() if app.id else name.replace(" ", "")
        # Windows-Pakete beginnen mit "microsoft." und enden auf den Namen der App
        return len(last) >= 6 and any(p.startswith("microsoft.") and p.endswith(last) for p in provisioned)

    return is_builtin


def drop_builtin(apps):
    """Entfernt Windows-Standardapps aus einer Liste (Einstellungen bleiben immer)."""
    is_builtin = builtin_check()
    return [a for a in apps if a.kind == "setting" or not is_builtin(a)]


def prepare_import(apps):
    """Import: Standardapps raus, dann prüfen, was schon auf dem PC ist."""
    return mark_installed(drop_builtin(apps))


# ---------- Scan, Duplikat-Schutz ----------
def scan():
    """Programme, Einstellungen dieses PCs. Winget-Pakete zuerst, dann Rest aus der Registry.
    Windows-Standardapps werden nicht angezeigt."""
    is_builtin = builtin_check()
    try:
        found = winget_installed()
    except (OSError, subprocess.SubprocessError):
        found = {}  # winget fehlt oder hängt: Registry-Liste trotzdem zeigen
    winget = sorted(found.items(), key=lambda x: x[1][0].lower())
    apps = [App(n, "app", pid, v, installed=True) for pid, (n, v) in winget]
    apps = [a for a in apps if not is_builtin(a)]
    for name, ver in sorted(registry_apps().items(), key=lambda x: x[0].lower()):
        cand = App(name, "manual", version=ver, installed=True)
        if is_builtin(cand) or any(same_app(name, a.name) for a in apps):
            continue
        apps.append(cand)
    for name, path, reg_name, _ in SETTINGS:
        current = read_setting(path, reg_name)
        if current is not None:
            apps.append(App(name, "setting", reg_name, installed=True, value=current, reg_path=path))
    return apps


def mark_installed(apps):
    """Setzt bei jedem Eintrag, ob er schon auf dem PC ist. Verhindert doppelte Installationen."""
    winget = winget_installed()
    ids = {pid.lower() for pid in winget}
    names = [n for n, _ in winget.values()] + list(registry_apps().keys())
    for a in apps:
        if a.kind == "setting":
            a.installed = read_setting(a.reg_path, a.id) == a.value
        elif a.kind == "app":
            a.installed = a.id.lower() in ids or any(same_app(a.name, n) for n in names)
        else:
            a.installed = any(same_app(a.name, n) for n in names)
    return apps


# ---------- Profil speichern / laden ----------
def save_profile(apps, path):
    data = {"format": "TimeSaver", "version": PROFILE_VERSION, "apps": [], "settings": []}
    for a in apps:
        if a.kind == "setting":
            data["settings"].append({"name": a.name, "path": a.reg_path,
                                     "reg_name": a.id, "value": a.value})
        else:
            data["apps"].append({"name": a.name, "kind": a.kind, "id": a.id,
                                 "version": a.version, "switches": a.switches})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_profile(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if data.get("format") != "TimeSaver" or not isinstance(data.get("apps", []), list):
        raise ValueError("INVALID")
    apps = []
    for a in data.get("apps", []):
        kind = a.get("kind") or ("app" if a.get("id") else "manual")  # Version 1 kennt kein kind
        pid = a.get("id", "")
        # Nur gültige winget-IDs übernehmen, sonst könnte eine Datei beliebige Pakete vorschlagen
        if kind == "app" and not WINGET_ID.fullmatch(pid or ""):
            continue
        apps.append(App(a["name"], kind, pid, a.get("version", ""),
                        switches=a.get("switches", "")))
    known = {(p, n) for _, p, n, _ in SETTINGS}
    for s in data.get("settings", []):
        # Nur bekannte Einstellungen akzeptieren, nie beliebige Registry-Pfade aus einer Datei
        if (s.get("path"), s.get("reg_name")) in known:
            apps.append(App(s["name"], "setting", s["reg_name"], value=s["value"], reg_path=s["path"]))
    return apps


# ---------- Installation ----------
# Exit-Codes, an denen man sieht, dass der Installer selbst abgestürzt ist
CRASH_CODES = {
    0xC0000005,  # Zugriffsverletzung
    0xC0000409,  # Stack-Pufferüberlauf
    0xC0000374,  # Heap beschädigt
    0xC000001D,  # ungültiger Befehl
}
# winget wollte nachfragen (z. B. nach dem Installationsordner), konnte aber nicht
WINGET_PROMPT_FAILED = 0x8A150042


def _unsigned(code):
    return code & 0xFFFFFFFF if code is not None else code


def _crashed(code, out=""):
    if _unsigned(code) in CRASH_CODES:
        return True
    m = re.search(r"exit code:?\s*(-?\d+)", out, re.IGNORECASE)
    return bool(m) and _unsigned(int(m.group(1))) in CRASH_CODES


def default_location(app):
    """Installationsordner für Pakete, die danach fragen (z. B. Battle.net)."""
    base = os.environ.get("ProgramFiles(x86)") or os.environ.get("ProgramFiles") or r"C:\Program Files"
    folder = re.sub(r'[<>:"/\\|?*]+', " ", app.name).strip() or app.id
    return os.path.join(base, folder)


def _winget_install(app, extra=()):
    return _run(["winget", "install", "--id", app.id, "-e", "--silent",
                 "--accept-package-agreements", "--accept-source-agreements", *extra], timeout=900)


def install(app):
    """winget-Paket still installieren. Gibt (ok, letzte Zeile der Ausgabe) zurück."""
    try:
        code, out = _winget_install(app)
        if _unsigned(code) == WINGET_PROMPT_FAILED or "0x8a150042" in out.lower():
            # Paket will einen Installationsordner wissen: mit festem Ordner noch einmal
            code, out = _winget_install(app, ("--location", default_location(app)))
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT"
    except (OSError, subprocess.SubprocessError) as e:
        return False, str(e)
    low = out.lower()
    ok = code == 0 or "already installed" in low or "bereits installiert" in low
    if not ok and _crashed(code, out):
        return False, "CRASH"
    lines = [l for l in out.strip().splitlines() if l.strip()]
    return ok, lines[-1] if lines else ""


def install_manual(app):
    """Lokalen Installer mit den hinterlegten Parametern ausführen."""
    if not app.installer or not os.path.isfile(app.installer):
        return False, "NO_INSTALLER"
    if app.installer.lower().endswith(".msi"):
        args = ["msiexec", "/i", app.installer, "/qn", "/norestart"]
    else:
        args = [app.installer] + app.switches.split()
    try:
        code, _ = _run(args, timeout=1800)
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT"
    except (OSError, subprocess.SubprocessError) as e:
        return False, str(e)
    if code in (0, 3010):  # 3010 = Neustart nötig, aber erfolgreich
        return True, ""
    if _crashed(code):
        return False, "CRASH"
    return False, f"exit:{code}"


def install_any(app):
    if app.kind == "app":
        return install(app)
    if app.kind == "manual":
        return install_manual(app)
    try:
        apply_setting(app.reg_path, app.id, app.value)
        return True, ""
    except OSError as e:
        return False, str(e)
