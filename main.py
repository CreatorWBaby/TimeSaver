"""TimeSaver: Oberfläche (PySide6) im Stil von TimeTaskTweak. Frameless, dunkel, DE/EN/RU."""
import getpass
import math
import sys

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QThread, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QGraphicsOpacityEffect
from PySide6.QtWidgets import (QApplication, QComboBox, QFileDialog, QHBoxLayout, QHeaderView,
                               QInputDialog, QLabel, QLineEdit, QMainWindow, QMessageBox,
                               QProgressBar, QPushButton, QSizeGrip, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

import core
import i18n
from i18n import tr

# Design wie TimeTaskTweak: dunkle Flächen, Segoe UI, Akzentblau, Grün/Rot/Orange für Status
STYLE = """
QLabel { color: #e8ecf4; font: 12px 'Segoe UI'; }
QPushButton { background: rgba(255,255,255,0.10); color: #e8ecf4; border: 1px solid rgba(255,255,255,0.14);
              border-radius: 8px; padding: 6px 12px; font-family: 'Segoe UI'; font-size: 12px; }
QPushButton:hover { background: rgba(255,255,255,0.20); }
QPushButton:disabled { color: #6b7385; }
QLineEdit { background: rgba(0,0,0,0.35); color: #e8ecf4; border: 1px solid rgba(255,255,255,0.14);
            border-radius: 8px; padding: 5px 10px; font: 12px 'Segoe UI'; }
QComboBox { background: rgba(255,255,255,0.10); color: #e8ecf4; border: 1px solid rgba(255,255,255,0.14);
            border-radius: 8px; padding: 4px 10px; font: 12px 'Segoe UI'; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView { background: #1b1e27; color: #e8ecf4; border: 1px solid #3a3f4d;
                              selection-background-color: #35507d; outline: none; }
QTableWidget { background: rgba(0,0,0,0.35); color: #e8ecf4; border: 1px solid rgba(255,255,255,0.10);
               border-radius: 8px; gridline-color: rgba(255,255,255,0.06);
               selection-background-color: #35507d; font: 12px 'Segoe UI'; }
QHeaderView::section { background: rgba(255,255,255,0.06); color: #7fb2ff; border: none;
                       padding: 6px; font: 600 12px 'Segoe UI'; }
QProgressBar { background: rgba(0,0,0,0.35); border: none; border-radius: 6px; max-height: 10px; }
QProgressBar::chunk { background: #7fb2ff; border-radius: 6px; }
QScrollBar:vertical { background: rgba(255,255,255,0.06); width: 12px; margin: 0; border-radius: 6px; }
QScrollBar::handle:vertical { background: rgba(255,255,255,0.40); border-radius: 4px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QMessageBox { background: #1b1e27; }
QToolTip { background-color: #1b1e27; color: #e8ecf4; border: 1px solid #3a3f4d; padding: 6px;
           font: 12px 'Segoe UI'; }
"""


class Task(QThread):
    """Führt eine Funktion im Hintergrund aus, damit die Oberfläche nicht hängt."""
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn, *args):
        super().__init__()
        self.fn, self.args = fn, args

    def run(self):
        try:
            self.done.emit(self.fn(*self.args))
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))


class InstallTask(QThread):
    step = Signal(int, str, str, int)   # Zeile, Code (skip/run/done/fail), Detail, fertig gezählt
    finished_all = Signal(int, int)     # erfolgreich, gesamt

    def __init__(self, items):
        super().__init__()
        self.items = items              # Liste aus (Zeile, App)

    def run(self):
        core.mark_installed([app for _, app in self.items])  # kurz vor dem Start frisch prüfen
        ok_count = 0
        for n, (row, app) in enumerate(self.items, 1):
            if app.installed:
                self.step.emit(row, "skip", "", n)
                ok_count += 1
                continue
            self.step.emit(row, "run", "", n - 1)
            ok, detail = core.install_any(app)
            ok_count += ok
            self.step.emit(row, "done" if ok else "fail", detail, n)
        self.finished_all.emit(ok_count, len(self.items))


class TitleBar(QWidget):
    """Leiste oben, mit der man das framelose Fenster verschiebt."""

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._off = e.globalPosition().toPoint() - self.window().frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.MouseButton.LeftButton and getattr(self, "_off", None) is not None:
            self.window().move(e.globalPosition().toPoint() - self._off)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(STYLE)
        self.resize(1000, 640)
        self.setMinimumSize(720, 480)
        self.apps, self.importing, self.task, self.had_settings = [], False, None, False

        # Titelleiste: Name, Sprachwahl, Minimieren, Schließen
        self.title = QLabel("TimeSaver")
        self.title.setStyleSheet("color: #7fb2ff; font: 600 13px 'Segoe UI';")
        self.lang_box = QComboBox()
        for code, name in i18n.LANG_NAMES.items():
            self.lang_box.addItem(name, code)
        self.lang_box.setCurrentIndex(list(i18n.LANG_NAMES).index(i18n.current()))
        self.lang_box.currentIndexChanged.connect(self.change_lang)
        self.btn_min = QPushButton("–")
        self.btn_min.setFixedSize(32, 26)
        self.btn_min.clicked.connect(self.showMinimized)
        self.btn_close = QPushButton("✕")
        self.btn_close.setFixedSize(32, 26)
        self.btn_close.clicked.connect(self.close)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(self.title)
        top.addStretch()
        top.addWidget(self.lang_box)
        top.addWidget(self.btn_min)
        top.addWidget(self.btn_close)
        title_bar = TitleBar()
        title_bar.setLayout(top)

        self.welcome = QLabel()
        self.welcome.setStyleSheet("color: #7fb2ff; font: 600 18px 'Segoe UI';")

        self.btn_scan = QPushButton()
        self.btn_scan.clicked.connect(self.scan)
        self.btn_import = QPushButton()
        self.btn_import.clicked.connect(self.import_list)
        self.btn_export = QPushButton()
        self.btn_export.clicked.connect(self.export_list)
        self.btn_assign = QPushButton()
        self.btn_assign.clicked.connect(self.assign_installer)
        self.btn_install = QPushButton()
        self.btn_install.clicked.connect(self.install_selected)
        buttons = QHBoxLayout()
        for b in (self.btn_scan, self.btn_import, self.btn_export, self.btn_assign, self.btn_install):
            buttons.addWidget(b)

        self.search = QLineEdit()
        self.search.textChanged.connect(self.apply_filter)

        self.table = QTableWidget(0, 4)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)

        self.bar = QProgressBar()
        self.bar.setVisible(False)
        self.info = QLabel()
        self.info.setStyleSheet("color: #8a93a6; font: 11px 'Segoe UI';")

        credit = QLabel("TimeSaver v0.1  ·  Coded by W-BABY")
        credit.setStyleSheet("color: #4d5568; font: 10px 'Segoe UI';")
        bottom = QHBoxLayout()
        bottom.addWidget(credit)
        bottom.addStretch()
        bottom.addWidget(QSizeGrip(self), 0, Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight)

        root = QVBoxLayout()
        root.setContentsMargins(18, 10, 18, 6)
        root.addWidget(title_bar)
        root.addWidget(self.welcome)
        root.addLayout(buttons)
        root.addWidget(self.search)
        root.addWidget(self.table)
        root.addWidget(self.bar)
        root.addWidget(self.info)
        root.addLayout(bottom)
        wrap = QWidget()
        wrap.setLayout(root)
        self.setCentralWidget(wrap)
        self.wrap = wrap
        self._t = None                     # None = Startanimation vorbei

        self.info.setText(tr("ready"))
        self.retranslate()

    # ---------- Rahmen zeichnen wie TTT (abgerundet, halbtransparent) ----------
    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = self._t
        full = self.rect().adjusted(1, 1, -1, -1)
        if t is None:
            rect, radius = full, 14
        else:
            # Startanimation: die Uhr-Scheibe wächst zum Fenster
            grow = self._ease(max(0.0, min(1.0, (t - 0.25) / 0.75)))
            side = 150
            w = side + (full.width() - side) * grow
            h = side + (full.height() - side) * grow
            c = self.rect().center()
            rect = QRectF(c.x() - w / 2, c.y() - h / 2, w, h)
            radius = 75 + (14 - 75) * grow
        p.setBrush(QColor(18, 20, 26, 245))
        p.setPen(QPen(QColor(255, 255, 255, 40), 1))
        p.drawRoundedRect(rect, radius, radius)
        if t is not None:
            self._draw_clock(p, t)

    # ---------- Startanimation: schnelle Uhr, Fenster und Titel bauen sich darum auf ----------
    INTRO_MS = 3200

    @staticmethod
    def _ease(x):
        return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2

    def start_intro(self):
        self._t = 0.0
        self._wrap_fx = QGraphicsOpacityEffect(self.wrap)
        self._wrap_fx.setOpacity(0.0)
        self.wrap.setGraphicsEffect(self._wrap_fx)
        self._intro = QVariantAnimation(self)
        self._intro.setStartValue(0.0)
        self._intro.setEndValue(1.0)
        self._intro.setDuration(self.INTRO_MS)
        self._intro.setEasingCurve(QEasingCurve.Type.Linear)
        self._intro.valueChanged.connect(self._intro_tick)
        self._intro.finished.connect(self._intro_done)
        self._intro.start()

    def _intro_tick(self, t):
        self._t = float(t)
        # Inhalt (Titel, Buttons, Liste) blendet erst ein, wenn das Fenster schon fast steht
        self._wrap_fx.setOpacity(min(1.0, max(0.0, (self._t - 0.45) / 0.55)))
        self.update()

    def _intro_done(self):
        self._t = None
        self.wrap.setGraphicsEffect(None)
        self.update()

    def _draw_clock(self, p, t):
        alpha = 1.0 - max(0.0, min(1.0, (t - 0.7) / 0.3))   # Uhr verblasst am Ende
        if alpha <= 0:
            return
        c = QPointF(self.rect().center())
        r = 52
        p.setPen(QPen(QColor(127, 178, 255, int(255 * alpha)), 3))
        p.setBrush(QColor(30, 34, 44, int(255 * alpha)))
        p.drawEllipse(c, r, r)
        # Stundenstriche
        p.setPen(QPen(QColor(138, 147, 166, int(200 * alpha)), 2))
        for i in range(12):
            a = math.radians(i * 30)
            r1, r2 = r - 12, r - 4
            p.drawLine(QPointF(c.x() + r1 * math.sin(a), c.y() - r1 * math.cos(a)),
                       QPointF(c.x() + r2 * math.sin(a), c.y() - r2 * math.cos(a)))
        # Zeiger drehen schnell und werden zum Ende hin langsamer (Ease-out)
        e = 1 - (1 - min(1.0, t)) ** 3
        minute = e * 2160                 # 6 Umdrehungen
        hour = minute / 12
        second = e * 21600                # 60 Umdrehungen
        hands = [(hour, r - 26, 4, QColor(232, 236, 244)),
                 (minute, r - 12, 3, QColor(232, 236, 244)),
                 (second, r - 8, 1.5, QColor(127, 178, 255))]
        for angle, length, width, color in hands:
            color.setAlpha(int(255 * alpha))
            pen = QPen(color, width)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            a = math.radians(angle)
            p.drawLine(c, QPointF(c.x() + length * math.sin(a), c.y() - length * math.cos(a)))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(127, 178, 255, int(255 * alpha)))
        p.drawEllipse(c, 4, 4)

    # ---------- Sprache ----------
    def change_lang(self, index):
        i18n.set_lang(self.lang_box.itemData(index))
        self.retranslate()

    def retranslate(self):
        self.welcome.setText(tr("welcome", user=getpass.getuser()))
        self.btn_scan.setText(tr("btn_scan"))
        self.btn_import.setText(tr("btn_import"))
        self.btn_export.setText(tr("btn_export"))
        self.btn_assign.setText(tr("btn_assign"))
        self.btn_install.setText(tr("btn_install"))
        self.search.setPlaceholderText(tr("search"))
        self.table.setHorizontalHeaderLabels([tr("hdr_sel"), tr("hdr_name"), tr("hdr_type"), tr("hdr_status")])
        for r in range(len(self.apps)):
            self.refresh_row(r)

    # ---------- Anzeige ----------
    def name_text(self, a):
        return tr("set_" + a.id) if a.kind == "setting" else a.name

    def selectable(self, a):
        if not self.importing:
            return True                      # Scan/Export: alles anwählbar
        if a.installed:
            return False                     # schon vorhanden -> nicht doppelt
        if a.kind == "app":
            return bool(a.id)
        if a.kind == "manual":
            return bool(a.installer)         # braucht zugewiesenen Installer
        return True

    def type_text(self, a):
        if a.kind == "app":
            return a.id
        return tr("type_manual") if a.kind == "manual" else tr("type_setting")

    def status_text(self, a):
        if not self.importing:
            if a.kind == "setting":
                return tr("status_current", v=a.value)
            if a.kind == "manual":
                return tr("status_here_manual")
            return tr("status_here")
        if a.installed:
            return tr("status_present")
        if a.kind == "manual":
            return tr("status_ready") if a.installer else tr("status_assign")
        if a.kind == "setting":
            return tr("status_set", v=a.value)
        return tr("status_missing")

    def status_color(self, a):
        if not self.importing:
            return "#8a93a6"
        if a.installed:
            return "#6b7385"                 # grau: schon vorhanden
        if a.kind == "manual" and not a.installer:
            return "#f5a524"                 # orange: Handlung nötig
        return "#2ecc71"                     # grün: wird installiert/gesetzt

    def refresh_row(self, r):
        a = self.apps[r]
        chk = self.table.item(r, 0)
        ok = self.selectable(a)
        flags = Qt.ItemFlag.ItemIsEnabled
        if ok:
            flags |= Qt.ItemFlag.ItemIsUserCheckable
        chk.setFlags(flags)
        if not ok:
            chk.setCheckState(Qt.CheckState.Unchecked)
        self.table.item(r, 1).setText(self.name_text(a))
        self.table.item(r, 2).setText(self.type_text(a))
        self.table.item(r, 3).setText(self.status_text(a))
        self.table.item(r, 3).setForeground(QColor(self.status_color(a)))

    def populate(self, apps, importing):
        self.apps, self.importing = apps, importing
        self.table.setRowCount(len(apps))
        for r in range(len(apps)):
            chk = QTableWidgetItem()
            chk.setCheckState(Qt.CheckState.Unchecked)
            self.table.setItem(r, 0, chk)
            for c in (1, 2, 3):
                self.table.setItem(r, c, QTableWidgetItem())
        for r in range(len(apps)):
            self.refresh_row(r)
            if not importing and self.apps[r].kind == "app":
                self.table.item(r, 0).setCheckState(Qt.CheckState.Checked)  # Scan: winget-Pakete vorab an
        self.apply_filter()

    def apply_filter(self):
        q = self.search.text().lower()
        for r, a in enumerate(self.apps):
            self.table.setRowHidden(r, q not in self.name_text(a).lower() and q not in a.id.lower())

    def checked_rows(self):
        return [r for r in range(self.table.rowCount())
                if self.table.item(r, 0).checkState() == Qt.CheckState.Checked]

    # ---------- Statusleiste ----------
    def busy(self, text):
        self.bar.setRange(0, 0)
        self.bar.setVisible(True)
        self.info.setText(text)

    def idle(self, text):
        self.bar.setVisible(False)
        self.info.setText(text)

    def error(self, msg):
        self.idle(tr("err_generic"))
        QMessageBox.warning(self, "TimeSaver", msg)

    # ---------- Aktionen ----------
    def scan(self):
        self.busy(tr("busy_scan"))
        self.task = Task(core.scan)
        self.task.done.connect(self.on_scanned)
        self.task.failed.connect(self.error)
        self.task.start()

    def on_scanned(self, apps):
        self.populate(apps, importing=False)
        self.idle(tr("scan_done", n=len(apps)))

    def export_list(self):
        apps = [self.apps[r] for r in self.checked_rows()]
        if not apps:
            QMessageBox.information(self, "TimeSaver", tr("msg_pick_one"))
            return
        path, _ = QFileDialog.getSaveFileName(self, tr("dlg_save"), "timesaver-profil.json", tr("flt_list"))
        if path:
            try:
                core.save_profile(apps, path)
                self.idle(tr("exported", n=len(apps), path=path))
            except OSError as e:
                self.error(str(e))

    def import_list(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("dlg_open"), "", tr("flt_list"))
        if not path:
            return
        try:
            apps = core.load_profile(path)
        except ValueError as e:
            return self.error(tr("err_invalid") if str(e) == "INVALID" else tr("err_read", e=e))
        except Exception as e:  # noqa: BLE001
            return self.error(tr("err_read", e=e))
        self.busy(tr("busy_check"))
        self.task = Task(core.prepare_import, apps)
        self.task.done.connect(self.on_imported)
        self.task.failed.connect(self.error)
        self.task.start()

    def on_imported(self, apps):
        self.populate(apps, importing=True)
        todo = sum(1 for a in apps if not a.installed)
        self.idle(tr("import_done", n=len(apps), todo=todo))

    def assign_installer(self):
        r = self.table.currentRow()
        if r < 0 or self.apps[r].kind != "manual":
            QMessageBox.information(self, "TimeSaver", tr("msg_pick_row"))
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("dlg_installer"), "", tr("flt_installer"))
        if not path:
            return
        switches = ""
        if not path.lower().endswith(".msi"):
            text, ok = QInputDialog.getText(self, tr("dlg_params_title"), tr("dlg_params_text"), text="/S")
            if not ok:
                return
            switches = text.strip()
        a = self.apps[r]
        a.installer, a.switches = path, switches
        self.refresh_row(r)
        self.idle(tr("assigned", name=self.name_text(a)))

    def install_selected(self):
        if not self.importing:
            QMessageBox.information(self, "TimeSaver", tr("msg_import_first"))
            return
        items = [(r, self.apps[r]) for r in self.checked_rows() if self.selectable(self.apps[r])]
        if not items:
            QMessageBox.information(self, "TimeSaver", tr("msg_nothing"))
            return
        self.had_settings = any(a.kind == "setting" for _, a in items)
        self.bar.setRange(0, len(items))
        self.bar.setValue(0)
        self.bar.setVisible(True)
        self.info.setText(tr("installing", n=len(items)))
        self.task = InstallTask(items)
        self.task.step.connect(self.on_step)
        self.task.finished_all.connect(self.on_installed)
        self.task.start()

    def detail_text(self, detail):
        if detail == "NO_INSTALLER":
            return tr("det_no_installer")
        if detail == "TIMEOUT":
            return tr("det_timeout")
        if detail == "CRASH":
            return tr("det_crash")
        if detail.startswith("exit:"):
            return tr("det_exit", c=detail[5:])
        return detail

    def on_step(self, row, code, detail, done):
        text, color = {
            "skip": (tr("prog_skip"), "#2ecc71"),
            "run": (tr("prog_run"), "#f5a524"),
            "done": (tr("prog_done"), "#2ecc71"),
            "fail": (tr("prog_fail", d=self.detail_text(detail)), "#e5484d"),
        }[code]
        item = self.table.item(row, 3)
        item.setText(text)
        item.setForeground(QColor(color))
        self.bar.setValue(done)

    def on_installed(self, ok, total):
        text = tr("done", ok=ok, total=total)
        if self.had_settings:
            text += tr("restart_note")
        self.idle(text)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # neutrale Basis, damit die dunklen Styles überall gleich wirken
    i18n.load_lang()
    win = MainWindow()
    win.start_intro()   # vor dem Anzeigen starten, damit der Inhalt nicht kurz aufblitzt
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
