import pytest
from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt6.QtGui import QColor, QImage, QPalette
from PyQt6.QtWidgets import QWidget

from qt_controls_pyrs import ReferenceStrip, ReferenceThumb
from qt_controls_pyrs.referencestrip import LEFT, RIGHT

THUMBS = 16                 # wie im APIImageGenerator: die größte Höchstzahl der Modelle
WIDTH = 640                 # 6 Karten à 100 px + 5 Lücken à 8 px


@pytest.fixture
def bilddatei(tmp_path):
    bild = QImage(80, 60, QImage.Format.Format_ARGB32)
    bild.fill(QColor("#3366cc"))
    pfad = tmp_path / "referenz.png"
    assert bild.save(str(pfad))
    return str(pfad)


def make(qtbot) -> ReferenceStrip:
    strip = ReferenceStrip(visible_count=6)
    strip.SCROLL_MS = 0                       # in Tests ohne Animation
    for index in range(THUMBS):
        strip.add_thumb(ReferenceThumb(index, ""))    # ohne Key: kein Upload
    strip.resize(WIDTH, strip.height())
    qtbot.addWidget(strip)
    strip.show()
    qtbot.waitExposed(strip)
    return strip


def fill(strip: ReferenceStrip, bild: str, *indices: int) -> None:
    for index in indices:
        strip.thumbs()[index].set_image(bild)


def shown(strip: ReferenceStrip) -> list[int]:
    return [i for i, thumb in enumerate(strip.thumbs()) if not thumb.isHidden()]


def senden(widget, kind, global_pos: QPointF, button) -> None:
    """Ein Maus-Ereignis direkt an widget, mit gehaltener linker Taste bei Bewegungen."""
    from PyQt6.QtGui import QMouseEvent
    from PyQt6.QtWidgets import QApplication

    if kind == QEvent.Type.MouseButtonRelease:
        held = Qt.MouseButton.NoButton
    else:
        held = Qt.MouseButton.LeftButton
    local = QPointF(widget.mapFromGlobal(global_pos.toPoint()))
    event = QMouseEvent(kind, local, global_pos, button, held, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(widget, event)


# ----------------------------------------------------------------------
# Wie viele Plätze
# ----------------------------------------------------------------------

def test_sechs_plaetze_auf_der_vollen_breite(qtbot):
    strip = make(qtbot)
    assert shown(strip) == [0, 1, 2, 3, 4, 5]
    assert [thumb.x() for thumb in strip.thumbs()[:6]] == [0, 108, 216, 324, 432, 540]
    assert strip.max_offset() == 0
    assert not strip.is_expanded()


def test_vier_bilder_erweitern_noch_nicht(qtbot, bilddatei):
    strip = make(qtbot)
    fill(strip, bilddatei, 0, 1, 2, 3)
    assert not strip.is_expanded()
    assert strip.max_offset() == 0


def test_fuenf_bilder_irgendwo_erweitern_bis_zur_hoechstzahl(qtbot, bilddatei):
    strip = make(qtbot)
    fill(strip, bilddatei, 0, 1, 2, 5, 3)       # Platz 5 bleibt frei — es zählt die Anzahl
    assert strip.is_expanded()
    assert strip.shown_count() == THUMBS
    assert strip.max_offset() == (THUMBS - 1) * 108 + 100 - WIDTH


def test_erweitert_nur_bis_zur_hoechstzahl_des_modells(qtbot, bilddatei):
    strip = make(qtbot)
    strip.set_available(10)
    fill(strip, bilddatei, 0, 1, 2, 3, 4)
    assert strip.shown_count() == 10
    assert [thumb.isEnabled() for thumb in strip.thumbs()] == [i < 10 for i in range(THUMBS)]


def test_kleine_hoechstzahl_bleibt_bei_sechs_plaetzen(qtbot, bilddatei):
    strip = make(qtbot)
    strip.set_available(5)                      # z.B. Grok: 5 Referenzbilder
    fill(strip, bilddatei, 0, 1, 2, 3, 4)
    assert strip.shown_count() == 6
    assert strip.max_offset() == 0
    assert not strip.thumbs()[5].isEnabled()


def test_zurueck_auf_sechs_wenn_weniger_belegt(qtbot, bilddatei):
    strip = make(qtbot)
    fill(strip, bilddatei, 0, 1, 2, 3, 4)
    assert strip.is_expanded()
    strip.thumbs()[4].clear()
    assert not strip.is_expanded()
    assert shown(strip) == [0, 1, 2, 3, 4, 5]
    assert strip.offset == 0


def test_bleibt_erweitert_solange_hinter_platz_sechs_ein_bild_liegt(qtbot, bilddatei):
    strip = make(qtbot)
    fill(strip, bilddatei, 0, 1, 2, 3, 4, 5, 6)
    for index in (0, 1, 2, 3):
        strip.thumbs()[index].clear()
    assert strip.is_expanded()                   # Platz 7 hat noch ein Bild


# ----------------------------------------------------------------------
# Scrollen
# ----------------------------------------------------------------------

def test_laeuft_mit_zum_naechsten_freien_platz(qtbot, bilddatei):
    strip = make(qtbot)
    fill(strip, bilddatei, 0, 1, 2, 3, 4, 5)
    # Der nächste freie Platz ist der 7. (Index 6): ganz zu sehen, rechts bündig.
    assert strip.offset == 6 * 108 + 100 - WIDTH


def drehen(strip: ReferenceStrip, rastungen: int):
    """Mausrad über der Leiste: positive Rastungen nach unten (= weiter nach rechts)."""
    from PyQt6.QtGui import QWheelEvent
    from PyQt6.QtWidgets import QApplication

    position = QPointF(300, 50)
    event = QWheelEvent(position, QPointF(strip.mapToGlobal(position.toPoint())), QPoint(0, 0),
                        QPoint(0, -120 * rastungen), Qt.MouseButton.NoButton,
                        Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(strip, event)
    return event


def test_mausrad_scrollt_um_eine_miniatur(qtbot, bilddatei):
    strip = make(qtbot)
    fill(strip, bilddatei, 0, 1, 2, 3, 4)
    drehen(strip, 1)
    assert strip.offset == 108
    drehen(strip, -5)
    assert strip.offset == 0


def test_ohne_erweiterung_nimmt_die_leiste_das_mausrad_nicht(qtbot):
    # Nicht scrollbar: das Mausrad bleibt für die Elternfenster übrig.
    strip = make(qtbot)
    event = drehen(strip, 1)
    assert not event.isAccepted()
    assert strip.offset == 0


def test_ziehen_an_einer_karte_verschiebt_ohne_dialog(qtbot, bilddatei, monkeypatch):
    strip = make(qtbot)
    fill(strip, bilddatei, 0, 1, 2, 3, 4)
    dialoge = []
    for thumb in strip.thumbs():
        monkeypatch.setattr(thumb, "load_image_dialog", lambda: dialoge.append(1))

    karte = strip.thumbs()[5]                     # leer: Klick öffnet sonst den Dialog
    # Nach dem Drücken hält die Karte die Maus fest und bekommt alle Bewegungen,
    # auch wenn sie dabei selbst mitwandert. Gerechnet wird in Bildschirmkoordinaten.
    start = QPointF(karte.mapToGlobal(QPoint(80, 50)))
    senden(karte, QEvent.Type.MouseButtonPress, start, Qt.MouseButton.LeftButton)
    senden(karte, QEvent.Type.MouseMove, start - QPointF(40, 0), Qt.MouseButton.NoButton)
    senden(karte, QEvent.Type.MouseMove, start - QPointF(70, 0), Qt.MouseButton.NoButton)
    senden(karte, QEvent.Type.MouseButtonRelease, start - QPointF(70, 0), Qt.MouseButton.LeftButton)

    assert strip.offset == 70
    assert dialoge == []


def test_klick_ohne_ziehen_oeffnet_weiter_den_dialog(qtbot, bilddatei, monkeypatch):
    strip = make(qtbot)
    dialoge = []
    monkeypatch.setattr(strip.thumbs()[2], "load_image_dialog", lambda: dialoge.append(1))
    qtbot.mouseClick(strip.thumbs()[2], Qt.MouseButton.LeftButton, pos=QPoint(50, 50))
    assert dialoge == [1]


# ----------------------------------------------------------------------
# Randbereiche mit Dreieck
# ----------------------------------------------------------------------

def test_randbereich_nur_wo_es_weitergeht(qtbot, bilddatei):
    strip = make(qtbot)
    zones = strip._zones
    assert zones.isHidden()                       # nicht scrollbar: keine Schablone

    fill(strip, bilddatei, 0, 1, 2, 3, 4)
    strip.scroll_to(0, animated=False)
    assert zones.active_directions() == [RIGHT]
    strip.scroll_to(200, animated=False)
    assert zones.active_directions() == [LEFT, RIGHT]
    strip.scroll_to(strip.max_offset(), animated=False)
    assert zones.active_directions() == [LEFT]


def test_randbereich_reicht_bis_zur_mitte_der_fuenften_karte(qtbot, bilddatei):
    strip = make(qtbot)
    fill(strip, bilddatei, 0, 1, 2, 3, 4)
    strip.scroll_to(200, animated=False)
    rechts = strip._zones.zone_rect(RIGHT)
    links = strip._zones.zone_rect(LEFT)
    assert (rechts.left(), rechts.right()) == (432 + 50, WIDTH)     # Mitte Karte 5 .. Rand
    assert (links.left(), links.right()) == (0, 108 + 50)           # Rand .. Mitte Karte 2

    spitze = strip._zones.triangle(RIGHT)
    assert spitze[1] == QPointF(WIDTH, 50)                          # Spitze außen, mittig
    assert spitze[0].x() == spitze[2].x() == 482                    # Grundseite innen


def test_randbereich_ist_einstellbar(qtbot, bilddatei):
    strip = make(qtbot)
    strip.ARROW_ZONE = 1.0
    fill(strip, bilddatei, 0, 1, 2, 3, 4)
    assert strip._zones.zone_rect(RIGHT).left() == 540 - 4          # bis in die Lücke vor Karte 6


def test_klick_ins_dreieck_scrollt_bis_ans_ende(qtbot, bilddatei, monkeypatch):
    strip = make(qtbot)
    fill(strip, bilddatei, 0, 1, 2, 3, 4)
    strip.scroll_to(0, animated=False)
    dialoge = []
    for thumb in strip.thumbs():
        monkeypatch.setattr(thumb, "load_image_dialog", lambda: dialoge.append(1))

    qtbot.mouseClick(strip._zones, Qt.MouseButton.LeftButton, pos=QPoint(WIDTH - 20, 50))
    assert strip.offset == strip.max_offset()
    assert dialoge == []                          # die Karte darunter bekam den Klick nicht

    qtbot.mouseClick(strip._zones, Qt.MouseButton.LeftButton, pos=QPoint(20, 50))
    assert strip.offset == 0


def test_schablone_dunkel_ohne_licht_offen_im_lichtkegel(qtbot, bilddatei):
    strip = make(qtbot)
    fill(strip, bilddatei, 0, 1, 2, 3, 4, 5)      # Karte 6 hat ein (blaues) Bild
    strip.scroll_to(0, animated=False)
    zones = strip._zones
    window = strip.palette().color(QPalette.ColorRole.Window)

    def pixel(x, y):
        return QColor(strip.grab().toImage().pixel(x, y))

    # Ohne Licht: im Dreieck nur Fensterfarbe, die Karte darunter verdeckt
    zones._light = 0.0
    zones.update()
    assert pixel(WIDTH - 40, 50) == window

    # Licht genau dort: im Dreieck sieht man die Karte (blaues Bild)
    zones._light_pos = QPointF(WIDTH - 40, 50)
    zones._light = 1.0
    zones.update()
    offen = pixel(WIDTH - 40, 50)
    assert offen != window and offen.blue() > offen.red()

    # Außerhalb des Dreiecks bleibt es hart zu, auch im Licht
    assert pixel(WIDTH - 40, 5) == window


def test_zeichnen_ohne_fehler(qtbot, bilddatei, paint):
    strip = make(qtbot)
    paint(strip)
    fill(strip, bilddatei, 0, 1, 2, 3, 4)
    strip.scroll_to(300, animated=False)
    strip._zones.set_light(QPointF(strip.mapToGlobal(QPoint(600, 40))))
    paint(strip)


def test_miniaturen_leuchten_gemeinsam(qtbot):
    strip = make(qtbot)
    familie = strip.thumbs()[0]._family()
    assert set(familie) == set(strip.thumbs())


def test_leere_leiste(qtbot):
    strip = ReferenceStrip()
    qtbot.addWidget(strip)
    strip.resize(300, 110)
    strip.show()
    assert strip.max_offset() == 0
    assert strip.sizeHint().width() > 0
    assert isinstance(strip, QWidget)


def test_karten_leuchten_nicht_ohne_mausbewegung(qtbot, bilddatei):
    """Aufbau und Umordnen dürfen das Licht nicht einschalten, auch wenn der Zeiger dort steht."""
    strip = make(qtbot)
    strip.set_available(8)
    strip.set_available(16)
    qtbot.wait(ReferenceThumb.GLOW_MS + 50)
    assert all(thumb.glow == 0.0 for thumb in strip.thumbs())


def test_leiste_wird_sofort_freigegeben_nicht_erst_vom_zyklus_sammler():
    """Hielten sich Leiste und Animation/Schablone gegenseitig fest, räumte Python
    sie erst irgendwann per Zyklus-Sammler ab — womöglich mitten im Zeichnen einer
    Miniatur, was abstürzt. Ohne Zyklus ist sie mit dem letzten Verweis weg."""
    import gc
    import weakref

    gc.disable()
    try:
        strip = ReferenceStrip()
        for index in range(3):
            strip.add_thumb(ReferenceThumb(index, ""))
        strip.scroll_to(10)                       # Animationen einmal benutzt
        verweis = weakref.ref(strip)
        del strip
        assert verweis() is None
    finally:
        gc.enable()
