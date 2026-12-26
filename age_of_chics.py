"""AGE OF CHICS — standalone presentation app.

Opens the bundled deck by default, or a PDF / presentation from the user's PC.
©2026 EX Inc./HYPERION DIGITAL ©2026
"""
from __future__ import annotations

import json
import os
import re
import shutil
import ssl
import sys
import threading
from collections import OrderedDict
import time
from datetime import datetime
from urllib.request import Request, urlopen

import deck_io

APP = "AGE OF CHICS™ BY HYPERION"
APP_VERSION = "2.7.4"
COPYRIGHT = "\u00a92026 EX Inc./HYPERION DIGITAL \u00a92026"
REPO = "Teobokki/age-of-chics"
UPDATE_URL = "https://raw.githubusercontent.com/%s/main/latest.json" % REPO
BUNDLED_SLIDE_COUNT = 7
SLIDE_COUNT = BUNDLED_SLIDE_COUNT  # bundled default; live count is len(pixmaps)
DLC_LABEL = "AOC\u2122 DLC 2026"
DLC_SLIDE_COUNT = 26
START_SLIDE_COUNT = 74  # 2.7.1: default START scene board deck (AGE OF CHICS.pptx from Downloads)
DECK_PPTX = "AGE OF CHICS.pptx"
DECK_PDF = "AGE OF CHICS.pdf"
ZVR_LABEL = "debauche lux zvr™ JANUARY 12 2027"
ZVR_CAPTION = "debauche lux zvr™ — JANUARY 12 2027"
ZVR_RELEASE = datetime(2027, 1, 12, 0, 0, 0)
ZVR_IMAGE = "debauche_lux_zvr.jpg"

def zvr_countdown_text():
    """Live countdown to 12 January 2027 00:00 local time. 'OUT NOW' once reached."""
    secs = int((ZVR_RELEASE - datetime.now()).total_seconds())
    if secs <= 0:
        return "OUT NOW"
    days, rem = divmod(secs, 86400)
    hours, rem = divmod(rem, 3600)
    mins, secs = divmod(rem, 60)
    return "%dd %02dh %02dm %02ds" % (days, hours, mins, secs)


# Cinematic dark palette. Accent is the gold from the EX/H mark. No glow.
BG = "#0B0B0D"
PANEL = "#141416"
CARD = "#1B1B1E"
BORDER = "#2A2A2E"
TXT = "#F4F4F0"
MUT = "#9A9A94"
DIM = "#6E6E68"
ACC = "#F5A804"
ACC_DN = "#C48403"
DANGER = "#C44A3A"

from PySide6.QtCore import Qt, QTimer, QUrl, QSize, QEvent, Signal, QObject, QEventLoop, QThread
from PySide6.QtGui import (
    QIcon, QPixmap, QPainter, QAction, QFont, QKeySequence, QColor, QDesktopServices,
    QShortcut, QFontDatabase, QCursor, QImage, QImageReader,
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QMessageBox, QFileDialog, QStackedWidget, QDialog, QProgressBar, QSizePolicy,
    QFrame, QScrollArea, QStatusBar, QMenuBar, QMenu,
)


def res_path(*parts):
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, *parts)


def load_app_icon():
    """Window / taskbar / exe icon: the character photo, never the in-app H emblem."""
    icon = QIcon()
    for s in (16, 32, 48, 64, 128, 256):
        path = res_path("assets", "appicon-%d.png" % s)
        if os.path.isfile(path):
            icon.addFile(path, QSize(s, s))
    ico = res_path("assets", "logo.ico")
    if os.path.isfile(ico):
        icon.addFile(ico)
    if icon.isNull():
        png = res_path("assets", "logo256.png")
        if os.path.isfile(png):
            icon.addFile(png)
    return icon


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:4]) or (0,)


def is_wine():
    if os.name != "nt":
        return False
    try:
        import ctypes
        return hasattr(ctypes.windll.ntdll, "wine_get_version")
    except Exception:
        return False


def downloads_dir():
    home = os.path.expanduser("~")
    for key in ("USERPROFILE", "HOME"):
        if os.environ.get(key):
            home = os.environ[key]
            break
    d = os.path.join(home, "Downloads")
    return d if os.path.isdir(d) else home


def deck_file(name):
    return res_path("assets", "deck", name)


def slide_path(i):
    return deck_file("slide-%d.png" % i)


def start_slide_path(i):
    return res_path("assets", "start", "slide-%d.png" % i)


def dlc_slide_path(i):
    return res_path("assets", "dlc", "dlc-%d.png" % i)


QSS = """
QWidget { background: %s; color: %s; font-family: 'Segoe UI', 'DejaVu Sans', sans-serif; font-size: 13px; }
QMainWindow, QDialog, QWidget#root, QWidget#splash, QWidget#stage, QWidget#present {
  background: %s; color: %s; border: 0;
}
QWidget#topbar, QWidget#bar, QWidget#thumbs, QWidget#home { background: %s; }
QWidget#hline { background: %s; }
QLabel#apptitle { color: %s; font-size: 15px; font-weight: 700; letter-spacing: 2px; }
QLabel#muted, QLabel#foot { color: %s; font-size: 11px; }
QLabel#kicker { color: %s; font-size: 13px; font-weight: 700; letter-spacing: 4px; }
QLabel#hero { color: %s; font-size: 36px; font-weight: 700; letter-spacing: 2px; }
QLabel#sub { color: %s; font-size: 14px; font-weight: 700; letter-spacing: 3px; }
QLabel#splashTitle { color: %s; font-size: 16px; font-weight: 700; letter-spacing: 1px; }
QLabel#splashMsg { color: %s; font-size: 13px; }
QLabel#counter { color: %s; font-size: 13px; font-weight: 700; letter-spacing: 1px; }
QPushButton {
  background: %s; color: %s; border: 1px solid %s; border-radius: 2px;
  padding: 8px 16px; font-weight: 700; letter-spacing: 1px; outline: none;
}
QPushButton:hover { background: %s; border-color: %s; }
QPushButton:pressed { background: %s; }
QPushButton:disabled { color: %s; border-color: %s; background: %s; }
QPushButton#accent {
  background: %s; color: #111; border: 1px solid %s; padding: 10px 28px;
  font-size: 14px; letter-spacing: 2px;
}
QPushButton#accent:hover { background: %s; }
QPushButton#accent:pressed { background: %s; }
QPushButton#flat {
  background: transparent; color: %s; border: 1px solid %s; padding: 7px 14px;
}
QPushButton#flat:hover { color: %s; border-color: %s; }
QPushButton#navbtn {
  background: %s; color: %s; border: 1px solid %s; min-width: 44px; padding: 8px 14px;
  font-size: 16px;
}
QPushButton#thumb {
  background: transparent; border: 2px solid %s; border-radius: 0; padding: 0;
}
QPushButton#thumb:hover { border-color: %s; }
QPushButton#thumb[current="true"] { border-color: %s; }
QProgressBar { background: %s; border: 0; border-radius: 0; max-height: 3px; min-height: 3px; }
QProgressBar::chunk { background: %s; }
QMenuBar { background: %s; color: %s; border: 0; }
QMenuBar::item { background: transparent; padding: 6px 10px; }
QMenuBar::item:selected { background: %s; }
QMenu { background: %s; color: %s; border: 1px solid %s; }
QMenu::item:selected { background: %s; }
QStatusBar { background: %s; color: %s; border: 0; }
QScrollArea { border: 0; background: %s; }
QScrollBar:horizontal { background: %s; height: 8px; border: 0; }
QScrollBar::handle:horizontal { background: %s; min-width: 32px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QMessageBox { background: %s; }
""" % (
    BG, TXT,
    BG, TXT,
    PANEL,
    BORDER,
    TXT,
    MUT,
    ACC,
    TXT,
    MUT,
    TXT,
    MUT,
    TXT,
    CARD, TXT, BORDER,
    "#222226", ACC,
    "#101012",
    DIM, BORDER, PANEL,
    ACC, ACC,
    "#FFC43A",
    ACC_DN,
    MUT, BORDER,
    TXT, ACC,
    CARD, TXT, BORDER,
    BORDER,
    MUT,
    ACC,
    CARD,
    ACC,
    PANEL, TXT,
    CARD,
    PANEL, TXT, BORDER,
    CARD,
    PANEL, MUT,
    PANEL,
    BG,
    BORDER,
    PANEL,
)



QSS += """
QWidget#teaser { background: #000000; }
QWidget#zvrbtn {
  background: #F5A804; color: #111; border: 1px solid #F5A804; border-radius: 2px;
}
QWidget#zvrbtn:hover { background: #FFC43A; }
QWidget#zvrbtn:pressed { background: #C48403; }
QLabel#zvrlabel {
  background: transparent; color: #111; font-size: 14px; font-weight: 700; letter-spacing: 2px;
}
QLabel#zvrcount {
  background: transparent; color: #111; font-size: 11px; font-weight: 700; letter-spacing: 1px;
}
QWidget#teaserbar { background: #0B0B0D; }
QLabel#teasercaption {
  background: transparent; color: #F4F4F0; font-size: 20px; font-weight: 700; letter-spacing: 2px;
}
QLabel#teasercount {
  background: transparent; color: #F5A804; font-size: 16px; font-weight: 700; letter-spacing: 2px;
}
"""

def check_update_sync(timeout=10):
    """Fetch latest.json. Returns ('ok', data) or ('error', message). Never disables TLS."""
    try:
        req = Request(
            UPDATE_URL + "?t=%d" % int(time.time()),
            headers={"User-Agent": "%s/%s" % (APP, APP_VERSION)},
        )
        ctx = ssl.create_default_context()
        with urlopen(req, timeout=timeout, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return "ok", data if isinstance(data, dict) else {}
    except Exception as e:
        return "error", str(getattr(e, "reason", None) or e)


def installer_url_of(data):
    if not isinstance(data, dict):
        return ""
    for k in ("installer_url", "url", "release_url"):
        v = str(data.get(k) or "").strip()
        if v.startswith("https://"):
            return v
    return ""


class UpdateSplash(QDialog):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Dialog)
        self.setObjectName("splash")
        self.setWindowTitle(APP)
        self.setWindowIcon(load_app_icon())
        self.setModal(True)
        self.setFixedSize(520, 300)
        self.setStyleSheet(QSS)
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 28, 24, 24)
        v.setSpacing(0)
        v.addStretch(1)
        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        pm = QPixmap(res_path("assets", "emblem.png"))
        logo.setPixmap(pm.scaled(96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        v.addWidget(logo, 0, Qt.AlignCenter)
        v.addSpacing(16)
        t = QLabel(APP)
        t.setObjectName("splashTitle")
        t.setAlignment(Qt.AlignCenter)
        t.setWordWrap(True)
        v.addWidget(t)
        v.addSpacing(10)
        self.msg = QLabel("Checking for updates\u2026")
        self.msg.setObjectName("splashMsg")
        self.msg.setAlignment(Qt.AlignCenter)
        v.addWidget(self.msg)
        v.addSpacing(18)
        bar = QProgressBar()
        bar.setRange(0, 0)
        bar.setTextVisible(False)
        v.addWidget(bar)
        v.addStretch(1)
        foot = QLabel(COPYRIGHT)
        foot.setObjectName("foot")
        foot.setAlignment(Qt.AlignCenter)
        v.addWidget(foot)

    def set_message(self, text):
        self.msg.setText(text)


def offer_update(data):
    remote = str((data or {}).get("version") or "")
    notes = str((data or {}).get("notes") or "").strip()
    url = installer_url_of(data)
    msg = "Version %s is available (you have %s)." % (remote, APP_VERSION)
    if notes:
        msg += "\n\n" + notes
    if url:
        msg += "\n\nOpen the new installer?"
        if QMessageBox.question(None, APP, msg, QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes) == QMessageBox.Yes:
            QDesktopServices.openUrl(QUrl(url))
    else:
        QMessageBox.information(None, APP, msg)


def run_startup_update_check(app, force_shots=False):
    """Show the splash, check latest.json, offer an update if one exists, then continue.
    Network failures (offline, timeout, missing file) are ignored and the app starts."""
    splash = UpdateSplash()
    splash.show()
    splash.raise_()
    app.processEvents()
    grabbed = None
    box = [None]

    def work():
        box[0] = check_update_sync(timeout=10)

    th = threading.Thread(target=work, daemon=True)
    t0 = time.time()
    th.start()
    # Keep the splash visible long enough to read, and pump the UI.
    min_s = 1.2 if force_shots else 0.85
    while th.is_alive() or (time.time() - t0) < min_s:
        if force_shots and grabbed is None and (time.time() - t0) > 0.25:
            grabbed = splash.grab()
        app.processEvents()
        time.sleep(0.03)
        if time.time() - t0 > 14:
            break
    th.join(timeout=0.2)
    st, data = box[0] if box[0] else ("error", "timeout")
    splash.close()
    app.processEvents()
    if st == "ok" and vtuple(str((data or {}).get("version") or "")) > vtuple(APP_VERSION):
        offer_update(data)
    return grabbed


class SlideStage(QWidget):
    """Letterboxed slide on a black stage. No glow."""
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("stage")
        self._pm = QPixmap()
        self._fit = None
        self._fit_key = None
        self.setMinimumSize(320, 180)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_pixmap(self, pm: QPixmap):
        self._pm = pm
        self._fit = None
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0))
        if self._pm.isNull():
            p.end()
            return
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        r = self.rect()
        fit_key = (self._pm.cacheKey(), r.width(), r.height())
        if self._fit is None or self._fit_key != fit_key:   # 2.7.4
            self._fit = self._pm.scaled(r.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self._fit_key = fit_key
        scaled = self._fit
        x = r.x() + (r.width() - scaled.width()) // 2
        y = r.y() + (r.height() - scaled.height()) // 2
        p.drawPixmap(x, y, scaled)
        p.end()

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self.clicked.emit()


class ThumbBar(QWidget):
    jumped = Signal(int)

    def __init__(self, pixmaps, parent=None):
        super().__init__(parent)
        self.setObjectName("thumbs")
        self.buttons = []
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(8)
        lay.addStretch(1)
        for i, pm in enumerate(pixmaps, start=1):
            b = QPushButton()
            b.setObjectName("thumb")
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.NoFocus)
            thumb = pm.scaled(128, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            b.setIcon(QIcon(thumb))
            b.setIconSize(QSize(thumb.width(), thumb.height()))
            b.setFixedSize(thumb.width() + 8, thumb.height() + 8)
            b.setProperty("index", i)
            b.clicked.connect(lambda _=False, n=i: self.jumped.emit(n))
            self.buttons.append(b)
            lay.addWidget(b)
        lay.addStretch(1)

    def _clear(self):
        lay = self.layout()
        while lay.count():
            item = lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.buttons = []

    def rebuild(self, pixmaps):
        self._clear()
        lay = self.layout()
        lay.addStretch(1)
        for i, pm in enumerate(pixmaps, start=1):
            b = QPushButton()
            b.setObjectName("thumb")
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.NoFocus)
            thumb = pm.scaled(128, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            b.setIcon(QIcon(thumb))
            b.setIconSize(QSize(thumb.width(), thumb.height()))
            b.setFixedSize(thumb.width() + 8, thumb.height() + 8)
            b.setProperty("index", i)
            b.clicked.connect(lambda _=False, n=i: self.jumped.emit(n))
            self.buttons.append(b)
            lay.addWidget(b)
        lay.addStretch(1)

    def set_current(self, index):
        for b in self.buttons:
            on = b.property("index") == index
            b.setProperty("current", "true" if on else "false")
            b.style().unpolish(b)
            b.style().polish(b)


class PresentWindow(QWidget):
    closed = Signal()

    def __init__(self, pixmaps, index, parent=None):
        super().__init__(None, Qt.Window)
        self.setObjectName("present")
        self.setWindowTitle(APP + " \u2014 Present")
        self.setWindowIcon(load_app_icon())
        self.setStyleSheet(QSS)
        self.pixmaps = pixmaps
        self.index = index
        self.stage = SlideStage(self)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.stage)
        self.badge = QLabel(self)
        self.badge.setObjectName("counter")
        self.badge.setStyleSheet(
            "QLabel#counter { background: rgba(0,0,0,180); color: #F4F4F0; padding: 4px 10px; }"
        )
        self.badge.adjustSize()
        self._hide_badge = QTimer(self)
        self._hide_badge.setSingleShot(True)
        self._hide_badge.timeout.connect(lambda: self.badge.hide())
        self._apply()
        self.setMouseTracking(True)
        self.stage.clicked.connect(self.next_slide)

    def _apply(self):
        if not self.pixmaps:
            return
        self.index = max(1, min(len(self.pixmaps), int(self.index)))
        self.stage.set_pixmap(self.pixmaps[self.index - 1])
        self.badge.setText("%d / %d" % (self.index, len(self.pixmaps)))
        self.badge.adjustSize()
        self.badge.move(16, 16)
        self.badge.show()
        self._hide_badge.start(1800)

    def set_pixmaps(self, pixmaps, index=None):
        self.pixmaps = pixmaps
        if index is not None:
            self.index = index
        self._apply()

    def next_slide(self):
        if self.index < len(self.pixmaps):
            self.index += 1
            self._apply()

    def prev_slide(self):
        if self.index > 1:
            self.index -= 1
            self._apply()

    def keyPressEvent(self, ev):
        k = ev.key()
        if k in (Qt.Key_Escape, Qt.Key_Q):
            self.close()
        elif k in (Qt.Key_Right, Qt.Key_Down, Qt.Key_Space, Qt.Key_PageDown, Qt.Key_N):
            self.next_slide()
        elif k in (Qt.Key_Left, Qt.Key_Up, Qt.Key_Backspace, Qt.Key_PageUp, Qt.Key_P):
            self.prev_slide()
        elif k == Qt.Key_Home:
            self.index = 1
            self._apply()
        elif k == Qt.Key_End:
            self.index = len(self.pixmaps)
            self._apply()
        elif k == Qt.Key_F5:
            self.close()
        else:
            super().keyPressEvent(ev)

    def mouseMoveEvent(self, ev):
        self.badge.show()
        self._hide_badge.start(1800)
        super().mouseMoveEvent(ev)

    def closeEvent(self, ev):
        ev.accept()
        self.closed.emit()


class ZvrHomeButton(QWidget):
    """Accent-family home button with a live countdown on a second line."""
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("zvrbtn")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setCursor(Qt.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 10, 16, 10)
        lay.setSpacing(2)
        lab = QLabel(ZVR_LABEL)
        lab.setObjectName("zvrlabel")
        lab.setAlignment(Qt.AlignCenter)
        lab.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.count = QLabel(zvr_countdown_text())
        self.count.setObjectName("zvrcount")
        self.count.setAlignment(Qt.AlignCenter)
        self.count.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        lay.addWidget(lab)
        lay.addWidget(self.count)
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self):
        self.count.setText(zvr_countdown_text())

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self.clicked.emit()

    def mouseReleaseEvent(self, ev):
        ev.accept()


class TeaserPage(QWidget):
    """Letterboxed teaser image, caption, countdown, and Back. Esc is handled by Main."""
    back = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("teaser")
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.stage = SlideStage()
        pm = QPixmap(res_path("assets", ZVR_IMAGE))
        self.stage.set_pixmap(pm)
        v.addWidget(self.stage, 1)
        bar = QWidget()
        bar.setObjectName("teaserbar")
        bar.setAttribute(Qt.WA_StyledBackground, True)
        bv = QVBoxLayout(bar)
        bv.setContentsMargins(24, 16, 24, 20)
        bv.setSpacing(8)
        cap = QLabel(ZVR_CAPTION)
        cap.setObjectName("teasercaption")
        cap.setAlignment(Qt.AlignCenter)
        cap.setWordWrap(True)
        bv.addWidget(cap)
        self.count = QLabel(zvr_countdown_text())
        self.count.setObjectName("teasercount")
        self.count.setAlignment(Qt.AlignCenter)
        bv.addWidget(self.count)
        row = QHBoxLayout()
        row.addStretch(1)
        back = QPushButton("Back")
        back.setObjectName("flat")
        back.setCursor(Qt.PointingHandCursor)
        back.clicked.connect(self.back.emit)
        row.addWidget(back)
        row.addStretch(1)
        bv.addSpacing(4)
        bv.addLayout(row)
        v.addWidget(bar)
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self):
        self.count.setText(zvr_countdown_text())


# ==== 2.7.0: Emblade Starheart-style scene board (unlimited scenes, online sync, fullscreen, owner controls) ====
import base64
import hashlib
import io
import subprocess

BOARD_MANIFEST_URL = "https://raw.githubusercontent.com/%s/main/board.json" % REPO
BOARD_ASSET_PREFIX = "https://github.com/%s/releases/download/board-" % REPO
BOARD_MAX_BYTES = 20 * 1024 * 1024
BOARD_MAX_SIDE = 1920
BOARD_PUBLISH_LABEL = "AOC ADAUGA"
BOARD_PUBLISHER = "Teobokki"
BOARD_USER_AGENT = "AGE-OF-CHICS-BY-HYPERION/%s" % APP_VERSION   # ASCII only (HTTP headers are latin-1)
_BOARD_NOWIN = {"creationflags": 0x08000000} if os.name == "nt" else {}


def board_dir():
    d = os.path.join(deck_io.app_data_dir(), "board")
    os.makedirs(d, exist_ok=True)
    return d


def _board_sha(b):
    return hashlib.sha256(b).hexdigest()


def _board_check_entry(im):
    url, sha, size = str(im.get("url") or ""), str(im.get("sha256") or "").lower(), int(im.get("size") or 0)
    if not url.startswith(BOARD_ASSET_PREFIX) or ".." in url or len(url) > 300:
        raise ValueError("board image url not allowed")
    if not re.fullmatch(r"[0-9a-f]{64}", sha) or not (0 < size <= BOARD_MAX_BYTES):
        raise ValueError("bad board image hash/size")
    return {"url": url, "sha256": sha, "size": size}


def board_validate(m):
    """Cleaned board manifest (same layout as Emblade Starheart's board.json), or ValueError. No scene limit."""
    if not isinstance(m, dict):
        raise ValueError("board.json is not an object")
    v = int(m.get("board_version"))
    im = m.get("image")
    if v < 1 or not isinstance(im, dict):
        raise ValueError("bad board.json")
    scenes = m.get("scenes")
    if isinstance(scenes, list) and scenes:
        if not all(isinstance(x, dict) for x in scenes):
            raise ValueError("bad scenes list")
        scenes = [_board_check_entry(x) for x in scenes]
    else:
        scenes = [_board_check_entry(im)]
    return {"board_version": v, "updated": str(m.get("updated") or "")[:40], "image": scenes[0], "scenes": scenes}


def _board_scene_path(v, i):
    return os.path.join(board_dir(), "board-%d-%d.jpg" % (v, i))


def board_cached_scenes():
    """(paths, version, updated) of the verified cached published scenes, or ([], 0, "")."""
    try:
        d = board_dir()
        with open(os.path.join(d, "board.json"), encoding="utf-8-sig") as f:
            m = board_validate(json.load(f))
        v = m["board_version"]
        out = []
        for i, sc in enumerate(m["scenes"], 1):
            p = _board_scene_path(v, i)
            if os.path.isfile(p) and os.path.getsize(p) == sc["size"]:
                out.append(p)
            else:
                break
        if out and len(out) == len(m["scenes"]):
            return out, v, m["updated"]
    except Exception:
        pass
    return [], 0, ""


def board_stamp():
    try:
        return os.stat(os.path.join(board_dir(), "board.json")).st_mtime_ns
    except OSError:
        return 0


def _board_http_get(url, timeout):
    req = Request(url, headers={"User-Agent": BOARD_USER_AGENT, "Cache-Control": "no-cache"})
    with urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
        return r.read(BOARD_MAX_BYTES + 1)


def _board_install(blobs, manifest):
    d = board_dir()
    v = manifest["board_version"]
    for i, b in enumerate(blobs, 1):
        p = _board_scene_path(v, i)
        with open(p + ".tmp", "wb") as f:
            f.write(b)
        os.replace(p + ".tmp", p)
    with open(os.path.join(d, "board.json.tmp"), "w", encoding="utf-8") as f:
        json.dump(manifest, f)
    os.replace(os.path.join(d, "board.json.tmp"), os.path.join(d, "board.json"))
    for n in os.listdir(d):
        mm = re.match(r"^board-(\d+)-(\d+)\.jpg$", n)
        if mm and int(mm.group(1)) != v:
            try:
                os.remove(os.path.join(d, n))
            except OSError:
                pass


def board_sync(timeout=15):
    """Fetch board.json from GitHub and, when newer than the cache, every scene (size + sha256 + real image).
    Returns 'updated' | 'current' | 'none'. Raises on network trouble (caller keeps what it shows)."""
    try:
        raw = _board_http_get(BOARD_MANIFEST_URL + "?t=%d" % int(time.time()), timeout)
    except Exception as e:
        if getattr(e, "code", None) == 404:
            return "none"                      # nothing published yet: the bundled START deck stays
        raise
    m = board_validate(json.loads(raw.decode("utf-8")))
    have = board_cached_scenes()
    if have[0] and have[1] >= m["board_version"]:
        return "current"
    from PIL import Image
    blobs = []
    for sc in m["scenes"]:
        data = _board_http_get(sc["url"], max(timeout, 60))
        if len(data) != sc["size"] or _board_sha(data) != sc["sha256"]:
            raise ValueError("board picture failed its size/sha256 check")
        with Image.open(io.BytesIO(data)) as im:
            im.verify()
        blobs.append(data)
    _board_install(blobs, m)
    return "updated"


def bundled_scene_paths():
    """2.7.1: the 74-slide START deck: the initial scenes and the fallback when nothing is published."""
    return [start_slide_path(i) for i in range(1, START_SLIDE_COUNT + 1)]


# ---- owner side (same approach as Emblade Starheart owner mode: owner.json + GitHub CLI signed in as Teobokki) ----
def _board_owner_config():
    if os.environ.get("AOC_OWNER_OFF"):
        return None
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        home = os.environ.get("USERPROFILE") or os.path.expanduser("~")
        local = os.path.join(home, "AppData", "Local")
    for d in (os.path.join(local, "AGE OF CHICS"), os.path.join(local, "Emblade Starheart")):
        try:
            with open(os.path.join(d, "owner.json"), encoding="utf-8-sig") as f:
                cfg = json.load(f)
        except Exception:
            continue
        if isinstance(cfg, dict) and cfg.get("owner") is True and str(cfg.get("publisher") or BOARD_PUBLISHER) == BOARD_PUBLISHER:
            return cfg
    return None


def _board_gh_exe():
    """2.7.3: find the GitHub CLI the same way Emblade Starheart owner mode does: the owner tools folder
    (%LOCALAPPDATA%\\Emblade Starheart\\owner\\tools\\gh\\bin\\gh.exe, or a gh_dir / tools_dir set in owner.json),
    then gh on PATH or the standard GitHub CLI install folders. Returns None when gh is not installed."""
    cands = []
    cfg = _board_owner_config() or {}
    local = os.environ.get("LOCALAPPDATA") or os.path.join(os.environ.get("USERPROFILE") or os.path.expanduser("~"), "AppData", "Local")
    if cfg.get("gh_dir"):
        cands.append(os.path.join(str(cfg["gh_dir"]), "gh.exe"))
        cands.append(os.path.join(str(cfg["gh_dir"]), "gh"))
    for base in (os.path.join(local, "Emblade Starheart"), os.path.join(local, "AGE OF CHICS")):
        tdir = str(cfg.get("tools_dir") or os.path.join(base, "owner", "tools"))
        cands.append(os.path.join(tdir, "gh", "bin", "gh.exe"))
        cands.append(os.path.join(base, "owner", "tools", "gh", "bin", "gh.exe"))
    cands += [shutil.which("gh"),
              os.path.join(os.environ.get("ProgramFiles", "C:\\Program Files"), "GitHub CLI", "gh.exe"),
              os.path.join(local, "Programs", "GitHub CLI", "gh.exe")]
    for p in cands:
        if p and os.path.isfile(p):
            return p
    return None


def _board_gh(args, **kw):
    exe = _board_gh_exe()
    if not exe:
        raise FileNotFoundError("GitHub CLI (gh) was not found")
    return subprocess.run([exe] + args, capture_output=True, timeout=kw.pop("timeout", 300),
                          **_BOARD_NOWIN, **kw)


def board_publish_auth_problem():
    """2.7.3: None when publishing can work (gh found and signed in as Teobokki), else a clear message. Never raises."""
    try:
        if _board_gh_exe() is None:
            return ("The GitHub CLI (gh) was not found on this PC, so %s cannot publish. "
                    "Your scenes stay saved in your draft." % BOARD_PUBLISH_LABEL)
        r = _board_gh(["api", "user", "--jq", ".login"], timeout=30)
        who = r.stdout.decode("utf-8", "replace").strip()
        if r.returncode != 0 or who != BOARD_PUBLISHER:
            return ("The GitHub CLI (gh) is not signed in as %s, so %s cannot publish. "
                    "Your scenes stay saved in your draft." % (BOARD_PUBLISHER, BOARD_PUBLISH_LABEL))
        return None
    except BaseException as e:
        return "Could not check the GitHub CLI (gh): %s. Your scenes stay saved in your draft." % e


def board_owner_ready():
    """2.7.3: True on the owner's PC when owner.json has "owner": true. gh is NOT required to show the owner
    controls (gh is only checked when AOC ADAUGA publishes). Never raises."""
    try:
        return _board_owner_config() is not None
    except BaseException:
        return False


def _board_draft_dir():
    d = os.path.join(deck_io.app_data_dir(), "owner", "board-draft")
    os.makedirs(d, exist_ok=True)
    return d


def board_load_draft():
    d = _board_draft_dir()
    try:
        with open(os.path.join(d, "draft.json"), encoding="utf-8-sig") as f:
            j = json.load(f)
        out = []
        for it in j.get("scenes", []):
            p = os.path.join(d, it["file"])
            if os.path.isfile(p):
                out.append((p, it.get("source") or it["file"]))
        return out
    except Exception:
        return None


def board_save_draft(scenes):
    """scenes: [(path, source_name)]. Copies live in the owner board-draft folder.
    2.7.4: scenes that are already saved in the draft folder stay in place untouched (same file name), and only
    new pictures are copied in, so + ADD SCENE / Replace / Delete / Move no longer rewrite every scene."""
    import uuid
    d = _board_draft_dir()
    d_abs = os.path.normcase(os.path.abspath(d))
    items, used = [], set()
    for p, src in scenes:
        ap = os.path.abspath(p)
        name = os.path.basename(ap)
        if (os.path.normcase(os.path.dirname(ap)) == d_abs and name.startswith("scene-")
                and name not in used and os.path.isfile(ap)):
            used.add(name)                          # already in the draft: keep it in place
        else:
            ext = os.path.splitext(p)[1].lower() or ".jpg"
            name = "scene-%s%s" % (uuid.uuid4().hex[:16], ext)
            shutil.copyfile(p, os.path.join(d, name))
            used.add(name)
        items.append({"file": name, "source": src})
    with open(os.path.join(d, "draft.json.tmp"), "w", encoding="utf-8") as f:
        json.dump({"scenes": items}, f)
    os.replace(os.path.join(d, "draft.json.tmp"), os.path.join(d, "draft.json"))
    for n in os.listdir(d):                          # drop scenes no longer in the draft
        if n.startswith("scene-") and n not in used:
            try:
                os.remove(os.path.join(d, n))
            except OSError:
                pass
    return board_load_draft()


BOARD_IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif")


def board_check_image(path):
    if not str(path).lower().endswith(BOARD_IMAGE_EXTS):
        raise ValueError("%s is not a picture file" % os.path.basename(path))
    if os.path.getsize(path) > 40 * 1024 * 1024:
        raise ValueError("%s is too large" % os.path.basename(path))
    from PIL import Image
    with Image.open(path) as im:
        im.verify()


def board_encode_jpeg(path, max_side=BOARD_MAX_SIDE):
    """Re-encode any picture as a metadata-free RGB JPEG whose longest side is <= max_side."""
    from PIL import Image, ImageOps
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (0, 0, 0))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        if max(im.size) > max_side:
            im.thumbnail((max_side, max_side), Image.LANCZOS)
        clean = Image.new("RGB", im.size)
        clean.paste(im)
        buf = io.BytesIO()
        clean.save(buf, "JPEG", quality=90, optimize=True)
        return buf.getvalue(), clean.size


def _board_gh_json(path):
    r = _board_gh(["api", path])
    if r.returncode != 0:
        return None
    return json.loads(r.stdout.decode("utf-8"))


def board_remote_version():
    r = _board_gh(["api", "repos/%s/contents/board.json" % REPO, "-H", "Accept: application/vnd.github.raw"])
    if r.returncode != 0:
        return 0
    try:
        return int(json.loads(r.stdout.decode("utf-8")).get("board_version") or 0)
    except Exception:
        return 0


def _board_put_file(path, data, message, tries=4):
    last = ""
    for i in range(tries):
        meta = _board_gh_json("repos/%s/contents/%s" % (REPO, path))
        body = {"message": message, "branch": "main", "content": base64.b64encode(data).decode("ascii"),
                "committer": {"name": "EX Inc.", "email": "exinc@hyperion.local"},
                "author": {"name": "EX Inc.", "email": "exinc@hyperion.local"}}
        if meta and meta.get("sha"):
            body["sha"] = meta["sha"]
        r = _board_gh(["api", "-X", "PUT", "repos/%s/contents/%s" % (REPO, path), "--input", "-"],
                      input=json.dumps(body).encode("ascii"))
        if r.returncode == 0:
            return
        last = r.stderr.decode("utf-8", "replace")[:200]
        time.sleep(2 + 3 * i)
    raise RuntimeError("could not write %s: %s" % (path, last))


def board_release_versions():
    """2.7.4: version numbers of every existing board-N release on GitHub (including leftover partial ones)."""
    out = set()
    r = _board_gh(["release", "list", "--repo", REPO, "--limit", "1000", "--json", "tagName"], timeout=60)
    if r.returncode != 0:
        raise RuntimeError("could not list the board releases: " + r.stderr.decode("utf-8", "replace")[:200])
    for it in json.loads(r.stdout.decode("utf-8", "replace") or "[]"):
        m = re.fullmatch(r"board-(\d+)", str((it or {}).get("tagName") or "").strip())
        if m:
            out.add(int(m.group(1)))
    return out


def _board_upload_assets(tag, files, step=None):
    """2.7.4: upload every scene to the board release with --clobber, in batches of 20 (one gh call per batch).
    If GitHub still answers 'already exists' (HTTP 422), delete that asset and upload the batch again."""
    batches = [files[i:i + 20] for i in range(0, len(files), 20)]
    done = 0
    for bi, batch in enumerate(batches, 1):
        last = ""
        for attempt in range(4):
            r = _board_gh(["release", "upload", tag, "--repo", REPO, "--clobber"] + batch)
            if r.returncode == 0:
                break
            last = r.stderr.decode("utf-8", "replace")
            if "already exists" in last or "already_exists" in last:
                for fp in batch:
                    _board_gh(["release", "delete-asset", tag, os.path.basename(fp), "--repo", REPO, "--yes"], timeout=60)
                time.sleep(1 + attempt)
                continue
            time.sleep(2 + 2 * attempt)
        else:
            raise RuntimeError("upload failed: " + last[:200])
        done += len(batch)
        if step:
            step(30 + int(38 * done / max(1, len(files))), "Uploading the scenes\u2026 %d / %d" % (done, len(files)))


def board_publish(image_paths, progress=None, dry_run=False):
    """Owner: post the scenes (in order, no limit) as board-N release assets + board.json on Teobokki/age-of-chics.
    Uses the GitHub CLI already signed in on the owner's PC; no secret is stored in the app.
    Does not touch the HYPERION DIGITAL EX store. Returns the new board version."""
    def step(p, m):
        if progress:
            progress(p, m)
    if not image_paths:
        raise ValueError("Add at least one scene.")
    step(5, "Preparing the scenes\u2026")
    enc = [board_encode_jpeg(p) for p in image_paths]
    if dry_run:
        version = board_cached_scenes()[1] + 1
    else:
        # 2.7.4: never reuse a board-N that already exists as a release (e.g. a leftover partial upload)
        version = max([board_remote_version(), board_cached_scenes()[1]] + sorted(board_release_versions())) + 1
    scenes = []
    for i, ((j, (w, h))) in enumerate(enc, 1):
        scenes.append({"file": "scene-%d.jpg" % i, "sha256": _board_sha(j), "size": len(j), "width": w, "height": h,
                       "url": "%s%d/scene-%d.jpg" % (BOARD_ASSET_PREFIX, version, i)})
    manifest = {"board_version": version, "updated": time.strftime("%Y-%m-%d"), "image": scenes[0], "scenes": scenes}
    if not dry_run:
        work = os.path.join(deck_io.app_data_dir(), "owner", "board-upload")
        shutil.rmtree(work, ignore_errors=True)
        os.makedirs(work, exist_ok=True)
        files = []
        for i, (j, _s) in enumerate(enc, 1):
            fp = os.path.join(work, "scene-%d.jpg" % i)
            with open(fp, "wb") as f:
                f.write(j)
            files.append(fp)
        tag = "board-%d" % version
        step(30, "Uploading the scenes\u2026")
        if _board_gh(["release", "view", tag, "--repo", REPO]).returncode != 0:
            r = _board_gh(["release", "create", tag, "--repo", REPO, "--title", "AGE OF CHICS\u2122 BY HYPERION board %d" % version,
                           "--notes", "Scene board %d: %d scene(s), shown after START in AGE OF CHICS\u2122 BY HYPERION." % (version, len(files)),
                           "--latest=false"])
            if r.returncode != 0 and _board_gh(["release", "view", tag, "--repo", REPO]).returncode != 0:
                raise RuntimeError("upload failed: " + r.stderr.decode("utf-8", "replace")[:200])
        # 2.7.4: assets always go up with --clobber, so a re-upload never fails with "already exists"
        _board_upload_assets(tag, files, step)
        step(70, "Publishing the board\u2026")
        _board_put_file("board.json", (json.dumps(manifest, indent=1) + "\n").encode("ascii"),
                        "board.json: board %d (%d scenes)" % (version, len(files)))
        shutil.rmtree(work, ignore_errors=True)
    _board_install([j for j, _s in enc], manifest)
    step(100, "Done")
    return version


# ==== 2.7.2: START powered by PowerPoint (owner PC: live link to a .pptx, auto re-render on save) ====
import tempfile
import zipfile

PPTX_LINK_KEY = "start_pptx_path"        # config.json: linked path; "" = unlinked on purpose (no auto-link again)
PPTX_PAUSED_KEY = "start_pptx_paused"    # config.json: True after manual edits of the PowerPoint slides
PPTX_SIG_KEY = "start_pptx_sig"          # config.json: signature of the .pptx last synced into the draft
PPTX_DEFAULT_NAME = "AGE OF CHICS.pptx"
PPTX_TAG = "pptx:"                       # draft source prefix marking a scene rendered from the linked PowerPoint
PPTX_POLL_MS = 2000
PPTX_DEBOUNCE_S = 1.0


def pptx_default_path():
    return os.path.join(downloads_dir(), PPTX_DEFAULT_NAME)


def pptx_is_lock_name(path):
    return os.path.basename(str(path)).startswith("~$")


def pptx_linked_path():
    """The linked PowerPoint path from config.json, or "" when not linked."""
    p = deck_io.load_config().get(PPTX_LINK_KEY)
    return p if isinstance(p, str) and p.strip() and not pptx_is_lock_name(p) else ""


def pptx_set_linked(path):
    data = deck_io.load_config()
    data[PPTX_LINK_KEY] = os.path.abspath(path) if path else ""
    data[PPTX_PAUSED_KEY] = False
    data.pop(PPTX_SIG_KEY, None)
    deck_io.save_config(data)


def pptx_auto_link():
    """Owner PC: when no link was ever set, link Downloads\\AGE OF CHICS.pptx if it is there."""
    data = deck_io.load_config()
    if PPTX_LINK_KEY in data:
        return pptx_linked_path()
    cand = pptx_default_path()
    if os.path.isfile(cand):
        pptx_set_linked(cand)
        return os.path.abspath(cand)
    return ""


def pptx_paused():
    return deck_io.load_config().get(PPTX_PAUSED_KEY) is True


def pptx_set_paused(on):
    data = deck_io.load_config()
    data[PPTX_PAUSED_KEY] = bool(on)
    deck_io.save_config(data)


def pptx_saved_sig():
    s = deck_io.load_config().get(PPTX_SIG_KEY)
    return s if isinstance(s, dict) else None


def pptx_store_sig(sig):
    data = deck_io.load_config()
    data[PPTX_SIG_KEY] = sig
    deck_io.save_config(data)


def pptx_signature(path):
    """(mtime_ns, size) of the linked file, or None when missing / a PowerPoint lock file / unreadable."""
    if not path or pptx_is_lock_name(path):
        return None
    try:
        s = deck_io.file_sig(path)
    except OSError:
        return None
    if s["size"] <= 0:
        return None
    return {"path": s["path"], "mtime_ns": s["mtime_ns"], "size": s["size"]}


def pptx_copy_snapshot(path, workdir):
    """Copy the PowerPoint file to a temp file first, so conversion never opens (or locks) the user's
    own file, even while it is open in PowerPoint. Retries briefly if PowerPoint is mid-save."""
    ext = os.path.splitext(path)[1].lower() or ".pptx"
    dst = os.path.join(workdir, "linked-deck" + ext)
    last = None
    for i in range(5):
        try:
            with open(path, "rb") as f:
                data = f.read()
            if not data:
                raise OSError("empty file")
            with open(dst, "wb") as f:
                f.write(data)
            if ext == ".pptx":
                with zipfile.ZipFile(dst) as z:      # a half-written save is not a valid zip yet
                    if z.testzip() is not None:
                        raise zipfile.BadZipFile("damaged zip")
            return dst
        except Exception as e:
            last = e
            time.sleep(0.4 + 0.3 * i)
    raise deck_io.DeckError("Could not read the PowerPoint file.\n%s" % last)


def _pptx_powerpoint_running():
    try:
        import comtypes.client
        comtypes.client.GetActiveObject("PowerPoint.Application")
        return True
    except Exception:
        return False


def _pptx_convert_with_powerpoint(src, dest):
    """PowerPoint COM on a temp copy. If PowerPoint was already open, it is left running (never Quit)."""
    if os.name != "nt":
        return False
    try:
        import comtypes.client
    except Exception:
        return False
    src, dest = os.path.abspath(src), os.path.abspath(dest)
    if os.path.isfile(dest):
        try:
            os.remove(dest)
        except Exception:
            pass
    was_running = _pptx_powerpoint_running()
    ppt = None
    pres = None
    try:
        if was_running:
            ppt = comtypes.client.GetActiveObject("PowerPoint.Application")
        else:
            ppt = comtypes.client.CreateObject("PowerPoint.Application")
        try:
            ppt.DisplayAlerts = 0
        except Exception:
            pass
        pres = ppt.Presentations.Open(src, True, False, False)   # ReadOnly, Untitled=False, WithWindow=False
        pres.SaveAs(dest, 32)                                     # ppSaveAsPDF
        return os.path.isfile(dest) and os.path.getsize(dest) > 0
    except Exception:
        return False
    finally:
        if pres is not None:
            try:
                pres.Close()
            except Exception:
                pass
        if ppt is not None and not was_running:
            try:
                if int(ppt.Presentations.Count) == 0:
                    ppt.Quit()
            except Exception:
                pass


def pptx_cache_dir():
    d = os.path.join(deck_io.app_data_dir(), "start-pptx")
    os.makedirs(d, exist_ok=True)
    return d


def _pptx_strip_png(src, dst):
    """Re-save a rendered slide as a metadata-free PNG."""
    from PIL import Image
    with Image.open(src) as im:
        im.load()
        if im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        clean = Image.new(im.mode, im.size)
        clean.paste(im)
        clean.save(dst, "PNG")


def pptx_render(path, progress=None):
    """Render the linked PowerPoint to cached, metadata-free slide PNGs (no slide limit).
    Returns (slide_paths, signature). Reuses the cache when the file signature is unchanged."""
    sig = pptx_signature(path)
    if sig is None:
        raise deck_io.DeckError("The PowerPoint file is not at:\n%s" % path)
    ext = os.path.splitext(path)[1].lower()
    if ext not in deck_io.PRES_EXTS:
        raise deck_io.DeckError("Link a PowerPoint file (.pptx or .ppt).")
    root = pptx_cache_dir()
    key = hashlib.sha256(("%s|%s|%s" % (sig["path"], sig["mtime_ns"], sig["size"])).encode("utf-8", "replace")).hexdigest()[:20]
    out = os.path.join(root, key)
    meta = os.path.join(out, "meta.json")
    try:
        with open(meta, encoding="utf-8") as f:
            names = json.load(f).get("slides") or []
        slides = [os.path.join(out, n) for n in names]
        if slides and all(os.path.isfile(p) and os.path.getsize(p) > 0 for p in slides):
            return slides, sig
    except Exception:
        pass
    work = tempfile.mkdtemp(prefix="aoc-pptx-")
    tmp_out = out + ".tmp"
    shutil.rmtree(tmp_out, ignore_errors=True)
    os.makedirs(tmp_out, exist_ok=True)
    try:
        snap = pptx_copy_snapshot(path, work)
        pdf = os.path.join(work, "linked-deck.pdf")
        if progress:
            progress("Converting PowerPoint\u2026")
        if not _pptx_convert_with_powerpoint(snap, pdf):
            if not deck_io._convert_with_soffice(snap, pdf):
                raise deck_io.DeckError(deck_io.NEED_PDF_MSG, need_pdf=True)
        pages = deck_io.render_pdf_pages(pdf, work)
        slides = []
        for i, p in enumerate(pages, 1):
            name = "slide-%03d.png" % i
            _pptx_strip_png(p, os.path.join(tmp_out, name))
            slides.append(name)
        if not slides:
            raise deck_io.DeckError("This PowerPoint has no slides.")
        with open(os.path.join(tmp_out, "meta.json"), "w", encoding="utf-8") as f:
            json.dump({"sig": sig, "slides": slides}, f)
        shutil.rmtree(out, ignore_errors=True)
        os.replace(tmp_out, out)
        # drop older renders of the same link
        for n in os.listdir(root):
            if n != key:
                shutil.rmtree(os.path.join(root, n), ignore_errors=True)
        if pptx_signature(path) != sig:
            raise deck_io.DeckError("The PowerPoint file changed while it was being read.")
        return [os.path.join(out, n) for n in slides], sig
    finally:
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(tmp_out, ignore_errors=True)


# ==== 2.7.4: lightweight "draft differs from published" check (no JPEG encoding on the GUI thread) ====
_BOARD_RAW_SHA = {}


def board_raw_sha(path):
    """sha256 of the file bytes, cached by file identity."""
    key = scene_file_key(path)
    h = _BOARD_RAW_SHA.get(key)
    if h is None:
        with open(path, "rb") as f:
            h = hashlib.sha256(f.read()).hexdigest()
        _BOARD_RAW_SHA[key] = h
        while len(_BOARD_RAW_SHA) > 800:
            _BOARD_RAW_SHA.pop(next(iter(_BOARD_RAW_SHA)))
    return h


def board_light_sig(paths):
    out = []
    for p in paths:
        try:
            out.append(board_raw_sha(p))
        except Exception:
            out.append("missing:" + str(p))
    return out


def _board_clean_record_path():
    return os.path.join(_board_draft_dir(), "published_match.json")


def board_store_clean_record(draft_paths, pub_paths):
    """Remember which draft (byte for byte) matched which published scenes, so after publishing (draft PNGs vs
    published JPEGs of the same pictures) the lightweight check knows the draft is published."""
    try:
        with open(_board_clean_record_path(), "w", encoding="utf-8") as f:
            json.dump({"draft": board_light_sig(draft_paths), "pub": board_light_sig(pub_paths)}, f)
    except Exception:
        pass


def board_clean_record():
    try:
        with open(_board_clean_record_path(), encoding="utf-8") as f:
            j = json.load(f)
        if isinstance(j, dict) and isinstance(j.get("draft"), list) and isinstance(j.get("pub"), list):
            return j
    except Exception:
        pass
    return None
# ==== end 2.7.4 lightweight dirty check ====


def draft_is_pptx(item):
    return str(item[1] or "").startswith(PPTX_TAG)


def draft_merge_pptx(draft, slides, base_name, baseline_paths=(), jpeg_hashes=None):
    """Put the PowerPoint slides into the owner draft, keeping every manually added scene.
    - scenes already tagged as PowerPoint slides are replaced in place by the new slides;
    - on the first sync, untagged scenes identical to the old default deck (published or bundled
      START slides) are dropped so the deck is not duplicated; other untagged scenes are kept."""
    new = [(p, "%s%s #%d" % (PPTX_TAG, base_name, i)) for i, p in enumerate(slides, 1)]
    draft = list(draft or [])
    if any(draft_is_pptx(it) for it in draft):
        out, done = [], False
        for it in draft:
            if draft_is_pptx(it):
                if not done:
                    out.extend(new)
                    done = True
            else:
                out.append(it)
        return out
    def jh(p):
        # 2.7.4: use the hashes prepared in the background when available
        if jpeg_hashes is not None and p in jpeg_hashes:
            return jpeg_hashes[p]
        return hashlib.sha256(board_encode_jpeg(p)[0]).hexdigest()
    base = set()
    for p in baseline_paths:
        try:
            base.add(jh(p))
        except Exception:
            pass
    kept = []
    for it in draft:
        try:
            h = jh(it[0])
        except Exception:
            h = None
        if h is None or h not in base:
            kept.append(it)
    return new + kept
# ==== end 2.7.2 helpers ====


# ==== 2.7.4: fast scene images (decoded once, cached; neighbours + thumbnails prepared in the background) ====
_SCENE_FULL = OrderedDict()     # key -> QPixmap (full size), GUI thread only
_SCENE_THUMB = OrderedDict()    # key -> rounded 80x46 thumbnail QPixmap, GUI thread only
_SCENE_FULL_MAX = 10            # full 2001x1125 pixmaps kept (about 9 MB each)
_SCENE_THUMB_MAX = 600
_SCENE_PENDING = {}             # key -> QImage decoded by the loader thread, not yet turned into a QPixmap
_SCENE_QUEUED = set()
_SCENE_LOCK = threading.Lock()
_SCENE_QUEUE = []               # [(priority, seq, key, path)]
_SCENE_SEQ = [0]
_SCENE_WAKE = threading.Event()
_SCENE_LOADER = [None]
_SCENE_KEEP = set()             # neighbour keys kept decoded for the big view


def scene_file_key(path):
    """Cache key of a scene picture: (volume, file id, mtime, size), so a draft re-saved as a hard link
    under a new name still hits the cache. Falls back to the path when the file id is unknown."""
    try:
        st = os.stat(path)
    except OSError:
        return ("path", str(path), 0, 0)
    if getattr(st, "st_ino", 0):
        return ("ino", st.st_dev, st.st_ino, st.st_mtime_ns, st.st_size)
    return ("path", os.path.normcase(os.path.abspath(path)), st.st_mtime_ns, st.st_size)


def _scene_trim(cache, limit):
    while len(cache) > limit:
        cache.popitem(last=False)


def scene_pixmap(path):
    """Full-size QPixmap of a scene, decoded from disk only the first time (GUI thread)."""
    if not path:
        return QPixmap()
    key = scene_file_key(path)
    pm = _SCENE_FULL.get(key)
    if pm is not None:
        _SCENE_FULL.move_to_end(key)
        return pm
    with _SCENE_LOCK:
        img = _SCENE_PENDING.pop(key, None)
    pm = QPixmap.fromImage(img) if img is not None and not img.isNull() else QPixmap(path)
    if not pm.isNull():
        _SCENE_FULL[key] = pm
        _scene_trim(_SCENE_FULL, _SCENE_FULL_MAX)
    return pm


def scene_warm():
    """GUI thread, idle: turn background-decoded neighbour pictures into cached pixmaps ahead of the click."""
    with _SCENE_LOCK:
        keys = [k for k in _SCENE_PENDING if k in _SCENE_KEEP and k not in _SCENE_FULL]
    for key in keys:
        with _SCENE_LOCK:
            img = _SCENE_PENDING.pop(key, None)
        if img is None or img.isNull():
            continue
        pm = QPixmap.fromImage(img)
        if not pm.isNull():
            _SCENE_FULL[key] = pm
            _scene_trim(_SCENE_FULL, _SCENE_FULL_MAX)


class LazyScenePixmaps(list):
    """2.7.4: fullscreen list that decodes a scene (from the cache) only when it is shown."""
    def __init__(self, paths):
        self.paths = list(paths)
        super().__init__([None] * len(self.paths))

    def __getitem__(self, i):
        if isinstance(i, slice):
            return [self[j] for j in range(*i.indices(len(self)))]
        pm = list.__getitem__(self, i)
        if pm is None:
            pm = scene_pixmap(self.paths[i])
            list.__setitem__(self, i, pm)
        return pm


def scene_thumb_cached(path):
    t = _SCENE_THUMB.get(scene_file_key(path))
    return t


def scene_thumb(path):
    """Rounded thumbnail of a scene (cached)."""
    key = scene_file_key(path)
    t = _SCENE_THUMB.get(key)
    if t is not None:
        _SCENE_THUMB.move_to_end(key)
        return t
    pm = scene_pixmap(path)
    if pm.isNull():
        return QPixmap()
    t = _round_pixmap(pm.scaled(80, 46, Qt.KeepAspectRatio, Qt.SmoothTransformation), 6)
    _SCENE_THUMB[key] = t
    _scene_trim(_SCENE_THUMB, _SCENE_THUMB_MAX)
    return t


def _scene_loader_loop():
    while True:
        _SCENE_WAKE.wait()
        while True:
            with _SCENE_LOCK:
                if not _SCENE_QUEUE:
                    _SCENE_WAKE.clear()
                    break
                _SCENE_QUEUE.sort(key=lambda x: (x[0], x[1]))
                _pr, _sq, key, path = _SCENE_QUEUE.pop(0)
            img = None
            try:
                rd = QImageReader(path)
                rd.setAutoTransform(True)
                img = rd.read()
            except Exception:
                img = None
            with _SCENE_LOCK:
                _SCENE_QUEUED.discard(key)
                if img is not None and not img.isNull():
                    _SCENE_PENDING[key] = img
                    while len(_SCENE_PENDING) > 12:
                        _SCENE_PENDING.pop(next(iter(_SCENE_PENDING)))


def scene_prefetch(paths, priority=5):
    """Decode scene pictures in a background thread (QImage only; QPixmap is made on the GUI thread)."""
    if _SCENE_LOADER[0] is None:
        t = threading.Thread(target=_scene_loader_loop, daemon=True)
        _SCENE_LOADER[0] = t
        t.start()
    with _SCENE_LOCK:
        for p in paths:
            if not p:
                continue
            key = scene_file_key(p)
            if key in _SCENE_FULL or key in _SCENE_THUMB or key in _SCENE_PENDING or key in _SCENE_QUEUED:
                continue
            _SCENE_SEQ[0] += 1
            _SCENE_QUEUED.add(key)
            _SCENE_QUEUE.append((priority, _SCENE_SEQ[0], key, p))
        if _SCENE_QUEUE:
            _SCENE_WAKE.set()


def scene_take_ready():
    """GUI thread: thumbnails that the loader decoded become cached thumbnail pixmaps. Returns how many."""
    with _SCENE_LOCK:
        items = list(_SCENE_PENDING.items())
    n = 0
    for key, img in items:
        if key in _SCENE_THUMB:
            continue
        pm = QPixmap.fromImage(img)
        if pm.isNull():
            continue
        _SCENE_THUMB[key] = _round_pixmap(pm.scaled(80, 46, Qt.KeepAspectRatio, Qt.SmoothTransformation), 6)
        _scene_trim(_SCENE_THUMB, _SCENE_THUMB_MAX)
        if key not in _SCENE_KEEP:
            with _SCENE_LOCK:
                _SCENE_PENDING.pop(key, None)  # thumbnail made: free the full-size decoded image
        # keep a few full images around for the big view only if there is room
        n += 1
    return n
# ==== end 2.7.4 image cache ====


def _round_pixmap(pm, radius):
    from PySide6.QtGui import QPainterPath
    out = QPixmap(pm.size())
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.Antialiasing, True)
    path = QPainterPath()
    path.addRoundedRect(0, 0, pm.width(), pm.height(), radius, radius)
    p.setClipPath(path)
    p.drawPixmap(0, 0, pm)
    p.end()
    return out


class BoardView(QWidget):
    """The image board: the current scene shown whole (never cropped) in a rounded frame, with small
    previous/next arrows at the sides and a small "1 / N" pill when there is more than one scene."""
    prev = Signal()
    next = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pm = None
        self._fit = None            # 2.7.4: cached smooth-scaled picture
        self._fit_key = None
        self.owner = False
        self.pos = (1, 1)
        self.setMinimumSize(360, 220)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        css = ("QPushButton { background: rgba(10,10,12,150); color: %s; border: 1px solid rgba(255,255,255,40);"
               " border-radius: 19px; font-size: 20px; padding: 0; min-width: 38px; max-width: 38px;"
               " min-height: 38px; max-height: 38px; }"
               "QPushButton:hover { background: rgba(245,168,4,190); color: #000000; border-color: %s; }" % (TXT, ACC))
        self.btn_prev = QPushButton("\u2039", self)
        self.btn_next = QPushButton("\u203a", self)
        for bt, sig, tip in ((self.btn_prev, self.prev, "Previous scene (Left)"), (self.btn_next, self.next, "Next scene (Right)")):
            bt.setStyleSheet(css)
            bt.setCursor(Qt.PointingHandCursor)
            bt.setToolTip(tip)
            bt.setFocusPolicy(Qt.NoFocus)
            bt.clicked.connect(sig.emit)
            bt.hide()
        self.badge = QLabel("", self)
        self.badge.setStyleSheet("QLabel { background: rgba(10,10,12,150); color: %s; border-radius: 11px;"
                                 " padding: 2px 10px; font-size: 12px; font-weight: 700; }" % TXT)
        self.badge.hide()

    def set_picture(self, path):
        pm = scene_pixmap(path) if path else QPixmap()   # 2.7.4: cached decode
        self.pm = pm if not pm.isNull() else None
        self._fit = None
        self.update()

    def set_owner(self, on):
        self.owner = bool(on)
        self.update()

    def set_position(self, i, n):
        self.pos = (i, n)
        many = n > 1
        self.btn_prev.setVisible(many)
        self.btn_next.setVisible(many)
        self.badge.setVisible(many)
        self.badge.setText("%d / %d" % (i, n))
        self.badge.adjustSize()
        self._place()

    def _place(self):
        y = (self.height() - self.btn_prev.height()) // 2
        self.btn_prev.move(14, y)
        self.btn_next.move(self.width() - self.btn_next.width() - 14, y)
        self.badge.move((self.width() - self.badge.width()) // 2, self.height() - self.badge.height() - 14)
        self.btn_prev.raise_()
        self.btn_next.raise_()
        self.badge.raise_()

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._place()

    def paintEvent(self, ev):
        from PySide6.QtGui import QPainterPath, QPen
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        r = self.rect().adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(r, 16, 16)
        p.fillPath(path, QColor(PANEL))
        if self.pm is not None:
            inner = r.adjusted(8, 8, -8, -8)
            dpr = self.devicePixelRatioF()
            fit_key = (self.pm.cacheKey(), inner.width(), inner.height(), dpr)
            if self._fit is None or self._fit_key != fit_key:   # 2.7.4: scale once per size, not on every repaint
                self._fit = self.pm.scaled(inner.size() * dpr, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self._fit.setDevicePixelRatio(dpr)
                self._fit_key = fit_key
            sc = self._fit
            w, h = sc.width() / self.devicePixelRatioF(), sc.height() / self.devicePixelRatioF()
            x, y = inner.x() + (inner.width() - w) / 2, inner.y() + (inner.height() - h) / 2
            clip = QPainterPath()
            clip.addRoundedRect(x, y, w, h, 10, 10)
            p.setClipPath(clip)
            p.drawPixmap(int(x), int(y), sc)
            p.setClipping(False)
        else:
            p.setPen(QColor(MUT))
            f = p.font()
            f.setPointSize(11)
            p.setFont(f)
            msg = ("No scenes yet. Use + ADD SCENE below to add a picture from your Downloads"
                   if self.owner else "Nothing on the board yet")
            p.drawText(r, Qt.AlignCenter, msg)
        p.setClipping(False)
        p.setPen(QPen(QColor(BORDER), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.end()


class SceneThumb(QLabel):
    """One small scene thumbnail in the owner's strip; click to show that scene."""
    picked = Signal(int)

    def __init__(self, i, path, current, parent=None):
        super().__init__(parent)
        self.i = i
        self.setFixedSize(84, 50)
        self.setAlignment(Qt.AlignCenter)
        self.setCursor(Qt.PointingHandCursor)
        self.path = path
        self.current = None
        self.loaded = False
        t = scene_thumb_cached(path)
        if t is not None:
            self.setPixmap(t)
            self.loaded = True
        self.set_current(current)

    def set_current(self, current):
        current = bool(current)
        if current == self.current:
            return
        self.current = current
        self.setStyleSheet("QLabel { border: 2px solid %s; border-radius: 8px; background: %s; }"
                           % (ACC if current else BORDER, PANEL))

    def fill(self, allow_decode=True):
        """2.7.4: put the cached thumbnail in; decode only when allow_decode."""
        if self.loaded:
            return True
        t = scene_thumb_cached(self.path)
        if t is None and allow_decode:
            t = scene_thumb(self.path)
        if t is not None and not t.isNull():
            self.setPixmap(t)
            self.loaded = True
        return self.loaded

    def set_index(self, i):
        self.i = i
        self.setToolTip("Scene %d" % (i + 1))

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self.picked.emit(self.i)


class BoardPage(QWidget):
    """Scene board opened by START: the image board with scene navigation and a fullscreen button for everyone.
    The owner also gets a scene strip and the owner-only scene controls."""
    add_scene = Signal()
    replace_scene = Signal()
    delete_scene = Signal()
    move_left = Signal()
    move_right = Signal()
    publish = Signal()
    scene_picked = Signal(int)
    fullscreen = Signal()
    prev_scene = Signal()
    next_scene = Signal()
    link_pptx = Signal()      # 2.7.2
    unlink_pptx = Signal()    # 2.7.2

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("home")
        self.owner = False
        v = QVBoxLayout(self)
        v.setContentsMargins(40, 18, 40, 18)
        v.setSpacing(0)
        kicker = QLabel("EX PRESENTS")
        kicker.setObjectName("kicker")
        kicker.setAlignment(Qt.AlignCenter)
        v.addWidget(kicker)
        v.addSpacing(6)
        hero = QLabel(APP)
        hero.setObjectName("hero")
        hero.setAlignment(Qt.AlignCenter)
        v.addWidget(hero)
        v.addSpacing(14)
        self.board = BoardView()
        self.board.prev.connect(self.prev_scene.emit)
        self.board.next.connect(self.next_scene.emit)
        v.addWidget(self.board, 1)
        v.addSpacing(8)
        self.caption = QLabel("")
        self.caption.setObjectName("muted")
        self.caption.setAlignment(Qt.AlignCenter)
        v.addWidget(self.caption)
        v.addSpacing(8)
        fs_row = QHBoxLayout()
        fs_row.addStretch(1)
        self.btn_fullscreen = QPushButton(APP + " FULLSCREEN MODE")
        self.btn_fullscreen.setObjectName("accent")
        self.btn_fullscreen.setCursor(Qt.PointingHandCursor)
        self.btn_fullscreen.setToolTip("Show the board scenes fullscreen (Esc to leave)")
        self.btn_fullscreen.clicked.connect(self.fullscreen.emit)
        fs_row.addWidget(self.btn_fullscreen)
        # 2.7.3: EX DEV ONLY CONTROLS sits right beside the FULLSCREEN MODE button (owner PC only)
        self.btn_dev = QPushButton("EX DEV ONLY CONTROLS")
        self.btn_dev.setObjectName("flat")
        self.btn_dev.setCursor(Qt.PointingHandCursor)
        self.btn_dev.setToolTip("Show Replace, Delete, LINK PPTX, UNLINK PPTX and " + BOARD_PUBLISH_LABEL)
        self.btn_dev.clicked.connect(self.toggle_dev_popup)
        fs_row.addSpacing(8)
        fs_row.addWidget(self.btn_dev)
        self.btn_dev.hide()
        fs_row.addStretch(1)
        v.addLayout(fs_row)
        self.editor = QWidget()
        ev = QVBoxLayout(self.editor)
        ev.setContentsMargins(0, 6, 0, 0)
        ev.setSpacing(6)
        self.strip_area = QScrollArea()
        self.strip_area.setObjectName("scenestrip")
        self.strip_area.setWidgetResizable(True)
        self.strip_area.setFrameShape(QFrame.NoFrame)
        self.strip_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.strip_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.strip_area.setFixedHeight(62)
        self.strip_area.setStyleSheet("QScrollArea#scenestrip, QScrollArea#scenestrip > QWidget > QWidget { background: transparent; }"
                                      "QScrollBar:horizontal { height: 8px; background: transparent; margin: 0; }"
                                      "QScrollBar::handle:horizontal { background: %s; border-radius: 4px; min-width: 40px; }"
                                      "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }"
                                      "QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }" % BORDER)
        inner = QWidget()
        strip = QHBoxLayout(inner)
        strip.setContentsMargins(0, 0, 0, 0)
        strip.setSpacing(8)
        strip.addStretch(1)
        self.strip = strip
        self.thumbs = []
        self._strip_paths = None
        self._thumb_timer = QTimer(self)          # 2.7.4: fills thumbnails gradually, never blocking a click
        self._thumb_timer.setInterval(30)
        self._thumb_timer.timeout.connect(self._thumb_step)
        strip.addStretch(1)
        self.strip_area.setWidget(inner)
        ev.addWidget(self.strip_area)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addStretch(1)
        self.btn_add = QPushButton("+ ADD SCENE")
        self.btn_add.setToolTip("Add a scene with a picture from your Downloads")
        self.btn_replace = QPushButton("Replace")
        self.btn_replace.setToolTip("Replace the picture of the scene shown")
        self.btn_delete = QPushButton("Delete")
        self.btn_delete.setToolTip("Delete the scene shown")
        self.btn_ml = QPushButton("\u25c0 Move")
        self.btn_ml.setToolTip("Move the scene shown one place to the left")
        self.btn_mr = QPushButton("Move \u25b6")
        self.btn_mr.setToolTip("Move the scene shown one place to the right")
        self.btn_publish = QPushButton(BOARD_PUBLISH_LABEL)
        self.btn_publish.setObjectName("accent")
        self.btn_publish.setCursor(Qt.PointingHandCursor)
        self.btn_publish.setToolTip("Publish all scenes for everyone with AGE OF CHICS\u2122 BY HYPERION")
        self.btn_publish.clicked.connect(self.publish.emit)
        self.btn_publish.clicked.connect(lambda: self.dev_popup.hide())
        self.dev_popup = QFrame(self, Qt.Popup)
        self.dev_popup.setObjectName("devpopup")
        self.dev_popup.setStyleSheet("QFrame#devpopup { background: %s; border: 1px solid %s; border-radius: 14px; }" % (PANEL, BORDER))
        dp = QHBoxLayout(self.dev_popup)
        dp.setContentsMargins(8, 8, 8, 8)
        dp.setSpacing(8)
        self.btn_replace.setObjectName("flat")
        self.btn_replace.setCursor(Qt.PointingHandCursor)
        self.btn_replace.clicked.connect(self.replace_scene.emit)
        self.btn_replace.clicked.connect(lambda: self.dev_popup.hide())
        dp.addWidget(self.btn_replace)
        self.btn_delete.setObjectName("flat")
        self.btn_delete.setCursor(Qt.PointingHandCursor)
        self.btn_delete.clicked.connect(self.delete_scene.emit)
        self.btn_delete.clicked.connect(lambda: self.dev_popup.hide())
        dp.addWidget(self.btn_delete)
        dp.addWidget(self.btn_publish)
        # 2.7.2: PowerPoint link controls live only inside EX DEV ONLY CONTROLS
        self.btn_link_pptx = QPushButton("LINK PPTX")
        self.btn_link_pptx.setObjectName("flat")
        self.btn_link_pptx.setCursor(Qt.PointingHandCursor)
        self.btn_link_pptx.setToolTip("Link START to a PowerPoint file; saving it in PowerPoint updates START")
        self.btn_link_pptx.clicked.connect(self.link_pptx.emit)
        self.btn_link_pptx.clicked.connect(lambda: self.dev_popup.hide())
        dp.addWidget(self.btn_link_pptx)
        self.btn_unlink_pptx = QPushButton("UNLINK PPTX")
        self.btn_unlink_pptx.setObjectName("flat")
        self.btn_unlink_pptx.setCursor(Qt.PointingHandCursor)
        self.btn_unlink_pptx.setToolTip("Stop following the PowerPoint file; the scenes stay as they are")
        self.btn_unlink_pptx.clicked.connect(self.unlink_pptx.emit)
        self.btn_unlink_pptx.clicked.connect(lambda: self.dev_popup.hide())
        dp.addWidget(self.btn_unlink_pptx)
        self.lbl_pptx = QLabel("")
        self.lbl_pptx.setObjectName("muted")
        dp.addWidget(self.lbl_pptx)
        for bt, sig in ((self.btn_add, self.add_scene), (self.btn_ml, self.move_left),
                        (self.btn_mr, self.move_right)):
            if bt.objectName() != "accent":
                bt.setObjectName("flat")
            bt.setCursor(Qt.PointingHandCursor)
            if sig is not None:
                bt.clicked.connect(sig.emit)
            row.addWidget(bt)
        self.lbl_max = QLabel("")
        self.lbl_max.setObjectName("muted")
        row.addWidget(self.lbl_max)
        row.addStretch(1)
        ev.addLayout(row)
        self.editor.hide()
        v.addWidget(self.editor)
        v.addSpacing(8)
        foot = QLabel(COPYRIGHT)
        foot.setObjectName("foot")
        foot.setAlignment(Qt.AlignCenter)
        v.addWidget(foot)

    def toggle_dev_popup(self):
        if self.dev_popup.isVisible():
            self.dev_popup.hide()
            return
        self.dev_popup.adjustSize()
        g = self.btn_dev.mapToGlobal(self.btn_dev.rect().topLeft())
        x = g.x() + (self.btn_dev.width() - self.dev_popup.width()) // 2
        self.dev_popup.move(x, g.y() - self.dev_popup.height() - 6)
        self.dev_popup.show()

    def set_pptx_status(self, text, linked):
        """2.7.2: PowerPoint status, shown only inside the EX DEV ONLY CONTROLS popup."""
        self.lbl_pptx.setText(text or "")
        self.lbl_pptx.setVisible(bool(text))
        self.btn_unlink_pptx.setVisible(bool(linked))

    def set_owner(self, on):
        self.owner = bool(on)
        self.board.set_owner(on)
        self.editor.setVisible(self.owner)
        self.btn_dev.setVisible(self.owner)      # 2.7.3: beside FULLSCREEN MODE, owner PC only
        if not self.owner:
            self.dev_popup.hide()

    def set_scenes(self, paths, index, updated="", dirty=False, published=True):
        n = len(paths)
        index = max(0, min(index, n - 1)) if n else 0
        self.board.set_picture(paths[index] if n else None)
        self.board.set_position(index + 1, n)
        txt = ("Posted %s" % updated) if (n and updated and published) else ""
        if self.owner:
            txt = "Scene %d of %d%s" % (index + 1, n, "  \u00b7  not published yet" if dirty else "") if n else ""
        self.caption.setText(txt)
        if self.owner:
            self._fill_strip(paths, index)
            self.btn_add.setVisible(True)
            self.lbl_max.setText("%d scene%s" % (n, "" if n == 1 else "s"))
            self.lbl_max.setVisible(n > 0)
            self.btn_replace.setEnabled(n > 0)
            self.btn_delete.setEnabled(n > 0)
            self.btn_ml.setEnabled(index > 0)
            self.btn_mr.setEnabled(n > 0 and index < n - 1)
            self.btn_publish.setEnabled(dirty)
            if not dirty:
                self.dev_popup.hide()

    def _fill_strip(self, paths, index):
        paths = list(paths)
        keys = [scene_file_key(p) for p in paths]
        if self._strip_paths == keys and len(self.thumbs) == len(paths):
            # 2.7.4: same scenes, only the current one changed: just move the highlight
            for i, t in enumerate(self.thumbs):
                t.set_current(i == index)
            if self.thumbs and 0 <= index < len(self.thumbs):
                self.strip_area.ensureWidgetVisible(self.thumbs[index], 24, 0)
            return
        old = self._strip_paths or []
        if (self.thumbs and len(old) == len(self.thumbs) and len(keys) == len(old) + 1 and keys[:len(old)] == old):
            # 2.7.4: + ADD SCENE appended one picture: add one thumbnail instead of rebuilding all
            i = len(old)
            t = SceneThumb(i, paths[i], i == index, self.strip_area.widget())
            t.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            t.picked.connect(self.scene_picked.emit)
            self.strip.insertWidget(self.strip.count() - 1, t)
            self.thumbs.append(t)
        else:
            while self.strip.count():
                it = self.strip.takeAt(0)
                if it.widget() is not None:
                    it.widget().hide()
                    it.widget().deleteLater()
            self.strip.addStretch(1)
            self.thumbs = []
            for i, p in enumerate(paths):
                t = SceneThumb(i, p, i == index, self.strip_area.widget())
                t.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
                t.picked.connect(self.scene_picked.emit)
                self.strip.addWidget(t)
                self.thumbs.append(t)
            self.strip.addStretch(1)
        self._strip_paths = keys
        for i, t in enumerate(self.thumbs):
            t.set_index(i)
            t.set_current(i == index)
        inner = self.strip.parentWidget()
        n_t = len(self.thumbs)
        inner.setMinimumWidth(n_t * 84 + max(0, n_t - 1) * self.strip.spacing() + 4)
        if self.thumbs and 0 <= index < len(self.thumbs):
            QTimer.singleShot(0, lambda t=self.thumbs[index]: self.strip_area.ensureWidgetVisible(t, 24, 0))
        missing = [t.path for t in self.thumbs if not t.loaded]
        if missing:
            scene_prefetch(missing, priority=3)
            if not self._thumb_timer.isActive():
                self._thumb_timer.start()

    def _thumb_step(self):
        """2.7.4: turn background-decoded pictures into thumbnails, a few per tick."""
        scene_take_ready()
        decoded = 0
        left = 0
        busy = self._loader_busy()
        for t in self.thumbs:
            if t.loaded:
                continue
            if scene_thumb_cached(t.path) is not None:
                t.fill(allow_decode=False)
            elif not busy and decoded < 2:
                t.fill(allow_decode=True)      # loader idle (or failed on this file): decode here, max 2 per tick
                decoded += 1
            if not t.loaded:
                left += 1
        if left == 0:
            self._thumb_timer.stop()

    @staticmethod
    def _loader_busy():
        with _SCENE_LOCK:
            return bool(_SCENE_QUEUE) or bool(_SCENE_QUEUED)
# ==== end 2.7.0 board ====


class HomePage(QWidget):
    start = Signal()
    zvr = Signal()
    dlc = Signal()
    present = Signal()
    export_pdf = Signal()
    open_deck = Signal()
    about = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("home")
        v = QVBoxLayout(self)
        v.setContentsMargins(40, 32, 40, 24)
        v.setSpacing(0)
        v.addStretch(2)
        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        pm = QPixmap(res_path("assets", "emblem.png"))
        logo.setPixmap(pm.scaled(140, 140, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        v.addWidget(logo, 0, Qt.AlignCenter)
        v.addSpacing(28)
        kicker = QLabel("EX PRESENTS")
        kicker.setObjectName("kicker")
        kicker.setAlignment(Qt.AlignCenter)
        v.addWidget(kicker)
        v.addSpacing(8)
        hero = QLabel(APP)
        hero.setObjectName("hero")
        hero.setAlignment(Qt.AlignCenter)
        hero.setWordWrap(True)
        v.addWidget(hero)
        v.addSpacing(8)
        sub = QLabel("ARVICIA CITY")
        sub.setObjectName("sub")
        sub.setAlignment(Qt.AlignCenter)
        v.addWidget(sub)
        v.addSpacing(36)
        row = QHBoxLayout()
        row.setSpacing(12)
        row.addStretch(1)
        b = QPushButton("AGE OF CHICS™")   # 2.7.2: home button renamed from START
        b.setObjectName("accent")
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(self.start.emit)
        row.addWidget(b)
        d = QPushButton(DLC_LABEL)
        d.setObjectName("accent")
        d.setCursor(Qt.PointingHandCursor)
        d.clicked.connect(self.dlc.emit)
        row.addWidget(d)
        z = ZvrHomeButton()
        z.clicked.connect(self.zvr.emit)
        row.addWidget(z)
        row.addStretch(1)
        v.addLayout(row)
        v.addStretch(3)
        v.addStretch(3)
        foot = QLabel(COPYRIGHT)
        foot.setObjectName("foot")
        foot.setAlignment(Qt.AlignCenter)
        v.addWidget(foot)


class Main(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP)
        self.setWindowIcon(load_app_icon())
        self.resize(1280, 800)
        self.setMinimumSize(960, 600)
        self.index = 1
        self.present_win = None
        self.pixmaps = []
        self._external_path = None
        self._dlc = False
        self._export_pdf_path = deck_file(DECK_PDF)
        self._source_for_open = deck_file(DECK_PPTX)
        self._load_bundled_pixmaps()

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        top = QWidget()
        top.setObjectName("topbar")
        th = QHBoxLayout(top)
        th.setContentsMargins(12, 8, 12, 8)
        th.setSpacing(10)
        emblem = QLabel()
        epm = QPixmap(res_path("assets", "emblem.png"))
        emblem.setPixmap(epm.scaled(28, 28, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        th.addWidget(emblem)
        title = QLabel(APP)
        title.setObjectName("apptitle")
        th.addWidget(title)
        ver = QLabel("v" + APP_VERSION)
        ver.setObjectName("muted")
        th.addWidget(ver)
        th.addStretch(1)
        self.btn_home = QPushButton("Home")
        self.btn_home.setObjectName("flat")
        self.btn_home.clicked.connect(self.show_home)
        th.addWidget(self.btn_home)
        b_upd = QPushButton("Check for updates")
        b_upd.setObjectName("flat")
        b_upd.clicked.connect(self.check_updates_manual)
        th.addWidget(b_upd)
        b_ab = QPushButton("About")
        b_ab.setObjectName("flat")
        b_ab.clicked.connect(self.about)
        th.addWidget(b_ab)
        v.addWidget(top)
        line = QWidget()
        line.setFixedHeight(1)
        line.setObjectName("hline")
        v.addWidget(line)

        self.stack = QStackedWidget()
        v.addWidget(self.stack, 1)

        self.home = HomePage()
        self.home.start.connect(self.start_base)
        self.home.dlc.connect(self.show_dlc)
        self.home.zvr.connect(self.show_teaser)
        self.home.present.connect(self.present_from_home)
        self.home.export_pdf.connect(self.export_pdf)
        self.home.open_deck.connect(self.open_original)
        self.home.about.connect(self.about)
        self.stack.addWidget(self.home)

        viewer = QWidget()
        vv = QVBoxLayout(viewer)
        vv.setContentsMargins(0, 0, 0, 0)
        vv.setSpacing(0)
        self.stage = SlideStage()
        self.stage.clicked.connect(self.next_slide)
        vv.addWidget(self.stage, 1)

        bar = QWidget()
        bar.setObjectName("bar")
        bh = QHBoxLayout(bar)
        bh.setContentsMargins(16, 10, 16, 10)
        bh.setSpacing(10)
        self.btn_prev = QPushButton("\u25c0")
        self.btn_prev.setObjectName("navbtn")
        self.btn_prev.setToolTip("Previous slide (Left)")
        self.btn_prev.clicked.connect(self.prev_slide)
        bh.addWidget(self.btn_prev)
        self.counter = QLabel()
        self.counter.setObjectName("counter")
        self.counter.setAlignment(Qt.AlignCenter)
        self.counter.setMinimumWidth(80)
        bh.addWidget(self.counter)
        self.btn_next = QPushButton("\u25b6")
        self.btn_next.setObjectName("navbtn")
        self.btn_next.setToolTip("Next slide (Right)")
        self.btn_next.clicked.connect(self.next_slide)
        bh.addWidget(self.btn_next)
        bh.addSpacing(12)
        b_pres = QPushButton("Present")
        b_pres.setObjectName("accent")
        b_pres.setToolTip("Fullscreen present mode (F5)")
        b_pres.clicked.connect(self.start_present)
        bh.addWidget(b_pres)
        bh.addStretch(1)
        b_open_file = QPushButton("Open file…")
        b_open_file.setObjectName("flat")
        b_open_file.setToolTip("Open a PDF or presentation from your PC")
        b_open_file.clicked.connect(self.open_file)
        bh.addWidget(b_open_file)
        b_reload = QPushButton("Reload")
        b_reload.setObjectName("flat")
        b_reload.setToolTip("Re-read the current file from disk (Ctrl+R)")
        b_reload.clicked.connect(self.reload_file)
        bh.addWidget(b_reload)
        b_pdf = QPushButton("Export PDF")
        b_pdf.setObjectName("flat")
        b_pdf.clicked.connect(self.export_pdf)
        bh.addWidget(b_pdf)
        b_open = QPushButton("Open original deck")
        b_open.setObjectName("flat")
        b_open.setToolTip("Open the current file in your default app")
        b_open.clicked.connect(self.open_original)
        bh.addWidget(b_open)
        vv.addWidget(bar)

        self.thumbs = ThumbBar(self.pixmaps)
        self.thumbs.jumped.connect(self.goto_slide)
        vv.addWidget(self.thumbs)
        self.stack.addWidget(viewer)

        self.teaser = TeaserPage()
        self.teaser.back.connect(self.show_home)
        self.stack.addWidget(self.teaser)

        # 2.7.0: Emblade Starheart-style scene board (stack index 3), opened by START
        self.board_page = BoardPage()
        bp = self.board_page
        bp.prev_scene.connect(lambda: self.scene_step(-1))
        bp.next_scene.connect(lambda: self.scene_step(1))
        bp.add_scene.connect(self.add_scene)
        bp.replace_scene.connect(self.replace_scene)
        bp.delete_scene.connect(self.delete_scene)
        bp.move_left.connect(lambda: self.move_scene(-1))
        bp.move_right.connect(lambda: self.move_scene(1))
        bp.publish.connect(self.publish_scenes)
        bp.link_pptx.connect(self.link_pptx)          # 2.7.2
        bp.unlink_pptx.connect(self.unlink_pptx)      # 2.7.2
        bp.scene_picked.connect(self.pick_scene)
        bp.fullscreen.connect(self.fullscreen_board)
        self.stack.addWidget(bp)
        self.board_present_win = None
        self.scene_i = 0
        self.pub_scenes, self.pub_version, self.pub_updated = [], 0, ""
        self.draft = None             # owner: [(path, source name)] being edited, None = show the published scenes
        self.draft_dirty = False
        self._owner_ok = False
        self._board_stamp = -1
        self._board_thread = None
        self._board_at = 0.0
        self._owner_thread = None
        self._owner_res = None
        self._owner_at = 0.0
        # 2.7.2: PowerPoint live link (owner PC only)
        self._pptx_thread = None
        self._pptx_result = None
        self._pptx_seen = None
        self._pptx_seen_at = 0.0
        self._pptx_status = ""
        self._pptx_failed_sig = None
        self._pptx_timer = None

        self._build_menus()
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage(COPYRIGHT)

        QShortcut(QKeySequence(Qt.Key_Right), self, self.next_slide)
        QShortcut(QKeySequence(Qt.Key_Left), self, self.prev_slide)
        QShortcut(QKeySequence(Qt.Key_Space), self, self.next_slide)
        QShortcut(QKeySequence(Qt.Key_PageDown), self, self.next_slide)
        QShortcut(QKeySequence(Qt.Key_PageUp), self, self.prev_slide)
        QShortcut(QKeySequence(Qt.Key_Home), self, lambda: self.goto_slide(1))
        QShortcut(QKeySequence(Qt.Key_End), self, lambda: self.goto_slide(self.slide_count()))
        QShortcut(QKeySequence(Qt.Key_F5), self, self.start_present)
        QShortcut(QKeySequence("Ctrl+E"), self, self.export_pdf)
        QShortcut(QKeySequence("Ctrl+O"), self, self.open_file)
        QShortcut(QKeySequence("Ctrl+R"), self, self.reload_file)
        QShortcut(QKeySequence("Ctrl+Shift+O"), self, self.open_original)
        QShortcut(QKeySequence(Qt.Key_Escape), self, self._esc)

        skip_restore = "--shots" in sys.argv or "--skip-restore" in sys.argv
        if not skip_restore:
            self._restore_last_file()
        # --open PATH for tests and scripted shots
        if "--open" in sys.argv:
            i = sys.argv.index("--open")
            if i + 1 < len(sys.argv):
                self.load_external(sys.argv[i + 1], remember=False, show_errors=True)

        self.show_home()
        self._refresh()
        self._init_board()             # 2.7.0
    def _build_menus(self):
        mb = self.menuBar()
        f = mb.addMenu("File")
        f.addAction("Open file\u2026\tCtrl+O", self.open_file)
        f.addAction("Reload\tCtrl+R", self.reload_file)
        f.addAction("Use bundled deck", self.use_bundled)
        f.addAction("Open original deck\tCtrl+Shift+O", self.open_original)
        f.addSeparator()
        f.addAction("Export PDF\tCtrl+E", self.export_pdf)
        f.addSeparator()
        f.addAction("Exit", self.close)
        v = mb.addMenu("View")
        v.addAction("Home", self.show_home)
        v.addAction("Slides", self.show_slides)
        self.act_board = v.addAction("Scene board", self.show_board)          # 2.7.0
        v.addAction("Present\tF5", self.start_present)
        v.addSeparator()
        v.addAction("Previous slide\tLeft", self.prev_slide)
        v.addAction("Next slide\tRight", self.next_slide)
        h = mb.addMenu("Help")
        h.addAction("Check for updates", self.check_updates_manual)
        h.addAction("About " + APP, self.about)

    def _esc(self):
        if self.stack.currentIndex() != 0:
            self.show_home()

    def _on_board(self):
        return self.stack.currentIndex() == 3

    def show_board(self):
        """2.7.0: the Emblade Starheart-style scene board."""
        self.stack.setCurrentIndex(3)
        self.btn_home.setEnabled(True)
        self._show_scenes()
        self.status.showMessage("Scene %d of %d  \u00b7  %s" % (self.scene_i + 1, len(self._scene_paths()), COPYRIGHT)
                                if self._scene_paths() else COPYRIGHT)

    def show_home(self):
        self.stack.setCurrentIndex(0)
        self.btn_home.setEnabled(False)
        self.status.showMessage(COPYRIGHT)

    def show_teaser(self):
        self.stack.setCurrentIndex(2)
        self.btn_home.setEnabled(True)
        self.status.showMessage(ZVR_CAPTION)

    def show_slides(self):
        self.stack.setCurrentIndex(1)
        self.btn_home.setEnabled(True)
        self._refresh()

    def start_base(self):
        # 2.7.0: START opens the Emblade Starheart-style scene board.
        # The 7-slide main deck stays available in View > Slides. 2.7.1: the board's initial/fallback scenes
        # are the 74-slide START deck (assets/start).
        self.scene_i = 0
        self.show_board()

    def show_dlc(self):
        self.load_dlc()
        self.show_slides()

    def load_dlc(self):
        pms = []
        for i in range(1, DLC_SLIDE_COUNT + 1):
            pm = QPixmap(dlc_slide_path(i))
            if pm.isNull():
                pm = QPixmap(1280, 720)
                pm.fill(QColor(0, 0, 0))
            pms.append(pm)
        self.pixmaps = pms
        self._dlc = True
        self._external_path = None
        self._export_pdf_path = None
        self._source_for_open = None
        self.index = 1
        self._rebuild_thumbs()
        if self.present_win is not None:
            self.present_win.set_pixmaps(self.pixmaps, self.index)
        self._apply_title()
        self._refresh()

    def present_from_home(self):
        self.index = 1
        self.show_slides()
        self.start_present()

    def slide_count(self):
        return max(1, len(self.pixmaps))

    def _source_label(self):
        if self._external_path:
            return os.path.basename(self._external_path)
        if self._dlc:
            return DLC_LABEL
        return "Bundled deck"

    def _apply_title(self):
        if self._dlc:
            self.setWindowTitle("%s \u2014 %s" % (APP, DLC_LABEL))
        elif self._external_path:
            self.setWindowTitle("%s \u2014 %s" % (APP, os.path.basename(self._external_path)))
        else:
            self.setWindowTitle(APP)

    def _pixmaps_from_paths(self, paths):
        out = []
        for path in paths:
            pm = QPixmap(path)
            if pm.isNull():
                pm = QPixmap(1280, 720)
                pm.fill(QColor(0, 0, 0))
            out.append(pm)
        return out

    def _load_bundled_pixmaps(self):
        self.pixmaps = []
        for i in range(1, BUNDLED_SLIDE_COUNT + 1):
            pm = QPixmap(slide_path(i))
            if pm.isNull():
                pm = QPixmap(1280, 720)
                pm.fill(QColor(0, 0, 0))
            self.pixmaps.append(pm)
        self._external_path = None
        self._dlc = False
        self._export_pdf_path = deck_file(DECK_PDF)
        self._source_for_open = deck_file(DECK_PPTX)

    def _rebuild_thumbs(self):
        self.thumbs.rebuild(self.pixmaps)
        self.thumbs.set_current(self.index)

    def _busy(self, message, fn):
        dlg = QDialog(self)
        dlg.setWindowTitle(APP)
        dlg.setWindowIcon(load_app_icon())
        dlg.setModal(True)
        dlg.setMinimumWidth(420)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(20, 18, 20, 18)
        lab = QLabel(message)
        lab.setWordWrap(True)
        lay.addWidget(lab)
        bar = QProgressBar()
        bar.setRange(0, 0)
        bar.setTextVisible(False)
        lay.addWidget(bar)
        dlg.show()
        QApplication.processEvents()

        def progress(i, n, msg):
            if n:
                bar.setRange(0, n)
                bar.setValue(i)
            if msg:
                lab.setText(msg)
            QApplication.processEvents()

        try:
            return fn(progress)
        finally:
            dlg.close()
            dlg.deleteLater()
            QApplication.processEvents()

    def load_bundled(self):
        self._load_bundled_pixmaps()
        self.index = 1
        self._rebuild_thumbs()
        if self.present_win is not None:
            self.present_win.set_pixmaps(self.pixmaps, self.index)
        self._apply_title()
        self._refresh()

    def use_bundled(self):
        deck_io.set_last_file("")
        self.load_bundled()
        self.status.showMessage("Bundled deck  \u00b7  " + COPYRIGHT)

    def load_external(self, path, remember=True, show_errors=True):
        try:
            def work(progress):
                return deck_io.load_pages(path, progress=progress)

            pages, pdf_path, source = self._busy("Loading slides\u2026", work)
            pms = self._pixmaps_from_paths(pages)
            if not pms:
                raise deck_io.DeckError("This file has no pages.")
            self.pixmaps = pms
            self._dlc = False
            self._external_path = source
            self._export_pdf_path = pdf_path or source
            self._source_for_open = source
            if remember:
                deck_io.set_last_file(source)
            self.index = 1
            self._rebuild_thumbs()
            if self.present_win is not None:
                self.present_win.set_pixmaps(self.pixmaps, self.index)
            self._apply_title()
            self._refresh()
            return True
        except deck_io.DeckError as e:
            if show_errors:
                QMessageBox.warning(self, APP, str(e))
            return False
        except Exception as e:
            if show_errors:
                QMessageBox.warning(self, APP, "Could not open this file.\n%s" % e)
            return False

    def _restore_last_file(self):
        last = deck_io.get_last_file()
        if not last:
            return
        if not os.path.isfile(last):
            deck_io.set_last_file("")
            return
        self.load_external(last, remember=True, show_errors=True)

    def open_file(self):
        start = ""
        if self._external_path and os.path.isdir(os.path.dirname(self._external_path)):
            start = self._external_path
        elif deck_io.get_last_file():
            start = deck_io.get_last_file()
        else:
            start = os.path.join(os.environ.get("USERPROFILE") or os.path.expanduser("~"), "Documents")
        path, _ = QFileDialog.getOpenFileName(self, "Open file", start, deck_io.OPEN_FILTER)
        if not path:
            return
        if self.load_external(path, remember=True, show_errors=True):
            self.show_slides()

    def reload_file(self):
        if self._dlc:
            self.load_dlc()
            self.status.showMessage("Reloaded %s  \u00b7  %s" % (DLC_LABEL, COPYRIGHT))
            return
        if self._external_path:
            if not os.path.isfile(self._external_path):
                QMessageBox.warning(
                    self, APP,
                    "The file is no longer at:\n%s\nThe bundled deck will be shown instead."
                    % self._external_path,
                )
                deck_io.set_last_file("")
                self.load_bundled()
                return
            if self.load_external(self._external_path, remember=True, show_errors=True):
                self.status.showMessage(
                    "Reloaded %s  \u00b7  %s" % (os.path.basename(self._external_path), COPYRIGHT)
                )
        else:
            self.load_bundled()
            self.status.showMessage("Reloaded bundled deck  \u00b7  " + COPYRIGHT)

    def goto_slide(self, n):
        if self._on_board():           # 2.7.0: Home / End jump to the first / last board scene
            cnt = len(self._scene_paths())
            if cnt:
                self.scene_i = 0 if int(n) <= 1 else cnt - 1
                self._show_scenes()
            return
        n = max(1, min(self.slide_count(), int(n)))
        self.index = n
        if self.stack.currentIndex() != 1:
            self.show_slides()
        else:
            self._refresh()

    def next_slide(self):
        if self._on_board():
            self.scene_step(1)         # 2.7.0: Right / Space / PageDown flip through the board scenes
            return
        if self.stack.currentIndex() != 1:
            return
        if self.index < self.slide_count():
            self.index += 1
            self._refresh()

    def prev_slide(self):
        if self._on_board():
            self.scene_step(-1)        # 2.7.0: Left / PageUp flip back through the board scenes
            return
        if self.stack.currentIndex() != 1:
            return
        if self.index > 1:
            self.index -= 1
            self._refresh()

    def _refresh(self):
        if not self.pixmaps:
            return
        self.index = max(1, min(self.slide_count(), int(self.index)))
        self.stage.set_pixmap(self.pixmaps[self.index - 1])
        self.counter.setText("%d / %d" % (self.index, self.slide_count()))
        self.thumbs.set_current(self.index)
        self.btn_prev.setEnabled(self.index > 1)
        self.btn_next.setEnabled(self.index < self.slide_count())
        self._apply_title()
        if self.stack.currentIndex() == 1:
            self.status.showMessage(
                "Slide %d of %d  \u00b7  %s  \u00b7  %s"
                % (self.index, self.slide_count(), self._source_label(), COPYRIGHT)
            )

    def start_present(self):
        if self._on_board():           # 2.7.0: F5 / View > Present on the board = board fullscreen mode
            self.fullscreen_board()
            return
        if self.present_win is not None:
            self.present_win.index = self.index
            self.present_win._apply()
            self.present_win.showFullScreen()
            self.present_win.activateWindow()
            return
        win = PresentWindow(self.pixmaps, self.index, self)
        self.present_win = win

        def done():
            self.index = win.index
            self.present_win = None
            self.show_slides()
            self._refresh()
            self.activateWindow()

        win.closed.connect(done)
        win.showFullScreen()
        win.activateWindow()

    def _export_dlc_pdf(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export PDF", os.path.join(downloads_dir(), "AOC DLC 2026.pdf"),
            "PDF (*.pdf);;All files (*.*)"
        )
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            from PIL import Image
            ims = [Image.open(dlc_slide_path(i)).convert("RGB") for i in range(1, DLC_SLIDE_COUNT + 1)]
            ims[0].save(path, "PDF", save_all=True, append_images=ims[1:], resolution=150.0,
                        title=DLC_LABEL)
        except Exception as e:
            QMessageBox.warning(self, APP, "Could not save the PDF.\n%s" % e)
            return
        self.status.showMessage("Saved " + path)
        QMessageBox.information(self, APP, "Saved:\n" + path)

    def export_pdf(self):
        if self._dlc:
            self._export_dlc_pdf()
            return
        src = self._export_pdf_path or deck_file(DECK_PDF)
        if not src or not os.path.isfile(src):
            QMessageBox.warning(self, APP, "No PDF is available to export.")
            return
        suggested_name = os.path.basename(src) if src.lower().endswith(".pdf") else (
            os.path.splitext(os.path.basename(self._external_path or DECK_PDF))[0] + ".pdf"
        )
        suggested = os.path.join(downloads_dir(), suggested_name)
        path, _ = QFileDialog.getSaveFileName(
            self, "Export PDF", suggested, "PDF (*.pdf);;All files (*.*)"
        )
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            shutil.copyfile(src, path)
        except Exception as e:
            QMessageBox.warning(self, APP, "Could not save the PDF.\n%s" % e)
            return
        self.status.showMessage("Saved " + path)
        QMessageBox.information(self, APP, "Saved:\n" + path)

    def open_original(self):
        if self._dlc:
            QMessageBox.information(
                self, APP,
                "%s is shown as protected slide images. Use Export PDF to save a copy." % DLC_LABEL)
            return
        src = self._source_for_open or deck_file(DECK_PPTX)
        if not src or not os.path.isfile(src):
            QMessageBox.warning(self, APP, "The presentation file is missing.")
            return
        # For the bundled deck, copy out of the package so the default app can open it.
        # For a file opened from the PC, open that path directly so edits go to the real file.
        if self._external_path:
            target = src
        else:
            dest = os.path.join(downloads_dir(), os.path.basename(src) or DECK_PPTX)
            try:
                if os.path.abspath(src) != os.path.abspath(dest):
                    shutil.copyfile(src, dest)
                target = dest if os.path.isfile(dest) else src
            except Exception:
                target = src
        ok = QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.abspath(target)))
        if not ok:
            QMessageBox.information(
                self, APP,
                "The presentation was saved here:\n%s\n\nOpen it with your default app." % target,
            )
        else:
            self.status.showMessage("Opened " + target)

    def about(self):
        m = QMessageBox(self)
        m.setWindowTitle("About " + APP)
        m.setIconPixmap(
            QPixmap(res_path("assets", "emblem.png")).scaled(72, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )
        m.setText("<b>%s</b> &nbsp; v%s" % (APP, APP_VERSION))
        m.setInformativeText(COPYRIGHT)
        m.exec()

    def check_updates_manual(self):
        self.status.showMessage("Checking for updates\u2026")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        QApplication.processEvents()
        st, data = check_update_sync(timeout=12)
        QApplication.restoreOverrideCursor()
        if st != "ok":
            QMessageBox.warning(self, APP, "Could not check for updates.\n%s" % data)
            self.status.showMessage(COPYRIGHT)
            return
        remote = str((data or {}).get("version") or "")
        if remote and vtuple(remote) > vtuple(APP_VERSION):
            offer_update(data)
        else:
            QMessageBox.information(self, APP, "You have the latest version (%s)." % APP_VERSION)
        self.status.showMessage(COPYRIGHT)

    # ---- 2.7.0 scene board (ported from Emblade Starheart) ---------------------------------------
    def _init_board(self):
        """Load cached published scenes (or the bundled START deck) and start background sync + owner check."""
        self._refresh_board()
        self._board_timer = QTimer(self)
        self._board_timer.setInterval(5000)
        self._board_timer.timeout.connect(self._board_tick)
        self._board_timer.start()
        self._pptx_timer = QTimer(self)               # 2.7.2: watch the linked PowerPoint file
        self._pptx_timer.setInterval(PPTX_POLL_MS)
        self._pptx_timer.timeout.connect(self._pptx_tick)
        self._pptx_timer.start()

    def _board_tick(self):
        try:
            self._refresh_board()
            self._poll_owner_ready()
        except Exception:
            pass

    def _load_draft(self):
        self.draft = board_load_draft()

    def _set_owner(self, on):
        self._owner_ok = bool(on)
        self.board_page.set_owner(on)
        if on:
            self._load_draft()
            try:
                pptx_auto_link()
            except Exception:
                pass
            self._pptx_seen = None
            self._pptx_tick()
        self._show_scenes()

    def _poll_owner_ready(self):
        """2.7.3: show the owner controls when owner.json has "owner": true (gh not required)."""
        t = self._owner_thread
        if t is not None and not t.is_alive():
            self._owner_thread = None
            res = self._owner_res
            if res is not None and res[0] != self._owner_ok:
                self._set_owner(res[0])
            self._owner_at = time.time()
        if self._owner_thread is None and time.time() - self._owner_at > (30 if not self._owner_ok else 180):
            self._owner_res = [False]

            def chk(r=self._owner_res):
                r[0] = board_owner_ready()
            self._owner_thread = threading.Thread(target=chk, daemon=True)
            self._owner_thread.start()

    def _owner_editing(self):
        return self._owner_ok and self.draft is not None

    def _published_paths(self):
        return list(self.pub_scenes) if self.pub_scenes else bundled_scene_paths()

    def _scene_paths(self):
        if self._owner_editing():
            return [p for p, _s in self.draft]
        return self._published_paths()

    def _show_scenes(self):
        paths = self._scene_paths()
        self.scene_i = max(0, min(self.scene_i, len(paths) - 1)) if paths else 0
        dirty = self._owner_editing() and (self.draft_dirty or self._draft_differs())
        if paths:
            n_all = len(paths)
            nb = [paths[(self.scene_i + 1) % n_all], paths[(self.scene_i - 1) % n_all]]
            _SCENE_KEEP.clear()
            _SCENE_KEEP.update(scene_file_key(p) for p in nb)
            scene_prefetch(nb, priority=1)
            QTimer.singleShot(60, scene_warm)
            QTimer.singleShot(250, scene_warm)
        editing = self._owner_editing()
        self.board_page.set_scenes(paths, self.scene_i, self.pub_updated if not editing else "", dirty,
                                   published=bool(self.pub_scenes))
        self._pptx_update_label()   # 2.7.2
        if self._on_board():
            self.status.showMessage("Scene %d of %d  \\u00b7  %s" % (self.scene_i + 1, len(paths), COPYRIGHT)
                                    if paths else COPYRIGHT)

    def _draft_differs(self):
        """2.7.4: lightweight check. Compares file bytes (cached hashes) instead of re-encoding every scene to
        JPEG on the GUI thread, and remembers the draft/published pair recorded at the last publish."""
        try:
            draft_paths = [p for p, _s in self.draft]
            ref = self._published_paths()
            key = (tuple(scene_file_key(p) for p in draft_paths), tuple(scene_file_key(p) for p in ref))
            if getattr(self, "_diff_key", None) == key:
                return self._diff_val
            a = board_light_sig(draft_paths)
            b = board_light_sig(ref)
            if a == b:
                val = False
            else:
                rec = board_clean_record()
                val = not (rec is not None and rec["draft"] == a and rec["pub"] == b)
            self._diff_key, self._diff_val = key, val
            return val
        except Exception:
            return True

    def _save_draft(self):
        try:
            saved = board_save_draft(self.draft)
            if saved is not None:
                self.draft = saved
        except Exception:
            pass

    def _start_draft(self):
        if self.draft is None:
            self.draft = [(p, os.path.basename(p)) for p in self._published_paths()]

    def scene_step(self, d):
        n = len(self._scene_paths())
        if n > 1:
            self.scene_i = (self.scene_i + d) % n
            self._show_scenes()

    def pick_scene(self, i):
        self.scene_i = i
        self._show_scenes()

    def _board_notify(self, text):
        m = QMessageBox(self)
        m.setWindowTitle(APP)
        m.setWindowIcon(load_app_icon())
        m.setText(text)
        m.exec()

    def _board_ask(self, text, yes, no="Cancel"):
        m = QMessageBox(self)
        m.setWindowTitle(APP)
        m.setWindowIcon(load_app_icon())
        m.setText(text)
        by = m.addButton(yes, QMessageBox.AcceptRole)
        m.addButton(no, QMessageBox.RejectRole)
        m.exec()
        return m.clickedButton() is by

    def _choose_picture(self, title):
        path, _ = QFileDialog.getOpenFileName(self, title, downloads_dir(),
                                              "Pictures (*.png *.jpg *.jpeg *.webp *.bmp *.gif);;All files (*.*)")
        if not path:
            return None
        try:
            board_check_image(path)
        except Exception as e:
            self._board_notify("That file can't be used: %s" % e)
            return None
        return path

    def add_scene(self):
        if not self._owner_ok:
            return
        self._start_draft()
        path = self._choose_picture("Add a scene: choose a picture")
        if not path:
            return
        self.draft.append((path, os.path.basename(path)))
        self.scene_i = len(self.draft) - 1
        self.draft_dirty = True
        self._save_draft()
        self._show_scenes()

    def replace_scene(self):
        if not self._owner_ok:
            return
        self._start_draft()
        if not self.draft:
            return
        path = self._choose_picture("Replace scene %d: choose a picture" % (self.scene_i + 1))
        if not path:
            return
        self._pptx_note_manual_edit(self.scene_i)
        self.draft[self.scene_i] = (path, os.path.basename(path))
        self.draft_dirty = True
        self._save_draft()
        self._show_scenes()

    def delete_scene(self):
        if not self._owner_ok:
            return
        self._start_draft()
        if not self.draft:
            return
        if not self._board_ask("Delete scene %d?\n\nNothing changes for players until you publish." % (self.scene_i + 1),
                               "Delete"):
            return
        self._pptx_note_manual_edit(self.scene_i)
        del self.draft[self.scene_i]
        self.scene_i = max(0, min(self.scene_i, len(self.draft) - 1))
        self.draft_dirty = True
        self._save_draft()
        self._show_scenes()

    def move_scene(self, d):
        if not self._owner_ok:
            return
        self._start_draft()
        j = self.scene_i + d
        if not self.draft or not (0 <= j < len(self.draft)):
            return
        self._pptx_note_manual_edit(self.scene_i, j)
        self.draft[self.scene_i], self.draft[j] = self.draft[j], self.draft[self.scene_i]
        self.scene_i = j
        self.draft_dirty = True
        self._save_draft()
        self._show_scenes()

    def publish_scenes(self):
        """Owner: publish the whole scene set after one confirm (AOC ADAUGA)."""
        if getattr(self, "_publishing", False):
            return                                   # 2.7.4: already publishing; ignore a second click
        if not self._owner_ok or not self._owner_editing():
            return
        if not self.draft:
            self._board_notify("Add at least one scene before publishing.")
            return
        n = len(self.draft)
        listing = "\n".join(["%d. %s" % (i, s) for i, (_p, s) in enumerate(self.draft, 1)][:20]
                            + (["\u2026 and %d more" % (n - 20)] if n > 20 else []))
        self._publishing = True                      # 2.7.4: guard from the click until publishing ends
        self.board_page.btn_publish.setEnabled(False)
        try:
            self._publish_scenes_inner(n, listing)
        finally:
            self._publishing = False
            self._show_scenes()

    def _publish_scenes_inner(self, n, listing):
        if not self._board_ask("%s: publish %d scene%s on the %s scene board?\n\n%s\n\n"
                               "Everyone with %s will see them after START." % (
                                   BOARD_PUBLISH_LABEL, n, "" if n == 1 else "s", APP, listing, APP),
                               BOARD_PUBLISH_LABEL):
            return
        paths = [p for p, _s in self.draft]
        prog = {"p": 0, "m": "Publishing the scenes\u2026", "done": False, "ok": False, "err": "", "v": 0}

        def work():
            try:
                # 2.7.4: the gh sign-in check (runs gh) happens in the background, not on the GUI thread
                problem = board_publish_auth_problem()      # 2.7.3: gh is checked here, not for showing the controls
                if problem:
                    prog["err"] = problem
                    return
                prog["v"] = board_publish(paths, progress=lambda p, m: prog.update(p=p, m=m))
                prog["ok"] = True
            except Exception as e:
                prog["err"] = str(e)
            prog["done"] = True

        dlg = QDialog(self)
        dlg.setWindowTitle(APP)
        dlg.setWindowIcon(load_app_icon())
        dlg.setModal(True)
        dlg.setMinimumWidth(420)
        lay = QVBoxLayout(dlg)
        lab = QLabel(prog["m"])
        lab.setWordWrap(True)
        lay.addWidget(lab)
        bar = QProgressBar()
        bar.setRange(0, 100)
        lay.addWidget(bar)
        dlg.show()
        threading.Thread(target=work, daemon=True).start()
        while not prog["done"]:
            bar.setValue(int(prog["p"]))
            lab.setText(prog["m"])
            QApplication.processEvents()
            time.sleep(0.1)
        dlg.close()
        dlg.deleteLater()
        if prog["ok"]:
            self.draft_dirty = False
            self._board_stamp = -1
            self._refresh_board()
            try:   # 2.7.4: remember that this draft is now the published board
                board_store_clean_record([p for p, _s in (self.draft or [])], self._published_paths())
            except Exception:
                pass
            self._diff_key = None
            self._board_notify("Published: board %d, %d scene%s. Everyone gets it automatically."
                               % (prog["v"], n, "" if n == 1 else "s"))
        else:
            self._board_notify("Publishing failed: %s" % prog["err"])

    def _refresh_board(self):
        """Show the cached published scenes; fetch a newer board from GitHub in the background (every 10 minutes)."""
        st = board_stamp()
        if st != self._board_stamp:
            self._board_stamp = st
            paths, ver, upd = board_cached_scenes()
            self.pub_scenes, self.pub_version, self.pub_updated = paths, ver, upd
            self._show_scenes()
        t = self._board_thread
        if t is not None and not t.is_alive():
            self._board_thread = None
        if self._board_thread is None and time.time() - self._board_at > 600:
            self._board_at = time.time()
            self._board_thread = threading.Thread(target=self._board_sync, daemon=True)
            self._board_thread.start()

    @staticmethod
    def _board_sync():
        try:
            board_sync()
        except Exception:
            pass          # offline: the cached scenes (or the bundled START deck) stay

    def fullscreen_board(self):
        """Board fullscreen mode: the board scenes fullscreen in the present window. Esc leaves."""
        paths = self._scene_paths()
        paths = [p for p in paths if p and os.path.isfile(p)]
        pix = LazyScenePixmaps(paths)               # 2.7.4: decode lazily instead of all 74 at once
        if not pix:
            return
        if self.board_present_win is not None:
            self.board_present_win.close()
        win = PresentWindow(pix, self.scene_i + 1, self)
        win.setWindowTitle(APP + " FULLSCREEN MODE")
        self.board_present_win = win

        def done():
            self.scene_i = max(0, win.index - 1)
            self.board_present_win = None
            self._show_scenes()
            self.activateWindow()

        win.closed.connect(done)
        win.showFullScreen()
        win.activateWindow()


    # ---- 2.7.2: START powered by PowerPoint (owner PC) ------------------------------------------
    def _pptx_active(self):
        return bool(self._owner_ok and pptx_linked_path())

    def _pptx_update_label(self):
        try:
            bp = self.board_page
            if not self._owner_ok:
                bp.set_pptx_status("", False)
                return
            path = pptx_linked_path()
            if not path:
                bp.set_pptx_status(self._pptx_status if self._pptx_status == "PowerPoint unlinked" else "No PowerPoint linked", False)
                return
            n = sum(1 for it in (self.draft or []) if draft_is_pptx(it))
            name = os.path.basename(path)
            if self._pptx_status.startswith("Updating") or self._pptx_status.startswith("PowerPoint update failed") \
                    or self._pptx_status.startswith("PowerPoint file missing"):
                txt = self._pptx_status
            elif pptx_paused():
                txt = "Manual edits (PowerPoint sync paused)  \u00b7  LINK PPTX to sync again"
            else:
                txt = "PowerPoint synced (%d slide%s)" % (n, "" if n == 1 else "s")
            bp.set_pptx_status("%s  \u00b7  %s" % (txt, name), True)
        except Exception:
            pass

    def _pptx_note_manual_edit(self, *idx):
        """Replace / Delete / Move on a PowerPoint slide switches the board to manual edits (sync paused)."""
        try:
            if not self._pptx_active() or not self.draft:
                return
            if any(0 <= i < len(self.draft) and draft_is_pptx(self.draft[i]) for i in idx):
                pptx_set_paused(True)
        except Exception:
            pass

    def _pptx_tick(self):
        try:
            self._pptx_collect()
            if not self._owner_ok or self._pptx_thread is not None:
                return
            path = pptx_linked_path()
            if not path or pptx_paused():
                return
            sig = pptx_signature(path)
            if sig is None:
                if self._pptx_status != "PowerPoint file missing":
                    self._pptx_status = "PowerPoint file missing"
                    self._pptx_update_label()
                return
            if self._pptx_status == "PowerPoint file missing":
                self._pptx_status = ""
            if sig != self._pptx_seen:
                self._pptx_seen = sig
                self._pptx_seen_at = time.time()
                return                                   # wait until the file stops changing
            if time.time() - self._pptx_seen_at < PPTX_DEBOUNCE_S:
                return
            try:
                if time.time() - os.path.getmtime(path) < PPTX_DEBOUNCE_S:
                    return                               # PowerPoint may still be saving
            except OSError:
                return
            if sig == self._pptx_failed_sig:
                return
            saved = pptx_saved_sig()
            has_pptx = self.draft is not None and any(draft_is_pptx(it) for it in self.draft)
            if saved == sig and has_pptx:
                return
            self._pptx_start_render(path)
        except Exception:
            pass

    def _pptx_start_render(self, path):
        if self._pptx_thread is not None:
            return
        self._pptx_status = "Updating from PowerPoint\u2026"
        self._pptx_update_label()
        res = {}
        draft_snapshot = list(self.draft or [])
        draft_snapshot_paths = [p for p, _s in draft_snapshot]
        baseline_snapshot = list(self._published_paths())

        def work():
            try:
                slides, sig = pptx_render(path)
                hashes = None
                if not any(draft_is_pptx(it) for it in draft_snapshot):
                    # 2.7.4: first sync compares pictures by JPEG hash; do that encoding here, off the GUI thread
                    hashes = {}
                    for p in list(slides) + list(draft_snapshot_paths) + list(baseline_snapshot):
                        try:
                            hashes[p] = hashlib.sha256(board_encode_jpeg(p)[0]).hexdigest()
                        except Exception:
                            pass
                res.update(ok=True, slides=slides, sig=sig, path=path, hashes=hashes)
            except Exception as e:
                res.update(ok=False, err=str(e), sig=pptx_signature(path), path=path)
        t = threading.Thread(target=work, daemon=True)
        self._pptx_result = res
        self._pptx_thread = t
        t.start()

    def _pptx_collect(self):
        t = self._pptx_thread
        if t is None or t.is_alive():
            return
        self._pptx_thread = None
        res, self._pptx_result = self._pptx_result or {}, None
        if not self._owner_ok or pptx_linked_path() != res.get("path") or pptx_paused():
            self._pptx_status = ""
            self._pptx_update_label()
            return
        if not res.get("ok"):
            self._pptx_failed_sig = res.get("sig")
            self._pptx_status = "PowerPoint update failed: %s" % (res.get("err") or "").splitlines()[0][:80]
            self._pptx_update_label()
            return
        if pptx_signature(res["path"]) != res.get("sig"):
            self._pptx_seen = None                       # changed again meanwhile: render the newer save
            return
        base = os.path.basename(res["path"])
        if self.draft is None:
            self.draft = []
        baseline = self._published_paths()
        merged = draft_merge_pptx(self.draft, res["slides"], base, baseline, res.get("hashes"))
        self.draft = merged
        self._save_draft()
        pptx_store_sig(res["sig"])
        self._pptx_failed_sig = None
        self._pptx_status = ""
        self.draft_dirty = True
        self._show_scenes()

    def link_pptx(self):
        """Owner: LINK PPTX (inside EX DEV ONLY CONTROLS). Also resumes syncing after manual edits."""
        if not self._owner_ok:
            return
        start = os.path.dirname(pptx_linked_path()) if pptx_linked_path() else downloads_dir()
        path, _ = QFileDialog.getOpenFileName(self, "Link START to a PowerPoint file", start,
                                              "PowerPoint (*.pptx *.ppt);;All files (*.*)")
        if not path:
            if pptx_linked_path() and pptx_paused():
                pptx_set_paused(False)
                self._pptx_seen = None
                self._pptx_failed_sig = None
                self._show_scenes()
            return
        if pptx_is_lock_name(path) or os.path.splitext(path)[1].lower() not in deck_io.PRES_EXTS:
            self._board_notify("Choose a PowerPoint file (.pptx or .ppt).")
            return
        pptx_set_linked(path)
        self._pptx_status = ""
        self._pptx_seen = None
        self._pptx_failed_sig = None
        self._show_scenes()
        self._pptx_tick()

    def unlink_pptx(self):
        """Owner: UNLINK PPTX. The scenes stay in the saved draft; START stops following the file."""
        if not self._owner_ok:
            return
        pptx_set_linked("")
        self._pptx_status = "PowerPoint unlinked"
        self._show_scenes()

    def closeEvent(self, ev):
        if self.present_win is not None:
            self.present_win.close()
        if self.board_present_win is not None:
            self.board_present_win.close()
        ev.accept()


def take_shots(app, win: Main, splash_pm, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    log = open(os.path.join(out_dir, "shots.log"), "w", encoding="utf-8")

    def L(*a):
        log.write(" ".join(str(x) for x in a) + "\n")
        log.flush()
        print(*a)

    def save(name, widget=None):
        target = widget or win
        path = os.path.join(out_dir, name)
        ok = target.grab().save(path)
        L("shot", name, "ok" if ok else "FAIL", path, os.path.getsize(path) if ok and os.path.isfile(path) else 0)

    win.resize(1280, 800)
    win.show()
    win.setFocus(Qt.OtherFocusReason)
    app.processEvents()
    if splash_pm is not None:
        path = os.path.join(out_dir, "screenshot_splash.png")
        splash_pm.save(path)
        L("shot", "screenshot_splash.png", "ok", path, os.path.getsize(path))
    win.show_home()
    app.processEvents()
    time.sleep(0.2)
    app.processEvents()
    save("screenshot_home.png")
    save("aoc_home_zvr.png")
    win.show_teaser()
    app.processEvents()
    time.sleep(0.2)
    app.processEvents()
    save("screenshot_teaser.png")
    save("aoc_teaser_zvr.png")
    win.show_home()
    app.processEvents()
    # Proof image: title-bar uses the live window icon (photo), home still shows the H emblem.
    def _icon_proof():
        bar_h = 36
        home_pm = win.grab()
        w, h = home_pm.width(), home_pm.height()
        canvas = QPixmap(w, h + bar_h)
        canvas.fill(QColor(32, 32, 32))
        p = QPainter(canvas)
        p.fillRect(0, 0, w, bar_h, QColor(24, 24, 24))
        ico = win.windowIcon().pixmap(24, 24)
        if ico.isNull():
            L("windowIcon pixmap is null")
        else:
            p.drawPixmap(8, (bar_h - 24) // 2, ico)
        p.setPen(QColor(244, 244, 240))
        font = QFont("DejaVu Sans", 11)
        font.setBold(True)
        p.setFont(font)
        p.drawText(40, 0, w - 48, bar_h, int(Qt.AlignVCenter | Qt.AlignLeft), APP)
        p.drawPixmap(0, bar_h, home_pm)
        p.end()
        path = os.path.join(out_dir, "screenshot_window_icon.png")
        ok = canvas.save(path)
        L("shot", "screenshot_window_icon.png", "ok" if ok else "FAIL", path, os.path.getsize(path) if ok else 0)
        icon_path = os.path.join(out_dir, "screenshot_window_icon_only.png")
        win.windowIcon().pixmap(128, 128).save(icon_path)
        L("shot", "screenshot_window_icon_only.png")
    _icon_proof()
    def _grab_about():
        about = None
        for w in app.topLevelWidgets():
            if isinstance(w, QMessageBox) and w.isVisible():
                about = w
                break
        if about is not None:
            save("screenshot_about.png", about)
            about.done(0)
        else:
            L("about dialog missing")
    QTimer.singleShot(400, _grab_about)
    win.about()  # modal; the timer runs inside exec()
    app.processEvents()
    win.goto_slide(4)
    app.processEvents()
    time.sleep(0.2)
    app.processEvents()
    save("screenshot_slide.png")
    win.start_present()
    app.processEvents()
    time.sleep(0.35)
    app.processEvents()
    if win.present_win is not None:
        save("screenshot_present.png", win.present_win)
        win.present_win.close()
        app.processEvents()
    else:
        L("present window missing")
    # one more of the title slide in the viewer
    win.goto_slide(1)
    app.processEvents()
    time.sleep(0.15)
    app.processEvents()
    save("screenshot_slide1.png")
    src_pdf = deck_file(DECK_PDF)
    dest_pdf = os.path.join(out_dir, "export_test.pdf")
    shutil.copyfile(src_pdf, dest_pdf)
    L("pdf_copy", os.path.getsize(dest_pdf), "from", os.path.getsize(src_pdf))
    L("pptx", os.path.getsize(deck_file(DECK_PPTX)))

    # Open a distinct external PDF so shots prove user-file loading.
    ext_pdf = os.path.join(out_dir, "external_test.pdf")
    deck_io.write_sample_pdf(ext_pdf)
    L("external_pdf", os.path.getsize(ext_pdf))
    ok = win.load_external(ext_pdf, remember=False, show_errors=False)
    L("load_external", ok, "pages", win.slide_count(), "name", win._source_label())
    win.show_slides()
    win.goto_slide(1)
    app.processEvents()
    time.sleep(0.2)
    app.processEvents()
    save("screenshot_open_file.png")
    if win.slide_count() >= 2:
        win.goto_slide(2)
        app.processEvents()
        time.sleep(0.15)
        app.processEvents()
        save("screenshot_open_file_page2.png")

    # Presentation-without-converter message (expected on machines with no converter).
    dummy = os.path.join(out_dir, "dummy_deck.pptx")
    import zipfile
    with zipfile.ZipFile(dummy, "w") as z:
        z.writestr("[Content_Types].xml", "<Types></Types>")

    def _grab_need_pdf():
        box = None
        for w in app.topLevelWidgets():
            if isinstance(w, QMessageBox) and w.isVisible():
                box = w
                break
        if box is not None:
            save("screenshot_open_pptx_message.png", box)
            box.done(0)
        else:
            L("pptx message missing")

    # Only grab the message if conversion is not available (typical under Wine).
    # load_external shows the warning synchronously; hook the timer first.
    QTimer.singleShot(300, _grab_need_pdf)
    win.load_external(dummy, remember=False, show_errors=True)
    app.processEvents()
    # Restore the external PDF for any later inspection.
    win.load_external(ext_pdf, remember=False, show_errors=False)
    win.show_slides()
    app.processEvents()

    L("wine", is_wine())
    L("done")
    log.close()
    QTimer.singleShot(200, app.quit)


def take_dlc_shots(app, win, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    win.resize(1280, 800)
    win.show()
    app.processEvents()
    win.show_home()
    app.processEvents()
    time.sleep(0.3)
    app.processEvents()
    win.grab().save(os.path.join(out_dir, "aoc_dlc_home.png"))
    win.show_dlc()
    win.goto_slide(4)
    app.processEvents()
    time.sleep(0.3)
    app.processEvents()
    win.grab().save(os.path.join(out_dir, "aoc_dlc_slide4.png"))
    print("DLC", win.slide_count(), win.windowTitle(), win.counter.text())
    win.start_base()
    app.processEvents()
    print("BASE", win.slide_count(), win.windowTitle())
    app.quit()


def main():
    shots = "--shots" in sys.argv
    dlcshots = "--dlcshots" in sys.argv
    skip = "--skip-update" in sys.argv
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setOrganizationName("EX Inc.")
    app.setApplicationVersion(APP_VERSION)
    app.setWindowIcon(load_app_icon())
    for f in ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf"):
        QFontDatabase.addApplicationFont(res_path("assets", "fonts", f))
    QFont.insertSubstitutions("Segoe UI", ["Segoe UI Symbol", "DejaVu Sans"])
    app.setStyleSheet(QSS)

    splash_pm = None
    if not skip:
        splash_pm = run_startup_update_check(app, force_shots=shots)

    win = Main()
    if dlcshots:
        out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "docs"
        QTimer.singleShot(100, lambda: take_dlc_shots(app, win, out))
    elif shots:
        out = "docs"
        if "--out" in sys.argv:
            i = sys.argv.index("--out")
            if i + 1 < len(sys.argv):
                out = sys.argv[i + 1]
        QTimer.singleShot(100, lambda: take_shots(app, win, splash_pm, out))
    else:
        win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
