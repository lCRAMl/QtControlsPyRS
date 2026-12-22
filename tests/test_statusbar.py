from PyQt6.QtWidgets import QLabel

from qt_controls_pyrs import StatusBar

LONG = (
    "Fehler: Unbekanntes Status-Antwortformat. Beispiel-Antwort: "
    "{'code': 200, 'msg': 'success', 'data': {'taskId': 'abc123', 'state': 'waiting', "
    "'failMsg': 'Eine absichtlich sehr lange Meldung, die niemals in eine "
    "einzige Zeile passt.'}}"
)


def make(qtbot, host) -> StatusBar:
    window, slot = host
    bar = StatusBar(slot, window)
    bar.show()
    qtbot.waitUntil(lambda: bar.width() > 0, timeout=1000)
    return bar


def test_kurze_meldung_bleibt_einzeilig(qtbot, host, paint):
    bar = make(qtbot, host)
    bar.setText("Bereit")

    assert bar.height() == 20
    assert bar.text() == "Bereit"
    assert not bar._up.isVisible()
    paint(bar)


def test_lange_meldung_klappt_auf_ohne_das_fenster_zu_aendern(qtbot, host, paint):
    window, slot = host
    bar = make(qtbot, host)

    groesse_vorher = window.size()
    unterkante = slot.mapTo(window, slot.rect().bottomLeft()).y()

    bar.setText(LONG)
    qtbot.waitUntil(lambda: bar.height() > 20, timeout=2000)

    assert window.size() == groesse_vorher, "Fenster darf sich nicht veraendern"
    assert abs((bar.y() + bar.height()) - unterkante) <= 1, "Unterkante verschoben"
    assert bar.width() == slot.width()
    paint(bar)


def test_klappt_von_selbst_zurueck_und_bietet_scrollpfeile(qtbot, host):
    bar = make(qtbot, host)
    bar.HOLD_MS = 300

    bar.setText(LONG)
    qtbot.waitUntil(lambda: bar.height() > 20, timeout=2000)
    qtbot.waitUntil(lambda: bar.height() == 20, timeout=3000)

    assert bar._up.isVisible() and bar._down.isVisible()

    vorher = bar._scroll.verticalScrollBar().value()
    bar._down.click()
    assert bar._scroll.verticalScrollBar().value() > vorher


def test_klick_klappt_wieder_auf(qtbot, host):
    bar = make(qtbot, host)
    bar.HOLD_MS = 300

    bar.setText(LONG)
    qtbot.waitUntil(lambda: bar.height() == 20, timeout=4000)

    bar.expand()
    qtbot.waitUntil(lambda: bar.height() > 20, timeout=2000)


def test_folgt_dem_platzhalter_wenn_ein_nachbar_breiter_wird(qtbot, host):
    """Regression: sonst ueberdeckt die Leiste den Nachbarn in der Zeile."""
    window, slot = host

    nachbar = QLabel("0")
    slot.parentWidget().layout().addWidget(nachbar)
    bar = make(qtbot, host)
    bar.setText("Bereit")

    nachbar.setText("Ein deutlich laengerer Text als vorher")
    qtbot.waitUntil(lambda: bar.width() == slot.width(), timeout=2000)

    assert bar.x() + bar.width() <= slot.x() + slot.width()


def test_verhaelt_sich_wie_ein_label(qtbot, host):
    bar = make(qtbot, host)

    bar.setText("Erste Meldung")
    assert bar.text() == "Erste Meldung"
    bar.setText("Zweite Meldung")
    assert bar.text() == "Zweite Meldung"
    assert bar.toolTip() == "Zweite Meldung"


def test_keine_maptowarnung_vor_dem_layout(qtbot):
    from PyQt6.QtCore import qInstallMessageHandler
    from PyQt6.QtWidgets import QVBoxLayout, QWidget

    from qt_controls_pyrs import StatusBar

    messages = []
    previous = qInstallMessageHandler(lambda mode, ctx, msg: messages.append(msg))
    try:
        window = QWidget()
        qtbot.addWidget(window)
        column = QVBoxLayout()          # noch ohne Fenster
        slot = QWidget()
        column.addWidget(slot)
        bar = StatusBar(slot, window)
        bar.setText("Hallo")
    finally:
        qInstallMessageHandler(previous)

    assert not [m for m in messages if "mapTo" in m]


# ==============================
# Stufen und Einzelheiten
# ==============================

def _schriftfarbe(bar) -> str:
    from PyQt6.QtGui import QPalette
    return bar._label.palette().color(QPalette.ColorRole.WindowText).name()


def test_warnung_und_fehler_faerben_schrift_und_balken(qtbot, host, paint):
    bar = make(qtbot, host)

    bar.show_message("Achtung", "warning")
    assert bar.level() == "warning"
    assert _schriftfarbe(bar) == bar.WARNING_COLOR
    assert bar._mark.isVisible()
    paint(bar)

    bar.show_message("Kaputt", "error")
    assert _schriftfarbe(bar) == bar.ERROR_COLOR
    assert bar._mark.isVisible()
    paint(bar)


def test_settext_setzt_die_stufe_zurueck(qtbot, host):
    window, _slot = host
    bar = make(qtbot, host)
    normal = _schriftfarbe(bar)

    bar.show_message("Kaputt", "error", details="Traceback ...")
    bar.setText("Bereit")

    assert bar.level() == "info"
    assert bar.details() == ""
    assert _schriftfarbe(bar) == normal
    assert not bar._mark.isVisible()
    assert not bar._details_button.isVisible()


def test_info_folgt_einer_spaeteren_fensterpalette(qtbot, host):
    """Nach einer Warnung darf die Schrift nicht auf alter Farbe festkleben."""
    from PyQt6.QtGui import QColor, QPalette

    window, _slot = host
    bar = make(qtbot, host)
    bar.show_message("Achtung", "warning")
    bar.show_message("Wieder gut")

    palette = window.palette()
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#123456"))
    window.setPalette(palette)

    assert _schriftfarbe(bar) == "#123456"


def test_details_knopf_nur_mit_einzelheiten_und_meldet_beides(qtbot, host):
    bar = make(qtbot, host)

    bar.show_message("Kurz", "warning")
    assert not bar._details_button.isVisible()

    bar.show_message("Export fehlgeschlagen", "error", details="Traceback: xyz")
    assert bar._details_button.isVisible()

    with qtbot.waitSignal(bar.details_requested, timeout=1000) as blocker:
        bar._details_button.click()
    assert blocker.args == ["Export fehlgeschlagen", "Traceback: xyz"]


def test_unbekannte_stufe_wird_abgelehnt(qtbot, host):
    import pytest

    bar = make(qtbot, host)
    with pytest.raises(ValueError):
        bar.show_message("x", "fatal")


def test_ereignisse_nach_dem_abraeumen_werfen_nicht(host):
    """Beim Abbau des Fensters meldet der Platzhalter noch Ereignisse, waehrend
    Python die Zeile schon abgeraeumt hat; der Filter darf dann nicht werfen."""
    from PyQt6.QtCore import QEvent

    window, slot = host
    status = StatusBar(slot, window)
    saved = status.__dict__.pop("_slot")
    try:
        assert status.eventFilter(slot, QEvent(QEvent.Type.Resize)) is False
    finally:
        status._slot = saved
