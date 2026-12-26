# referencestrip.py
#
# Eine waagerecht scrollbare Leiste aus ReferenceThumbs.
#
# Zu sehen sind bis zu VISIBLE_COUNT Plätze nebeneinander; so viele füllen die
# volle Breite — die erste Miniatur bündig links, die letzte bündig rechts. Ist
# die Leiste dafür zu schmal, sind es weniger; überlappen dürfen sie nie.
# Insgesamt gibt es so viele Plätze, wie set_available() erlaubt. Sind das mehr
# als VISIBLE_COUNT, ist die Leiste scrollbar. Plätze über der Höchstzahl
# verschwinden, solange kein Bild darin liegt; belegte bleiben gesperrt stehen
# und rücken an die erlaubten heran.
#
# In Ruhe steht die Leiste immer auf ganzen Miniaturen, und alle sind samt
# Rahmen unverdeckt zu sehen.
#
# Bedienung, solange sie scrollbar ist:
#   - eine Miniatur anklicken und ziehen verschiebt die Leiste; beim Loslassen
#     rastet sie auf die nächste ganze Miniatur ein
#   - das Mausrad scrollt um je eine Miniatur
#   - über einem Rand, in den es weitergeht, liegt ein Dreieck in Scrollrichtung
#     mit demselben Rahmen wie die Miniaturen: in Ruhe blass, in der Nähe der
#     Maus vom Lichtkegel erhellt. Die Miniaturen darunter bleiben ganz zu
#     sehen. Ein Klick in den Bereich scrollt um CLICK_STEP Miniaturen weiter.
#   - nach dem Belegen oder Tauschen läuft die Leiste mit, bis genau diese
#     Miniatur neben den Rändern liegt. Liegt sie schon dort, bleibt sie stehen.
#
# Gebaut ohne QScrollArea: die Miniaturen liegen auf einer inneren Fläche
# (_content), die einfach um `offset` Pixel nach links verschoben wird.

from __future__ import annotations

import math

from PyQt6.QtCore import (
    QEasingCurve, QEvent, QObject, QPointF, QRectF, QSize, Qt, QVariantAnimation, pyqtProperty,
)
from PyQt6.QtGui import (
    QBrush, QCursor, QPainter, QPalette, QPen, QPolygonF, QRadialGradient, QRegion,
)
from PyQt6.QtWidgets import QApplication, QSizePolicy, QWidget

from .referencethumb import ReferenceThumb, _faded

LEFT = -1       # Richtung zum Anfang
RIGHT = 1       # Richtung zum Ende


class ReferenceStrip(QWidget):
    """Waagerecht scrollbare Leiste aus ReferenceThumbs.

    Die Miniaturen erzeugt das Programm und gibt sie mit add_thumb() in der
    gewünschten Reihenfolge herein — so behält es die Kontrolle über ihre
    Einstellungen und Signale. Die Leiste ordnet sie nur an und scrollt.
    """

    VISIBLE_COUNT = 6       # so viele Plätze sind zu sehen
    MIN_GAP = 4             # so viel Lücke bleibt mindestens zwischen zwei Miniaturen
    CLICK_STEP = 2          # so viele Miniaturen scrollt ein Klick auf den Rand
    ARROW_ZONE = 1.5        # Breite des Randbereichs in Miniaturen, vom äußeren Rand
                            # gemessen: 1.5 = bis zur Mitte der vorletzten
    SCROLL_MS = 300         # Dauer des weichen Scrollens

    def __init__(self, visible_count: int | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._visible_count = visible_count or self.VISIBLE_COUNT
        self._thumbs: list[ReferenceThumb] = []
        self._available: int | None = None     # None = alle Plätze nutzbar
        self._order: list[int] = []             # Miniaturen in der Leiste, von links nach rechts
        self._offset = 0.0                      # so weit ist nach links gescrollt (Pixel)
        self._laid_out_pitch = 0.0              # Abstand beim letzten Anordnen
        self._wheel_rest = 0.0                  # angefangene Rastung (Touchpad, feine Räder)

        # Ziehen mit der Maus: wo gedrückt wurde und wie weit damals gescrollt war
        self._press_x: float | None = None
        self._press_offset = 0.0
        self._dragging = False

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self._content = QWidget(self)
        self._content.setMouseTracking(True)
        self._content.installEventFilter(self)

        self._zones = _ArrowZones(self)

        # QVariantAnimation mit Signal statt QPropertyAnimation auf self: die
        # hielte die Leiste fest (Zyklus), und Python räumte sie dann erst
        # irgendwann per Zyklus-Sammler ab — womöglich mitten im Zeichnen.
        self._scroll_anim = QVariantAnimation(self)
        self._scroll_anim.setDuration(self.SCROLL_MS)
        self._scroll_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._scroll_anim.valueChanged.connect(self._on_scroll_step)

    # ==============================
    # Miniaturen
    # ==============================

    def add_thumb(self, thumb: ReferenceThumb) -> None:
        """Hängt eine Miniatur hinten an. Alle Miniaturen sollten gleich groß sein."""
        thumb.setParent(self._content)
        thumb.image_selected.connect(self._on_thumb_filled)
        thumb.cleared.connect(self._on_thumb_cleared)
        # Ziehen und Lichtkegel: Mausbewegungen über der Karte und ihrer Decke
        thumb.installEventFilter(self)
        thumb.overlay.installEventFilter(self)
        self._thumbs.append(thumb)
        self.setFixedHeight(thumb.height())
        self._update_layout()

    def thumbs(self) -> list[ReferenceThumb]:
        return list(self._thumbs)

    def set_available(self, count: int) -> None:
        """Wie viele Plätze nutzbar sind (z.B. die Höchstzahl des Modells).

        Miniaturen dahinter werden gesperrt. Leere verschwinden, belegte bleiben
        mit ihrem Bild zu sehen.
        """
        self._available = count
        for index, thumb in enumerate(self._thumbs):
            thumb.setEnabled(index < count)
        self._update_layout()

    # ==============================
    # Zustand
    # ==============================

    def visible_count(self) -> int:
        return self._visible_count

    def shown_count(self) -> int:
        """So viele Plätze liegen gerade in der Leiste (sichtbar oder per Scrollen)."""
        return len(self._order)

    def is_expanded(self) -> bool:
        """True, wenn es mehr Plätze gibt, als auf einmal zu sehen sind."""
        return self.shown_count() > self._columns()

    def max_offset(self) -> float:
        """So weit lässt sich höchstens nach links scrollen; 0 = nicht scrollbar."""
        return max(0, self.shown_count() - self._columns()) * self._pitch()

    def can_scroll(self, direction: int) -> bool:
        if direction == LEFT:
            return self._offset > 0.5
        return self._offset < self.max_offset() - 0.5

    @pyqtProperty(float)
    def offset(self) -> float:
        return self._offset

    @offset.setter
    def offset(self, value: float) -> None:
        new_offset = max(0.0, min(float(value), self.max_offset()))
        moved = new_offset != self._offset
        self._offset = new_offset
        self._content.move(-round(self._offset), 0)
        self._zones.update_zones()
        # Nur nach echtem Scrollen: sonst leuchteten die Karten schon beim
        # Aufbau auf, wenn der Zeiger zufällig dort steht.
        if moved:
            self._reaim_light()

    # ==============================
    # Scrollen
    # ==============================

    def scroll_to(self, target: float, animated: bool = True) -> None:
        target = max(0.0, min(float(target), self.max_offset()))
        self._scroll_anim.stop()
        if not animated or self.SCROLL_MS <= 0:
            self.offset = target
            return
        self._scroll_anim.setStartValue(self._offset)
        self._scroll_anim.setEndValue(target)
        self._scroll_anim.start()

    def scroll_by(self, count: float) -> None:
        """Weich um `count` Miniaturen weiter (negativ = zurück), auf ganze eingerastet."""
        pitch = self._pitch()
        if pitch <= 0:
            return
        # Vom Ziel einer laufenden Bewegung aus: schnelle Klicks zählen alle.
        self.scroll_to(round(self._scroll_target() / pitch + count) * pitch)

    def ensure_visible(self, index: int) -> None:
        """Scrollt so, dass die Miniatur `index` neben den Randbereichen liegt.

        Dort ist sie anklickbar. Am Anfang und am Ende der Leiste gibt es
        keinen Randbereich, da reicht es, dass sie zu sehen ist.
        """
        if index not in self._order or self._pitch() <= 0:
            return
        position = self._order.index(index)
        margin = min(math.ceil(self.ARROW_ZONE), (self._columns() - 1) // 2)
        first = round(self._scroll_target() / self._pitch())
        lowest = position - (self._columns() - 1 - margin)
        highest = position - margin
        self.scroll_to(max(lowest, min(first, highest)) * self._pitch())

    def _on_scroll_step(self, value) -> None:
        self.offset = value

    def _scroll_target(self) -> float:
        """Wohin gerade gescrollt wird — bei laufender Animation ihr Ziel."""
        if self._scroll_anim.state() == QVariantAnimation.State.Running:
            return float(self._scroll_anim.endValue())
        return self._offset

    # ==============================
    # Anordnung
    # ==============================

    def _thumb_width(self) -> int:
        return self._thumbs[0].width() if self._thumbs else 0

    def _columns(self) -> int:
        """So viele Miniaturen passen ganz nebeneinander, höchstens visible_count."""
        width = self._thumb_width()
        if width <= 0:
            return self._visible_count
        fitting = (self.width() + self.MIN_GAP) // (width + self.MIN_GAP)
        return max(1, min(self._visible_count, fitting))

    def _pitch(self) -> float:
        """Abstand von einer Miniatur zur nächsten: die sichtbaren füllen die Breite."""
        width = self._thumb_width()
        columns = self._columns()
        if columns <= 1:
            return float(max(width, self.width()))      # eine je Leistenbreite
        return (self.width() - width) / (columns - 1)

    def _update_layout(self) -> None:
        usable = len(self._thumbs) if self._available is None else self._available
        self._order = [index for index, thumb in enumerate(self._thumbs)
                       if index < usable or thumb.has_image()]

        pitch = self._pitch()
        for index, thumb in enumerate(self._thumbs):
            if index not in self._order:
                thumb.hide()
        for position, index in enumerate(self._order):
            self._thumbs[index].move(round(position * pitch), 0)
            self._thumbs[index].show()

        content_width = round((len(self._order) - 1) * pitch) + self._thumb_width()
        self._content.resize(max(content_width, self.width()), self.height())
        self._zones.setGeometry(self.rect())

        offset = self._offset
        if pitch != self._laid_out_pitch:
            # Andere Breite: dieselbe Miniatur soll links stehen bleiben.
            self._scroll_anim.stop()
            if self._laid_out_pitch > 0:
                offset = offset / self._laid_out_pitch * pitch
            self._laid_out_pitch = pitch
        self.offset = offset                # in die neuen Grenzen holen

    def _on_thumb_filled(self, index: int, path: str) -> None:
        self._update_layout()
        # Zum gerade belegten Platz, nicht zum nächsten freien: sonst spränge die
        # Leiste ans Ende, wenn vorne ein Bild getauscht wird.
        self.ensure_visible(index)

    def _on_thumb_cleared(self, index: int) -> None:
        self._scroll_anim.stop()
        self._update_layout()

    # ==============================
    # Maus: Ziehen, Mausrad, Lichtkegel
    # ==============================

    def _begin_press(self, global_x: float) -> None:
        self._press_x = global_x
        self._press_offset = self._offset
        self._dragging = False

    def _drag_to(self, global_x: float) -> bool:
        """True, wenn die Bewegung als Ziehen zählt (dann kein Klick)."""
        if self._press_x is None or self.max_offset() <= 0:
            return False
        moved = global_x - self._press_x
        if not self._dragging and abs(moved) < QApplication.startDragDistance():
            return False
        self._dragging = True
        self._scroll_anim.stop()
        self.offset = self._press_offset - moved
        return True

    def _end_press(self) -> bool:
        """True, wenn gezogen wurde — dann soll das Loslassen nichts auslösen."""
        was_dragging = self._dragging
        self._press_x = None
        self._dragging = False
        if was_dragging:
            self.scroll_by(0)               # auf ganze Miniaturen einrasten
        return was_dragging

    def _track_pointer(self, global_pos: QPointF) -> None:
        self._zones.set_pointer(global_pos)

    def _reaim_light(self) -> None:
        """Nach dem Verschieben das Licht der Karten neu ausrichten (Zeiger steht still)."""
        if not self._thumbs or not self.isVisible():
            return
        cursor = QCursor.pos()
        if self.rect().contains(self.mapFromGlobal(cursor)):
            if self._zones.direction_at(QPointF(self.mapFromGlobal(cursor))) is None:
                self._thumbs[0].pointer_moved(QPointF(cursor))
            self._track_pointer(QPointF(cursor))

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if kind == QEvent.Type.MouseMove:
            self._track_pointer(event.globalPosition())
            if event.buttons() & Qt.MouseButton.LeftButton:
                if self._drag_to(event.globalPosition().x()):
                    return True                     # Ziehen: die Karte bekommt nichts
        elif kind == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            self._begin_press(event.globalPosition().x())
        elif kind == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
            if self._end_press():
                return True                         # nach dem Ziehen kein Dateidialog
        return super().eventFilter(watched, event)

    def wheelEvent(self, event) -> None:
        if self.max_offset() <= 0:
            event.ignore()
            return
        delta = event.angleDelta()
        # Eine Rastung = eine Miniatur; Teilschritte sammeln, bis es eine ganze ist.
        self._wheel_rest -= (delta.y() or delta.x()) / 120
        steps = int(self._wheel_rest)
        self._wheel_rest -= steps
        if steps:
            self.scroll_by(steps)
        event.accept()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._zones.clear_pointer()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_layout()

    def sizeHint(self) -> QSize:
        width = self._thumb_width() or ReferenceThumb.THUMB_SIZE
        height = self._thumbs[0].height() if self._thumbs else ReferenceThumb.WIDGET_HEIGHT
        return QSize(self._visible_count * width + (self._visible_count - 1) * 8, height)


class _ArrowZones(QWidget):
    """Die Randbereiche, in die man scrollen kann.

    Liegt über der ganzen Leiste, fängt aber nur in den Randbereichen Maus-
    ereignisse ab (setMask): überall sonst gehen sie an die Miniaturen.
    Zu sehen ist je Rand ein Dreieck in Scrollrichtung, gezeichnet wie der
    Rahmen einer Miniatur: in Ruhe blass, unter dem Lichtkegel hell. Steht die
    Maus in einem Randbereich, leuchtet nur das Dreieck, nicht die Miniaturen.
    """

    BACKING_WIDTH = 3.0     # dunkler Saum unter dem Rahmen, damit er auch auf
    BACKING_ALPHA = 0.55    # hellen Bildern zu sehen ist

    def __init__(self, strip: ReferenceStrip) -> None:
        super().__init__(strip)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hide()

        self._light_pos = QPointF()     # Zeiger, in eigenen Koordinaten
        self._light = 0.0               # 0 = Ruhe, 1 = Licht an
        self._light_anim = QVariantAnimation(self)      # wie _scroll_anim: ohne Zyklus
        self._light_anim.setDuration(ReferenceThumb.GLOW_MS)
        self._light_anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self._light_anim.valueChanged.connect(self._on_light_step)

    @property
    def _strip(self) -> ReferenceStrip:
        # Über das Elternwidget, nicht über eine eigene Python-Referenz: sonst
        # hielten sich Leiste und Randbereiche gegenseitig fest, und Python räumte
        # beide erst irgendwann per Zyklus-Sammler ab — womöglich mitten im
        # Zeichnen einer Miniatur, was das Programm abstürzen ließe.
        return self.parentWidget()

    # ==============================
    # Lage der Randbereiche
    # ==============================

    def _zone_width(self) -> float:
        """ARROW_ZONE Miniaturen vom äußeren Rand, über die Lücken hinweg."""
        strip = self._strip
        pitch = strip._pitch()
        gap = pitch - strip._thumb_width()
        # Bei wenigen Spalten schmaler: zwischen den Rändern bleibt eine Karte frei.
        cards = min(strip.ARROW_ZONE, (strip._columns() - 1) / 2)
        width = cards * pitch - gap / 2
        return max(0.0, min(width, self.width() / 2))

    def zone_rect(self, direction: int) -> QRectF:
        width = self._zone_width()
        if direction == LEFT:
            return QRectF(0, 0, width, self.height())
        return QRectF(self.width() - width, 0, width, self.height())

    def active_directions(self) -> list[int]:
        return [d for d in (LEFT, RIGHT) if self._strip.can_scroll(d)]

    def triangle(self, direction: int) -> QPolygonF:
        """Spitze am äußeren Rand, mittig; Grundseite innen, über die Kartenhöhe."""
        zone = self.zone_rect(direction)
        card_height = float(self._strip._thumbs[0].THUMB_SIZE) if self._strip._thumbs else zone.height()
        if direction == RIGHT:
            tip_x, base_x = zone.right(), zone.left()
        else:
            tip_x, base_x = zone.left(), zone.right()
        return QPolygonF([
            QPointF(base_x, 0.0),
            QPointF(tip_x, card_height / 2),
            QPointF(base_x, card_height),
        ])

    def direction_at(self, pos: QPointF) -> int | None:
        for direction in self.active_directions():
            if self.zone_rect(direction).contains(pos):
                return direction
        return None

    def update_zones(self) -> None:
        directions = self.active_directions()
        if not directions:
            self.hide()
            return
        region = QRegion()
        for direction in directions:
            region = region.united(QRegion(self.zone_rect(direction).toAlignedRect()))
        self.setMask(region)
        self.show()
        self.raise_()
        self.update()

    # ==============================
    # Lichtkegel
    # ==============================

    def light(self) -> float:
        return self._light

    def _on_light_step(self, value) -> None:
        self._light = float(value)
        self.update()

    def set_pointer(self, global_pos: QPointF) -> None:
        """Das Licht folgt der Maus, wo auch immer sie über der Leiste steht."""
        self._light_pos = self.mapFromGlobal(global_pos)
        self._fade_light(1.0)
        self.update()

    def clear_pointer(self) -> None:
        self._fade_light(0.0)

    def _fade_light(self, target: float) -> None:
        running = self._light_anim.state() == QVariantAnimation.State.Running
        if (self._light_anim.endValue() if running else self._light) == target:
            return
        self._light_anim.stop()
        self._light_anim.setStartValue(self._light)
        self._light_anim.setEndValue(target)
        self._light_anim.start()

    # ==============================
    # Maus
    # ==============================

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        # Ab hier leuchtet nur noch das Dreieck. Die Karte darunter merkt das
        # nicht selbst: der Zeiger steht ja weiter über ihr.
        for thumb in self._strip._thumbs:
            thumb.release_pointer()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._strip._begin_press(event.globalPosition().x())
        event.accept()

    def mouseMoveEvent(self, event) -> None:
        self._strip._track_pointer(event.globalPosition())
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._strip._drag_to(event.globalPosition().x())
        event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and not self._strip._end_press():
            # Ein Klick (kein Ziehen): ein Stück in diese Richtung
            direction = self.direction_at(event.position())
            if direction is not None:
                self._strip.scroll_by(direction * self._strip.CLICK_STEP)
        event.accept()

    # ==============================
    # Darstellung
    # ==============================

    def _spotlight(self, thumb: ReferenceThumb, reach: float, alpha: float) -> QBrush:
        """Derselbe Schein wie auf den Karten, um den Zeiger herum."""
        radius = max(thumb.THUMB_SIZE * thumb.GLOW_SPREAD * reach, 1.0)
        gradient = QRadialGradient(self._light_pos, radius)
        gradient.setColorAt(0.0, _faded(thumb.glow_color(), alpha))
        gradient.setColorAt(1.0, _faded(thumb.glow_color(), 0.0))
        return QBrush(gradient)

    def _outline_of(self, direction: int) -> QPolygonF:
        """Das Dreieck, so weit eingerückt, dass der Strich ganz hineinpasst."""
        top, tip, bottom = self.triangle(direction)
        return QPolygonF([
            QPointF(top.x() - direction * -0.5, top.y() + 0.5),
            QPointF(tip.x() - direction * 2.0, tip.y()),
            QPointF(bottom.x() - direction * -0.5, bottom.y() - 0.5),
        ])

    def paintEvent(self, event) -> None:
        if not self._strip._thumbs:
            return
        # Farben und Werte kommen von der Karte: stellt das Programm sie dort
        # um, sieht das Dreieck weiter genauso aus.
        thumb = self._strip._thumbs[0]
        palette = self.palette()
        ink = palette.color(QPalette.ColorGroup.Normal, QPalette.ColorRole.WindowText)
        base = palette.color(QPalette.ColorRole.Base)

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for direction in self.active_directions():
            shape = self._outline_of(direction)
            if self._light > 0.0:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(self._spotlight(
                    thumb, thumb.INNER_REACH, thumb.INNER_ALPHA * self._light))
                painter.drawPolygon(shape)

            painter.setBrush(Qt.BrushStyle.NoBrush)
            pens = [
                QPen(_faded(base, self.BACKING_ALPHA), self.BACKING_WIDTH),
                QPen(_faded(ink, thumb.RIM_ALPHA), 1.0),
            ]
            if self._light > 0.0:
                pens.append(QPen(self._spotlight(thumb, thumb.GLOW_REACH, self._light), 1.0))
            for pen in pens:
                pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
                painter.setPen(pen)
                painter.drawPolygon(shape)
        painter.end()
