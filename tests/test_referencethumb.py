import pytest
from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QFileDialog, QHBoxLayout, QWidget

from qt_controls_pyrs import ReferenceThumb


@pytest.fixture
def bilddatei(tmp_path):
    bild = QImage(80, 60, QImage.Format.Format_ARGB32)
    bild.fill(QColor("#3366cc"))
    pfad = tmp_path / "referenz.png"
    assert bild.save(str(pfad))
    return str(pfad)


def make(qtbot, api_key: str = "") -> ReferenceThumb:
    thumb = ReferenceThumb(2, api_key)
    qtbot.addWidget(thumb)
    thumb.show()
    qtbot.waitExposed(thumb)
    return thumb


def make_paar(qtbot) -> tuple[QWidget, ReferenceThumb, ReferenceThumb]:
    """Zwei Miniaturen nebeneinander, wie in einem Feld aus mehreren."""
    host = QWidget()
    layout = QHBoxLayout(host)
    erste, zweite = ReferenceThumb(0, ""), ReferenceThumb(1, "")
    layout.addWidget(erste)
    layout.addWidget(zweite)
    qtbot.addWidget(host)
    host.show()
    qtbot.waitExposed(host)
    return host, erste, zweite


def test_leerer_zustand(qtbot, paint):
    thumb = make(qtbot)

    assert thumb.upload_url is None
    assert not thumb.has_image()
    assert not thumb.overlay.isVisible()
    assert thumb.size().width() == ReferenceThumb.THUMB_SIZE
    paint(thumb)


def test_bild_setzen_zeigt_die_vorschau(qtbot, paint, bilddatei):
    thumb = make(qtbot)

    thumb.set_image(bilddatei)

    assert thumb.has_image()
    assert not thumb.pixmap().isNull()
    # Die Decke kommt erst, wenn die Maus darauf steht.
    assert not thumb.overlay.isVisible()
    paint(thumb)


def test_decke_kommt_nur_mit_bild(qtbot, paint, bilddatei):
    thumb = make(qtbot)

    thumb.pointer_entered()
    assert not thumb.overlay.isVisible(), "leer gibt es nichts wegzunehmen"

    thumb.set_image(bilddatei)
    thumb.pointer_entered()
    assert thumb.overlay.isVisible()
    paint(thumb)


def test_das_x_dreht_sich_aus(qtbot, bilddatei):
    thumb = make(qtbot)
    thumb.set_image(bilddatei)

    thumb.pointer_entered()
    knopf = thumb.overlay.button

    # Erst dreht es schnell, dann steht es still.
    qtbot.waitUntil(lambda: knopf.spin > 0.0, timeout=1000)
    qtbot.waitUntil(
        lambda: knopf.spin == 360.0 * knopf.SPIN_TURNS,
        timeout=3000,
    )


def test_underMouse_allein_entscheidet_nicht(qtbot, monkeypatch):
    """Der Fall aus der Anwendung: Bild waehlen, Dialog zu, Zeiger woanders.

    Nach einem modalen Dialog meldet Qt weiter `underMouse`, obwohl der Zeiger
    laengst woanders steht — ein Leave kommt dafuer nie. Deshalb fragt die Karte
    zusaetzlich nach, wo der Zeiger wirklich ist.
    """
    thumb = make(qtbot)

    monkeypatch.setattr(ReferenceThumb, "_under_cursor", lambda self: False)
    assert not thumb._pointer_over()

    # Fuer den Weg auf die eigene Decke bleibt die grosszuegige Pruefung.
    monkeypatch.setattr(ReferenceThumb, "_under_cursor", lambda self: True)
    assert thumb._pointer_inside()


def test_sync_nimmt_decke_und_hover_zurueck(qtbot, paint, bilddatei, monkeypatch):
    thumb = make(qtbot)
    thumb.set_image(bilddatei)
    thumb.pointer_entered()
    assert thumb.overlay.isVisible()

    monkeypatch.setattr(ReferenceThumb, "_under_cursor", lambda self: False)
    thumb._sync_pointer()

    # Beides laeuft zurueck: die Decke blendet aus, die Karte waechst wieder.
    assert thumb.overlay._anim.endValue() == 0.0
    assert thumb._hover_anim.endValue() == 0.0
    assert thumb._glow_anim.endValue() == 0.0
    paint(thumb)


def test_abgebrochener_dialog_zieht_den_zustand_nach(qtbot, monkeypatch):
    thumb = make(qtbot)
    gerufen = []

    monkeypatch.setattr(
        QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: ("", ""))
    )
    monkeypatch.setattr(ReferenceThumb, "_sync_pointer", lambda self: gerufen.append(1))

    thumb.load_image_dialog()
    assert gerufen == [1], "auch nach einem Abbruch muss der Zustand stimmen"


def test_licht_folgt_dem_zeiger(qtbot, paint):
    thumb = make(qtbot)
    vorher = thumb._light

    ecke = thumb.mapToGlobal(thumb.rect().topLeft())
    thumb.pointer_moved(QPointF(ecke))

    assert thumb._light != vorher
    qtbot.waitUntil(lambda: thumb.glow == 1.0, timeout=2000)
    paint(thumb)


def test_nachbarinnen_leuchten_mit(qtbot, paint):
    host, erste, zweite = make_paar(qtbot)

    mitte = erste.mapToGlobal(erste.rect().center())
    erste.pointer_moved(QPointF(mitte))

    # Beide bekommen dieselbe Stelle, jede in ihren eigenen Koordinaten.
    qtbot.waitUntil(lambda: erste.glow == 1.0 and zweite.glow == 1.0, timeout=2000)
    assert erste._light != zweite._light
    paint(erste)
    paint(zweite)

    erste.pointer_left()
    qtbot.waitUntil(lambda: erste.glow == 0.0 and zweite.glow == 0.0, timeout=2000)


def test_ohne_api_key_startet_kein_upload(qtbot, bilddatei):
    thumb = make(qtbot)

    thumb.set_image(bilddatei)

    assert thumb._worker is None, "Ohne Schluessel darf kein Upload starten"
    assert not thumb._uploading


def test_leeren_setzt_zurueck_und_meldet(qtbot, paint, bilddatei):
    thumb = make(qtbot)
    thumb.set_image(bilddatei)
    thumb.pointer_entered()

    with qtbot.waitSignal(thumb.cleared, timeout=1000) as signal:
        thumb.clear()

    assert signal.args == [2]
    assert thumb.upload_url is None
    assert not thumb.has_image()
    assert thumb.progress.width() == 0
    qtbot.waitUntil(lambda: not thumb.overlay.isVisible(), timeout=2000)
    paint(thumb)


def test_fortschritt_wird_begrenzt(qtbot):
    thumb = make(qtbot)

    thumb.set_progress(0.5)
    assert thumb.progress.width() == ReferenceThumb.THUMB_SIZE // 2

    thumb.set_progress(2.0)
    assert thumb.progress.width() == ReferenceThumb.THUMB_SIZE

    thumb.set_progress(-1.0)
    assert thumb.progress.width() == 0


def test_fehlgeschlagener_upload_meldet_und_zeigt_es(qtbot, paint):
    thumb = make(qtbot)

    with qtbot.waitSignal(thumb.upload_failed, timeout=1000) as signal:
        thumb._on_upload_failed("Netzwerk weg")

    assert signal.args == [2, "Netzwerk weg"]
    assert "failed" in thumb.message().lower()
    paint(thumb)


def test_erfolgreicher_upload_merkt_sich_die_url(qtbot):
    thumb = make(qtbot)

    with qtbot.waitSignal(thumb.uploaded, timeout=1000) as signal:
        thumb._on_upload_finished("https://i.ibb.co/abc/bild.png")

    assert signal.args == [2, "https://i.ibb.co/abc/bild.png"]
    assert thumb.upload_url == "https://i.ibb.co/abc/bild.png"
    assert thumb.progress.width() == ReferenceThumb.THUMB_SIZE


def test_schein_haengt_an_der_kartengroesse(qtbot):
    class GrossesThumb(ReferenceThumb):
        THUMB_SIZE = 200
        WIDGET_HEIGHT = 220

    klein = make(qtbot)
    gross = GrossesThumb(0, "")
    qtbot.addWidget(gross)
    gross.show()
    qtbot.waitExposed(gross)

    def radius(thumb) -> float:
        return thumb._spotlight(thumb._card_rect(), thumb.GLOW_REACH, 1.0).radius()

    # Doppelt so grosse Karte, doppelt so grosser Schein — keine festen Pixel.
    assert radius(gross) == pytest.approx(2 * radius(klein), rel=0.02)

    # Und GLOW_SPREAD stellt ihn ein.
    vorher = radius(klein)
    klein.GLOW_SPREAD = 2 * ReferenceThumb.GLOW_SPREAD
    assert radius(klein) == pytest.approx(2 * vorher, rel=0.02)


def test_schein_bleibt_auch_bei_winzigen_karten_gueltig(qtbot, paint):
    class WinzigesThumb(ReferenceThumb):
        THUMB_SIZE = 8
        WIDGET_HEIGHT = 10

    thumb = WinzigesThumb(0, "")
    qtbot.addWidget(thumb)
    thumb.show()

    thumb.GLOW_SPREAD = 0.0          # Radius 0 waere fuer Qt ungueltig
    assert thumb._spotlight(thumb._card_rect(), thumb.GLOW_REACH, 1.0).radius() > 0
    thumb.glow = 1.0
    paint(thumb)


def test_leuchtfarbe_ist_austauschbar(qtbot, paint):
    thumb = make(qtbot)

    assert thumb.glow_color() == QColor(ReferenceThumb.GLOW_COLOR)
    thumb.setGlowColor("#ff7a18")
    assert thumb.glow_color() == QColor("#ff7a18")

    thumb.glow = 1.0
    paint(thumb)


def test_eckenradius_ist_einstellbar(qtbot, paint, bilddatei):
    class Rund(ReferenceThumb):
        RADIUS = 14

    class Eckig(ReferenceThumb):
        RADIUS = 0

    for cls in (Rund, Eckig):
        thumb = cls(0, "")
        qtbot.addWidget(thumb)
        thumb.show()

        # Auch die Decke mit dem X folgt der Rundung der Karte.
        assert thumb.overlay.RADIUS == cls.RADIUS

        thumb.glow = 1.0
        paint(thumb)
        thumb.set_image(bilddatei)
        thumb.pointer_entered()
        paint(thumb)


def test_karte_schrumpft_unter_der_maus(qtbot, paint):
    thumb = make(qtbot)

    ruhe = thumb._card_rect()
    thumb.hover = 1.0
    unter_maus = thumb._card_rect()

    assert unter_maus.width() < ruhe.width()
    assert unter_maus.center() == ruhe.center()
    paint(thumb)


def dialoge_zaehlen(monkeypatch, antwort: str = "") -> list:
    """Zählt die Aufrufe des Dateidialogs und merkt sich den Startordner."""
    aufrufe: list = []

    def dialog(parent, titel, start="", filter="", *rest):
        aufrufe.append(start)
        return (antwort, "")

    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(dialog))
    return aufrufe


def test_ein_klick_oeffnet_genau_einen_dialog(qtbot, monkeypatch, bilddatei):
    """Die Decke liegt über der Karte. Nimmt sie den Klick nicht an, reicht Qt
    ihn an die Karte weiter — und der Dialog ginge zweimal auf."""
    thumb = make(qtbot)
    aufrufe = dialoge_zaehlen(monkeypatch)

    # Ohne Bild: Klick auf die Karte
    qtbot.mouseClick(thumb, Qt.MouseButton.LeftButton, pos=QPoint(12, 12))
    assert len(aufrufe) == 1

    # Mit Bild liegt die Decke darüber — ein Klick neben das X tauscht das Bild.
    thumb.set_image(bilddatei)
    thumb.overlay.reveal()
    neben_dem_x = QPoint(12, 12)
    assert not thumb.overlay.button.geometry().contains(neben_dem_x)
    qtbot.mouseClick(thumb.overlay, Qt.MouseButton.LeftButton, pos=neben_dem_x)
    assert len(aufrufe) == 2, "ein Klick auf die Decke, ein Dialog"

    # Das X selbst leert die Karte und öffnet keinen Dialog: der Knopf nimmt
    # den Klick an, also bekommt ihn die Decke darunter gar nicht erst.
    qtbot.mouseClick(thumb.overlay.button, Qt.MouseButton.LeftButton)
    assert len(aufrufe) == 2
    assert not thumb.has_image()


def test_startordner_des_dialogs(qtbot, monkeypatch, tmp_path):
    thumb = make(qtbot)
    aufrufe = dialoge_zaehlen(monkeypatch)

    # Ohne Angabe bleibt es bei dem, was Qt zuletzt gezeigt hat.
    thumb.load_image_dialog()
    assert aufrufe == [""]

    thumb.setStartDir(tmp_path)
    assert thumb.start_dir() == str(tmp_path)
    thumb.load_image_dialog()
    assert aufrufe[-1] == str(tmp_path)

    # Auch gleich beim Erzeugen
    mit_ordner = ReferenceThumb(0, "", start_dir=str(tmp_path))
    qtbot.addWidget(mit_ordner)
    mit_ordner.load_image_dialog()
    assert aufrufe[-1] == str(tmp_path)


def test_upload_nutzt_uebergebene_url_und_zeitlimit(qtbot, monkeypatch, bilddatei):
    from qt_controls_pyrs import referencethumb
    from qt_controls_pyrs.imgbb import ImgBBNetworkError

    erzeugt = {}
    meldung = "Upload-Timeout: der Server hat nicht innerhalb von 90 s geantwortet.\nDatei: referenz.png"

    class FakeClient:
        """Merkt sich, womit er erzeugt wurde, und lässt den Upload scheitern."""

        def __init__(self, api_key, timeout, upload_endpoint):
            erzeugt.update(api_key=api_key, timeout=timeout, upload_endpoint=upload_endpoint)

        def upload_image(self, path, progress_callback=None):
            raise ImgBBNetworkError(meldung)

    monkeypatch.setattr(referencethumb, "ImgBBClient", FakeClient)
    thumb = ReferenceThumb(0, "key", upload_endpoint="https://example.org/up", upload_timeout_s=90)
    qtbot.addWidget(thumb)

    with qtbot.waitSignal(thumb.upload_failed, timeout=3000) as signal:
        thumb._start_upload(bilddatei)
    thumb._worker.wait()

    assert erzeugt == {"api_key": "key", "timeout": 90, "upload_endpoint": "https://example.org/up"}
    assert signal.args == [0, meldung]       # die ganze Meldung kommt beim Programm an


def test_gewaehltes_bild_wird_mit_pfad_gemeldet(qtbot, bilddatei):
    thumb = make(qtbot)                 # ohne API-Key: kein Upload
    with qtbot.waitSignal(thumb.image_selected, timeout=1000) as signal:
        thumb.set_image(bilddatei)
    assert signal.args == [2, bilddatei]


def test_abgebrochener_dialog_meldet_kein_bild(qtbot, monkeypatch):
    thumb = make(qtbot)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: ("", ""))
    with qtbot.assertNotEmitted(thumb.image_selected):
        thumb.load_image_dialog()


class _FakeClient:
    """Ein beliebiger Client: lädt nicht wirklich hoch, liefert eine feste URL."""

    def __init__(self, url):
        self.url = url
        self.pfade = []

    def upload_image(self, path, progress_callback=None):
        from qt_controls_pyrs.imgbb import UploadResult

        self.pfade.append(path)
        return UploadResult(display_url=self.url)


def test_gesetzter_client_laedt_hoch_auch_ohne_imgbb_key(qtbot, bilddatei):
    thumb = make(qtbot)                          # ohne ImgBB-Key
    client = _FakeClient("https://imgdb.io/i/abc.png")
    thumb.setUploadClient(client)
    assert thumb.upload_client() is client

    with qtbot.waitSignal(thumb.uploaded, timeout=3000) as signal:
        thumb.set_image(bilddatei)
    thumb._worker.wait()

    assert signal.args == [2, "https://imgdb.io/i/abc.png"]
    assert client.pfade == [bilddatei]


def test_hochgeladenes_bild_behaelt_url_beim_wechsel(qtbot, bilddatei):
    thumb = make(qtbot)
    thumb.setUploadClient(_FakeClient("https://erster/hoster.png"))
    with qtbot.waitSignal(thumb.uploaded, timeout=3000):
        thumb.set_image(bilddatei)
    thumb._worker.wait()

    thumb.setUploadClient(_FakeClient("https://zweiter/hoster.png"))
    assert thumb.upload_url == "https://erster/hoster.png"


def test_upload_fehler_eines_beliebigen_hosters_wird_gemeldet(qtbot, bilddatei):
    from qt_controls_pyrs.imgdb import ImgDBNetworkError

    class Scheitert:
        def upload_image(self, path, progress_callback=None):
            raise ImgDBNetworkError("HTTP 413 Payload Too Large: file too large")

    thumb = make(qtbot)
    thumb.setUploadClient(Scheitert())
    with qtbot.waitSignal(thumb.upload_failed, timeout=3000) as signal:
        thumb.set_image(bilddatei)
    thumb._worker.wait()
    assert signal.args == [2, "HTTP 413 Payload Too Large: file too large"]
