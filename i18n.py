"""TimeSaver: Texte in Deutsch, Englisch und Russisch. Die Sprache wird in %APPDATA% gespeichert."""
import json
import locale
import os

LANG_NAMES = {"de": "Deutsch", "en": "English", "ru": "Русский"}
CONFIG = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "TimeSaver", "config.json")
_current = "de"

T = {
    "de": {
        "welcome": "Herzlich Willkommen, {user}",
        "btn_scan": "PC scannen",
        "btn_import": "Liste importieren …",
        "btn_export": "Auswahl exportieren …",
        "btn_assign": "Installer zuweisen …",
        "btn_install": "Ausgewählte installieren",
        "search": "Programm suchen …",
        "hdr_sel": "Auswahl", "hdr_name": "Programm", "hdr_type": "Typ / ID", "hdr_status": "Status",
        "ready": "Bereit. Klick auf „PC scannen“ oder importiere eine Liste.",
        "busy_scan": "Scanne deinen PC …",
        "busy_check": "Prüfe, was schon auf dem PC ist …",
        "scan_done": "Scan fertig: {n} Einträge. Auswählen und als Liste exportieren.",
        "import_done": "{n} Einträge geladen, {todo} fehlen noch. Installer bei manuellen Einträgen zuweisen, dann auswählen.",
        "exported": "{n} Einträge exportiert nach {path}",
        "assigned": "Installer für „{name}“ zugewiesen.",
        "installing": "Verarbeite {n} Einträge …",
        "done": "Fertig: {ok} von {total} erfolgreich. Fehler stehen in der Spalte Status.",
        "restart_note": " Für manche Einstellungen Explorer neu starten oder PC neu anmelden.",
        "err_generic": "Fehler.",
        "err_read": "Datei konnte nicht gelesen werden: {e}",
        "err_invalid": "Keine gültige TimeSaver-Datei.",
        "msg_pick_row": "Wähle in der Liste einen Eintrag „ohne winget“ aus.",
        "msg_pick_one": "Wähle mindestens einen Eintrag aus.",
        "msg_import_first": "Importiere zuerst eine Liste.",
        "msg_nothing": "Nichts Neues ausgewählt.",
        "dlg_save": "Liste speichern", "dlg_open": "Liste öffnen", "dlg_installer": "Installer wählen",
        "dlg_params_title": "Stille Installation",
        "dlg_params_text": "Parameter für stille Installation (z. B. /S oder /VERYSILENT):",
        "flt_list": "TimeSaver-Liste (*.json)", "flt_installer": "Installer (*.exe *.msi)",
        "status_here": "auf diesem PC", "status_here_manual": "auf diesem PC, ohne winget",
        "status_present": "bereits vorhanden", "status_assign": "Installer zuweisen",
        "status_ready": "Installer bereit", "status_missing": "fehlt",
        "status_set": "wird auf {v} gesetzt", "status_current": "aktuell: {v}",
        "type_manual": "kein winget-Paket", "type_setting": "Windows-Einstellung",
        "prog_skip": "übersprungen (schon vorhanden)", "prog_run": "läuft …",
        "prog_done": "fertig ✔", "prog_fail": "Fehler: {d}",
        "det_no_installer": "kein Installer zugewiesen", "det_timeout": "Zeitlimit erreicht, bitte später erneut versuchen", "det_exit": "Exit-Code {c}",
        "det_crash": "Installer abgestürzt, bitte von Hand installieren",
        "set_HideFileExt": "Dateiendungen anzeigen",
        "set_Hidden": "Versteckte Dateien anzeigen",
        "set_AppsUseLightTheme": "Dunkler Modus für Apps",
        "set_SystemUsesLightTheme": "Dunkler Modus für Windows",
    },
    "en": {
        "welcome": "Welcome, {user}",
        "btn_scan": "Scan PC",
        "btn_import": "Import list …",
        "btn_export": "Export selection …",
        "btn_assign": "Assign installer …",
        "btn_install": "Install selected",
        "search": "Search programs …",
        "hdr_sel": "Select", "hdr_name": "Program", "hdr_type": "Type / ID", "hdr_status": "Status",
        "ready": "Ready. Click “Scan PC” or import a list.",
        "busy_scan": "Scanning your PC …",
        "busy_check": "Checking what is already on this PC …",
        "scan_done": "Scan done: {n} entries. Select and export as a list.",
        "import_done": "{n} entries loaded, {todo} still missing. Assign installers to manual entries, then select.",
        "exported": "{n} entries exported to {path}",
        "assigned": "Installer assigned to “{name}”.",
        "installing": "Processing {n} entries …",
        "done": "Done: {ok} of {total} successful. Errors are shown in the Status column.",
        "restart_note": " Some settings need an Explorer restart or a sign-out.",
        "err_generic": "Error.",
        "err_read": "The file could not be read: {e}",
        "err_invalid": "Not a valid TimeSaver file.",
        "msg_pick_row": "Select an entry “not in winget” in the list.",
        "msg_pick_one": "Select at least one entry.",
        "msg_import_first": "Import a list first.",
        "msg_nothing": "Nothing new selected.",
        "dlg_save": "Save list", "dlg_open": "Open list", "dlg_installer": "Choose installer",
        "dlg_params_title": "Silent install",
        "dlg_params_text": "Parameters for silent install (e.g. /S or /VERYSILENT):",
        "flt_list": "TimeSaver list (*.json)", "flt_installer": "Installer (*.exe *.msi)",
        "status_here": "on this PC", "status_here_manual": "on this PC, not in winget",
        "status_present": "already present", "status_assign": "assign installer",
        "status_ready": "installer ready", "status_missing": "missing",
        "status_set": "will be set to {v}", "status_current": "current: {v}",
        "type_manual": "not in winget", "type_setting": "Windows setting",
        "prog_skip": "skipped (already present)", "prog_run": "running …",
        "prog_done": "done ✔", "prog_fail": "Error: {d}",
        "det_no_installer": "no installer assigned", "det_timeout": "time limit reached, please try again later", "det_exit": "exit code {c}",
        "det_crash": "installer crashed, please install manually",
        "set_HideFileExt": "Show file extensions",
        "set_Hidden": "Show hidden files",
        "set_AppsUseLightTheme": "Dark mode for apps",
        "set_SystemUsesLightTheme": "Dark mode for Windows",
    },
    "ru": {
        "welcome": "Добро пожаловать, {user}",
        "btn_scan": "Сканировать ПК",
        "btn_import": "Импорт списка …",
        "btn_export": "Экспорт выбора …",
        "btn_assign": "Назначить установщик …",
        "btn_install": "Установить выбранное",
        "search": "Поиск программ …",
        "hdr_sel": "Выбор", "hdr_name": "Программа", "hdr_type": "Тип / ID", "hdr_status": "Статус",
        "ready": "Готово. Нажмите «Сканировать ПК» или импортируйте список.",
        "busy_scan": "Сканирую ваш ПК …",
        "busy_check": "Проверяю, что уже есть на ПК …",
        "scan_done": "Сканирование завершено: записей — {n}. Выберите и экспортируйте список.",
        "import_done": "Загружено записей: {n}, еще не хватает: {todo}. Назначьте установщики для ручных записей и выберите нужные.",
        "exported": "Экспортировано записей: {n} в {path}",
        "assigned": "Установщик назначен для «{name}».",
        "installing": "Обрабатываю записей: {n} …",
        "done": "Готово: успешно {ok} из {total}. Ошибки показаны в столбце «Статус».",
        "restart_note": " Некоторым настройкам нужен перезапуск Explorer или выход из системы.",
        "err_generic": "Ошибка.",
        "err_read": "Не удалось прочитать файл: {e}",
        "err_invalid": "Это не файл TimeSaver.",
        "msg_pick_row": "Выберите в списке запись «без winget».",
        "msg_pick_one": "Выберите хотя бы одну запись.",
        "msg_import_first": "Сначала импортируйте список.",
        "msg_nothing": "Ничего нового не выбрано.",
        "dlg_save": "Сохранить список", "dlg_open": "Открыть список", "dlg_installer": "Выберите установщик",
        "dlg_params_title": "Тихая установка",
        "dlg_params_text": "Параметры тихой установки (например /S или /VERYSILENT):",
        "flt_list": "Список TimeSaver (*.json)", "flt_installer": "Установщик (*.exe *.msi)",
        "status_here": "на этом ПК", "status_here_manual": "на этом ПК, без winget",
        "status_present": "уже есть", "status_assign": "назначить установщик",
        "status_ready": "установщик готов", "status_missing": "отсутствует",
        "status_set": "будет установлено: {v}", "status_current": "сейчас: {v}",
        "type_manual": "нет в winget", "type_setting": "настройка Windows",
        "prog_skip": "пропущено (уже есть)", "prog_run": "выполняется …",
        "prog_done": "готово ✔", "prog_fail": "Ошибка: {d}",
        "det_no_installer": "установщик не назначен", "det_timeout": "превышено время ожидания, попробуйте позже", "det_exit": "код выхода {c}",
        "det_crash": "установщик аварийно завершился, установите вручную",
        "set_HideFileExt": "Показывать расширения файлов",
        "set_Hidden": "Показывать скрытые файлы",
        "set_AppsUseLightTheme": "Тёмный режим для приложений",
        "set_SystemUsesLightTheme": "Тёмный режим Windows",
    },
}


def tr(key, **kw):
    s = T.get(_current, T["de"]).get(key) or T["de"].get(key) or key
    return s.format(**kw) if kw else s


def current():
    return _current


def set_lang(code):
    global _current
    if code not in T:
        return
    _current = code
    try:
        os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
        with open(CONFIG, "w", encoding="utf-8") as f:
            json.dump({"lang": code}, f)
    except OSError:
        pass  # Speichern ist optional


INSTALLER_LANG = {"german": "de", "english": "en", "russian": "ru"}


def _installer_lang():
    """Sprache, die der Installer in die Registry geschrieben hat (Standard beim ersten Start)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\TimeSaver") as k:
            return INSTALLER_LANG.get(winreg.QueryValueEx(k, "Language")[0])
    except (ImportError, OSError):
        return None


def load_lang():
    """Gespeicherte Sprache laden, sonst Installer-Sprache, sonst Windows-Sprache."""
    global _current
    code = None
    try:
        with open(CONFIG, encoding="utf-8") as f:
            code = json.load(f).get("lang")
    except (OSError, ValueError):
        pass
    if code not in T:
        code = _installer_lang()
    if code not in T:
        loc = (locale.getlocale()[0] or "")[:2].lower()
        code = loc if loc in T else "de"
    _current = code
