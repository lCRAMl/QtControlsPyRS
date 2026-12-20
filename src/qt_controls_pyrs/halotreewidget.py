# halotreewidget.py
#
# Baum mit Häkchen im Stil der Halo-Kästchen, zum Auswählen aus einer
# Struktur – etwa Alben in Kategorien einer Galerie, bevor sie
# heruntergeladen werden.
#
#   Gruppen   entstehen über ihren Pfad (group(["Kategorie", "Unterkategorie"]))
#             und tragen ein Häkchen, das ihren Einträgen folgt: an, aus oder
#             "teilweise". Ein Klick darauf hakt alle Einträge darunter an
#             oder ab.
#   Einträge  haben einen Schlüssel und beliebige Daten (add_entry). Gefragt
#             wird nach den Schlüsseln oder Daten der angehakten Einträge.
#
# Dazu: ein hervorgehobener Eintrag (highlight) – "hier wird gerade
# gearbeitet" –, Mitscrollen dorthin (reveal), einmal pro Durchlauf der
# Ereignisschleife statt bei jedem Aufruf, und Sperren der Häkchen
# (set_checkable), solange die Auswahl nicht geändert werden darf.
#
# Ordner: Ein Eintrag kann einen Ordner auf der Platte haben (set_folder,
# add_entry(folder=…)); seine Gruppen bekommen dabei die Elternordner. Gibt
# es den Ordner schon, bietet ein Rechtsklick "Im Explorer öffnen".
#
# Die Häkchen zeichnet Qt nach einem Stylesheet, das hier aus der Palette und
# ACCENT gebaut wird – der Baum folgt also wie die übrigen Halo-Widgets dem
# Farbschema der Anwendung. Ein eigenes setStyleSheet() ersetzt es.

from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from PyQt6.QtCore import QEvent, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QContextMenuEvent, QDesktopServices, QPalette
from PyQt6.QtWidgets import (
    QAbstractItemView, QMenu, QTreeWidget, QTreeWidgetItem, QTreeWidgetItemIterator, QWidget,
)

from .haloscrollbar import HaloScrollBar

# Wo ein Eintrag seine Angaben ablegt (Qt.ItemDataRole.UserRole + n)
_KEY_ROLE    = Qt.ItemDataRole.UserRole + 1
_DATA_ROLE   = Qt.ItemDataRole.UserRole + 2
_FOLDER_ROLE = Qt.ItemDataRole.UserRole + 3

_CHECKABLE = Qt.ItemFlag.ItemIsUserCheckable
_NO_BACKGROUND = QColor(0, 0, 0, 0)


def _rgba(color: QColor, alpha: float) -> str:
    return f"rgba({color.red()}, {color.green()}, {color.blue()}, {round(alpha * 255)})"


def _check(checked: bool) -> Qt.CheckState:
    return Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked


class HaloTreeWidget(QTreeWidget):
    """Baum zum Auswählen: Gruppen und Einträge mit Häkchen im Halo-Stil.

    Nach außen bleibt es ein ``QTreeWidget``; die Einträge sind gewöhnliche
    ``QTreeWidgetItem``. Text, Farbe und Tooltip setzt die Anwendung wie
    gewohnt daran.
    """

    ACCENT         = "#5a8cff"   # Kern eines angehakten Kästchens, Hervorhebung
    BOX            = 9           # Kantenlänge des Kerns
    FILL_PAD       = 2           # Abstand des Kerns zum Rahmen
    RADIUS         = 0           # Eckenradius der Kästchen
    OUTLINE_ALPHA  = 0.55        # Deckkraft des Kästchen-Rahmens in Ruhe
    PARTIAL_ALPHA  = 0.4         # Deckkraft des Kerns bei "teilweise"
    BORDER_ALPHA   = 0.2         # Rahmen um den ganzen Baum
    SELECT_ALPHA   = 0.25        # Hintergrund einer markierten Zeile
    HIGHLIGHT_ALPHA = 0.3        # Hintergrund des hervorgehobenen Eintrags
    ITEM_PAD       = 2           # Luft über und unter jeder Zeile
    OPEN_TEXT      = "Im Explorer öffnen"

    # (angehakte Einträge, Einträge insgesamt) – nach jeder Änderung der
    # Auswahl, einmal pro Durchlauf der Ereignisschleife
    checked_changed = pyqtSignal(int, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._accent = QColor(self.ACCENT)
        self._groups:  dict[tuple[str, ...], QTreeWidgetItem] = {}
        self._entries: dict[str, QTreeWidgetItem] = {}
        self._checkable = True
        self._highlighted: QTreeWidgetItem | None = None
        self._reveal_target: QTreeWidgetItem | None = None
        self._reveal_pending = False
        self._count_pending = False
        self._styling = False

        self.setHeaderHidden(True)
        self.setAnimated(True)
        self.setVerticalScrollBar(HaloScrollBar(self))
        self.setHorizontalScrollBar(HaloScrollBar(self))
        self.itemChanged.connect(self._schedule_count)
        self._apply_style()

    # ==============================
    # Aussehen
    # ==============================

    def accent_color(self) -> QColor:
        return QColor(self._accent)

    def setAccentColor(self, color) -> None:
        """Farbe der angehakten Kästchen und der Hervorhebung, nur für diesen Baum."""
        self._accent = QColor(color)
        self._apply_style()
        if self._highlighted is not None:
            self._highlighted.setBackground(0, self._highlight_brush())

    def _highlight_brush(self) -> QColor:
        color = QColor(self._accent)
        color.setAlphaF(self.HIGHLIGHT_ALPHA)
        return color

    def _apply_style(self) -> None:
        if self._styling:
            return
        self._styling = True
        try:
            ink = self.palette().color(QPalette.ColorRole.Text)
            accent = self._accent
            self.setStyleSheet(f"""
                QTreeWidget {{ border: 1px solid {_rgba(ink, self.BORDER_ALPHA)}; }}
                QTreeWidget::item {{ padding: {self.ITEM_PAD}px 0; }}
                QTreeWidget::item:selected {{ background: {_rgba(accent, self.SELECT_ALPHA)}; }}
                QTreeWidget::indicator {{
                    width: {self.BOX}px; height: {self.BOX}px; padding: {self.FILL_PAD}px;
                    background-clip: content; background-color: transparent;
                    border: 1px solid {_rgba(ink, self.OUTLINE_ALPHA)};
                    border-radius: {self.RADIUS}px;
                }}
                QTreeWidget::indicator:checked {{
                    border-color: {accent.name()}; background-color: {accent.name()};
                }}
                QTreeWidget::indicator:indeterminate {{
                    border-color: {accent.name()};
                    background-color: {_rgba(accent, self.PARTIAL_ALPHA)};
                }}
                QTreeWidget::indicator:disabled {{ border-color: {_rgba(ink, self.OUTLINE_ALPHA / 2)}; }}
            """)
        finally:
            self._styling = False

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self._apply_style()    # Hell/Dunkel gewechselt

    # ==============================
    # Aufbau
    # ==============================

    def _flags(self, group: bool) -> Qt.ItemFlag:
        flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        if group:
            # Das Häkchen einer Gruppe folgt ihren Einträgen, und ein Klick
            # darauf hakt alle Einträge darunter an oder ab.
            flags |= Qt.ItemFlag.ItemIsAutoTristate
        if self._checkable:
            flags |= _CHECKABLE
        return flags

    def group(self, path: Sequence[str]) -> QTreeWidgetItem:
        """Die Gruppe zu path; sie und ihre Eltern entstehen bei Bedarf.

        Neue Gruppen sind aufgeklappt; ihr Aussehen bestimmt decorate_group().
        """
        key = tuple(path)
        if not key:
            raise ValueError("Eine Gruppe braucht mindestens einen Namen im Pfad")
        if key in self._groups:
            return self._groups[key]

        parent = self.group(key[:-1]) if len(key) > 1 else None
        item = QTreeWidgetItem(parent if parent is not None else self, [key[-1]])
        item.setFlags(self._flags(group=True))
        # Ein eigener Wert, solange die Gruppe leer ist; sobald Einträge
        # darunter hängen, rechnet Qt ihn aus deren Häkchen aus.
        item.setCheckState(0, Qt.CheckState.Unchecked)
        self._groups[key] = item
        self.decorate_group(item, key)
        item.setExpanded(True)
        return item

    def decorate_group(self, item: QTreeWidgetItem, path: tuple[str, ...]) -> None:
        """Aussehen einer neuen Gruppe. Hier: oberste Ebene fett.

        Unterklassen setzen eigenen Text, Farbe oder Symbol.
        """
        if len(path) == 1:
            font = item.font(0)
            font.setBold(True)
            item.setFont(0, font)

    def add_entry(
        self,
        key: str,
        text: str,
        path: Sequence[str] = (),
        checked: bool = False,
        data: Any = None,
        folder: str | os.PathLike | None = None,
    ) -> QTreeWidgetItem:
        """Hängt einen Eintrag an die Gruppe path (leer = oberste Ebene).

        key muss im Baum eindeutig sein; ein zweiter Eintrag mit demselben
        Schlüssel ersetzt den ersten nicht, sondern wirft ValueError.
        folder: Ordner des Eintrags auf der Platte; seine Gruppen bekommen
        die Elternordner (siehe set_folder).
        """
        if key in self._entries:
            raise ValueError(f"Schlüssel schon vergeben: {key!r}")
        parent = self.group(path) if path else self.invisibleRootItem()
        item = QTreeWidgetItem(parent, [text])
        item.setFlags(self._flags(group=False))
        item.setData(0, _KEY_ROLE, key)
        item.setData(0, _DATA_ROLE, data)
        item.setCheckState(0, _check(checked))
        self._entries[key] = item
        if folder is not None:
            self.set_folder(item, folder, parents=True)
        return item

    def entry(self, key: str) -> QTreeWidgetItem | None:
        return self._entries.get(key)

    def entry_key(self, item: QTreeWidgetItem) -> str | None:
        return item.data(0, _KEY_ROLE)

    def entry_data(self, key: str) -> Any:
        item = self._entries.get(key)
        return item.data(0, _DATA_ROLE) if item is not None else None

    def set_entry_data(self, key: str, data: Any) -> None:
        self._entries[key].setData(0, _DATA_ROLE, data)

    def entry_count(self) -> int:
        return len(self._entries)

    def keys(self) -> list[str]:
        """Alle Schlüssel, in der Reihenfolge, in der die Einträge dazukamen."""
        return list(self._entries)

    def clear(self) -> None:
        """Leert den Baum samt Gruppen, Hervorhebung und Ordnern."""
        self._reveal_target = None          # gehört zu den Einträgen, die gleich verschwinden
        self._highlighted = None
        self._groups.clear()
        self._entries.clear()
        super().clear()
        self._schedule_count()

    # ==============================
    # Auswahl
    # ==============================

    def is_checked(self, key: str) -> bool:
        return self._entries[key].checkState(0) == Qt.CheckState.Checked

    def set_checked(self, key: str, checked: bool) -> None:
        self._entries[key].setCheckState(0, _check(checked))

    def checked_keys(self) -> list[str]:
        """Schlüssel der angehakten Einträge, in der Reihenfolge des Hinzufügens."""
        return [key for key, item in self._entries.items()
                if item.checkState(0) == Qt.CheckState.Checked]

    def checked_data(self) -> list[Any]:
        """Daten der angehakten Einträge, in der Reihenfolge des Hinzufügens."""
        return [item.data(0, _DATA_ROLE) for item in self._entries.values()
                if item.checkState(0) == Qt.CheckState.Checked]

    def check_all(self, checked: bool = True) -> None:
        for item in self._entries.values():
            item.setCheckState(0, _check(checked))

    def check_where(self, predicate: Callable[[str, Any], bool]) -> None:
        """Hakt genau die Einträge an, für die predicate(schlüssel, daten) wahr ist."""
        for key, item in self._entries.items():
            item.setCheckState(0, _check(predicate(key, item.data(0, _DATA_ROLE))))

    def set_checkable(self, checkable: bool) -> None:
        """Sperrt die Häkchen oder gibt sie frei. Gesperrt bleiben sie sichtbar,
        lassen sich aber nicht anklicken – etwa solange ein Lauf mit der
        Auswahl arbeitet. Aus dem Programm heraus änderbar bleiben sie."""
        self._checkable = checkable
        iterator = QTreeWidgetItemIterator(self)
        while iterator.value():
            item = iterator.value()
            flags = item.flags()
            item.setFlags(flags | _CHECKABLE if checkable else flags & ~_CHECKABLE)
            iterator += 1

    def is_checkable(self) -> bool:
        return self._checkable

    def _schedule_count(self, *_args) -> None:
        # Viele Häkchen ändern sich auf einmal (Gruppe, check_all) –
        # gezählt wird einmal danach.
        if not self._count_pending:
            self._count_pending = True
            QTimer.singleShot(0, self._emit_count)

    def _emit_count(self) -> None:
        self._count_pending = False
        self.checked_changed.emit(len(self.checked_keys()), self.entry_count())

    # ==============================
    # Wo gerade gearbeitet wird
    # ==============================

    def reveal(self, item: QTreeWidgetItem) -> None:
        """Klappt die Eltern auf und rückt item in die Mitte der Ansicht.

        Geschieht, sobald die Ereignisschleife wieder dran ist; bis dahin gilt
        der jeweils letzte Aufruf. scrollToItem rechnet das Layout des ganzen
        Baums neu – bei Hunderten Einträgen in kurzer Folge wäre das bei
        jedem einzelnen zu teuer.
        """
        self._reveal_target = item
        if not self._reveal_pending:
            self._reveal_pending = True
            QTimer.singleShot(0, self._reveal_now)

    def _reveal_now(self) -> None:
        self._reveal_pending = False
        item, self._reveal_target = self._reveal_target, None
        if item is None:
            return
        parent = item.parent()
        while parent is not None:
            parent.setExpanded(True)
            parent = parent.parent()
        self.scrollToItem(item, QAbstractItemView.ScrollHint.PositionAtCenter)

    def highlight(self, item: QTreeWidgetItem | None, reveal: bool = True) -> None:
        """Hebt item hervor (Hintergrund in der Signalfarbe); die vorige
        Hervorhebung verschwindet. None nimmt sie nur weg."""
        if self._highlighted is not None:
            self._highlighted.setBackground(0, _NO_BACKGROUND)
        self._highlighted = item
        if item is not None:
            item.setBackground(0, self._highlight_brush())
            if reveal:
                self.reveal(item)

    def highlighted(self) -> QTreeWidgetItem | None:
        return self._highlighted

    # ==============================
    # Ordner und Rechtsklick
    # ==============================

    def set_folder(self, item: QTreeWidgetItem, folder: str | os.PathLike, parents: bool = False) -> None:
        """Ordner von item auf der Platte.

        parents=True: Der Baum bildet die Ordner ab – die Gruppe über item
        bekommt den Elternordner, deren Gruppe dessen Elternordner und so
        weiter, solange sie noch keinen haben.
        """
        path = Path(folder)
        item.setData(0, _FOLDER_ROLE, str(path))
        if not parents:
            return
        parent, parent_path = item.parent(), path.parent
        while parent is not None and parent.data(0, _FOLDER_ROLE) is None:
            parent.setData(0, _FOLDER_ROLE, str(parent_path))
            parent, parent_path = parent.parent(), parent_path.parent

    def folder(self, item: QTreeWidgetItem) -> Path | None:
        value = item.data(0, _FOLDER_ROLE)
        return Path(value) if value else None

    def existing_folder(self, item: QTreeWidgetItem) -> Path | None:
        """Der Ordner von item, falls es ihn auf der Platte schon gibt."""
        path = self.folder(item)
        return path if path is not None and path.is_dir() else None

    def context_menu(self, item: QTreeWidgetItem | None) -> QMenu | None:
        """Das Menü für einen Rechtsklick auf item; None, wenn es nichts anzubieten gibt.

        Unterklassen erweitern es über extend_context_menu().
        """
        menu = QMenu(self)
        if item is not None:
            path = self.existing_folder(item)
            if path is not None:
                action = QAction(f"📂  {self.OPEN_TEXT}", menu)
                action.setToolTip(str(path))
                action.triggered.connect(lambda _checked=False, p=path: self.open_folder(p))
                menu.addAction(action)
        self.extend_context_menu(menu, item)
        if menu.isEmpty():
            menu.deleteLater()
            return None
        return menu

    def extend_context_menu(self, menu: QMenu, item: QTreeWidgetItem | None) -> None:
        """Platz für eigene Einträge im Rechtsklick-Menü. Hier: nichts."""

    def open_folder(self, path: str | os.PathLike) -> None:
        """Öffnet den Ordner im Dateimanager des Systems (Windows: Explorer)."""
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        item = self.itemAt(event.pos())
        menu = self.context_menu(item)
        if menu is None:
            super().contextMenuEvent(event)
            return
        menu.exec(event.globalPos())
        menu.deleteLater()
