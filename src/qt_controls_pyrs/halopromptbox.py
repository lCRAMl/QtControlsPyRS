# halopromptbox.py
#
# Prompt-Eingabe im Stil der Halo-Widgets: ein feiner Rahmen, innen der
# Fensterhintergrund, weiß unter der Maus und während man tippt. Oben und
# unten im Feld liegt je eine dünne Leiste mit einem Pfeil in der Mitte. Ein
# Klick auf eine der beiden fährt das Feld aus und legt es über das, was
# darunter liegt — nach unten bis zu einem Widget (set_expand_stop) oder über
# ein ganzes Fenster (set_expand_over). Die Pfeile drehen sich dabei um, und
# die Schrift wächst mit. Ausgefahren öffnet Strg+F eine Suchleiste.
#
# Wie die StatusBar hängt das Feld nicht im Layout, sondern schwebt über einem
# Platzhalter (`slot`). Nur so kann es beim Ausfahren über seine Nachbarn
# wachsen, ohne die Aufteilung darunter zu verschieben.

from __future__ import annotations

from PyQt6.QtCore import (
    QAbstractAnimation, QEasingCurve, QEvent, QPoint, QPointF, QPropertyAnimation,
    QRect, QRectF, Qt, QTimer, pyqtProperty, pyqtSignal as Signal
)
from PyQt6.QtGui import (
    QColor, QFont, QFontInfo, QPainter, QPalette, QPen, QPolygonF, QTextCursor
)
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QTextEdit, QWidget
)

from .buttons.hoverbuttons import _crisp, _faded, _glow, _outline
from .halolineedit import HaloLineEdit
from .haloscrollbar import HaloScrollBar


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


class ExpandBar(QPushButton):
    """Die dünne Leiste mit dem Pfeil, oben und unten im Feld.

    Ein ganz normaler Knopf, nur anders gezeichnet: eine feine Linie über die
    ganze Breite, in der Mitte ein Pfeil. Die ganze Leiste ist die
    Klickfläche, und unter der Maus wird sie hell.

    `base_angle` sagt, wohin der Pfeil in Ruhe zeigt: 0 nach oben (Leiste
    oben im Feld), 180 nach unten (Leiste unten). Beim Umschalten dreht er
    sich um 180 Grad, zeigt also zur jeweils anderen Seite.
    """

    HEIGHT = 16      # Höhe der Klickfläche
    ARROW  = 4.5     # halbe Breite des Pfeils
    GAP    = 8.0     # Lücke in der Linie links und rechts vom Pfeil
    WIDTH  = 1.2     # Strichstärke

    IDLE_ALPHA  = 0.45    # Deckkraft in Ruhe
    HOVER_ALPHA = 1.0     # ... und unter der Maus

    TURN_MS  = 220   # so lange dreht sich der Pfeil
    HOVER_MS = 150   # so lange dauert das Aufhellen

    def __init__(self, parent: QWidget, base_angle: float) -> None:
        super().__init__(parent)
        self.base_angle = base_angle
        self._turn = 0.0      # 0 = wie base_angle, 1 = um 180 Grad gedreht
        self._hover = 0.0

        self.setFixedHeight(self.HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        # Die Eingabe soll beim Klick im Textfeld bleiben.
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self._turn_anim = QPropertyAnimation(self, b"turn", self)
        self._turn_anim.setDuration(self.TURN_MS)
        self._turn_anim.setEasingCurve(QEasingCurve.Type.InOutCubic)

        self._hover_anim = QPropertyAnimation(self, b"hover", self)
        self._hover_anim.setDuration(self.HOVER_MS)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    # ==============================
    # Animierte Eigenschaften
    # ==============================

    @pyqtProperty(float)
    def turn(self) -> float:
        return self._turn

    @turn.setter
    def turn(self, value: float) -> None:
        self._turn = value
        self.update()

    @pyqtProperty(float)
    def hover(self) -> float:
        return self._hover

    @hover.setter
    def hover(self, value: float) -> None:
        self._hover = value
        self.update()

    def set_turned(self, turned: bool) -> None:
        """True dreht den Pfeil zur anderen Seite, False zurück."""
        target = 1.0 if turned else 0.0
        if not self.isVisible():
            self._turn_anim.stop()
            self.turn = target
            return
        self._run(self._turn_anim, self._turn, target)

    @staticmethod
    def _run(anim: QPropertyAnimation, current: float, target: float) -> None:
        anim.stop()
        anim.setStartValue(current)
        anim.setEndValue(target)
        anim.start()

    # ==============================
    # Maus
    # ==============================

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self._run(self._hover_anim, self._hover, 1.0)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._run(self._hover_anim, self._hover, 0.0)

    # ==============================
    # Darstellung
    # ==============================

    def _color(self) -> QColor:
        ink = self.palette().color(QPalette.ColorRole.ButtonText)
        alpha = self.IDLE_ALPHA + (self.HOVER_ALPHA - self.IDLE_ALPHA) * _clamp(self._hover)
        return _faded(ink, alpha)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        pen = QPen(self._color(), self.WIDTH)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)

        middle = self.height() / 2.0
        center = self.width() / 2.0
        free = self.ARROW + self.GAP      # so viel Platz bleibt für den Pfeil

        painter.drawLine(QPointF(0.0, middle), QPointF(center - free, middle))
        painter.drawLine(QPointF(center + free, middle), QPointF(float(self.width()), middle))

        # Der Pfeil in der Mitte. Ungedreht zeigt er nach oben; base_angle und
        # die Drehung kommen dazu.
        painter.translate(center, middle)
        painter.rotate(self.base_angle + 180.0 * _clamp(self._turn))
        painter.drawPolyline(QPolygonF([
            QPointF(-self.ARROW, self.ARROW / 2.0),
            QPointF(0.0, -self.ARROW / 2.0),
            QPointF(self.ARROW, self.ARROW / 2.0),
        ]))
        painter.end()


class _SearchButton(ExpandBar):
    """Kleiner Knopf der Suchleiste: ein Pfeil (wie ExpandBar) oder ein Kreuz."""

    HEIGHT = 28

    def __init__(self, parent: QWidget, base_angle: float | None, tooltip: str) -> None:
        super().__init__(parent, base_angle or 0.0)
        self._is_cross = base_angle is None
        self.setFixedWidth(self.HEIGHT)
        self.setToolTip(tooltip)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(self._color(), self.WIDTH)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.translate(self.width() / 2.0, self.height() / 2.0)
        arm = self.ARROW
        if self._is_cross:
            painter.drawLine(QPointF(-arm, -arm), QPointF(arm, arm))
            painter.drawLine(QPointF(-arm, arm), QPointF(arm, -arm))
        else:
            painter.rotate(self.base_angle)
            painter.drawPolyline(QPolygonF([
                QPointF(-arm, arm / 2.0), QPointF(0.0, -arm / 2.0), QPointF(arm, arm / 2.0),
            ]))
        painter.end()


class _SearchField(HaloLineEdit):
    HEIGHT = 28
    ROOM = 0
    ROOM_Y = 0
    PAD = 10
    INNER_GLOW = 10


class PromptSearch(QWidget):
    """Suchleiste für ein QPlainTextEdit: Feld, Trefferzahl, zurück, weiter, schließen.

    Alle Treffer sind hinterlegt, der aktuelle ist im Text markiert. Groß- und
    Kleinschreibung zählt nicht; am Ende geht es vorne weiter.
    """

    closed = Signal()

    HEIGHT = 28
    HIT_ALPHA = 0.35            # Deckkraft der übrigen Treffer
    ALERT_COLOR = "#ff5050"     # Rahmen, wenn nichts gefunden wurde

    def __init__(self, text: QPlainTextEdit, parent: QWidget) -> None:
        super().__init__(parent)
        self._text = text
        self._hits: list[tuple[int, int]] = []      # (Anfang, Ende) im Text
        self._start = 0                             # ab hier wird beim Tippen gesucht

        self.field = _SearchField(self)
        self.field.setPlaceholderText("Suchen ...")
        self.count_label = QLabel(self)
        self.previous_button = _SearchButton(self, 0.0, "Voriger Treffer (Umschalt+Enter)")
        self.next_button = _SearchButton(self, 180.0, "Nächster Treffer (Enter)")
        self.close_button = _SearchButton(self, None, "Suche schließen (Esc)")

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        row.addWidget(self.field, 1)
        for widget in (self.count_label, self.previous_button, self.next_button, self.close_button):
            row.addWidget(widget)
        self.setFixedHeight(self.HEIGHT)
        self.hide()

        self.field.textChanged.connect(self._on_query_changed)
        self.previous_button.clicked.connect(self.find_previous)
        self.next_button.clicked.connect(self.find_next)
        self.close_button.clicked.connect(self.close_search)
        text.textChanged.connect(self._on_text_changed)
        self.field.installEventFilter(self)

    def is_open(self) -> bool:
        return not self.isHidden()

    def open_search(self) -> None:
        """Zeigt die Leiste; markierter Text (eine Zeile) wird zum Suchbegriff."""
        cursor = self._text.textCursor()
        self._start = cursor.selectionStart()
        selected = cursor.selectedText()            # Absätze trennt Qt darin mit U+2029
        self.show()
        if selected and "\u2029" not in selected and selected != self.field.text():
            self.field.setText(selected)            # sucht über _on_query_changed
        else:
            self._on_query_changed()
        self.field.setFocus()
        self.field.selectAll()

    def close_search(self) -> None:
        """Schließt die Leiste; der letzte Treffer bleibt im Text markiert."""
        if not self.is_open():
            return
        self.hide()
        self._hits = []
        self._text.setExtraSelections([])
        self._text.setFocus()
        self.closed.emit()

    def find_next(self) -> None:
        end = self._text.textCursor().selectionEnd()
        self._go_to(next((hit for hit in self._hits if hit[0] >= end), None), wrap=0)

    def find_previous(self) -> None:
        start = self._text.textCursor().selectionStart()
        self._go_to(next((hit for hit in reversed(self._hits) if hit[1] <= start), None), wrap=-1)

    def _go_to(self, hit: tuple[int, int] | None, wrap: int) -> None:
        if not self._hits:
            return
        start, end = hit or self._hits[wrap]
        cursor = self._text.textCursor()
        cursor.setPosition(start)
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        self._text.setTextCursor(cursor)
        if not self._text.viewport().rect().contains(self._text.cursorRect().center()):
            self._text.centerCursor()
        # Wird der Suchbegriff verlängert, geht es beim jetzigen Treffer weiter.
        self._start = start
        self._show_count()

    def _on_query_changed(self) -> None:
        self._collect()
        self._go_to(next((hit for hit in self._hits if hit[0] >= self._start), None), wrap=0)

    def _on_text_changed(self) -> None:
        if self.is_open():          # Treffer nachführen, die Schreibmarke bleibt
            self._collect()

    def _collect(self) -> None:
        """Sucht alle Treffer und hinterlegt sie."""
        query = self.field.text()
        document = self._text.document()
        color = _faded(self.palette().color(QPalette.ColorRole.Highlight), self.HIT_ALPHA)
        self._hits = []
        marks = []
        cursor = document.find(query) if query else QTextCursor()
        while not cursor.isNull():
            self._hits.append((cursor.selectionStart(), cursor.selectionEnd()))
            mark = QTextEdit.ExtraSelection()
            mark.cursor = cursor
            mark.format.setBackground(color)
            marks.append(mark)
            cursor = document.find(query, cursor)
        self._text.setExtraSelections(marks)
        self.field.setAlert(self.ALERT_COLOR if query and not self._hits else None)
        self._show_count()

    def _show_count(self) -> None:
        if not self.field.text():
            self.count_label.setText("")
            return
        cursor = self._text.textCursor()
        current = (cursor.selectionStart(), cursor.selectionEnd())
        number = self._hits.index(current) + 1 if current in self._hits else 0
        self.count_label.setText(f"{number} / {len(self._hits)}")

    def handle_key(self, event) -> bool:
        """Tasten, die im Suchfeld wie im Text gelten. True = verbraucht."""
        if event.key() == Qt.Key.Key_Escape:
            self.close_search()
            return True
        if event.key() == Qt.Key.Key_F3:
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                self.find_previous()
            else:
                self.find_next()
            return True
        return False

    def eventFilter(self, watched, event) -> bool:
        if watched is self.field and event.type() == QEvent.Type.KeyPress:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                    self.find_previous()
                else:
                    self.find_next()
                return True
            if _is_ctrl_f(event):
                self.field.selectAll()
                return True
            return self.handle_key(event)
        return super().eventFilter(watched, event)


def _is_ctrl_f(event) -> bool:
    return (event.key() == Qt.Key.Key_F
            and event.modifiers() == Qt.KeyboardModifier.ControlModifier)


class HaloPromptBox(QWidget):
    """Mehrzeilige Eingabe im Halo-Stil, die sich über den Inhalt darunter ausfährt.

    Das Feld hängt nicht im Layout: dort steht ein Platzhalter (`slot`), der
    Lage und Breite vorgibt, und das Feld schwebt darüber — wie die StatusBar.
    Oben und unten liegt je eine dünne Leiste mit einem Pfeil; ein Klick auf
    eine davon fährt das Feld aus, bis an die Oberkante des Widgets aus
    `set_expand_stop()` oder über die ganze Fläche des Widgets aus
    `set_expand_over()`. Ein zweiter Klick oder Escape fährt es wieder ein; es
    bleibt dasselbe Textfeld, der Text steht also ohne Weiteres auch klein da.
    Eingefahren zeigen die Pfeile nach außen, ausgefahren nach innen.

    Eingefahren fährt auch ein Doppelklick ins Feld es aus.

    Ein- und ausgefahren hat die Schrift je eine eigene Größe. Alt oder Strg
    mit dem Mausrad ändert die des gerade gezeigten Zustands, Strg+0 stellt sie
    auf den Standard zurück; `font_size_changed` meldet es zum Speichern.

    Ausgefahren öffnet Strg+F eine Suchleiste über dem Text (`search`). Escape
    schließt dann erst die Suche, das nächste Escape fährt das Feld ein.

    Gescrollt wird mit der `HaloScrollBar`: einem glühenden Band, das sich
    beim Scrollen wellt.

    Der Text liegt im ganz normalen `QPlainTextEdit` unter `box.text`.
    `toPlainText()`, `setPlainText()`, `setPlaceholderText()`, `clear()` und
    das Signal `textChanged` sind direkt am Widget zu haben.

    Das Fenster muss zwei Dinge tun, sonst sitzt das Feld an der falschen
    Stelle: `sync_geometry()` in seinem `resizeEvent()` aufrufen und dem Feld
    mit `set_expand_stop()` oder `set_expand_over()` sagen, wie weit es ausfährt.
    """

    # Meldet nach einem Klick auf eine Leiste: True = ausgefahren.
    expanded_changed = Signal(bool)
    # Wie bei QPlainTextEdit: meldet jede Änderung am Text.
    textChanged = Signal()
    # Schriftgröße per Mausrad oder Strg+0 geändert: (ausgefahren?, Größe in pt);
    # 0 = Standard. Genau so nimmt set_font_size() die Werte wieder an.
    font_size_changed = Signal(bool, int)

    ROOM          = 16      # Rand links und rechts, wie bei den Halo-Knöpfen
    ROOM_Y        = 4       # Rand oben und unten
    PAD           = 12      # Abstand des Inhalts zum Rahmen
    GAP           = 6       # Abstand zwischen Leiste und Text
    RADIUS        = 0       # Eckenradius des Rahmens
    OUTLINE_ALPHA = 0.5     # Deckkraft des Rahmens in Ruhe
    INNER_GLOW    = 20      # innerer Schein, wenn die Maus darauf steht oder getippt wird
    HOVER_MS      = 1250    # wie die Halo-Knöpfe: schnell hin, lang aus
    GROW_MS       = 300     # Aus- und Einfahren (0 = ohne Bewegung)
    EXPANDED_ROOM = 12      # Rand ringsum, wenn das Feld ein ganzes Fenster zudeckt
    LARGE_FONT_PT = 16      # Schriftgröße ausgefahren (eingefahren: die des Widgets)
    MIN_FONT_PT   = 6       # Grenzen für das Mausrad
    MAX_FONT_PT   = 48
    BOTTOM_BAR    = True    # untere Leiste zeigen (sie tut dasselbe wie die obere)

    def __init__(self, slot: QWidget, parent: QWidget) -> None:
        super().__init__(parent)
        self._slot = slot                    # Platzhalter im Layout
        self._stop: QWidget | None = None    # bis dorthin fährt das Feld aus
        self._over: QWidget | None = None    # oder: diese Fläche deckt es ganz zu
        self._is_expanded = False
        self._openness = 0.0                 # 0 = eingefahren, 1 = ausgefahren
        self._font_sizes = {False: 0, True: 0}   # je Zustand in pt, 0 = Standard
        self._wheel_rest = 0.0               # angefangene Rastung (Touchpad)
        self._top_position = 0               # Textstelle, die beim Umbruch oben bleibt
        self._keep_cursor = False            # war die Schreibmarke vorher zu sehen?
        self._bright = 0.0                   # 0 = Ruhe, 1 = Maus darauf oder Eingabe

        self.text = QPlainTextEdit(self)
        self.text.setFrameShape(QFrame.Shape.NoFrame)
        self.text.setVerticalScrollBar(HaloScrollBar(self.text))
        self.text.textChanged.connect(self.textChanged)
        # Für Escape zum Einfahren und für den hellen Rahmen beim Tippen.
        self.text.installEventFilter(self)
        # Das Mausrad kommt an der Fläche im Textfeld an, nicht am Feld selbst.
        self.text.viewport().installEventFilter(self)

        # Oben zeigt der Pfeil in Ruhe nach oben, unten nach unten — nach
        # außen also. Ausgefahren zeigen beide nach innen.
        self.top_bar = ExpandBar(self, base_angle=0.0)
        self.bottom_bar = ExpandBar(self, base_angle=180.0)
        self.bottom_bar.setVisible(self.BOTTOM_BAR)
        for bar in (self.top_bar, self.bottom_bar):
            bar.setToolTip("Feld ausfahren")
            bar.clicked.connect(self.toggle)

        self.search = PromptSearch(self.text, self)
        self.search.closed.connect(self._place_children)
        self.search.field.installEventFilter(self)      # heller Rahmen auch beim Suchen

        self._grow_anim = QPropertyAnimation(self, b"geometry", self)
        self._grow_anim.setDuration(self.GROW_MS)
        self._grow_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        # Läuft neben dem Wachsen her: Schriftgröße und Rand.
        self._open_anim = QPropertyAnimation(self, b"openness", self)
        self._open_anim.setDuration(self.GROW_MS)
        self._open_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._open_anim.finished.connect(self._on_open_finished)

        self._bright_anim = QPropertyAnimation(self, b"bright", self)
        self._bright_anim.setDuration(self.HOVER_MS)
        self._bright_anim.setEasingCurve(QEasingCurve.Type.OutExpo)

        self._apply_text_colors()

        # Der Platzhalter ändert seine Breite auch ohne Größenänderung des
        # Fensters, etwa wenn ein Nachbar längeren Text bekommt.
        self._slot.installEventFilter(self)

        self.sync_geometry()
        # Beim ersten Durchlauf steht das Layout oft noch nicht; sobald es
        # steht, noch einmal ausrichten.
        QTimer.singleShot(0, self.sync_geometry)

    # ==============================
    # Text (wie bei QPlainTextEdit)
    # ==============================

    def toPlainText(self) -> str:
        return self.text.toPlainText()

    def setPlainText(self, text: str) -> None:
        self.text.setPlainText(text)

    def setPlaceholderText(self, text: str) -> None:
        self.text.setPlaceholderText(text)

    def clear(self) -> None:
        self.text.clear()

    # ==============================
    # Aus- und Einfahren
    # ==============================

    def set_expand_stop(self, widget: QWidget | None) -> None:
        """Bis an die Oberkante dieses Widgets fährt das Feld aus.

        Etwa ein Knopf, der bedienbar bleiben soll: alles darüber wird
        zugedeckt. Ohne Angabe reicht das Feld bis an die Unterkante des
        Elternfensters. Gilt nicht zusammen mit set_expand_over().
        """
        self._stop = widget
        self.sync_geometry()

    def set_expand_over(self, widget: QWidget | None) -> None:
        """Ausgefahren deckt das Feld dieses Widget ganz zu.

        Meist das Fenster selbst (das Elternwidget des Feldes), sonst ein
        Widget darin. None: wieder nach unten wie bei set_expand_stop().
        """
        self._over = widget
        self._place_children()
        self.sync_geometry()

    def is_expanded(self) -> bool:
        return self._is_expanded

    def expand(self) -> None:
        if self._is_expanded:
            return
        self._set_expanded(True)

    def collapse(self) -> None:
        if not self._is_expanded:
            return
        self._set_expanded(False)

    def toggle(self) -> None:
        if self._is_expanded:
            self.collapse()
            return
        self.expand()

    def _set_expanded(self, expanded: bool) -> None:
        self._is_expanded = expanded
        for bar in (self.top_bar, self.bottom_bar):
            bar.set_turned(expanded)
            bar.setToolTip("Feld einfahren" if expanded else "Feld ausfahren")

        if expanded:
            # Was zugedeckt ist, soll keine Tasten mehr bekommen; und Escape
            # muss hier ankommen.
            self.text.setFocus()
            self._animate_to(self._expanded_rect())
        else:
            self.search.close_search()
            self._animate_to(self._collapsed_rect())
        self._animate_openness(1.0 if expanded else 0.0)
        self.expanded_changed.emit(expanded)

    def open_search(self) -> None:
        """Öffnet die Suchleiste, nur ausgefahren (wie Strg+F)."""
        if not self._is_expanded:
            return
        self.search.open_search()
        self._place_children()

    # ==============================
    # Schriftgröße
    # ==============================

    def font_size(self, expanded: bool | None = None) -> int:
        """Eingestellte Größe in pt, 0 = Standard. Ohne Angabe die des jetzigen Zustands."""
        return self._font_sizes[self._is_expanded if expanded is None else expanded]

    def set_font_size(self, size: int, expanded: bool | None = None) -> None:
        """Stellt die Größe in pt ein, 0 = Standard. Meldet nichts über font_size_changed."""
        if expanded is None:
            expanded = self._is_expanded
        if size > 0:
            size = max(self.MIN_FONT_PT, min(self.MAX_FONT_PT, int(size)))
        else:
            size = 0
        self._font_sizes[expanded] = size
        if self._open_anim.state() != QAbstractAnimation.State.Running:
            self._remember_view()
            self._apply_font()
            self._restore_view(final=True)

    def _points(self, expanded: bool) -> float:
        """Die Größe, die in diesem Zustand wirklich gilt."""
        if self._font_sizes[expanded]:
            return float(self._font_sizes[expanded])
        if expanded:
            return float(self.LARGE_FONT_PT)
        points = self.font().pointSizeF()           # -1, wenn in Pixeln angegeben
        return points if points > 0 else max(1.0, QFontInfo(self.font()).pointSizeF())

    def _apply_font(self) -> None:
        small, large = self._points(False), self._points(True)
        size = small + (large - small) * self._openness
        if self.text.font().pointSizeF() == size:
            return
        font = QFont(self.font())
        font.setPointSizeF(size)
        self.text.setFont(font)

    def _change_font_size(self, size: int) -> None:
        """Vom Benutzer geändert: einstellen und melden."""
        before = self.font_size()
        self.set_font_size(size)
        if self.font_size() != before:
            self.font_size_changed.emit(self._is_expanded, self.font_size())

    def _zoom(self, event) -> None:
        """Eine Rastung am Mausrad = 1 pt."""
        # Mit Alt meldet Qt das Mausrad als waagerechtes Scrollen.
        delta = event.angleDelta().y() or event.angleDelta().x()
        self._wheel_rest += delta / 120
        steps = int(self._wheel_rest)
        self._wheel_rest -= steps
        if steps:
            size = round(self._points(self._is_expanded)) + steps
            self._change_font_size(max(self.MIN_FONT_PT, size))

    # ==============================
    # Ausfahren: Schrift, Rand und Textstelle
    # ==============================

    @pyqtProperty(float)
    def openness(self) -> float:
        return self._openness

    @openness.setter
    def openness(self, value: float) -> None:
        self._openness = value
        self._place_children()
        self._apply_font()
        self._restore_view()
        self.update()

    def _animate_openness(self, target: float) -> None:
        self._remember_view()
        self._open_anim.stop()
        if not self.isVisible() or self.GROW_MS <= 0:
            self.openness = target
            self._on_open_finished()
            return
        self._open_anim.setStartValue(self._openness)
        self._open_anim.setEndValue(target)
        self._open_anim.start()

    def _on_open_finished(self) -> None:
        self._restore_view(final=True)

    def _remember_view(self) -> None:
        """Merkt sich, welche Textstelle oben steht: gleich bricht der Text anders um."""
        if self._open_anim.state() == QAbstractAnimation.State.Running:
            return      # mitten in der Bewegung gilt die Stelle vom Anfang weiter
        self._top_position = self.text.cursorForPosition(QPoint(0, 0)).position()
        self._keep_cursor = self.text.viewport().rect().intersects(self.text.cursorRect())

    def _restore_view(self, final: bool = False) -> None:
        block = self.text.document().findBlock(self._top_position)
        if not block.isValid():
            return
        line = block.layout().lineForTextPosition(self._top_position - block.position())
        inside = line.lineNumber() if line.isValid() else 0
        self.text.verticalScrollBar().setValue(block.firstLineNumber() + inside)
        # Wer gerade schreibt, soll seine Schreibmarke danach noch sehen.
        if final and self._keep_cursor:
            self.text.ensureCursorVisible()

    # ==============================
    # Lage und Größe
    # ==============================

    def sync_geometry(self) -> None:
        """Richtet das Feld neu über dem Platzhalter aus (nach einer Größenänderung)."""
        self.raise_()
        if self._is_expanded:
            target = self._expanded_rect()
        else:
            target = self._collapsed_rect()

        if self._grow_anim.state() == QAbstractAnimation.State.Running:
            self._grow_anim.setEndValue(target)   # laufende Bewegung umlenken
            return
        self.setGeometry(target)

    def _animate_to(self, target: QRect) -> None:
        self.raise_()
        self._grow_anim.stop()
        if not self.isVisible() or self.GROW_MS <= 0:
            # Noch nicht zu sehen, etwa beim Aufbau: ohne Bewegung hinsetzen.
            self.setGeometry(target)
            return
        self._grow_anim.setStartValue(self.geometry())
        self._grow_anim.setEndValue(target)
        self._grow_anim.start()

    def _collapsed_rect(self) -> QRect:
        """Genau über dem Platzhalter."""
        parent = self.parentWidget()
        # Während das Fenster aufgebaut wird, hängt der Platzhalter oft noch in
        # einem Layout ohne Fenster und hat kein Elternwidget. mapTo() ginge
        # dann ins Leere (Qt-Warnung "parent must be in parent hierarchy").
        # Sobald das Layout steht, richtet sync_geometry() das Feld aus.
        if parent is None or not parent.isAncestorOf(self._slot):
            return self.geometry()
        top_left = self._slot.mapTo(parent, QPoint(0, 0))
        return QRect(top_left, self._slot.size())

    def _expanded_rect(self) -> QRect:
        """Die ganze Fläche aus set_expand_over(), sonst hinunter bis zum Stopp-Widget."""
        parent = self.parentWidget()
        if self._over is not None and parent is not None:
            if self._over is parent:
                return parent.rect()
            if parent.isAncestorOf(self._over):
                return QRect(self._over.mapTo(parent, QPoint(0, 0)), self._over.size())
        rect = self._collapsed_rect()
        height = max(rect.height(), self._expand_bottom() - rect.top())
        return QRect(rect.x(), rect.y(), rect.width(), height)

    def _expand_bottom(self) -> int:
        """Wo das ausgefahrene Feld endet, gemessen im Elternfenster."""
        parent = self.parentWidget()
        if parent is None:
            return self.geometry().bottom()
        # Wie beim Platzhalter: solange der Stopp noch nicht im Fenster hängt,
        # bis an die Unterkante.
        if self._stop is None or not parent.isAncestorOf(self._stop):
            return parent.height()
        return self._stop.mapTo(parent, QPoint(0, 0)).y()

    def _frame_rect(self) -> QRect:
        """Die sichtbare Fläche: das Widget ohne den Rand, in dem der Schein liegt."""
        room, room_y = float(self.ROOM), float(self.ROOM_Y)
        if self._over is not None:
            # Am Fensterrand braucht der Rahmen ringsum Luft.
            room += (self.EXPANDED_ROOM - room) * self._openness
            room_y += (self.EXPANDED_ROOM - room_y) * self._openness
        x, y = round(room), round(room_y)
        return self.rect().adjusted(x, y, -x, -y)

    def _place_children(self) -> None:
        """Leisten und Textfeld in den Rahmen setzen: oben Leiste, Text, unten Leiste."""
        frame = self._frame_rect()
        left = frame.x() + self.PAD
        width = max(0, frame.width() - 2 * self.PAD)

        top = frame.y() + self.PAD
        self.top_bar.setGeometry(left, top, width, self.top_bar.height())
        text_top = top + self.top_bar.height() + self.GAP
        if self.search.is_open():
            self.search.setGeometry(left, text_top, width, self.search.height())
            text_top += self.search.height() + self.GAP

        text_bottom = frame.y() + frame.height() - self.PAD
        # Nach der Einstellung fragen, nicht nach isVisible(): solange das
        # Fenster noch nicht gezeigt wurde, ist kein Kind sichtbar.
        if self.BOTTOM_BAR:
            self.bottom_bar.setGeometry(
                left, text_bottom - self.bottom_bar.height(), width, self.bottom_bar.height()
            )
            text_bottom -= self.bottom_bar.height() + self.GAP

        self.text.setGeometry(left, text_top, width, max(0, text_bottom - text_top))

    # ==============================
    # Heller Rahmen unter der Maus und beim Tippen
    # ==============================

    @pyqtProperty(float)
    def bright(self) -> float:
        return self._bright

    @bright.setter
    def bright(self, value: float) -> None:
        self._bright = value
        self.update()

    def _update_bright(self) -> None:
        """Hell, solange die Maus darauf steht oder jemand tippt."""
        if self.underMouse() or self.text.hasFocus() or self.search.field.hasFocus():
            target = 1.0
        else:
            target = 0.0
        if self._bright == target:
            return
        self._bright_anim.stop()
        self._bright_anim.setStartValue(self._bright)
        self._bright_anim.setEndValue(target)
        self._bright_anim.start()

    # ==============================
    # Ereignisse
    # ==============================

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self._update_bright()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._update_bright()

    def mouseDoubleClickEvent(self, event) -> None:
        # Der Streifen zwischen Rahmen und Text zählt mit zum Feld.
        if event.button() == Qt.MouseButton.LeftButton:
            self.expand()
        event.accept()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._place_children()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.sync_geometry()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self._apply_text_colors()
        elif event.type() == QEvent.Type.FontChange:
            self._apply_font()

    def eventFilter(self, watched, event) -> bool:
        if watched is self._slot:
            if event.type() in (QEvent.Type.Resize, QEvent.Type.Move, QEvent.Type.Show):
                self.sync_geometry()
            return False

        if watched is self.text.viewport():
            if event.type() == QEvent.Type.Wheel and event.modifiers() & (
                Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ControlModifier
            ):
                self._zoom(event)
                event.accept()
                return True         # vergrößern statt scrollen
            if (event.type() == QEvent.Type.MouseButtonDblClick
                    and event.button() == Qt.MouseButton.LeftButton
                    and not self._is_expanded):
                # Die Schreibmarke steht schon vom ersten Klick an der Stelle.
                # Ausgefahren markiert der Doppelklick wie gewohnt ein Wort.
                self.expand()
                return True
            return False

        if watched is self.search.field:
            if event.type() in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
                self._update_bright()
            return False

        if watched is self.text:
            if event.type() in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
                self._update_bright()
                return False
            if event.type() == QEvent.Type.KeyPress:
                if self._is_expanded and _is_ctrl_f(event):
                    self.open_search()
                    return True
                if self.search.is_open() and self.search.handle_key(event):
                    return True
                if event.key() == Qt.Key.Key_Escape and self._is_expanded:
                    self.collapse()
                    return True     # Escape fährt ein, statt weiterzulaufen
                if (event.key() == Qt.Key.Key_0
                        and event.modifiers() & Qt.KeyboardModifier.ControlModifier
                        and not event.modifiers() & Qt.KeyboardModifier.AltModifier):
                    self._change_font_size(0)   # AltGr+0 (Strg+Alt) bleibt das Zeichen }
                    return True

        return super().eventFilter(watched, event)

    # ==============================
    # Darstellung
    # ==============================

    def _ink(self) -> QColor:
        return self.palette().color(
            QPalette.ColorGroup.Normal, QPalette.ColorRole.ButtonText
        )

    def _apply_text_colors(self) -> None:
        """Der Text sitzt auf dem Fensterhintergrund, nicht auf dem Grund eines Eingabefeldes."""
        window = self.palette().color(QPalette.ColorRole.Window)
        palette = self.text.palette()
        palette.setColor(QPalette.ColorRole.Base, window)
        self.text.setPalette(palette)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Das ganze Widget deckt ab, was darunter liegt — sonst schiene beim
        # Ausfahren der Inhalt darunter durch.
        painter.fillRect(self.rect(), self.palette().color(QPalette.ColorRole.Window))

        frame = QRectF(self._frame_rect())
        ink = self._ink()
        bright = _clamp(self._bright)
        radius = float(self.RADIUS)

        # Unter der Maus und beim Tippen glimmt es innen auf — wie beim
        # Auswahlfeld.
        if bright > 0.0:
            _glow(painter, frame, _faded(ink, 0.5 * bright), self.INNER_GLOW,
                  inside=True, radius=radius)

        alpha = self.OUTLINE_ALPHA + (1.0 - self.OUTLINE_ALPHA) * bright
        painter.setPen(QPen(_faded(ink, alpha), 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        _outline(painter, _crisp(frame, 1.0), max(radius - 0.5, 0.0))
        painter.end()
