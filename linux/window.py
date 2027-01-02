"""The window of SRAKA for Linux. It looks and works like the one for Windows (window/), and uses the same converter.

    window.py [drawings and folders ...]
"""
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QRect, QRectF, QSize, QStandardPaths, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QFontDatabase, QFontMetrics, QIcon, QKeySequence, QPainter, QPainterPath, QPen, QPixmap, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QProgressBar, QPushButton, QRadioButton,
                               QStackedLayout, QStyle, QStyledItemDelegate, QTableView, QToolTip, QVBoxLayout, QWidget)

HERE = Path(__file__).resolve().parent
ENGINE = next(p for p in (HERE / "convert.py", HERE.parent / "engine" / "convert.py") if p.exists())
FONTS = next((p for p in (HERE / "fonts", HERE.parent / "window" / "fonts") if p.exists()), HERE)
MEMORY = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config", "sraka", "destination.txt")
REAL_SIZE = MEMORY.with_name("1-1.txt")   # separate, same or none
CHOICES = ("separate", "Separate file"), ("same", "Same file, beside the sheet"), ("none", "None")

INK, SOFT, GOLD = "#14161A", "#4A525C", "#F2A900"
WAITING, WORKING, GOOD, LOOK, BAD = range(5)
LABELS = "Waiting", "Converting…", "Converted", "Converted, please check", "Failed"
# color of the words, fill and rim of the dot, color of the sign, and the sign itself
LOOKS = ((SOFT, "#FFFFFF", "#8A939E", "#59616B", [[(10, 6), (10, 10), (12.5, 12)]]),
         (INK, GOLD, GOLD, INK, [[(6, 10), (14, 10)], [(11, 7), (14, 10), (11, 13)]]),
         ("#1C6B3A", "#1C6B3A", "#1C6B3A", "#FFFFFF", [[(6, 10.5), (8.8, 13.3), (14, 7.5)]]),
         ("#7A4B00", "#FFD67A", "#7A4B00", "#5A3700", [[(10, 5.5), (10, 10.5)], [(10, 14), (10, 14.1)]]),
         ("#A3231B", "#A3231B", "#A3231B", "#FFFFFF", [[(7, 7), (13, 13)], [(13, 7), (7, 13)]]))
WHY = {"missing": "The drawing is no longer there", "read": "The drawing cannot be read", "not_dwg": "This is not a DWG drawing", "no_cadcraft": "CADCraft is missing; install SRAKA again",
       "open": "CADCraft cannot open it", "empty": "The drawing is empty", "folder": "The destination folder cannot be created", "locked": "The DXF cannot be replaced",
       "write": "Cannot write to the destination folder"}

STYLE = """
QWidget { color: #14161A; }
#page { background: #E9ECEF; }
#top { background: #14161A; }
#top QLabel { color: #FFFFFF; }
#top #tagline { color: #B9C0C9; font-size: 16px; }
QPushButton { background: #F7F8F9; border: 1px solid #A9B1BB; border-radius: 6px; padding: 0 16px; min-height: 42px; font-weight: 600; }
QPushButton:hover { background: #FFFFFF; }
QPushButton:pressed { background: #DDE1E6; }
QPushButton:focus { border: 2px solid #14161A; padding: 0 15px; min-height: 40px; }
QPushButton:disabled { color: #8A929C; border-color: #C9CFD6; }
#clear { background: transparent; border-color: transparent; }
#clear:hover { background: #FFFFFF; }
#clear:focus { border-color: #14161A; }
#go, #open { background: #F2A900; border: 2px solid #F2A900; padding: 0 34px; min-height: 50px; font-size: 20px; font-weight: 700; }
#go:hover, #open:hover { background: #FFC02E; border-color: #FFC02E; }
#go:pressed, #open:pressed { background: #D99700; border-color: #D99700; }
#go:focus, #open:focus { border-color: #14161A; }
#go:disabled { background: #CDD2D8; border-color: #CDD2D8; color: #59616B; }
#stop { border: 2px solid #14161A; padding: 0 34px; min-height: 50px; font-size: 20px; font-weight: 700; }
#frame { background: #FFFFFF; border: 2px solid #C3CAD2; border-radius: 8px; }
#frame[state="empty"] { border: 2px dashed #7D8792; }
#frame[state="over"] { background: #FFF3D1; border: 2px dashed #14161A; }
QLineEdit { background: #FFFFFF; border: 1px solid #8A939E; border-radius: 6px; padding: 0 10px; min-height: 42px; selection-background-color: #F2A900; selection-color: #14161A; }
QLineEdit:focus { border: 2px solid #14161A; padding: 0 9px; min-height: 40px; }
QLineEdit[wrong="true"] { border: 2px solid #A3231B; padding: 0 9px; min-height: 40px; }
QRadioButton { spacing: 8px; min-height: 26px; }
QRadioButton:disabled { color: #59616B; }
QRadioButton::indicator { width: 18px; height: 18px; border: 1px solid #8A939E; border-radius: 10px; background: #FFFFFF; }
QRadioButton::indicator:checked { border: 6px solid #14161A; width: 8px; height: 8px; }
QRadioButton::indicator:checked:disabled { border-color: #59616B; }
QRadioButton::indicator:focus { border-color: #F2A900; }
QTableView { background: transparent; border: none; outline: none; }
QHeaderView { background: transparent; border: none; }
QHeaderView::section { background: transparent; border: none; border-bottom: 1px solid #D3D8DE; padding: 9px 12px; color: #4A525C; font-size: 15px; font-weight: 600; }
QProgressBar { background: #C9CFD6; border: none; border-radius: 5px; max-height: 10px; min-height: 10px; }
QProgressBar::chunk { background: #14161A; border-radius: 5px; }
QToolTip { background: #FFFFFF; color: #14161A; border: 1px solid #A9B1BB; padding: 4px; font-size: 14px; }
QScrollBar:vertical { background: transparent; width: 12px; margin: 2px; }
QScrollBar::handle:vertical { background: #B4BBC4; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
"""


def number(n, one, more):
    return f"{n} {one if n == 1 else more}"


def natural(name):
    """1, 2, 10 and not 1, 10, 2."""
    return [(0, int(x), "") if x.isdigit() else (1, 0, x.lower()) for x in re.split(r"(\d+)", name) if x]


def is_drawing(path):
    return path.lower().endswith(".dwg")


def drawings_in(folder):
    """The drawings in a folder and in all folders below it. What cannot be opened is left out."""
    for at, below, files in os.walk(folder):
        below.sort(key=natural)
        for f in sorted(filter(is_drawing, files), key=natural):
            yield os.path.join(at, f)


def path_of(url):
    """The file behind something that was dropped. The file manager gives a Windows server as smb://server/share/..., and GNOME keeps it in a folder of its own."""
    if url.isLocalFile():
        return url.toLocalFile()
    share, _, rest = url.path().strip("/").partition("/")
    if url.scheme() != "smb" or not share:
        return None
    root = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}", "gvfs")
    try:
        for m in root.iterdir():
            has = dict(x.partition("=")[::2] for x in m.name.partition(":")[2].lower().split(","))
            if m.name.startswith("smb-share:") and has.get("server") == url.host().lower() and has.get("share") == share.lower():
                return str(m / rest)
    except OSError:
        pass
    return None


class Drawing:
    """One drawing on the list, and in words what became of it."""

    def __init__(self, path):
        self.path, self.name = path, os.path.basename(path)
        self.folder = os.sep.join(Path(path).parent.parts[-2:]).replace("//", "/")   # the last two are enough to know it; the whole path is in the tooltip
        self.set(WAITING)

    def set(self, state, more="", tip=""):
        self.state, self.more, self.tip = state, more, tip

    def said(self, r):
        """What the converter said (the JSON of engine/convert.py)."""
        if not r["ok"]:
            return self.set(BAD, WHY.get(r["why"], "The converter stopped with an error"), r["text"])
        short, lost, unread, homeless, made = r["short"], r["lost"], r["unread"], r["homeless"], r["made"]
        tip = ["Made: " + ", ".join(r["files"])]
        if short:
            tip.append("Too short in the 1:1 file (do not measure or cut by it): " + ", ".join(short))
        if lost:
            tip.append("Missing: " + ", ".join(f"{n} × {k}" for k, n in lost.items()))
        if unread:
            tip.append(f"Objects that CADCraft could not read: {unread}")
        if homeless:
            tip.append(f"Views that are on no sheet: {homeless}")
        more = ("A view with a piece left out is too short" if len(short) == 1 else "Views with a piece left out are too short" if short
                else "Some objects are missing" if lost or unread or homeless
                else f"{number(len(r['files']), 'file', 'files')}: sheet and {made[1]} 1:1" if len(made) > 1 else "1 file: model 1:1" if made == ["model"] else "1 file: sheet")
        self.set(LOOK if short or lost or unread or homeless else GOOD, more, "\n".join(tip))


class Model(QAbstractTableModel):
    HEADS = "Drawing", "Folder", "Status", ""

    def __init__(self):
        super().__init__()
        self.all, self.by_path = [], {}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.all)

    def columnCount(self, parent=QModelIndex()):
        return 4

    def headerData(self, i, way, role=Qt.DisplayRole):
        if way == Qt.Horizontal and role == Qt.DisplayRole:
            return self.HEADS[i]
        if way == Qt.Horizontal and role == Qt.TextAlignmentRole:
            return int(Qt.AlignLeft | Qt.AlignVCenter)

    def data(self, at, role=Qt.DisplayRole):
        d, c = self.all[at.row()], at.column()
        if role == Qt.DisplayRole or role == Qt.AccessibleTextRole:
            return (d.name, d.folder, LABELS[d.state] + (", " + d.more if d.more else ""), "Remove " + d.name if role == Qt.AccessibleTextRole else "")[c]
        if role == Qt.ToolTipRole:
            return (d.path, d.path, d.tip or None, "Remove from the list" if d.state != WORKING else None)[c]

    def put(self, paths):
        """A finished drawing that comes again waits again."""
        new = []
        for p in paths:
            d = self.by_path.get(p)
            if d is None:
                d = self.by_path[p] = Drawing(p)
                new.append(d)
            elif d.state >= GOOD:
                d.set(WAITING)
                self.changed(d)
        if new:
            self.beginInsertRows(QModelIndex(), len(self.all), len(self.all) + len(new) - 1)
            self.all += new
            self.endInsertRows()

    def remove(self, d):
        if d.state != WORKING and self.by_path.get(d.path) is d:
            i = self.all.index(d)
            self.beginRemoveRows(QModelIndex(), i, i)
            del self.all[i], self.by_path[d.path]
            self.endRemoveRows()

    def clear(self):
        self.beginResetModel()
        self.all, self.by_path = [], {}
        self.endResetModel()

    def changed(self, d):
        i = self.all.index(d)
        self.dataChanged.emit(self.index(i, 0), self.index(i, 3))

    def count(self, state):
        return sum(d.state == state for d in self.all)


class Row(QStyledItemDelegate):
    """Draws a row; the text of the status is under its label."""
    mouse = QModelIndex()

    def sizeHint(self, option, at):
        return QSize(0, 53)

    def paint(self, p, option, at):
        d, c, r = at.model().all[at.row()], at.column(), option.rect
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        selected = option.state & QStyle.State_Selected
        if d.state == WORKING or selected:
            p.fillRect(r, QColor("#FFF3D1" if d.state == WORKING else "#EEF1F4"))
        p.setPen(QColor("#E6E9ED"))
        p.drawLine(r.left(), r.bottom(), r.right(), r.bottom())
        words = r.adjusted(12, 0, -8, 0)
        if c < 2:
            f = QFont(option.font)
            f.setWeight(QFont.DemiBold if c == 0 else QFont.Medium)
            self.text(p, words, d.name if c == 0 else d.folder, f, INK if c == 0 else SOFT, Qt.ElideRight if c == 0 else Qt.ElideMiddle)
        elif c == 2:
            ink, fill, rim, pen, sign = LOOKS[d.state]
            p.translate(words.left(), r.center().y() - 9.5)
            p.setPen(QPen(QColor(rim), 1.5)), p.setBrush(QColor(fill))
            p.drawEllipse(QRectF(0.75, 0.75, 18.5, 18.5))
            p.setPen(QPen(QColor(pen), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)), p.setBrush(Qt.NoBrush)
            for line in sign:
                path = QPainterPath()
                path.moveTo(*line[0])
                for q in line[1:]:
                    path.lineTo(*q)
                p.drawPath(path)
            p.resetTransform()
            p.setClipRect(r)
            words.setLeft(words.left() + 29)
            f = QFont(option.font)
            f.setWeight(QFont.DemiBold)
            if d.more:
                small = QFont(option.font)
                small.setPixelSize(15)
                self.text(p, QRect(words.left(), r.center().y() - 21, words.width(), 22), LABELS[d.state], f, ink)
                self.text(p, QRect(words.left(), r.center().y() + 1, words.width(), 19), d.more, small, SOFT)
            else:
                self.text(p, words, LABELS[d.state], f, ink)
        elif d.state != WORKING:
            m = r.center()
            if self.mouse == at:
                p.setPen(Qt.NoPen), p.setBrush(QColor("#DDE1E6"))
                p.drawRoundedRect(QRectF(m.x() - 19, m.y() - 19, 40, 40), 6, 6)
            p.setPen(QPen(QColor(SOFT), 1.8, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(m.x() - 4, m.y() - 4, m.x() + 6, m.y() + 6), p.drawLine(m.x() + 6, m.y() - 4, m.x() - 4, m.y() + 6)
        p.restore()

    @staticmethod
    def text(p, r, words, font, color, cut=Qt.ElideRight):
        p.setFont(font), p.setPen(QColor(color))
        p.drawText(r, Qt.AlignVCenter | Qt.AlignLeft, QFontMetrics(font).elidedText(words, cut, r.width()))


class List(QTableView):
    removed = Signal(list)

    def __init__(self, model):
        super().__init__()
        self.setModel(model)
        self.row = Row(self)
        self.setItemDelegate(self.row)
        self.setAccessibleName("Drawings")
        self.setShowGrid(False), self.setMouseTracking(True), self.setTabKeyNavigation(False)
        self.setSelectionBehavior(QAbstractItemView.SelectRows), self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers), self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.verticalHeader().hide(), self.verticalHeader().setSectionResizeMode(QHeaderView.Fixed), self.verticalHeader().setDefaultSectionSize(53)
        h = self.horizontalHeader()
        h.setSectionsClickable(False), h.setHighlightSections(False), h.setSectionResizeMode(QHeaderView.Fixed), h.setMinimumSectionSize(40)
        self.viewport().setAutoFillBackground(False)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        w = self.viewport().width() - 48
        a, b = w * 36 // 97, w * 25 // 97
        for i, x in enumerate((a, b, w - a - b, 48)):
            self.setColumnWidth(i, x)

    def over(self, at):
        old, self.row.mouse = self.row.mouse, at
        self.viewport().setCursor(Qt.PointingHandCursor if at.isValid() else Qt.ArrowCursor)
        for i in (old, at):
            if i.isValid():
                self.viewport().update(self.visualRect(i))

    def mouseMoveEvent(self, e):
        at = self.indexAt(e.position().toPoint())
        self.over(at if at.column() == 3 and self.model().all[at.row()].state != WORKING else QModelIndex())
        super().mouseMoveEvent(e)

    def leaveEvent(self, e):
        self.over(QModelIndex())
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        at = self.indexAt(e.position().toPoint())
        if e.button() == Qt.LeftButton and at.column() == 3:
            self.row.mouse = QModelIndex()
            self.removed.emit([self.model().all[at.row()]])
        else:
            super().mousePressEvent(e)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Delete:
            self.removed.emit([self.model().all[i.row()] for i in self.selectionModel().selectedRows()])
        else:
            super().keyPressEvent(e)


class Window(QWidget):
    found = Signal(object, list)        # which search, and some drawings of it
    looked = Signal(object, int, bool)  # a search is over: which one, how much was no drawing, whether there was a folder
    ended = Signal(object, object)      # the drawing, and what the converter said, or None when it was stopped

    def __init__(self):
        super().__init__()
        self.setObjectName("page"), self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle("SRAKA"), self.setAcceptDrops(True), self.resize(940, 640), self.setMinimumSize(700, 480)
        self.model = Model()
        self.search, self.searches, self.any_found = object(), 0, False   # a new object for `search` ends the searches before
        self.job, self.stopping, self.busy, self.done, self.note, self.over = None, False, False, 0, None, False
        self.build()
        self.found.connect(self.on_found), self.looked.connect(self.on_looked), self.ended.connect(self.on_ended)
        self.refresh()

    # ---- what is in the window

    def button(self, words, name, do, icon=None):
        b = QPushButton(words, objectName=name)
        b.setCursor(Qt.PointingHandCursor), b.setFocusPolicy(Qt.TabFocus), b.clicked.connect(lambda: do())
        if icon:
            b.setIcon(drawn(icon, 20)), b.setIconSize(QSize(20, 20))
        return b

    def build(self):
        icon, title, tagline = QLabel(), QLabel("SRAKA"), QLabel("DWG to plain DXF", objectName="tagline")
        picture = QPixmap(str(HERE / "sraka.png"))
        if not picture.isNull():
            icon.setPixmap(picture.scaled(QSize(36, 36) * self.devicePixelRatio(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
            icon.setFixedSize(36, 36), icon.setScaledContents(True)
        title.setStyleSheet("font-size: 20px; font-weight: 700;")
        top = QWidget(objectName="top")
        top.setAttribute(Qt.WA_StyledBackground), top.setFixedHeight(46)
        t = QHBoxLayout(top)
        t.setContentsMargins(12, 0, 12, 0), t.setSpacing(12)
        t.addWidget(icon), t.addWidget(title), t.addWidget(tagline), t.addStretch()

        self.add_files = self.button(" Add drawings…", "addFiles", self.on_add_files, "file")
        self.add_folder = self.button(" Add folder…", "addFolder", self.on_add_folder, "folder")
        self.clear = self.button("Clear list", "clear", self.on_clear)
        tools = QHBoxLayout()
        tools.setSpacing(8)
        tools.addWidget(self.add_files), tools.addWidget(self.add_folder), tools.addStretch(), tools.addWidget(self.clear)

        self.list = List(self.model)
        self.list.removed.connect(self.on_remove)
        empty, e = QWidget(), QVBoxLayout()
        empty.setLayout(e)
        sheet, head, line = QLabel(), QLabel("Drop DWG drawings here"), QLabel("From Inventor or any other program, or a whole folder at once. Your drawings are only read, never changed.")
        sheet.setPixmap(drawn("drop", 72).pixmap(QSize(72, 72), self.devicePixelRatio()))
        head.setStyleSheet("font-size: 25px; font-weight: 700;"), line.setStyleSheet(f"color: {SOFT};"), line.setWordWrap(True)
        e.setSpacing(8), e.setContentsMargins(24, 24, 24, 24), e.addStretch()
        for x in (sheet, head, line):
            x.setAlignment(Qt.AlignCenter), e.addWidget(x)
        e.addStretch()
        self.frame = QFrame(objectName="frame")
        self.pages = QStackedLayout(self.frame)
        self.pages.setContentsMargins(3, 3, 3, 3)
        self.pages.addWidget(empty), self.pages.addWidget(self.list)

        label = QLabel("Destination folder")
        label.setStyleSheet("font-weight: 600;")
        self.target = QLineEdit(remembered(), objectName="target")
        self.target.setAcceptDrops(False)   # files that are dropped on it are for the list
        self.target.textEdited.connect(lambda: look(self.target, "wrong", False))
        label.setBuddy(self.target)
        self.choose = self.button("Browse…", "choose", self.on_choose)
        where = QHBoxLayout()
        where.setSpacing(10)
        where.addWidget(label), where.addWidget(self.target, 1), where.addWidget(self.choose)

        real = QLabel("Views or model 1:1")
        real.setStyleSheet("font-weight: 600;")
        self.real_size, now = {}, remembered_real_size()
        group, how = QButtonGroup(self), QHBoxLayout()
        how.setSpacing(22), how.addWidget(real)
        for key, words in CHOICES:
            b = self.real_size[key] = QRadioButton(words, objectName="realSize-" + key)
            b.setFocusPolicy(Qt.TabFocus), b.setCursor(Qt.PointingHandCursor), b.setChecked(key == now), b.setAccessibleDescription(real.text())
            group.addButton(b), how.addWidget(b)
            b.toggled.connect(lambda on: on and self.remember())
        how.addStretch()

        self.status = QLabel(objectName="status")
        self.status.setStyleSheet("font-weight: 600;"), self.status.setWordWrap(True)
        self.bar = QProgressBar(textVisible=False, maximum=1000)
        said = QVBoxLayout()
        said.setSpacing(7)
        said.addStretch(), said.addWidget(self.status), said.addWidget(self.bar), said.addStretch()
        self.go = self.button("Convert", "go", self.on_go)
        self.stop = self.button("Stop", "stop", self.on_stop)
        self.open = self.button("Open destination folder", "open", self.on_open)
        below = QHBoxLayout()
        below.setSpacing(20)
        below.addLayout(said, 1), below.addWidget(self.go), below.addWidget(self.stop), below.addWidget(self.open)

        inside = QVBoxLayout()
        inside.setContentsMargins(16, 14, 16, 16), inside.setSpacing(14)
        inside.addLayout(tools), inside.addWidget(self.frame, 1), inside.addLayout(where), inside.addLayout(how), inside.addLayout(below)
        all_ = QVBoxLayout(self)
        all_.setContentsMargins(0, 0, 0, 0), all_.setSpacing(0)
        all_.addWidget(top), all_.addLayout(inside, 1)
        self.setFocusPolicy(Qt.ClickFocus), self.setFocus()

    def say(self, what=None):
        self.note = what
        self.refresh()

    def refresh(self):
        m = self.model
        waiting, check, bad, some = m.count(WAITING), m.count(LOOK), m.count(BAD), bool(m.all)
        self.pages.setCurrentIndex(some)
        look(self.frame, "state", "over" if self.over else "list" if some else "empty")
        self.clear.setVisible(some and not self.busy)
        self.target.setReadOnly(self.busy), self.choose.setEnabled(not self.busy)
        for b in self.real_size.values():
            b.setEnabled(not self.busy)
        self.stop.setVisible(self.busy), self.bar.setVisible(self.busy)
        self.open.setVisible(not self.busy and some and not waiting)
        self.go.setVisible(not self.busy and not (some and not waiting)), self.go.setEnabled(waiting > 0)
        every = self.done + waiting + 1
        self.bar.setValue(int(1000 * (self.done + 0.5) / every))
        self.status.setText(f"Converting {self.done + 1} of {every}" if self.busy else self.note if self.note
                            else ("Looking for drawings…" if self.searches else "No drawings on the list yet") if not some
                            else number(len(m.all), "drawing", "drawings") + " on the list" + (f"  ·  waiting: {waiting}" if waiting < len(m.all) else "") + ("  ·  still looking…" if self.searches else "") if waiting
                            else f"Converted: {m.count(GOOD) + check}" + (f"  ·  to check: {check}" if check else "") + (f"  ·  failed: {bad}" if bad else ""))

    # ---- onto the list

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.setDropAction(Qt.CopyAction), e.accept()
            self.over = True
            self.refresh()

    def dragMoveEvent(self, e):
        e.setDropAction(Qt.CopyAction), e.accept()

    def dragLeaveEvent(self, e):
        self.over = False
        self.refresh()

    def dropEvent(self, e):
        self.over = False
        e.setDropAction(Qt.CopyAction), e.accept()
        self.add([path_of(u) for u in e.mimeData().urls()])

    def on_add_files(self):
        names, _ = QFileDialog.getOpenFileNames(self, "Add drawings", "", "DWG drawings (*.dwg *.DWG *.Dwg)")
        if names:
            self.add(names)

    def on_add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Add all drawings from a folder")
        if folder:
            self.add([folder])

    def add(self, paths):
        """Puts drawings, and all drawings of folders, onto the list. Folders are searched aside, so that the window stays awake."""
        self.searches += 1
        self.any_found = False
        self.say()
        which = self.search

        def go():
            other, folders, some = 0, False, []
            for p in paths:
                p = p and os.path.abspath(p)
                if p and is_drawing(p) and os.path.isfile(p):
                    some.append(p)
                elif p and os.path.isdir(p):
                    folders = True
                    for f in drawings_in(p):
                        some.append(f)
                        if len(some) >= 100:
                            self.found.emit(which, some)
                            some = []
                        if which is not self.search:
                            break
                else:
                    other += 1
            self.found.emit(which, some)
            self.looked.emit(which, other, folders)
        threading.Thread(target=go, daemon=True).start()

    def on_found(self, which, paths):
        if which is self.search and paths:
            self.any_found = True
            self.model.put(paths)
            self.refresh()

    def on_looked(self, which, other, folders):
        self.searches -= 1
        if which is self.search:
            self.say(f"Only DWG drawings go on the list. Left out: {other}" if other else "There are no DWG drawings in this folder." if folders and not self.any_found else None)
        else:
            self.refresh()

    def on_remove(self, some):
        for d in some:
            self.model.remove(d)
        self.say()

    def on_clear(self):
        self.search = object()
        self.model.clear()
        self.say()

    # ---- the folder for the results

    def folder(self):
        """The folder that is written in the box, or None, and then it is said what is wrong."""
        s = os.path.expanduser(self.target.text().strip())
        if os.path.isabs(s):
            return os.path.normpath(s)
        look(self.target, "wrong", True)
        self.target.setFocus()
        self.say("Enter the full path of the destination folder, for example /home/me/DXF, or browse for it.")

    def on_choose(self):
        s = QFileDialog.getExistingDirectory(self, "Where should the DXF files go?", self.target.text().strip())
        if s:
            self.target.setText(s)
            look(self.target, "wrong", False)
            self.remember()
            self.say()

    def on_open(self):
        s = self.folder()
        if s and not os.path.isdir(s):
            self.say("This folder does not exist yet: " + s)
        elif s:
            QDesktopServices.openUrl(QUrl.fromLocalFile(s))

    def chosen(self):
        return next(k for k, b in self.real_size.items() if b.isChecked())

    def remember(self):
        try:
            MEMORY.parent.mkdir(parents=True, exist_ok=True)
            MEMORY.write_text(self.target.text().strip(), "utf-8")
            REAL_SIZE.write_text(self.chosen(), "utf-8")
        except OSError:
            pass

    # ---- converting

    def on_go(self):
        folder = self.folder()
        if folder is None or self.busy:
            return
        self.remember()
        self.busy, self.stopping, self.done, self.note, self.to = True, False, 0, None, folder
        self.how = self.chosen()
        self.next()

    def next(self):
        d = None if self.stopping else next((d for d in self.model.all if d.state == WAITING), None)
        if d is None:
            self.busy = False
            self.refresh()
            return
        d.set(WORKING)
        self.model.changed(d)
        self.list.scrollTo(self.model.index(self.model.all.index(d), 0))
        self.refresh()
        self.thread_ = threading.Thread(target=self.convert, args=(d,), daemon=True)
        self.thread_.start()

    def convert(self, d):
        """Runs the converter in a process group of its own: it can be stopped at any moment together with CADCraft, and a bad drawing cannot take the window with it."""
        r = None
        try:
            with tempfile.TemporaryDirectory(prefix="sraka-", ignore_cleanup_errors=True) as t:
                p = subprocess.Popen([sys.executable, "-I", "-B", "-X", "utf8", str(ENGINE), "--json", "--real-size", self.how, "--to", self.to, d.path], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     start_new_session=True, env={**os.environ, "TMPDIR": t})
                self.job = p
                if self.stopping:
                    self.kill()
                out, err = p.communicate()
                self.job = None
                if out.startswith(b"{"):
                    r = json.loads(out)
                elif not self.stopping:
                    r = {"ok": False, "why": "other", "text": (err.decode("utf-8", "replace").strip().splitlines() or [f"Exit code {p.returncode}"])[-1]}
        except OSError as e:
            r = {"ok": False, "why": "other", "text": str(e)}
        self.ended.emit(d, r)

    def on_ended(self, d, r):
        if r is None:
            d.set(WAITING)   # stopped: it waits again
        else:
            d.said(r)
            self.done += 1
        self.model.changed(d)
        self.next()

    def kill(self):
        p = self.job
        if p is not None and p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    def on_stop(self):
        self.stopping = True
        self.kill()

    def closeEvent(self, e):
        self.search, self.stopping = object(), True
        self.kill()
        if self.busy:
            self.thread_.join(3)   # it takes its temporary files away
        self.remember()
        super().closeEvent(e)


def look(widget, name, value):
    """A property that the style sheet asks for."""
    if widget.property(name) != value:
        widget.setProperty(name, value)
        widget.style().unpolish(widget), widget.style().polish(widget)


def remembered():
    try:
        s = MEMORY.read_text("utf-8").strip()
        if s:
            return s
    except OSError:
        pass
    return os.path.join(QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation) or str(Path.home()), "SRAKA")


def remembered_real_size():
    try:
        s = REAL_SIZE.read_text("utf-8").strip()
        if s in dict(CHOICES):
            return s
    except OSError:
        pass
    return "none" if REAL_SIZE.with_name("no-1-1").exists() else "separate"   # the file of 0.2.2


def drawn(what, size):
    """The small pictures, drawn so that they are sharp on every screen."""
    lines = {"file": [[(5, 2), (11.5, 2), (15.5, 6), (15.5, 17), (5, 17), (5, 2)], [(10.25, 8), (10.25, 14)], [(7.25, 11), (13.25, 11)]],
             "folder": [[(1.5, 16.5), (1.5, 3.5), (7.5, 3.5), (9.5, 6), (18.5, 6), (18.5, 16.5), (1.5, 16.5)]],
             "drop": [[(16, 6), (43, 6), (56, 19), (56, 66), (16, 66), (16, 6)], [(43, 6), (43, 19), (56, 19)]]}[what]
    icon = QIcon()
    for k in (1, 2, 3):
        x = QPixmap(size * k, size * k)
        x.fill(Qt.transparent)
        p = QPainter(x)
        p.setRenderHint(QPainter.Antialiasing), p.scale(k, k)

        def draw(color, width, some):
            p.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            for line in some:
                path = QPainterPath()
                path.moveTo(*line[0])
                for q in line[1:]:
                    path.lineTo(*q)
                p.drawPath(path)
        draw(INK, 2.5 if what == "drop" else 1.5, lines)
        if what == "drop":
            draw(GOLD, 5, [[(36, 28), (36, 50)], [(27, 42), (36, 51), (45, 42)]])
        p.end()
        x.setDevicePixelRatio(k)
        icon.addPixmap(x)
    return icon


def dress(app):
    """The font, the colors and the name."""
    app.setApplicationName("SRAKA"), app.setDesktopFileName("sraka"), app.setStyle("Fusion")
    for f in sorted(FONTS.glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(f))
    font = QFont("Barlow Semi Condensed", weight=QFont.Medium)
    font.setPixelSize(17)
    app.setFont(font), QToolTip.setFont(font)
    p = app.palette()   # also on a desktop with dark colors the window stays as it is drawn
    for role, color in ((p.ColorRole.Window, "#E9ECEF"), (p.ColorRole.Base, "#FFFFFF"), (p.ColorRole.Text, INK), (p.ColorRole.WindowText, INK), (p.ColorRole.ButtonText, INK), (p.ColorRole.Button, "#F7F8F9"),
                        (p.ColorRole.AlternateBase, "#F7F8F9"), (p.ColorRole.ToolTipBase, "#FFFFFF"), (p.ColorRole.ToolTipText, INK), (p.ColorRole.Highlight, GOLD), (p.ColorRole.HighlightedText, INK)):
        p.setColor(role, QColor(color))
    app.setPalette(p), app.setStyleSheet(STYLE)
    app.setWindowIcon(QIcon(str(HERE / "sraka.png")))


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QApplication(sys.argv[:1])
    dress(app)
    w = Window()
    for keys in (QKeySequence.Quit, QKeySequence.Close):
        QShortcut(QKeySequence(keys), w, w.close)
    w.show()
    if sys.argv[1:]:
        w.add(sys.argv[1:])
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
