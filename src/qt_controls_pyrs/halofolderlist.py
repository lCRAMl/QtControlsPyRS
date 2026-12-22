# halofolderlist.py
#
# Ordnerliste im Stil der aufgeklappten HaloDropdown-Liste — nur fest im
# Fenster statt als Popup, und mit Unterordnern. Dieselbe Fläche in der
# Eingabefarbe mit feinem Rahmen, dieselbe gleitende Markierung, dasselbe
# weiche Rollen; dazu die HaloScrollBar.
#
# Klappt ein Ordner auf, rollt der Block seiner Unterordner von ihm aus auf,
# wie die Liste des Dropdowns von der Leiste: die Kante wandert nach unten,
# und jeder Eintrag blendet ein und gleitet ein paar Pixel nach, sobald sie
# ihn erreicht. Was darunter steht, rückt mit der Kante. Zuklappen läuft
# rückwärts.
#
# Gezeichnet wird alles selbst, Qt liefert nur die Bildlaufleiste. So bleibt
# die Lage jedes Eintrags eine Fließkommazahl, und Markierung, Rollen und
# Aufklappen können zwischen den Zeilen stehen.

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Any, Hashable, Iterable

from PyQt6.QtCore import (
    QEasingCurve, QEvent, QPoint, QPointF, QPropertyAnimation,
    QRectF, QSize, Qt, QTimer, pyqtProperty, pyqtSignal
)
from PyQt6.QtGui import (
    QBrush, QColor, QCursor, QFont, QFontMetricsF, QPainter, QPainterPath, QPalette,
    QPen, QPolygonF
)
from PyQt6.QtWidgets import QAbstractScrollArea, QFrame, QToolTip, QWidget

from .buttons.hoverbuttons import _crisp, _faded, _mix, _outline
from .dropdowns.halodropdown import _folded, _sort_key
from .haloscrollbar import HaloScrollBar


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def _out_cubic(t: float) -> float:
    """Schnell los, weich aus."""
    return 1.0 - (1.0 - _clamp(t)) ** 3


@dataclass(eq=False)
class _Node:
    key: Hashable
    text: str
    parent: "_Node | None"
    detail: str = ""
    tooltip: str = ""
    data: Any = None
    children: list["_Node"] = field(default_factory=list)

    @property
    def depth(self) -> int:
        depth, node = 0, self.parent
        while node is not None:
            depth, node = depth + 1, node.parent
        return depth


class HaloFolderList(QAbstractScrollArea):
    """Ordnerbaum als Liste im Stil der HaloDropdown-Liste.

    ```python
    folders = HaloFolderList()
    anna = folders.add_item(1, "Anna", detail="3481", data=node_anna)
    folders.add_item(2, "ai", parent=anna, detail="3481", data=node_ai)
    folders.item_selected.connect(load_folder)        # data des Eintrags
    folders.context_menu_requested.connect(show_menu)  # data, globale Position
    ```

    Einträge haben einen Schlüssel (`key`), eine Beschriftung, rechts daneben
    blass eine Angabe (`detail`, etwa eine Anzahl) und beliebige Daten. Ein
    Eintrag mit Unterordnern trägt links einen Pfeil; ein Klick darauf, ein
    Doppelklick, die Leertaste oder ←/→ klappen ihn auf und zu.

    `item_selected` kommt bei jedem Klick auf einen Eintrag — auch auf den
    schon gewählten, damit ein Programm neu laden kann — und wenn die Tastatur
    den aktuellen Eintrag wechselt. `set_current()` aus dem Programm meldet es
    nicht; `current_changed` kommt bei jedem Wechsel, gleich woher.

    Aufklappzustand und aktueller Eintrag überstehen `clear()`: kommen beim
    Neuaufbau dieselben Schlüssel wieder, stehen sie wie vorher. `reset()`
    vergisst auch das.
    """

    item_selected = pyqtSignal(object)            # data — Klick oder Tastatur
    item_activated = pyqtSignal(object)           # data — Doppelklick oder Enter
    current_changed = pyqtSignal(object)          # data oder None, bei jedem Wechsel
    context_menu_requested = pyqtSignal(object, QPoint)   # data, globale Position

    # --- Fläche, wie die Liste des HaloDropdown ---
    RADIUS        = 0
    OUTLINE_ALPHA = 0.5       # Rahmen der Fläche
    LIST_PAD      = 4         # Rand innen, oben und unten
    PAD           = 12        # Abstand der Schrift zum Rahmen
    ITEM_HEIGHT   = 30
    INDENT        = 16        # Einrückung je Ebene
    HIGHLIGHT     = "#5a8cff" # Markierung des Eintrags unter der Maus
    CURRENT_ALPHA = 0.28      # Grund unter dem gewählten Eintrag, solange die Markierung woanders steht
    DETAIL_ALPHA  = 0.5       # Deckkraft der Angabe rechts
    SORTED        = True      # Geschwister deutsch sortieren (Ä bei A, 2 vor 10)

    # --- Pfeil ---
    ARROW    = 4              # halbe Breite des Pfeils
    ARROW_W  = 18             # Platz für den Pfeil vor der Beschriftung
    ARROW_MS = 200            # Drehung von › nach ↓

    # --- Bewegung ---
    GLIDE_MS  = 120           # Markierung gleitet zum nächsten Eintrag
    SCROLL_MS = 160           # weiches Rollen
    UNFOLD_MS = 200           # so lange rollt ein aufgeklappter Block auf
    ITEM_MS   = 160           # so lange gleitet ein Eintrag an seinen Platz
    SLIDE     = 8             # so weit gleitet er dabei, in Pixeln
    WHEEL_ROWS = 3            # so viele Zeilen rollt eine Raste des Mausrads

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setVerticalScrollBar(HaloScrollBar(self))
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.viewport().setMouseTracking(True)
        self.viewport().setAutoFillBackground(False)

        self._nodes: dict[Hashable, _Node] = {}
        self._roots: list[_Node] = []
        self._expanded: set[Hashable] = set()
        self._current: Hashable | None = None
        self._rows_cache: list[_Node] | None = []
        self._index_cache: dict[Hashable, int] = {}
        self._placeholder = ""

        self._hot_key: Hashable | None = None      # Eintrag unter der Maus
        self._pinned_key: Hashable | None = None   # Eintrag, dessen Kontextmenü gerade offen ist
        self._glide = 0.0               # Lage der Markierung, als Zeilennummer
        self._marker = 0.0              # Deckkraft der Markierung
        self._scroll = 0.0              # erste sichtbare Pixelzeile, fließend
        self._scroll_target = 0.0
        self._syncing = False           # die Leiste wird gerade aus _scroll gesetzt
        self._bar_dirty = False         # Bereich der Leiste passt nicht mehr zu den Zeilen

        # Viele Einträge hintereinander: die Leiste wird einmal danach angepasst.
        self._relayout_timer = QTimer(self)
        self._relayout_timer.setSingleShot(True)
        self._relayout_timer.setInterval(0)
        self._relayout_timer.timeout.connect(self._update_scrollbar)

        # Pfeile, die sich gerade drehen: Schlüssel -> (Start, Ziel, Startzeit)
        self._arrows: dict[Hashable, tuple[float, float, float]] = {}
        self._arrow_timer = QTimer(self)
        self._arrow_timer.setInterval(16)
        self._arrow_timer.timeout.connect(self._on_arrow_frame)

        # Ein auf- oder zuklappender Block: Zeilen beim Zeichnen, Lage, Größe
        self._fold_rows: list[_Node] | None = None
        self._fold_start = 0
        self._fold_count = 0
        self._fold_opening = True
        self._clock = 0.0

        self._glide_anim = self._animation(b"glide", QEasingCurve.Type.OutCubic)
        self._marker_anim = self._animation(b"marker", QEasingCurve.Type.OutCubic)
        self._scroll_anim = self._animation(b"scroll", QEasingCurve.Type.OutCubic)
        self._fold_anim = self._animation(b"clock", QEasingCurve.Type.Linear)
        self._fold_anim.finished.connect(self._fold_finished)

        self.verticalScrollBar().valueChanged.connect(self._on_bar_moved)

    def _animation(self, name: bytes, curve) -> QPropertyAnimation:
        anim = QPropertyAnimation(self, name, self)
        anim.setEasingCurve(curve)
        return anim

    @staticmethod
    def _run(anim: QPropertyAnimation, start: float, end: float, duration: int) -> None:
        anim.stop()
        anim.setDuration(max(int(duration), 1))
        anim.setStartValue(float(start))
        anim.setEndValue(float(end))
        anim.start()

    # ==============================
    # Einträge
    # ==============================

    def add_item(
        self,
        key: Hashable,
        text: str,
        *,
        parent: Hashable | None = None,
        detail: str = "",
        tooltip: str = "",
        data: Any = None,
        expanded: bool | None = None,
    ) -> Hashable:
        """Fügt einen Eintrag hinzu und gibt seinen Schlüssel zurück.

        `parent` ist der Schlüssel des Elternordners; gibt es ihn nicht, steht
        der Eintrag oben. `expanded=None` übernimmt den gemerkten Zustand.

        Raises:
            KeyError: wenn es den Schlüssel schon gibt.
        """
        if key in self._nodes:
            raise KeyError(f"Eintrag {key!r} gibt es schon")
        owner = self._nodes.get(parent) if parent is not None else None
        node = _Node(key, str(text), owner, str(detail), str(tooltip), data)
        self._nodes[key] = node
        (owner.children if owner is not None else self._roots).append(node)
        if expanded is not None:
            self._set_expanded_flag(key, expanded)
        self._changed()
        return key

    def clear(self) -> None:
        """Alle Einträge weg; Aufklappzustand und Auswahl bleiben für den Neuaufbau gemerkt."""
        self._stop_fold()
        self._nodes.clear()
        self._roots.clear()
        self._arrows.clear()
        self._hot_key = None
        self._marker_anim.stop()
        self._marker = 0.0
        self._changed()

    def reset(self) -> None:
        """Wie clear(), vergisst aber auch Aufklappzustand und Auswahl."""
        self.clear()
        self._expanded.clear()
        self._current = None
        self.viewport().update()

    def count(self) -> int:
        return len(self._nodes)

    def has(self, key: Hashable) -> bool:
        return key in self._nodes

    def keys(self) -> list[Hashable]:
        """Alle Schlüssel in der Reihenfolge, in der sie angezeigt würden."""
        return [node.key for node in self._walk(self._sorted(self._roots), expanded_only=False)]

    def data(self, key: Hashable) -> Any:
        node = self._nodes.get(key)
        return node.data if node is not None else None

    def text(self, key: Hashable) -> str:
        node = self._nodes.get(key)
        return node.text if node is not None else ""

    def detail(self, key: Hashable) -> str:
        node = self._nodes.get(key)
        return node.detail if node is not None else ""

    def parent_key(self, key: Hashable) -> Hashable | None:
        node = self._nodes.get(key)
        return node.parent.key if node is not None and node.parent is not None else None

    def set_text(self, key: Hashable, text: str, detail: str | None = None) -> None:
        node = self._nodes.get(key)
        if node is None:
            return
        node.text = str(text)
        if detail is not None:
            node.detail = str(detail)
        self._changed()

    def setPlaceholderText(self, text: str) -> None:  # noqa: N802 - Qt-Namensschema
        """Steht blass in der Mitte, solange die Liste leer ist."""
        self._placeholder = str(text)
        self.viewport().update()

    def placeholderText(self) -> str:  # noqa: N802 - Qt-Namensschema
        return self._placeholder

    # ==============================
    # Aufklappen
    # ==============================

    def is_expanded(self, key: Hashable) -> bool:
        return key in self._expanded

    def has_children(self, key: Hashable) -> bool:
        node = self._nodes.get(key)
        return bool(node is not None and node.children)

    def expanded_keys(self) -> set[Hashable]:
        return set(self._expanded)

    def set_expanded(self, key: Hashable, expanded: bool, *, animated: bool = True) -> None:
        """Klappt einen Eintrag auf oder zu; mit `animated` rollt der Block."""
        node = self._nodes.get(key)
        if node is None or self.is_expanded(key) == bool(expanded):
            return
        before = self._rows()
        anchor = before.index(node) if node in before else -1
        self._set_expanded_flag(key, expanded)
        self._changed()
        after = self._rows()
        if node.children:
            self._turn_arrow(key, 1.0 if expanded else 0.0, animated)
        if not animated or anchor < 0 or not node.children or not self.isVisible():
            return
        if expanded:
            self._start_fold(after, anchor + 1, len(after) - len(before), opening=True)
        else:
            self._start_fold(before, anchor + 1, len(before) - len(after), opening=False)

    def toggle(self, key: Hashable) -> None:
        self.set_expanded(key, not self.is_expanded(key))

    def expand_to(self, key: Hashable) -> None:
        """Klappt alle Eltern auf, damit der Eintrag zu sehen ist."""
        node = self._nodes.get(key)
        parent = node.parent if node is not None else None
        while parent is not None:
            self._set_expanded_flag(parent.key, True)
            parent = parent.parent
        self._changed()

    def expand_all(self) -> None:
        for key, node in self._nodes.items():
            if node.children:
                self._set_expanded_flag(key, True)
        self._changed()

    def collapse_all(self) -> None:
        self._expanded.clear()
        self._changed()

    def set_expanded_keys(self, keys: Iterable[Hashable]) -> None:
        self._expanded = set(keys)
        self._changed()

    def _set_expanded_flag(self, key: Hashable, expanded: bool) -> None:
        if expanded:
            self._expanded.add(key)
        else:
            self._expanded.discard(key)

    def arrow_level(self, key: Hashable) -> float:
        """Stellung des Pfeils: 0 = zu (›), 1 = auf (↓); dazwischen dreht er sich."""
        turning = self._arrows.get(key)
        target = 1.0 if self.is_expanded(key) else 0.0
        if turning is None:
            return target
        start, end, began = turning
        duration = max(self.ARROW_MS, 1) / 1000.0
        progress = _out_cubic((time.perf_counter() - began) / duration)
        return start + (end - start) * progress

    def _turn_arrow(self, key: Hashable, target: float, animated: bool) -> None:
        if not animated or self.ARROW_MS <= 0:
            self._arrows.pop(key, None)
            return
        current = 1.0 - target if key not in self._arrows else self.arrow_level(key)
        self._arrows[key] = (current, target, time.perf_counter())
        if not self._arrow_timer.isActive():
            self._arrow_timer.start()

    def _on_arrow_frame(self) -> None:
        now = time.perf_counter()
        duration = max(self.ARROW_MS, 1) / 1000.0
        for key in [k for k, (_s, _e, began) in self._arrows.items() if now - began >= duration]:
            del self._arrows[key]
        if not self._arrows:
            self._arrow_timer.stop()
        self.viewport().update()

    # ==============================
    # Auswahl
    # ==============================

    def current_key(self) -> Hashable | None:
        return self._current if self._current in self._nodes else None

    def current_data(self) -> Any:
        key = self.current_key()
        return self._nodes[key].data if key is not None else None

    def set_current(self, key: Hashable | None, *, scroll: bool = True) -> bool:
        """Macht einen Eintrag zum aktuellen und klappt seine Eltern auf.

        Meldet `current_changed`, aber nicht `item_selected` — das gehört den
        Handgriffen des Benutzers. Gibt False zurück, wenn es den Schlüssel nicht gibt.
        """
        if key is None:
            self._set_current(None)
            return True
        if key not in self._nodes:
            return False
        self.expand_to(key)
        self._set_current(key)
        if scroll:
            self.scroll_to(key)
        return True

    def _set_current(self, key: Hashable | None) -> None:
        if key == self._current:
            self.viewport().update()
            return
        self._current = key
        # Steht die Maus nicht in der Liste, zieht die Markierung mit.
        if self._marker_anchor() is None or self._marker_anchor() == key:
            row = self.row_of(key)
            if row >= 0:
                self._glide_to(row)
                self._show_marker(True)
            else:
                self._show_marker(False)
        self.viewport().update()
        self.current_changed.emit(self.current_data())

    def _select_row(self, row: int, *, user: bool = True) -> None:
        rows = self._rows()
        if not 0 <= row < len(rows):
            return
        node = rows[row]
        self._set_current(node.key)
        self.ensure_row_visible(row)
        if user:
            self.item_selected.emit(node.data)

    # ==============================
    # Zeilen
    # ==============================

    def _sorted(self, nodes: list[_Node]) -> list[_Node]:
        if not self.SORTED:
            return list(nodes)
        return sorted(nodes, key=lambda node: _sort_key(node.text))

    def _walk(self, nodes: list[_Node], *, expanded_only: bool = True):
        for node in nodes:
            yield node
            if node.children and (not expanded_only or node.key in self._expanded):
                yield from self._walk(self._sorted(node.children), expanded_only=expanded_only)

    def _rows(self) -> list[_Node]:
        """Die sichtbaren Einträge von oben nach unten."""
        if self._rows_cache is None:
            self._rows_cache = list(self._walk(self._sorted(self._roots)))
            self._index_cache = {node.key: row for row, node in enumerate(self._rows_cache)}
            self._reanchor()
        return self._rows_cache

    def _reanchor(self) -> None:
        """Die Zeilen sind verrutscht; die Markierung steht sofort wieder richtig."""
        anchor = self._marker_anchor()
        row = self._index_cache.get(anchor, -1) if anchor is not None else -1
        if row >= 0:
            self._glide_anim.stop()
            self._glide = float(row)
        elif self._marker > 0.0:
            self._marker_anim.stop()
            self._marker = 0.0

    def visible_keys(self) -> list[Hashable]:
        """Die Schlüssel der Zeilen, die gerade aufgeklappt zu sehen wären."""
        return [node.key for node in self._rows()]

    def row_of(self, key: Hashable | None) -> int:
        if key is None:
            return -1
        self._rows()
        return self._index_cache.get(key, -1)

    def _changed(self) -> None:
        """Die Zeilen haben sich geändert. Neu gezählt wird erst, wenn jemand fragt.

        So kostet ein Neuaufbau mit tausend Einträgen einen Durchlauf, nicht tausend.
        """
        self._rows_cache = None
        self._bar_dirty = True
        self._relayout_timer.start()
        self.viewport().update()

    def content_height(self) -> float:
        return len(self._rows()) * self.ITEM_HEIGHT + 2 * self.LIST_PAD

    def _row_top(self, row: float) -> float:
        """Oberkante einer Zeile im Sichtfenster, ohne Auf- und Zuklappen."""
        return self.LIST_PAD + row * self.ITEM_HEIGHT - self._scroll

    def row_rect(self, row: int) -> QRectF:
        """Wo eine Zeile im Sichtfenster liegt (im Ruhezustand)."""
        return QRectF(0.0, self._row_top(row), float(self.viewport().width()), float(self.ITEM_HEIGHT))

    def row_at(self, pos: QPointF | QPoint) -> int:
        """Die Zeile an dieser Stelle des Sichtfensters, oder −1."""
        point = QPointF(pos)
        if not self._inner().contains(point):
            return -1
        row = int(math.floor((point.y() + self._scroll - self.LIST_PAD) / self.ITEM_HEIGHT))
        return row if 0 <= row < len(self._rows()) else -1

    def key_at(self, pos: QPointF | QPoint) -> Hashable | None:
        row = self.row_at(pos)
        return self._rows()[row].key if row >= 0 else None

    def arrow_rect(self, row: int) -> QRectF:
        """Die Fläche des Pfeils einer Zeile; ein Klick darauf klappt nur."""
        rows = self._rows()
        if not 0 <= row < len(rows) or not rows[row].children:
            return QRectF()
        box = self.row_rect(row)
        left = self.PAD + rows[row].depth * self.INDENT
        return QRectF(left - 4, box.top(), self.ARROW_W + 4, box.height())

    def _inner(self) -> QRectF:
        pad = self.LIST_PAD
        view = self.viewport().rect()
        return QRectF(view).adjusted(0, pad, 0, -pad)

    # ==============================
    # Rollen
    # ==============================

    def _max_scroll(self) -> float:
        return max(0.0, self.content_height() - self.viewport().height())

    def _update_scrollbar(self) -> None:
        self._bar_dirty = False
        bar = self.verticalScrollBar()
        self._syncing = True
        bar.setRange(0, int(math.ceil(self._max_scroll())))
        bar.setPageStep(max(1, self.viewport().height()))
        bar.setSingleStep(self.ITEM_HEIGHT)
        self._syncing = False
        if self._scroll > self._max_scroll() or self._scroll_target > self._max_scroll():
            self._scroll_anim.stop()
            self._scroll = self._scroll_target = min(self._scroll, self._max_scroll())
        self._sync_bar()

    def _sync_bar(self) -> None:
        if self._bar_dirty:
            self._update_scrollbar()
            return
        self._syncing = True
        self.verticalScrollBar().setValue(int(round(self._scroll)))
        self._syncing = False

    def _on_bar_moved(self, value: int) -> None:
        if self._syncing:
            return
        # Gezogen oder geklickt: sofort dort, ohne Gleiten.
        self._scroll_anim.stop()
        self._scroll = self._scroll_target = float(value)
        self.viewport().update()

    def scroll_value(self) -> float:
        return self._scroll

    def scroll_to_value(self, target: float, *, animated: bool = True) -> None:
        if self._bar_dirty:
            self._update_scrollbar()
        target = max(0.0, min(float(target), self._max_scroll()))
        self._scroll_target = target
        if not animated or self.SCROLL_MS <= 0 or not self.isVisible():
            self._scroll_anim.stop()
            self._scroll = target
            self._sync_bar()
            self.viewport().update()
            return
        self._run(self._scroll_anim, self._scroll, target, self.SCROLL_MS)

    def ensure_row_visible(self, row: int, *, animated: bool = True) -> None:
        top = self.LIST_PAD + row * self.ITEM_HEIGHT
        bottom = top + self.ITEM_HEIGHT
        view = self.viewport().height()
        if top - self.LIST_PAD < self._scroll_target:
            self.scroll_to_value(top - self.LIST_PAD, animated=animated)
        elif bottom + self.LIST_PAD > self._scroll_target + view:
            self.scroll_to_value(bottom + self.LIST_PAD - view, animated=animated)

    def scroll_to(self, key: Hashable, *, animated: bool = False) -> None:
        """Rollt einen Eintrag ins Bild — gibt es Platz, in die Mitte."""
        row = self.row_of(key)
        if row < 0:
            return
        top = self.LIST_PAD + row * self.ITEM_HEIGHT
        view = self.viewport().height()
        if self._scroll <= top and top + self.ITEM_HEIGHT <= self._scroll + view:
            return
        self.scroll_to_value(top - (view - self.ITEM_HEIGHT) / 2.0, animated=animated)

    # ==============================
    # Auf- und Zuklappen: der rollende Block
    # ==============================

    def _start_fold(self, rows: list[_Node], start: int, count: int, *, opening: bool) -> None:
        if count <= 0 or self.UNFOLD_MS <= 0:
            return
        self._fold_rows = rows
        self._fold_start = start
        self._fold_count = count
        self._fold_opening = opening
        self._clock = 0.0
        total = self._item_start(count - 1) + self.ITEM_MS if opening else self.UNFOLD_MS
        self._run(self._fold_anim, 0.0, total, int(math.ceil(total)))

    def _stop_fold(self) -> None:
        self._fold_anim.stop()
        self._fold_finished()

    def _fold_finished(self) -> None:
        self._fold_rows = None
        self._fold_count = 0
        self.viewport().update()

    def is_folding(self) -> bool:
        """Rollt gerade ein Block auf oder zu?"""
        return self._fold_rows is not None

    def _item_start(self, slot: int) -> float:
        """Wann ein Eintrag des Blocks zu gleiten beginnt — wenn die Kante ihn erreicht."""
        height = max(self._fold_count * self.ITEM_HEIGHT, 1)
        reached = _clamp(slot * self.ITEM_HEIGHT / height)
        return self.UNFOLD_MS * (1.0 - (1.0 - reached) ** (1.0 / 3.0))

    def fold_edge(self) -> float:
        """Wie weit der Block aufgerollt ist: 0 = gar nicht, 1 = ganz."""
        if self._fold_rows is None:
            return 1.0
        progress = _out_cubic(self._clock / max(self.UNFOLD_MS, 1))
        return progress if self._fold_opening else 1.0 - progress

    def _fold_item_progress(self, slot: int) -> float:
        if self._fold_rows is None:
            return 1.0
        if not self._fold_opening:
            return self.fold_edge()
        return _clamp((self._clock - self._item_start(slot)) / max(self.ITEM_MS, 1))

    @pyqtProperty(float)
    def clock(self) -> float:
        return self._clock

    @clock.setter
    def clock(self, value: float) -> None:
        self._clock = value
        self.viewport().update()

    # ==============================
    # Markierung
    # ==============================

    @pyqtProperty(float)
    def glide(self) -> float:
        return self._glide

    @glide.setter
    def glide(self, value: float) -> None:
        self._glide = value
        self.viewport().update()

    @pyqtProperty(float)
    def marker(self) -> float:
        return self._marker

    @marker.setter
    def marker(self, value: float) -> None:
        self._marker = value
        self.viewport().update()

    @pyqtProperty(float)
    def scroll(self) -> float:
        return self._scroll

    @scroll.setter
    def scroll(self, value: float) -> None:
        self._scroll = value
        self._sync_bar()
        self.viewport().update()

    def hot_row(self) -> int:
        return self.row_of(self._hot_key)

    def glide_position(self) -> float:
        return self._glide

    def _marker_anchor(self) -> Hashable | None:
        """Wo die Markierung hingehört: unter die Maus, ans offene Kontextmenü, sonst zur Auswahl."""
        for key in (self._hot_key, self._pinned_key, self._current):
            if key is not None and key in self._nodes:
                return key
        return None

    def _glide_to(self, row: int) -> None:
        if self._marker <= 0.01:
            # Die Markierung war nicht zu sehen: sie erscheint gleich am Ziel.
            self._glide_anim.stop()
            self._glide = float(row)
            return
        self._run(self._glide_anim, self._glide, float(row), self.GLIDE_MS)

    def _show_marker(self, visible: bool) -> None:
        target = 1.0 if visible else 0.0
        if abs(self._marker - target) < 1e-3:
            return
        self._run(self._marker_anim, self._marker, target, self.GLIDE_MS)

    def _set_hot(self, row: int) -> None:
        rows = self._rows()
        key = rows[row].key if 0 <= row < len(rows) else None
        if key == self._hot_key:
            return
        self._hot_key = key
        # Ist die Maus weg, gleitet die Markierung zurück zum gewählten Eintrag.
        target = self.row_of(self._marker_anchor())
        if target >= 0:
            self._glide_to(target)
            self._show_marker(True)
        else:
            self._show_marker(False)

    # ==============================
    # Maus und Tastatur
    # ==============================

    def viewportEvent(self, event) -> bool:  # noqa: N802 - Qt-Namensschema
        if event.type() == QEvent.Type.ToolTip:
            row = self.row_at(event.pos())
            if row >= 0:
                node = self._rows()[row]
                text = node.tooltip or (node.text if self._elided(row) else "")
                if text:
                    QToolTip.showText(event.globalPos(), text, self.viewport())
                    return True
            QToolTip.hideText()
            event.ignore()
            return True
        if event.type() == QEvent.Type.Leave:
            self._set_hot(-1)
        return super().viewportEvent(event)

    def mouseMoveEvent(self, event) -> None:
        self._set_hot(self.row_at(event.position()))
        event.accept()

    def mousePressEvent(self, event) -> None:
        row = self.row_at(event.position())
        if row < 0:
            super().mousePressEvent(event)
            return
        node = self._rows()[row]
        if event.button() == Qt.MouseButton.LeftButton:
            if self.arrow_rect(row).contains(event.position()):
                self.toggle(node.key)
            else:
                self._select_row(row)
            event.accept()
            return
        if event.button() == Qt.MouseButton.RightButton:
            # Wie im Explorer: der Rechtsklick wählt den Eintrag nicht, er zeigt nur.
            self._set_hot(row)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        row = self.row_at(event.position())
        if row < 0 or event.button() != Qt.MouseButton.LeftButton:
            super().mouseDoubleClickEvent(event)
            return
        node = self._rows()[row]
        if self.arrow_rect(row).contains(event.position()):
            # Zweiter Klick auf den Pfeil: einfach noch einmal klappen.
            self.toggle(node.key)
        else:
            if node.children:
                self.toggle(node.key)
            self.item_activated.emit(node.data)
        event.accept()

    def contextMenuEvent(self, event) -> None:
        # QAbstractScrollArea reicht das Ereignis des Sichtfensters weiter; die
        # Lage ist also schon in dessen Koordinaten.
        row = self.row_at(event.pos())
        if row < 0:
            event.ignore()
            return
        node = self._rows()[row]
        # Solange das Menü offen ist, bleibt die Markierung bei diesem Eintrag,
        # auch wenn die Maus dafür das Sichtfenster verlässt.
        self._pinned_key = node.key
        self._set_hot(row)
        try:
            self.context_menu_requested.emit(node.data, event.globalPos())
        finally:
            self._pinned_key = None
        inside = self.viewport().rect().contains(self.viewport().mapFromGlobal(QCursor.pos()))
        self._hot_key = None
        self._set_hot(self.row_at(self.viewport().mapFromGlobal(QCursor.pos())) if inside else -1)
        event.accept()

    def wheelEvent(self, event) -> None:
        steps = event.angleDelta().y() / 120.0
        if steps and self._max_scroll() > 0:
            self.scroll_to_value(self._scroll_target - steps * self.WHEEL_ROWS * self.ITEM_HEIGHT)
        event.accept()

    def keyPressEvent(self, event) -> None:
        rows = self._rows()
        if not rows:
            super().keyPressEvent(event)
            return
        # Wie in der Dropdown-Liste: die Tastatur übernimmt die Markierung von der Maus.
        self._hot_key = None
        key = event.key()
        current = self.row_of(self._current)
        page = max(1, int(self.viewport().height() // self.ITEM_HEIGHT) - 1)
        node = rows[current] if current >= 0 else None

        if key == Qt.Key.Key_Up:
            self._select_row(max(0, current - 1) if current >= 0 else 0)
        elif key == Qt.Key.Key_Down:
            self._select_row(min(len(rows) - 1, current + 1))
        elif key == Qt.Key.Key_PageUp:
            self._select_row(max(0, current - page))
        elif key == Qt.Key.Key_PageDown:
            self._select_row(min(len(rows) - 1, max(current, 0) + page))
        elif key == Qt.Key.Key_Home:
            self._select_row(0)
        elif key == Qt.Key.Key_End:
            self._select_row(len(rows) - 1)
        elif key == Qt.Key.Key_Right and node is not None:
            if node.children and not self.is_expanded(node.key):
                self.set_expanded(node.key, True)
            elif node.children:
                self._select_row(current + 1)
        elif key == Qt.Key.Key_Left and node is not None:
            if node.children and self.is_expanded(node.key):
                self.set_expanded(node.key, False)
            elif node.parent is not None:
                self._select_row(self.row_of(node.parent.key))
        elif key == Qt.Key.Key_Space and node is not None and node.children:
            self.toggle(node.key)
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and node is not None:
            self.item_activated.emit(node.data)
        elif event.text() and event.text().isprintable() and not event.text().isspace() \
                and not event.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier):
            row = self.find_typed(event.text(), current)
            if row >= 0:
                self._select_row(row)
        else:
            super().keyPressEvent(event)
            return
        event.accept()

    def find_typed(self, text: str, current: int) -> int:
        """Die nächste sichtbare Zeile nach `current`, die mit `text` beginnt, oder −1."""
        rows = self._rows()
        wanted = _folded(text)
        if not wanted or not rows:
            return -1
        for offset in range(1, len(rows) + 1):
            row = (current + offset) % len(rows)
            if _folded(rows[row].text).startswith(wanted):
                return row
        return -1

    # ==============================
    # Größe
    # ==============================

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_scrollbar()

    def sizeHint(self) -> QSize:
        return QSize(240, 400)

    def minimumSizeHint(self) -> QSize:
        return QSize(120, self.ITEM_HEIGHT * 3 + 2 * self.LIST_PAD)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.PaletteChange,
                            QEvent.Type.EnabledChange):
            if event.type() == QEvent.Type.EnabledChange and not self.isEnabled():
                self._set_hot(-1)
            self.viewport().update()

    # ==============================
    # Darstellung
    # ==============================

    def _ink(self) -> QColor:
        group = QPalette.ColorGroup.Normal if self.isEnabled() else QPalette.ColorGroup.Disabled
        return self.palette().color(group, QPalette.ColorRole.ButtonText)

    def _text_left(self, node: _Node) -> float:
        return self.PAD + node.depth * self.INDENT + self.ARROW_W

    def _elided(self, row: int) -> bool:
        node = self._rows()[row]
        metrics = QFontMetricsF(self.font())
        return metrics.horizontalAdvance(node.text) > self._text_width(node, metrics)

    def _text_width(self, node: _Node, metrics: QFontMetricsF) -> float:
        right = self.viewport().width() - self.PAD
        if node.detail:
            right -= metrics.horizontalAdvance(node.detail) + 8
        return max(0.0, right - self._text_left(node))

    def _hidden(self) -> float:
        """So viel des rollenden Blocks ist gerade noch eingerollt, in Pixeln."""
        if self._fold_rows is None:
            return 0.0
        return (1.0 - self.fold_edge()) * self._fold_count * self.ITEM_HEIGHT

    def _visual_top(self, row: float) -> float:
        """Oberkante einer Zeile (gezählt im Ruhezustand), während ein Block rollt."""
        top = self._row_top(row)
        if self._fold_rows is None:
            return top
        start, count = self._fold_start, self._fold_count
        if self._fold_opening:
            if row >= start + count:
                top -= self._hidden()
        elif row >= start:
            top += count * self.ITEM_HEIGHT - self._hidden()
        return top

    def _layout(self) -> list[tuple[_Node, float, float, float, float | None]]:
        """(Eintrag, Oberkante, Deckkraft, Versatz, Unterkante des Blocks) zum Zeichnen.

        Rollt gerade ein Block, stehen seine Zeilen in der Reihenfolge von vor
        dem Zuklappen bzw. nach dem Aufklappen; was darunter liegt, rückt mit
        der Kante. Der Block wird an seiner Kante abgeschnitten.
        """
        height = float(self.ITEM_HEIGHT)
        folding = self._fold_rows is not None
        rows = self._fold_rows if folding else self._rows()
        start, count = self._fold_start, self._fold_count
        hidden = self._hidden()
        block_bottom = self._row_top(start) + count * height - hidden if folding else None
        placed = []
        top_limit = -height
        bottom_limit = float(self.viewport().height()) + height
        first = max(0, int((self._scroll - self.LIST_PAD) // height) - 1)
        if folding:
            first = min(first, start)
        for row in range(first, len(rows)):
            node = rows[row]
            top = self._row_top(row)
            opacity, offset, clip = 1.0, 0.0, None
            if folding:
                if row >= start + count:
                    top -= hidden
                elif row >= start:
                    eased = _out_cubic(self._fold_item_progress(row - start))
                    opacity = eased
                    offset = -self.SLIDE * (1.0 - eased)
                    clip = block_bottom
            if top > bottom_limit:
                break
            if top + height < top_limit:
                continue
            placed.append((node, top, opacity, offset, clip))
        return placed

    def paintEvent(self, event) -> None:
        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self.palette()
        ink = self._ink()
        field = QRectF(self.viewport().rect())
        radius = float(self.RADIUS)
        shape = QPainterPath()
        if radius > 0:
            shape.addRoundedRect(field, radius, radius)
        else:
            shape.addRect(field)
        painter.fillPath(shape, QBrush(palette.color(QPalette.ColorRole.Base)))

        painter.save()
        painter.setClipRect(self._inner())
        painter.setClipPath(shape, Qt.ClipOperation.IntersectClip)
        if not self._nodes and self._placeholder:
            painter.setPen(_faded(ink, self.DETAIL_ALPHA))
            painter.drawText(field.adjusted(self.PAD, 0, -self.PAD, 0),
                             int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap),
                             self._placeholder)
        else:
            self._rows()
            placed = self._layout()
            self._paint_current(painter, placed)
            self._paint_marker(painter)
            for node, top, opacity, offset, clip in placed:
                if opacity > 0.0:
                    self._paint_row(painter, node, top, opacity, offset, clip, ink)
        painter.restore()

        painter.setPen(QPen(_faded(ink, self.OUTLINE_ALPHA), 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        _outline(painter, _crisp(field, 1.0), max(radius - 0.5, 0.0))
        painter.end()

    def _paint_current(self, painter: QPainter, placed) -> None:
        """Ein blasser Grund unter dem gewählten Eintrag, wenn die Markierung woanders steht."""
        if self._current is None:
            return
        for node, top, opacity, offset, _clip in placed:
            if node.key != self._current:
                continue
            cover = self._cover(self.row_of(node.key))
            alpha = self.CURRENT_ALPHA * opacity * (1.0 - cover)
            if alpha > 0.0:
                box = QRectF(0.0, top + offset, self.viewport().width(), self.ITEM_HEIGHT)
                painter.fillRect(box, _faded(QColor(self.HIGHLIGHT), alpha))
            return

    def _paint_marker(self, painter: QPainter) -> None:
        if self._marker <= 0.0 or not self._rows():
            return
        box = QRectF(0.0, self._visual_top(self._glide), self.viewport().width(), self.ITEM_HEIGHT)
        painter.fillRect(box, _faded(QColor(self.HIGHLIGHT), 0.9 * _clamp(self._marker)))

    def _cover(self, row: int) -> float:
        """Wie weit die gleitende Markierung eine Zeile gerade bedeckt."""
        if row < 0 or self._marker <= 0.0:
            return 0.0
        return _clamp(1.0 - abs(self._glide - row)) * _clamp(self._marker)

    def _paint_row(self, painter: QPainter, node: _Node, top: float, opacity: float,
                   offset: float, clip: float | None, ink: QColor) -> None:
        painter.save()
        height = float(self.ITEM_HEIGHT)
        width = float(self.viewport().width())
        if clip is not None:
            # Teil eines rollenden Blocks: nur bis zu dessen Kante.
            painter.setClipRect(QRectF(0.0, top - height, width, max(0.0, clip - top + height)),
                                Qt.ClipOperation.IntersectClip)
        painter.setOpacity(painter.opacity() * opacity)
        painter.translate(0.0, offset)
        box = QRectF(0.0, top, width, height)
        cover = self._cover(self.row_of(node.key))
        color = _mix(ink, QColor(Qt.GlobalColor.white), cover)

        font = QFont(self.font())
        font.setBold(node.key == self._current)
        painter.setFont(font)
        metrics = QFontMetricsF(font)

        if node.children:
            self._paint_arrow(painter, node, box, color)

        if node.detail:
            painter.setPen(QPen(_faded(color, self.DETAIL_ALPHA + (1 - self.DETAIL_ALPHA) * cover)))
            detail_box = box.adjusted(0, 0, -self.PAD, 0)
            painter.drawText(detail_box, int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                             node.detail)

        painter.setPen(QPen(color))
        left = self._text_left(node)
        text_box = QRectF(left, top, self._text_width(node, metrics), height)
        text = metrics.elidedText(node.text, Qt.TextElideMode.ElideRight, text_box.width())
        painter.drawText(text_box, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), text)
        painter.restore()

    def _paint_arrow(self, painter: QPainter, node: _Node, box: QRectF, color: QColor) -> None:
        """Der Pfeil des HaloDropdown: zu zeigt er nach rechts, auf nach unten."""
        level = _clamp(self.arrow_level(node.key))
        size = float(self.ARROW)
        center = QPointF(self.PAD + node.depth * self.INDENT + self.ARROW_W / 2.0 - 3.0,
                         box.center().y())
        painter.save()
        painter.translate(center)
        painter.rotate(-90.0 * (1.0 - level))
        pen = QPen(_faded(color, 0.85), 1.4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolyline(QPolygonF([
            QPointF(-size, -size / 2),
            QPointF(0.0, size / 2),
            QPointF(size, -size / 2),
        ]))
        painter.restore()
