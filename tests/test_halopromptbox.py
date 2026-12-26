import pytest
from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt6.QtGui import QEnterEvent, QKeyEvent, QTextCursor, QWheelEvent
from PyQt6.QtWidgets import (
    QApplication, QPushButton, QScrollBar, QSizePolicy, QVBoxLayout, QWidget,
)

from qt_controls_pyrs import HaloPromptBox, HaloScrollBar


class Host(QWidget):
    """Fenster wie im APIImageGenerator: Platzhalter oben, darunter Inhalt und ein Knopf."""

    def __init__(self, cls=HaloPromptBox) -> None:
        super().__init__()
        self.resize(400, 360)

        column = QVBoxLayout(self)
        column.setContentsMargins(10, 10, 10, 10)

        self.slot = QWidget()
        self.slot.setMinimumHeight(120)
        self.slot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        column.addWidget(self.slot, 1)

        self.covered = QPushButton("Einstellungen")
        column.addWidget(self.covered)

        self.stop = QPushButton("Generate")
        column.addWidget(self.stop)

        self.prompt = cls(self.slot, self)
        self.prompt.set_expand_stop(self.stop)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.prompt.sync_geometry()


def make(qtbot) -> Host:
    host = Host()
    qtbot.addWidget(host)
    host.show()
    qtbot.waitExposed(host)
    return host


def settle(qtbot, host: Host) -> None:
    """Wartet, bis die Bewegung steht."""
    prompt = host.prompt
    qtbot.waitUntil(
        lambda: prompt._grow_anim.state() != prompt._grow_anim.State.Running, timeout=3000
    )


def slot_rect(host: Host):
    return host.prompt._collapsed_rect()


def test_text_wie_ein_qplaintextedit(qtbot):
    host = make(qtbot)
    prompt = host.prompt

    prompt.setPlaceholderText("Prompt eingeben ...")
    assert prompt.text.placeholderText() == "Prompt eingeben ..."

    with qtbot.waitSignal(prompt.textChanged, timeout=1000):
        prompt.setPlainText("Ein Leuchtturm im Nebel")
    assert prompt.toPlainText() == "Ein Leuchtturm im Nebel"

    prompt.clear()
    assert prompt.toPlainText() == ""


def test_schwebt_ueber_dem_platzhalter(qtbot, paint):
    host = make(qtbot)
    prompt = host.prompt

    assert prompt.geometry() == slot_rect(host)
    paint(prompt)

    # Wird das Fenster größer, wächst der Platzhalter — das Feld zieht nach.
    host.resize(520, 420)
    qtbot.waitUntil(lambda: prompt.geometry() == slot_rect(host), timeout=2000)


def test_ausfahren_deckt_zu_und_laesst_den_knopf_frei(qtbot, paint):
    host = make(qtbot)
    prompt = host.prompt
    eingefahren = prompt.geometry()

    with qtbot.waitSignal(prompt.expanded_changed, timeout=1000) as signal:
        prompt.expand()
    assert signal.args == [True]
    assert prompt.is_expanded()

    # Unterwegs: schon größer, aber noch nicht am Ziel.
    qtbot.waitUntil(lambda: prompt.height() > eingefahren.height(), timeout=1000)
    paint(prompt)

    settle(qtbot, host)
    knopf_oben = host.stop.mapTo(host, QPoint(0, 0)).y()
    # Die Unterkante liegt genau auf der Oberkante des Knopfes.
    assert prompt.y() + prompt.height() == knopf_oben
    assert prompt.geometry().contains(host.covered.geometry()), "die Einstellungen sind zugedeckt"
    assert host.childAt(host.covered.geometry().center()) is not host.covered
    paint(prompt)


def test_einfahren_stellt_alles_zurueck(qtbot):
    host = make(qtbot)
    prompt = host.prompt

    prompt.expand()
    settle(qtbot, host)

    with qtbot.waitSignal(prompt.expanded_changed, timeout=1000) as signal:
        prompt.collapse()
    assert signal.args == [False]
    settle(qtbot, host)

    assert not prompt.is_expanded()
    assert prompt.geometry() == slot_rect(host)
    assert host.childAt(host.covered.geometry().center()) is host.covered


def test_klick_auf_eine_leiste_schaltet_um(qtbot, paint):
    host = make(qtbot)
    prompt = host.prompt

    # Eingefahren zeigen beide Pfeile nach außen: oben hinauf, unten hinab.
    assert (prompt.top_bar.base_angle, prompt.bottom_bar.base_angle) == (0.0, 180.0)
    assert prompt.top_bar.turn == 0.0 and prompt.bottom_bar.turn == 0.0

    qtbot.mouseClick(prompt.top_bar, Qt.MouseButton.LeftButton)
    assert prompt.is_expanded()
    # Ausgefahren drehen sich beide um 180 Grad, zeigen also nach innen.
    qtbot.waitUntil(lambda: prompt.top_bar.turn == 1.0, timeout=2000)
    qtbot.waitUntil(lambda: prompt.bottom_bar.turn == 1.0, timeout=2000)
    paint(prompt.top_bar)
    paint(prompt.bottom_bar)
    settle(qtbot, host)

    # Die untere Leiste tut dasselbe.
    qtbot.mouseClick(prompt.bottom_bar, Qt.MouseButton.LeftButton)
    assert not prompt.is_expanded()
    qtbot.waitUntil(lambda: prompt.top_bar.turn == 0.0, timeout=2000)


def test_untere_leiste_laesst_sich_abschalten(qtbot, paint):
    class NurOben(HaloPromptBox):
        BOTTOM_BAR = False

    host = Host(cls=NurOben)
    qtbot.addWidget(host)
    host.show()
    qtbot.waitExposed(host)

    assert not host.prompt.bottom_bar.isVisible()
    # Der Text reicht dann bis unten an den Rand.
    rahmen = host.prompt._frame_rect()
    text = host.prompt.text.geometry()
    assert text.y() + text.height() == rahmen.y() + rahmen.height() - HaloPromptBox.PAD
    paint(host.prompt)


def test_maus_hellt_eine_leiste_auf(qtbot, paint):
    host = make(qtbot)
    bar = host.prompt.top_bar
    assert bar.hover == 0.0

    bar.enterEvent(QEnterEvent(QPointF(1.0, 1.0), QPointF(1.0, 1.0), QPointF(1.0, 1.0)))
    qtbot.waitUntil(lambda: bar.hover == 1.0, timeout=2000)
    paint(bar)

    bar.leaveEvent(QEvent(QEvent.Type.Leave))
    qtbot.waitUntil(lambda: bar.hover == 0.0, timeout=2000)


def escape() -> QKeyEvent:
    return QKeyEvent(
        QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier
    )


def test_escape_faehrt_ein(qtbot):
    host = make(qtbot)
    prompt = host.prompt

    # Eingefahren geht Escape das Feld nichts an.
    assert not prompt.eventFilter(prompt.text, escape())

    prompt.expand()
    settle(qtbot, host)
    assert prompt.eventFilter(prompt.text, escape()), "Escape wird hier verbraucht"
    assert not prompt.is_expanded()


def test_rahmen_wird_hell_unter_der_maus_und_beim_tippen(qtbot, paint, monkeypatch):
    host = make(qtbot)
    prompt = host.prompt
    # Andere Tests bewegen den echten Zeiger; er kann noch über dem Feld stehen.
    monkeypatch.setattr(prompt, "underMouse", lambda: False)
    assert prompt.bright == 0.0

    prompt.text.setFocus()
    prompt._update_bright()
    qtbot.waitUntil(lambda: prompt.bright == 1.0, timeout=3000)
    paint(prompt)

    prompt.text.clearFocus()
    prompt._update_bright()
    qtbot.waitUntil(lambda: prompt.bright == 0.0, timeout=3000)


def test_leisten_sitzen_ueber_und_unter_dem_text(qtbot):
    host = make(qtbot)
    prompt = host.prompt

    rahmen = prompt._frame_rect()
    oben = prompt.top_bar.geometry()
    unten = prompt.bottom_bar.geometry()
    text = prompt.text.geometry()

    assert rahmen.contains(oben) and rahmen.contains(unten)
    assert oben.width() == text.width() == unten.width(), "alle drei gleich breit"
    assert oben.y() + oben.height() <= text.y(), "die obere Leiste liegt über dem Text"
    assert text.y() + text.height() <= unten.y(), "die untere darunter"


def test_scrollbar_ist_das_gluehende_band(qtbot):
    host = make(qtbot)
    balken = host.prompt.text.verticalScrollBar()

    assert isinstance(balken, HaloScrollBar)
    assert isinstance(balken, QScrollBar)
    assert balken.sizeHint().width() == HaloScrollBar.THICKNESS


def test_ohne_stopp_widget_bis_zum_fensterboden(qtbot):
    host = make(qtbot)
    prompt = host.prompt

    prompt.set_expand_stop(None)
    prompt.expand()
    settle(qtbot, host)

    assert prompt.y() + prompt.height() == host.height()


def test_ohne_bewegung_sitzt_es_sofort(qtbot):
    class Sofort(HaloPromptBox):
        GROW_MS = 0

    host = Host(cls=Sofort)
    qtbot.addWidget(host)
    host.show()
    qtbot.waitExposed(host)

    host.prompt.expand()
    knopf_oben = host.stop.mapTo(host, QPoint(0, 0)).y()
    assert host.prompt.y() + host.prompt.height() == knopf_oben


def test_keine_maptowarnung_beim_aufbau_vor_dem_layout(qtbot):
    """Das Feld entsteht, bevor das Layout mit dem Platzhalter am Fenster hängt."""
    from PyQt6.QtCore import qInstallMessageHandler

    messages = []
    previous = qInstallMessageHandler(lambda mode, ctx, msg: messages.append(msg))
    try:
        window = QWidget()
        qtbot.addWidget(window)
        column = QVBoxLayout()          # noch ohne Fenster
        slot = QWidget()
        column.addWidget(slot)
        stop = QPushButton("Generate")
        column.addWidget(stop)

        prompt = HaloPromptBox(slot, window)
        prompt.set_expand_stop(stop)
        window.setLayout(column)        # erst jetzt kommt das Layout ans Fenster
        window.resize(300, 300)
        window.show()
        qtbot.waitExposed(window)
        qtbot.wait(20)                  # nachgereichtes sync_geometry()
    finally:
        qInstallMessageHandler(previous)

    assert not [m for m in messages if "mapTo" in m]
    assert prompt.geometry().topLeft() == slot.mapTo(window, QPoint(0, 0))


# ----------------------------------------------------------------------
# Über das ganze Fenster, Schriftgröße
# ----------------------------------------------------------------------

def fertig(qtbot, prompt, ausgefahren: bool) -> None:
    ziel = 1.0 if ausgefahren else 0.0
    qtbot.waitUntil(
        lambda: prompt.openness == ziel
        and prompt._grow_anim.state() != prompt._grow_anim.State.Running
        and prompt._open_anim.state() != prompt._open_anim.State.Running, timeout=3000
    )


def drehen(prompt, rastungen: float, taste, waagerecht: bool = False) -> None:
    delta = round(120 * rastungen)
    winkel = QPoint(delta, 0) if waagerecht else QPoint(0, delta)
    flaeche = prompt.text.viewport()
    event = QWheelEvent(QPointF(20, 20), QPointF(flaeche.mapToGlobal(QPoint(20, 20))), QPoint(0, 0),
                        winkel, Qt.MouseButton.NoButton, taste, Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(flaeche, event)


def test_deckt_das_ganze_fenster_zu_und_escape_faehrt_ein(qtbot, paint):
    host = make(qtbot)
    prompt = host.prompt
    prompt.set_expand_over(host)
    prompt.setPlainText("klein")
    prompt.expand()
    fertig(qtbot, prompt, True)
    assert prompt.geometry() == host.rect()
    assert prompt._frame_rect() == host.rect().adjusted(12, 12, -12, -12)
    paint(prompt)

    host.resize(560, 440)                       # folgt dem Fenster
    assert prompt.geometry() == host.rect()

    prompt.text.insertPlainText("groß ")
    qtbot.keyClick(prompt.text, Qt.Key.Key_Escape)
    fertig(qtbot, prompt, False)
    assert prompt.geometry() == slot_rect(host)
    assert prompt.toPlainText() == "groß klein"     # Änderungen sind einfach da
    assert prompt._frame_rect().x() == prompt.ROOM


def test_schrift_waechst_mit_und_geht_zurueck(qtbot):
    host = make(qtbot)
    prompt = host.prompt
    klein = prompt._points(False)
    prompt.expand()
    fertig(qtbot, prompt, True)
    assert prompt.text.font().pointSizeF() == prompt.LARGE_FONT_PT
    prompt.collapse()
    fertig(qtbot, prompt, False)
    assert abs(prompt.text.font().pointSizeF() - klein) < 0.02


@pytest.mark.parametrize("taste, waagerecht", [
    (Qt.KeyboardModifier.AltModifier, True),        # so meldet Qt Alt + Mausrad
    (Qt.KeyboardModifier.AltModifier, False),
    (Qt.KeyboardModifier.ControlModifier, False),
])
def test_mausrad_aendert_nur_die_groesse_des_zustands(qtbot, taste, waagerecht):
    host = make(qtbot)
    prompt = host.prompt
    prompt.set_font_size(10, expanded=False)
    prompt.expand()
    fertig(qtbot, prompt, True)
    with qtbot.waitSignal(prompt.font_size_changed) as signal:
        drehen(prompt, 2, taste, waagerecht)
    assert signal.args == [True, 18]
    assert prompt.text.font().pointSizeF() == 18
    assert prompt.font_size(expanded=False) == 10


def test_strg_null_grenzen_und_teilrastungen(qtbot):
    strg = Qt.KeyboardModifier.ControlModifier
    host = make(qtbot)
    prompt = host.prompt
    prompt.set_font_size(10)
    drehen(prompt, 0.5, strg)
    assert prompt.font_size() == 10
    drehen(prompt, 0.5, strg)
    assert prompt.font_size() == 11
    drehen(prompt, 100, strg)
    assert prompt.font_size() == prompt.MAX_FONT_PT
    drehen(prompt, -100, strg)
    assert prompt.font_size() == prompt.MIN_FONT_PT
    qtbot.keyClick(prompt.text, Qt.Key.Key_0, strg)
    assert prompt.font_size() == 0


def test_mausrad_ohne_taste_scrollt_weiter(qtbot):
    host = make(qtbot)
    prompt = host.prompt
    prompt.setPlainText("\n".join(str(i) for i in range(100)))
    drehen(prompt, -1, Qt.KeyboardModifier.NoModifier)
    assert prompt.text.verticalScrollBar().value() > 0
    assert prompt.font_size() == 0


def test_textstelle_bleibt_beim_umschalten_oben(qtbot):
    host = make(qtbot)
    prompt = host.prompt
    prompt.set_expand_over(host)
    prompt.setPlainText("\n".join(f"{i} " + "Wort " * 40 for i in range(80)))
    prompt.text.verticalScrollBar().setValue(prompt.text.document().findBlockByNumber(40).firstLineNumber())
    assert prompt.text.firstVisibleBlock().blockNumber() == 40
    prompt.expand()
    fertig(qtbot, prompt, True)
    assert prompt.text.firstVisibleBlock().blockNumber() == 40
    prompt.collapse()
    fertig(qtbot, prompt, False)
    assert prompt.text.firstVisibleBlock().blockNumber() == 40


def test_schreibmarke_bleibt_nach_dem_einfahren_sichtbar(qtbot):
    host = make(qtbot)
    prompt = host.prompt
    prompt.set_expand_over(host)
    prompt.setPlainText("\n".join(str(i) for i in range(12)))
    prompt.expand()
    fertig(qtbot, prompt, True)
    prompt.text.moveCursor(QTextCursor.MoveOperation.End)
    prompt.collapse()
    fertig(qtbot, prompt, False)
    assert prompt.text.viewport().rect().contains(prompt.text.cursorRect().center())


# ----------------------------------------------------------------------
# Suche
# ----------------------------------------------------------------------

STRG = Qt.KeyboardModifier.ControlModifier
UMSCHALT = Qt.KeyboardModifier.ShiftModifier


def ausgefahren_mit(qtbot, inhalt: str) -> Host:
    host = make(qtbot)
    host.prompt.set_expand_over(host)
    host.prompt.setPlainText(inhalt)
    host.prompt.expand()
    fertig(qtbot, host.prompt, True)
    return host


def test_suche_findet_zaehlt_und_laeuft_im_kreis(qtbot, paint):
    host = ausgefahren_mit(qtbot, "Krone und krone\nohne\nKRONE")
    prompt, suche = host.prompt, host.prompt.search
    qtbot.keyClick(prompt.text, Qt.Key.Key_F, STRG)
    assert suche.is_open()
    assert suche.geometry().bottom() < prompt.text.geometry().top()
    qtbot.keyClicks(suche.field, "krone")
    paint(prompt)

    def stelle():
        return prompt.text.textCursor().selectionStart(), suche.count_label.text()

    assert len(prompt.text.extraSelections()) == 3
    assert stelle() == (0, "1 / 3")
    qtbot.keyClick(suche.field, Qt.Key.Key_Return)
    assert stelle() == (10, "2 / 3")
    qtbot.keyClick(suche.field, Qt.Key.Key_F3)
    assert stelle() == (21, "3 / 3")
    qtbot.keyClick(suche.field, Qt.Key.Key_Return)
    assert stelle() == (0, "1 / 3")
    qtbot.keyClick(suche.field, Qt.Key.Key_Return, UMSCHALT)
    assert stelle() == (21, "3 / 3")
    assert prompt.toPlainText() == "Krone und krone\nohne\nKRONE"


def test_escape_schliesst_erst_die_suche_dann_das_feld(qtbot):
    host = ausgefahren_mit(qtbot, "eins zwei")
    prompt, suche = host.prompt, host.prompt.search
    qtbot.keyClick(prompt.text, Qt.Key.Key_F, STRG)
    qtbot.keyClicks(suche.field, "zwei")
    qtbot.keyClick(suche.field, Qt.Key.Key_Escape)
    assert not suche.is_open() and prompt.is_expanded()
    assert prompt.text.extraSelections() == []
    assert prompt.text.textCursor().selectedText() == "zwei"
    qtbot.keyClick(prompt.text, Qt.Key.Key_Escape)
    assert not prompt.is_expanded()


def test_suche_nur_ausgefahren_und_schliesst_beim_einfahren(qtbot):
    host = make(qtbot)
    prompt = host.prompt
    qtbot.keyClick(prompt.text, Qt.Key.Key_F, STRG)
    assert not prompt.search.is_open()
    prompt.expand()
    prompt.open_search()
    prompt.collapse()
    assert not prompt.search.is_open()


def test_suche_uebernimmt_markierung_und_folgt_dem_text(qtbot):
    host = ausgefahren_mit(qtbot, "rot blau rot")
    prompt, suche = host.prompt, host.prompt.search
    cursor = prompt.text.textCursor()
    cursor.setPosition(9)
    cursor.setPosition(12, QTextCursor.MoveMode.KeepAnchor)
    prompt.text.setTextCursor(cursor)
    prompt.open_search()
    assert suche.field.text() == "rot"
    assert suche.count_label.text() == "2 / 2"

    prompt.setPlainText("nur noch ein rot")
    assert len(prompt.text.extraSelections()) == 1
    suche.field.setText("grün")
    assert suche.count_label.text() == "0 / 0"
    assert suche.field.alert_color() is not None
    suche.field.setText("")
    assert suche.field.alert_color() is None and suche.count_label.text() == ""


def test_suche_scrollt_zum_treffer(qtbot):
    host = ausgefahren_mit(qtbot, "\n".join(f"Zeile {i}" for i in range(200)))
    prompt = host.prompt
    prompt.open_search()
    prompt.search.field.setText("Zeile 150")
    assert prompt.text.viewport().rect().contains(prompt.text.cursorRect().center())


# ----------------------------------------------------------------------
# Doppelklick
# ----------------------------------------------------------------------

def test_doppelklick_faehrt_aus_ohne_etwas_zu_markieren(qtbot):
    host = make(qtbot)
    prompt = host.prompt
    prompt.setPlainText("Leuchtturm im Nebel")
    flaeche = prompt.text.viewport()
    qtbot.mouseClick(flaeche, Qt.MouseButton.LeftButton, pos=QPoint(20, 10))
    assert not prompt.is_expanded()
    qtbot.mouseDClick(flaeche, Qt.MouseButton.LeftButton, pos=QPoint(20, 10))
    assert prompt.is_expanded()
    assert not prompt.text.textCursor().hasSelection()

    # Ausgefahren markiert der Doppelklick ein Wort und fährt nicht ein.
    fertig(qtbot, prompt, True)
    qtbot.mouseDClick(flaeche, Qt.MouseButton.LeftButton, pos=QPoint(20, 10))
    assert prompt.is_expanded()
    assert prompt.text.textCursor().selectedText() == "Leuchtturm"


def test_doppelklick_nur_mit_links(qtbot):
    host = make(qtbot)
    qtbot.mouseDClick(host.prompt.text.viewport(), Qt.MouseButton.RightButton)
    assert not host.prompt.is_expanded()
