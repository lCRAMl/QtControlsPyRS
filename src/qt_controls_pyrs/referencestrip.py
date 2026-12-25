# referencestrip.py
#
# Eine waagerecht scrollbare Leiste aus ReferenceThumbs.
#
# Es sind immer VISIBLE_COUNT Plätze zu sehen, nebeneinander auf die volle
# Breite verteilt — die erste Miniatur bündig links, die letzte bündig rechts.
# Sind EXPAND_AT Miniaturen belegt, kommen weitere Plätze dazu, bis zur
# Höchstzahl aus set_available(), und die Leiste wird scrollbar. Wird wieder
# weniger belegt und liegt hinter dem letzten sichtbaren Platz kein Bild mehr,
# schrumpft sie zurück.
#
# Bedienung, solange sie scrollbar ist:
#   - eine Miniatur anklicken und ziehen verschiebt die Leiste
#   - das Mausrad scrollt um je eine Miniatur
#   - am Rand, in den es weitergeht, liegt eine Schablone in Fensterfarbe mit
#     einer Dreieck-Öffnung. Durch sie sieht man die Miniaturen darunter, aber
#     nur dort, wo der Lichtkegel des Mauszeigers hinfällt. Ein Klick darauf
#     scrollt weich bis ans Ende; dann verschwindet die Schablone, und die
#     Miniatur darunter ist wieder klickbar.
#   - nach dem Belegen eines Platzes läuft die Leiste mit, bis der nächste
#     freie Platz zu sehen ist.
#
# Gebaut ohne QScrollArea: die Miniaturen liegen auf einer inneren Fläche
# (_content), die einfach um `offset` Pixel nach links verschoben wird.

from __future__ import annotations

from PyQt6.QtCore import (
    QEasingCurve, QEvent, QObject, QPointF, QRectF, QSize, Qt, QVariantAnimation, pyqtProperty,
)
from PyQt6.QtGui import (
    QBrush, QColor, QCursor, QImage, QPainter, QPainterPath, QPalette, QPolygonF, QRadialGradient,
    QRegion,
)
from PyQt6.QtWidgets import QApplication, QSizePolicy, QWidget

from .referencethumb import ReferenceThumb

LEFT = -1       # Richtung zum Anfang
RIGHT = 1       # Richtung zum Ende


class ReferenceStrip(QWidget):
    """Waagerecht scrollbare Leiste aus ReferenceThumbs.

    Die Miniaturen erzeugt das Programm und gibt sie mit add_thumb() in der
    gewünschten Reihenfolge herein — so behält es die Kontrolle über ihre
    Einstellungen und Signale. Die Leiste ordnet sie nur an und scrollt.
    """

    VISIBLE_COUNT = 6       # so viele Plätze sind zu sehen
    EXPAND_AT = 5           # so viele belegte Miniaturen erweitern die Leiste
    ARROW_ZONE = 1.5        # Breite des Randbereichs in Miniaturen, vom äußeren Rand
                            # gemessen: 1.5 = bis zur Mitte der vorletzten
    SCROLL_MS = 300         # Dauer des weichen Scrollens

    def __init__(self, visible_count: int | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._visible_count = visible_count or self.VISIBLE_COUNT
        self._thumbs: list[ReferenceThumb] = []
        self._available: int | None = None     # None = alle Plätze nutzbar
        self._shown = self._visible_count       # so viele Plätze liegen gerade in der Leiste
        self._offset = 0.0                      # so weit ist nach links gescrollt (Pixel)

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

        Miniaturen dahinter werden gesperrt, behalten aber ihr Bild.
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
        return self._shown

    def is_expanded(self) -> bool:
        return self._shown > self._visible_count

    def max_offset(self) -> float:
        """So weit lässt sich höchstens nach links scrollen; 0 = nicht scrollbar."""
        if not self._thumbs:
            return 0.0
        content_width = (self._shown - 1) * self._pitch() + self._thumb_width()
        return max(0.0, content_width - self.width())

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

    def scroll_to_end(self, direction: int) -> None:
        """Weich bis ganz an den Anfang (LEFT) oder ans Ende (RIGHT)."""
        if direction == LEFT:
            self.scroll_to(0.0)
        else:
            self.scroll_to(self.max_offset())

    def ensure_visible(self, index: int) -> None:
        """Scrollt so, dass die Miniatur `index` ganz zu sehen ist."""
        left = index * self._pitch()
        right = left + self._thumb_width()
        if left < self._offset:
            self.scroll_to(left)
        elif right > self._offset + self.width():
            self.scroll_to(right - self.width())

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

    def _pitch(self) -> float:
        """Abstand von einer Miniatur zur nächsten: die sichtbaren füllen die Breite."""
        width = self._thumb_width()
        if self._visible_count <= 1:
            return float(width)
        return (self.width() - width) / (self._visible_count - 1)

    def _update_layout(self) -> None:
        filled = [index for index, thumb in enumerate(self._thumbs) if thumb.has_image()]
        usable = len(self._thumbs) if self._available is None else min(self._available, len(self._thumbs))

        expanded = len(filled) >= self.EXPAND_AT or any(i >= self._visible_count for i in filled)
        if expanded:
            # Bis zur Höchstzahl — und mindestens bis zum letzten Bild, auch
            # wenn es nach einem Modellwechsel hinter der Höchstzahl liegt.
            last_filled = max(filled) + 1 if filled else 0
            shown = max(self._visible_count, usable, last_filled)
        else:
            shown = self._visible_count
        self._shown = min(shown, len(self._thumbs))

        pitch = self._pitch()
        for index, thumb in enumerate(self._thumbs):
            thumb.move(round(index * pitch), 0)
            thumb.setVisible(index < self._shown)

        if self._thumbs:
            content_width = round((self._shown - 1) * pitch) + self._thumb_width()
            self._content.resize(max(content_width, self.width()), self.height())
        self._zones.setGeometry(self.rect())
        self.offset = self._offset          # in die neuen Grenzen holen

    def _next_free_index(self) -> int | None:
        for index in range(self._shown):
            thumb = self._thumbs[index]
            if thumb.isEnabled() and not thumb.has_image():
                return index
        return None

    def _on_thumb_filled(self, index: int, path: str) -> None:
        self._update_layout()
        # Mitlaufen: der nächste freie Platz soll zu sehen sein.
        next_free = self._next_free_index()
        if next_free is not None and self.max_offset() > 0:
            self.ensure_visible(next_free)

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
        return was_dragging

    def _track_pointer(self, global_pos: QPointF) -> None:
        self._zones.set_light(global_pos)

    def _reaim_light(self) -> None:
        """Nach dem Verschieben das Licht der Karten neu ausrichten (Zeiger steht still)."""
        if not self._thumbs or not self.isVisible():
            return
        cursor = QCursor.pos()
        if self.rect().contains(self.mapFromGlobal(cursor)):
            self._thumbs[0].pointer_moved(QPointF(cursor))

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
        steps = (delta.y() or delta.x()) / 120      # eine Rastung = eine Miniatur
        self.scroll_to(self._scroll_target() - steps * self._pitch())
        event.accept()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._zones.dim_light()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_layout()

    def sizeHint(self) -> QSize:
        width = self._thumb_width() or ReferenceThumb.THUMB_SIZE
        height = self._thumbs[0].height() if self._thumbs else ReferenceThumb.WIDGET_HEIGHT
        return QSize(self._visible_count * width + (self._visible_count - 1) * 8, height)


class _ArrowZones(QWidget):
    """Die Schablonen an den Rändern, in die man scrollen kann.

    Liegt über der ganzen Leiste, fängt aber nur in den Randbereichen Maus-
    ereignisse ab (setMask): überall sonst gehen sie an die Miniaturen.
    In einem Randbereich: Fensterfarbe deckt alles ab, außer einem Dreieck in
    Scrollrichtung. Im Dreieck sieht man die Miniaturen darunter — so weit
    der Lichtkegel des Zeigers reicht, dahinter wieder Fensterfarbe.
    """

    def __init__(self, strip: ReferenceStrip) -> None:
        super().__init__(strip)
        self._light_pos: QPointF | None = None      # Zeiger, in eigenen Koordinaten
        self._light = 0.0                           # 0 = dunkel, 1 = Licht an
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hide()

        self._light_anim = QVariantAnimation(self)        # wie _scroll_anim: ohne Zyklus
        self._light_anim.setDuration(ReferenceThumb.GLOW_MS)
        self._light_anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self._light_anim.valueChanged.connect(self._on_light_step)

    @property
    def _strip(self) -> ReferenceStrip:
        # Über das Elternwidget, nicht über eine eigene Python-Referenz: sonst
        # hielten sich Leiste und Schablone gegenseitig fest, und Python räumte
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
        width = strip.ARROW_ZONE * pitch - gap / 2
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

    def set_light(self, global_pos: QPointF) -> None:
        self._light_pos = QPointF(self.mapFromGlobal(global_pos.toPoint()))
        self._fade_light(1.0)
        self.update()

    def dim_light(self) -> None:
        self._fade_light(0.0)

    def _fade_light(self, target: float) -> None:
        if self._light == target:
            return
        self._light_anim.stop()
        self._light_anim.setStartValue(self._light)
        self._light_anim.setEndValue(target)
        self._light_anim.start()

    def _light_radius(self) -> float:
        """So weit wie der innere Schein der Karten (Kartenseite × GLOW_SPREAD × INNER_REACH)."""
        thumbs = self._strip._thumbs
        if not thumbs:
            return 1.0
        thumb = thumbs[0]
        return max(thumb.THUMB_SIZE * thumb.GLOW_SPREAD * thumb.INNER_REACH, 1.0)

    # ==============================
    # Maus
    # ==============================

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._strip._begin_press(event.globalPosition().x())
        event.accept()

    def mouseMoveEvent(self, event) -> None:
        self._strip._track_pointer(event.globalPosition())
        # Die Karten unter der Schablone sollen mitleuchten.
        if self._strip._thumbs:
            self._strip._thumbs[0].pointer_moved(event.globalPosition())
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._strip._drag_to(event.globalPosition().x())
        event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            event.accept()
            return
        if not self._strip._end_press():
            # Ein Klick (kein Ziehen): weich bis ans Ende in dieser Richtung
            direction = self.direction_at(event.position())
            if direction is not None:
                self._strip.scroll_to_end(direction)
        event.accept()

    # ==============================
    # Darstellung
    # ==============================

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        plate = self.palette().color(QPalette.ColorRole.Window)
        for direction in self.active_directions():
            zone = self.zone_rect(direction).toAlignedRect()
            painter.drawImage(zone.topLeft(), self._stencil(direction, zone.size(), plate))
        painter.end()

    def _stencil(self, direction: int, size: QSize, plate: QColor) -> QImage:
        """Die Schablone eines Randbereichs als ein einziges Bild.

        Erst ganz in Fensterfarbe, dann wird das Licht im Dreieck heraus-
        gestanzt (DestinationOut). Eine einzige Fläche statt zweier, die
        aneinanderstoßen — sonst schiene an der Dreieckskante ein Hauch der
        Karte durch, auch ohne Licht.
        """
        ratio = self.devicePixelRatioF()
        image = QImage(round(size.width() * ratio), round(size.height() * ratio),
                       QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(ratio)
        image.fill(plate)

        light = max(0.0, min(1.0, self._light))
        if self._light_pos is None or light <= 0.0:
            return image

        origin = self.zone_rect(direction).toAlignedRect().topLeft()
        opening = QPainterPath()
        opening.addPolygon(self.triangle(direction).translated(-QPointF(origin)))
        opening.closeSubpath()

        # Wie viel herausgestanzt wird: mitten im Lichtkegel alles, an seinem
        # Rand nichts mehr.
        cone = QRadialGradient(self._light_pos - QPointF(origin), self._light_radius())
        cone.setColorAt(0.0, QColor(0, 0, 0, round(255 * light)))
        cone.setColorAt(1.0, QColor(0, 0, 0, 0))

        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
        painter.fillPath(opening, QBrush(cone))
        painter.end()
        return image
