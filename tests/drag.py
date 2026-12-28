"""A small window from which files can be dragged with the mouse, as from a file manager. For tests/test_linux.py:  drag.py <file> ..."""
import sys

from PySide6.QtCore import QMimeData, Qt, QUrl
from PySide6.QtGui import QDrag
from PySide6.QtWidgets import QApplication, QLabel


class From(QLabel):
    def mousePressEvent(self, e):
        e.accept()

    def mouseMoveEvent(self, e):
        m = QMimeData()
        m.setUrls([QUrl.fromLocalFile(p) for p in sys.argv[1:]])
        d = QDrag(self)
        d.setMimeData(m)
        d.exec(Qt.CopyAction | Qt.MoveAction, Qt.CopyAction)


app = QApplication(sys.argv[:1])
w = From("DRAG FROM HERE")
w.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
w.setGeometry(0, 0, 150, 150)
w.show()
app.exec()
