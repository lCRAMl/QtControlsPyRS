import time

import pytest
from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QAbstractScrollArea, QApplication

from qt_controls_pyrs import HaloFolderList, HaloScrollBar


def make(qtbot, height=300, cls=HaloFolderList) -> HaloFolderList:
    folders = cls()
    folders.resize(260, height)
    qtbot.addWidget(folders)
    folders.show()
    qtbot.waitExposed(folders)
    return folders


def fill(folders: HaloFolderList) -> HaloFolderList:
    """Anna/ai, Anna/alt, Berta/ai, Äpfel, Ordner 10, Ordner 2"""
    folders.add_item("anna", "Anna", detail="3481", data={"name": "Anna"})
    folders.add_item("anna/ai", "ai", parent="anna", detail="3481", data={"name": "Anna/ai"})
    folders.add_item("anna/alt", "alt", parent="anna", data={"name": "Anna/alt"})
    folders.add_item("berta", "Berta", data={"name": "Berta"})
    folders.add_item("berta/ai", "ai", parent="berta", data={"name": "Berta/ai"})
    folders.add_item("äpfel", "Äpfel", data={"name": "Äpfel"})
    folders.add_item("o10", "Ordner 10", data={"name": "Ordner 10"})
    folders.add_item("o2", "Ordner 2", data={"name": "Ordner 2"})
    return folders


def settle(qtbot, folders: HaloFolderList) -> None:
    qtbot.waitUntil(lambda: not folders.is_folding(), timeout=2000)
    qtbot.wait(folders.ARROW_MS + 40)


def click_row(qtbot, folders, row, button=Qt.MouseButton.LeftButton, x=None):
    rect = folders.row_rect(row)
    point = QPoint(int(x if x is not None else rect.center().x()), int(rect.center().y()))
    qtbot.mouseMove(folders.viewport(), point)
    qtbot.mouseClick(folders.viewport(), button, pos=point)


def test_ist_eine_scrollflaeche_mit_halo_leiste(qtbot):
    folders = make(qtbot)

    assert isinstance(folders, QAbstractScrollArea)
    assert isinstance(folders.verticalScrollBar(), HaloScrollBar)


def test_oben_stehen_die_wurzeln_deutsch_sortiert(qtbot):
    folders = fill(make(qtbot))

    assert folders.visible_keys() == ["anna", "äpfel", "berta", "o2", "o10"]
    assert folders.count() == 8
    assert folders.parent_key("anna/ai") == "anna"
    assert folders.has_children("anna") and not folders.has_children("o2")


def test_unsortiert_bleibt_die_reihenfolge(qtbot):
    class Unsortiert(HaloFolderList):
        SORTED = False

    folders = fill(make(qtbot, cls=Unsortiert))
    assert folders.visible_keys() == ["anna", "berta", "äpfel", "o10", "o2"]


def test_aufklappen_zeigt_die_unterordner(qtbot, paint):
    folders = fill(make(qtbot))

    folders.set_expanded("anna", True)
    assert folders.is_folding()
    assert folders.visible_keys()[:3] == ["anna", "anna/ai", "anna/alt"]
    paint(folders)
    settle(qtbot, folders)
    assert folders.arrow_level("anna") == 1.0

    folders.set_expanded("anna", False)
    assert folders.visible_keys()[:2] == ["anna", "äpfel"]
    paint(folders)
    settle(qtbot, folders)
    assert folders.arrow_level("anna") == 0.0


def test_klick_auf_den_pfeil_klappt_ohne_zu_waehlen(qtbot):
    folders = fill(make(qtbot))
    chosen = []
    folders.item_selected.connect(chosen.append)

    arrow = folders.arrow_rect(0)
    click_row(qtbot, folders, 0, x=arrow.center().x())

    assert folders.is_expanded("anna")
    assert chosen == []
    assert folders.current_key() is None


def test_klick_waehlt_und_meldet_auch_erneut(qtbot):
    folders = fill(make(qtbot))
    chosen = []
    changed = []
    folders.item_selected.connect(chosen.append)
    folders.current_changed.connect(changed.append)

    click_row(qtbot, folders, 2)
    click_row(qtbot, folders, 2)

    assert folders.current_key() == "berta"
    assert chosen == [{"name": "Berta"}, {"name": "Berta"}]
    assert changed == [{"name": "Berta"}]


def test_set_current_klappt_eltern_auf_und_meldet_nicht_als_auswahl(qtbot):
    folders = fill(make(qtbot))
    chosen = []
    changed = []
    folders.item_selected.connect(chosen.append)
    folders.current_changed.connect(changed.append)

    assert folders.set_current("berta/ai")
    assert folders.is_expanded("berta")
    assert folders.current_data() == {"name": "Berta/ai"}
    assert chosen == []
    assert changed == [{"name": "Berta/ai"}]
    assert not folders.set_current("gibt-es-nicht")


def test_doppelklick_klappt_und_aktiviert(qtbot):
    folders = fill(make(qtbot))
    activated = []
    folders.item_activated.connect(activated.append)

    point = folders.row_rect(0).center().toPoint()
    qtbot.mouseDClick(folders.viewport(), Qt.MouseButton.LeftButton, pos=point)

    assert activated == [{"name": "Anna"}]
    assert folders.is_expanded("anna")


def test_tastatur(qtbot):
    folders = fill(make(qtbot))
    chosen = []
    folders.item_selected.connect(lambda data: chosen.append(data["name"]))
    folders.setFocus()

    qtbot.keyClick(folders, Qt.Key.Key_Down)           # Anna
    qtbot.keyClick(folders, Qt.Key.Key_Right)          # aufklappen
    assert folders.is_expanded("anna")
    qtbot.keyClick(folders, Qt.Key.Key_Right)          # erstes Kind
    assert folders.current_key() == "anna/ai"
    qtbot.keyClick(folders, Qt.Key.Key_Left)           # zum Elternordner
    assert folders.current_key() == "anna"
    qtbot.keyClick(folders, Qt.Key.Key_Left)           # zuklappen
    assert not folders.is_expanded("anna")
    qtbot.keyClick(folders, Qt.Key.Key_End)
    assert folders.current_key() == "o10"
    qtbot.keyClick(folders, Qt.Key.Key_B)              # Buchstabe springt
    assert folders.current_key() == "berta"
    qtbot.keyClick(folders, Qt.Key.Key_A)              # „a" findet auch „Äpfel"
    assert folders.current_key() == "anna"
    qtbot.keyClick(folders, Qt.Key.Key_A)
    assert folders.current_key() == "äpfel"

    assert chosen == ["Anna", "Anna/ai", "Anna", "Ordner 10", "Berta", "Anna", "Äpfel"]


def test_enter_aktiviert_leertaste_klappt(qtbot):
    folders = fill(make(qtbot))
    activated = []
    folders.item_activated.connect(activated.append)
    folders.set_current("anna")
    folders.setFocus()

    qtbot.keyClick(folders, Qt.Key.Key_Space)
    assert folders.is_expanded("anna")
    qtbot.keyClick(folders, Qt.Key.Key_Return)
    assert activated == [{"name": "Anna"}]


def test_neuaufbau_behaelt_aufgeklappt_und_auswahl(qtbot):
    folders = fill(make(qtbot))
    folders.set_expanded("anna", True, animated=False)
    folders.set_current("anna/alt")

    folders.clear()
    assert folders.count() == 0
    assert folders.current_key() is None
    fill(folders)

    assert folders.is_expanded("anna")
    assert folders.current_key() == "anna/alt"

    folders.reset()
    fill(folders)
    assert not folders.is_expanded("anna")
    assert folders.current_key() is None


def test_doppelter_schluessel(qtbot):
    folders = fill(make(qtbot))
    with pytest.raises(KeyError):
        folders.add_item("anna", "Anna")


def test_viele_eintraege_rollen_weich(qtbot, paint):
    folders = make(qtbot, height=200)
    for n in range(300):
        folders.add_item(n, f"Ordner {n}", detail=str(n))
    qtbot.wait(10)
    bar = folders.verticalScrollBar()

    assert bar.isVisible()
    assert bar.maximum() == int(folders.content_height() - folders.viewport().height() + 0.999)

    folders.set_current(250)
    assert folders.scroll_value() > 0
    assert folders.row_rect(folders.row_of(250)).intersects(folders.viewport().rect().toRectF())
    assert bar.value() == round(folders.scroll_value())
    paint(folders)

    # Das Mausrad rollt mit Gleiten; die Leiste läuft mit.
    before = folders.scroll_value()
    from PyQt6.QtGui import QWheelEvent
    center = QPointF(folders.viewport().rect().center())
    event = QWheelEvent(center, folders.viewport().mapToGlobal(center), QPoint(), QPoint(0, 120),
                        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                        Qt.ScrollPhase.NoScrollPhase, False)
    folders.wheelEvent(event)
    qtbot.waitUntil(lambda: folders.scroll_value() < before - folders.ITEM_HEIGHT * 2.5, timeout=2000)
    assert bar.value() == round(folders.scroll_value())

    # Leiste gezogen: sofort dort, ohne Gleiten
    bar.setValue(0)
    assert folders.scroll_value() == 0.0


def test_markierung_gleitet_zur_maus_und_zurueck(qtbot):
    folders = fill(make(qtbot))
    folders.set_current("o2")
    qtbot.wait(folders.GLIDE_MS + 50)
    assert folders.glide_position() == float(folders.row_of("o2"))

    qtbot.mouseMove(folders.viewport(), folders.row_rect(1).center().toPoint())
    qtbot.waitUntil(lambda: folders.hot_row() == 1, timeout=1000)
    qtbot.waitUntil(lambda: folders.glide_position() == 1.0, timeout=1000)

    QApplication.sendEvent(folders.viewport(), QEvent(QEvent.Type.Leave))
    qtbot.waitUntil(lambda: folders.glide_position() == float(folders.row_of("o2")), timeout=1000)


def test_kontextmenue_meldet_daten_und_haelt_die_markierung(qtbot):
    folders = fill(make(qtbot))
    asked = []

    def on_menu(data, pos):
        asked.append((data, folders.glide_position(), folders.hot_row()))

    folders.context_menu_requested.connect(on_menu)
    point = folders.row_rect(3).center().toPoint()
    from PyQt6.QtGui import QContextMenuEvent
    event = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, point,
                              folders.viewport().mapToGlobal(point))
    folders.contextMenuEvent(event)

    assert asked and asked[0][0] == {"name": "Ordner 2"}
    assert asked[0][2] == 3
    assert folders.current_key() is None     # ein Rechtsklick wählt nicht


def test_platzhalter_und_angaben_werden_gezeichnet(qtbot, paint):
    folders = make(qtbot)
    folders.setPlaceholderText("Kein Bibliotheksordner")
    assert folders.placeholderText() == "Kein Bibliotheksordner"
    paint(folders)

    fill(folders)
    folders.set_text("anna", "Anna Neu", detail="7")
    assert folders.text("anna") == "Anna Neu" and folders.detail("anna") == "7"
    folders.set_current("anna")
    paint(folders)


def test_gewaehlter_eintrag_traegt_die_markierung(qtbot, paint):
    folders = fill(make(qtbot))
    folders.set_current("berta")
    qtbot.wait(folders.GLIDE_MS + 50)

    image = paint(folders).toImage()
    row = folders.row_rect(folders.row_of("berta"))
    color = image.pixelColor(int(row.right()) - 30, int(row.center().y()))
    highlight = QColor(HaloFolderList.HIGHLIGHT)
    assert abs(color.blue() - highlight.blue()) < 40 and color.red() < 140


def test_lange_namen_mit_tooltip(qtbot):
    folders = make(qtbot)
    folders.add_item(1, "Ein ganz außerordentlich langer Ordnername, der nicht passt")
    folders.add_item(2, "kurz", tooltip="Z:/lib/kurz")

    assert folders._elided(0) or folders._elided(1)
    assert not folders._elided(folders.row_of(2))


def test_aufklappen_ohne_animation_bei_verborgenem_widget(qtbot):
    folders = fill(HaloFolderList())
    qtbot.addWidget(folders)
    folders.set_expanded("anna", True)
    assert not folders.is_folding()
    assert folders.visible_keys()[:3] == ["anna", "anna/ai", "anna/alt"]
