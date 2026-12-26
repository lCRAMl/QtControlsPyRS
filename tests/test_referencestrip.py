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
    assert [thumb.x() for thumb in strip.thumbs()[:6]] == [0, 108, 216, 324, 432, 540]


@pytest.mark.parametrize("hoechstzahl", [1, 3, 6, 10, 16])
def test_genau_so_viele_plaetze_wie_erlaubt(qtbot, hoechstzahl):
    strip = make(qtbot)
    strip.set_available(hoechstzahl)
    assert shown(strip) == list(range(hoechstzahl))
    assert strip.is_expanded() == (hoechstzahl > 6)
    assert strip.max_offset() == max(0, hoechstzahl - 6) * 108


def test_belegte_ueber_der_hoechstzahl_bleiben_gesperrt_sichtbar(qtbot, bilddatei):
    strip = make(qtbot)
    fill(strip, bilddatei, 9)
    strip.set_available(3)
    assert shown(strip) == [0, 1, 2, 9]
    assert strip.thumbs()[9].x() == 3 * 108          # rückt an die erlaubten heran
    assert not strip.thumbs()[9].isEnabled()
    strip.thumbs()[9].clear()
    assert shown(strip) == [0, 1, 2]


@pytest.mark.parametrize("breite, spalten", [(640, 6), (600, 5), (360, 3), (150, 1)])
def test_schmale_leiste_zeigt_weniger_statt_zu_ueberlappen(qtbot, breite, spalten):
    strip = make(qtbot)
    strip.set_available(10)
    strip.resize(breite, strip.height())
    x = [thumb.x() for thumb in strip.thumbs()[:10]]
    assert all(rechts - links >= 100 for links, rechts in zip(x, x[1:]))
    assert sum(links + 100 <= breite for links in x) == spalten
    strip.scroll_to(strip.max_offset(), animated=False)
    letzte = strip.thumbs()[9]
    assert letzte.mapTo(strip, QPoint(0, 0)).x() + 100 <= breite      # auch die letzte ganz


def test_schmale_leiste_laesst_die_mittlere_karte_anklickbar(qtbot):
    strip = make(qtbot)
    strip.resize(360, strip.height())                # drei Spalten
    strip.scroll_to(4 * strip._pitch(), animated=False)
    assert strip._zones.active_directions() == [LEFT, RIGHT]
    karte = strip.thumbs()[5]
    for x in (1, 50, 98):
        assert strip._zones.direction_at(QPointF(karte.mapTo(strip, QPoint(x, 50)))) is None


def test_andere_breite_behaelt_die_linke_miniatur(qtbot):
    strip = make(qtbot)
    strip.scroll_to(3 * 108, animated=False)
    strip.resize(WIDTH + 100, strip.height())
    assert strip.offset == pytest.approx(3 * 128)


# ----------------------------------------------------------------------
# Scrollen
# ----------------------------------------------------------------------

def test_laeuft_mit_zum_naechsten_freien_platz(qtbot, bilddatei):
    strip = make(qtbot)
    fill(strip, bilddatei, 0, 1, 2, 3, 4, 5)
    # Der nächste freie Platz (Index 6) liegt neben dem rechten Randbereich.
    assert strip.offset == 3 * 108
    karte = strip.thumbs()[6]
    mitte = QPointF(karte.mapTo(strip, QPoint(50, 50)))
    assert strip._zones.direction_at(mitte) is None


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
    drehen(strip, 1)
    assert strip.offset == 108
    drehen(strip, -5)
    assert strip.offset == 0


def test_ohne_erweiterung_nimmt_die_leiste_das_mausrad_nicht(qtbot):
    # Nicht scrollbar: das Mausrad bleibt für die Elternfenster übrig.
    strip = make(qtbot)
    strip.set_available(6)
    event = drehen(strip, 1)
    assert not event.isAccepted()
    assert strip.offset == 0


def test_ziehen_an_einer_karte_verschiebt_ohne_dialog(qtbot, bilddatei, monkeypatch):
    strip = make(qtbot)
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

    assert strip.offset == 108                    # eingerastet auf ganze Miniaturen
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
    strip.set_available(6)
    assert zones.isHidden()                       # nicht scrollbar: keine Randbereiche

    strip.set_available(16)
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


def test_klick_auf_den_rand_scrollt_zwei_miniaturen(qtbot, monkeypatch):
    strip = make(qtbot)
    dialoge = []
    for thumb in strip.thumbs():
        monkeypatch.setattr(thumb, "load_image_dialog", lambda: dialoge.append(1))

    qtbot.mouseClick(strip._zones, Qt.MouseButton.LeftButton, pos=QPoint(WIDTH - 20, 50))
    assert strip.offset == 2 * 108
    qtbot.mouseClick(strip._zones, Qt.MouseButton.LeftButton, pos=QPoint(WIDTH - 20, 50))
    assert strip.offset == 4 * 108
    qtbot.mouseClick(strip._zones, Qt.MouseButton.LeftButton, pos=QPoint(20, 50))
    assert strip.offset == 2 * 108
    assert dialoge == []                          # die Karte darunter bekam den Klick nicht


def test_schnelle_klicks_waehrend_der_animation_zaehlen_alle(qtbot):
    strip = make(qtbot)
    strip.SCROLL_MS = 300
    strip.scroll_by(2)
    strip.scroll_by(2)
    qtbot.waitUntil(lambda: strip.offset == 4 * 108, timeout=2000)


def test_ohne_maus_ist_alles_unverdeckt_mit_maus_nur_ihr_rand_dunkel(qtbot, bilddatei):
    strip = make(qtbot)
    fill(strip, bilddatei, *range(THUMBS))
    strip.scroll_to(2 * 108, animated=False)
    zones = strip._zones
    zones.clear_pointer()
    qtbot.waitUntil(lambda: zones.shade(LEFT) == zones.shade(RIGHT) == 0.0)
    window = strip.palette().color(QPalette.ColorRole.Window)

    zones.hide()
    ohne_rand = strip.grab().toImage()
    zones.show()
    assert strip.grab().toImage() == ohne_rand    # in Ruhe verdeckt der Rand nichts

    zones.set_pointer(QPointF(strip.mapToGlobal(QPoint(WIDTH - 40, 50))))
    qtbot.waitUntil(lambda: zones.shade(RIGHT) == 1.0)
    assert zones.shade(LEFT) == 0.0
    bild = strip.grab().toImage()
    assert QColor(bild.pixel(WIDTH - 40, 5)) == window              # neben dem Dreieck
    assert bild.pixel(WIDTH - 60, 50) == ohne_rand.pixel(WIDTH - 60, 50)   # im Dreieck
    assert bild.pixel(40, 5) == ohne_rand.pixel(40, 5)              # anderer Rand

    zones.set_pointer(QPointF(strip.mapToGlobal(QPoint(300, 50))))  # Mitte
    qtbot.waitUntil(lambda: zones.shade(RIGHT) == 0.0)


def test_zeichnen_ohne_fehler(qtbot, bilddatei, paint):
    strip = make(qtbot)
    paint(strip)
    fill(strip, bilddatei, 0, 1, 2, 3, 4)
    strip.scroll_to(300, animated=False)
    strip._zones.set_pointer(QPointF(strip.mapToGlobal(QPoint(600, 40))))
    strip._zones._shade[RIGHT] = 0.5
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
