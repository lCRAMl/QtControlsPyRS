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
    assert thumb.message() == ReferenceThumb.FAILED_TEXT
    assert "fehlgeschlagen" in thumb.message()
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


# ---------------------------------------------------------------------------
# Hoster, Rechtsklickmenü, neu hochladen
# ---------------------------------------------------------------------------

from qt_controls_pyrs import ImgBBClient, ImgDBClient, UploadHosts, UploadWorker  # noqa: E402


class _Hoster(_FakeClient):
    """Ein Fake-Hoster mit Kennung, Namen und (fehlendem) Key."""

    NEEDS_API_KEY = True

    def __init__(self, host_id, url, api_key="k"):
        super().__init__(url)
        self.HOST_ID = host_id
        self.HOST_NAME = host_id.upper()
        self.api_key = api_key

    def is_ready(self):
        return bool(self.api_key)


def aktionen(menu) -> dict:
    """Text -> QAction, auch aus Untermenüs ("Unter/Eintrag")."""
    out = {}
    for action in menu.actions():
        if action.isSeparator():
            continue
        if action.menu() is not None:
            titel = action.menu().title()
            out[titel] = action
            for text, sub in aktionen(action.menu()).items():
                out[f"{titel}/{text}"] = sub
        else:
            out[action.text()] = action
    return out


def hochgeladen(qtbot, thumb, ausloeser):
    with qtbot.waitSignal(thumb.uploaded, timeout=3000) as signal:
        ausloeser()
    thumb._worker.wait()
    return signal.args


def test_voreinstellung_imgbb_mit_key_und_imgdb_ohne(qtbot):
    thumb = make(qtbot, api_key="k")
    hosts = thumb.upload_hosts()
    assert hosts.ids() == ["imgbb", "imgdb"]
    assert hosts.active_id() == "imgbb"
    assert isinstance(thumb.upload_client(), ImgBBClient)

    # Der Key lässt sich später setzen, wie früher das Attribut.
    ohne = make(qtbot)
    assert not ohne.upload_client().is_ready()
    ohne.imgbb_api_key = "spaeter"
    assert ohne.upload_client().is_ready()
    assert ohne.imgbb_api_key == "spaeter"


def test_upload_client_none_heisst_wieder_imgbb(qtbot):
    thumb = make(qtbot, api_key="k")
    thumb.setUploadClient(ImgDBClient(ttl_s=3_600))
    assert thumb.upload_hosts().active_id() == "imgdb"
    assert thumb.upload_hosts().client("imgdb").ttl_s == 3_600, "gleiche Kennung ersetzt"

    thumb.setUploadClient(None)
    assert thumb.upload_hosts().active_id() == "imgbb"
    assert thumb.upload_client().api_key == "k"


def test_pfad_wird_gemerkt_und_beim_leeren_vergessen(qtbot, bilddatei):
    thumb = make(qtbot)
    thumb.set_image(bilddatei)
    assert thumb.image_path() == bilddatei
    thumb.clear()
    assert thumb.image_path() is None


def test_neues_bild_vergisst_die_alte_url(qtbot, bilddatei):
    thumb = make(qtbot)
    thumb.setUploadClient(_FakeClient("https://alt/bild.png"))
    hochgeladen(qtbot, thumb, lambda: thumb.set_image(bilddatei))
    assert thumb.upload_url == "https://alt/bild.png"

    thumb.setUploadClient(None)             # ImgBB ohne Key: kein Upload
    thumb.set_image(bilddatei)
    assert thumb.upload_url is None
    assert thumb.upload_host() is None
    assert thumb.progress.width() == 0


def test_unlesbare_datei_zeigt_meldung_und_laedt_nicht(qtbot, paint, tmp_path):
    kaputt = tmp_path / "kaputt.png"
    kaputt.write_bytes(b"kein Bild")
    thumb = make(qtbot)
    client = _FakeClient("https://x/y.png")
    thumb.setUploadClient(client)

    thumb.set_image(str(kaputt))

    assert not thumb.has_image()
    assert thumb.message() == ReferenceThumb.UNREADABLE_TEXT
    assert thumb._worker is None and client.pfade == []
    paint(thumb)


def test_vorschau_in_echter_pixelgroesse(qtbot, tmp_path):
    gross = QImage(1600, 800, QImage.Format.Format_RGB32)
    gross.fill(QColor("#884422"))
    pfad = tmp_path / "gross.jpg"
    assert gross.save(str(pfad))
    klein = QImage(40, 30, QImage.Format.Format_RGB32)
    klein.fill(QColor("#224488"))
    pfad_klein = tmp_path / "klein.png"
    assert klein.save(str(pfad_klein))

    thumb = make(qtbot)
    seite = round(ReferenceThumb.THUMB_SIZE * thumb.devicePixelRatioF())

    thumb.set_image(str(pfad))
    vorschau = thumb.pixmap()
    assert (vorschau.width(), vorschau.height()) == (seite, seite // 2)
    assert vorschau.devicePixelRatio() == thumb.devicePixelRatioF()

    thumb.set_image(str(pfad_klein))
    assert (thumb.pixmap().width(), thumb.pixmap().height()) == (40, 30), "nicht hochgerechnet"


def test_menue_ohne_bild_und_ohne_key(qtbot):
    thumb = make(qtbot)
    menu = aktionen(thumb.context_menu())

    assert not menu[ReferenceThumb.REUPLOAD_TEXT].isEnabled()
    assert not menu[ReferenceThumb.REUPLOAD_ALL_TEXT].isEnabled()
    assert not menu[ReferenceThumb.COPY_URL_TEXT].isEnabled()
    # Der Hoster ohne Key steht da, ist aber gesperrt; imgdb.io geht immer.
    hoster = "Hoster: ImgBB"
    assert menu[f"{hoster}/ImgBB (kein API-Key)"].isChecked()
    assert not menu[f"{hoster}/ImgBB (kein API-Key)"].isEnabled()
    assert menu[f"{hoster}/imgdb.io"].isEnabled()
    assert f"{ReferenceThumb.UPLOAD_TO_TEXT}/imgdb.io" in menu


def test_menue_dieses_bild_neu_hochladen(qtbot, bilddatei):
    thumb = make(qtbot)
    client = _Hoster("eins", "https://eins/bild.png")
    thumb.setUploadClient(client)
    hochgeladen(qtbot, thumb, lambda: thumb.set_image(bilddatei))

    menu = aktionen(thumb.context_menu())
    assert menu[ReferenceThumb.REUPLOAD_TEXT].isEnabled()
    args = hochgeladen(qtbot, thumb, menu[ReferenceThumb.REUPLOAD_TEXT].trigger)

    assert args == [2, "https://eins/bild.png"]
    assert client.pfade == [bilddatei, bilddatei]
    assert thumb.upload_host() == "eins"


def test_menue_gezielt_zu_einem_anderen_hoster(qtbot, bilddatei):
    thumb = make(qtbot)
    eins, zwei = _Hoster("eins", "https://eins/x.png"), _Hoster("zwei", "https://zwei/x.png")
    thumb.setUploadHosts(UploadHosts([eins, zwei], active="eins"))
    hochgeladen(qtbot, thumb, lambda: thumb.set_image(bilddatei))

    menu = aktionen(thumb.context_menu())
    args = hochgeladen(qtbot, thumb, menu[f"{ReferenceThumb.UPLOAD_TO_TEXT}/ZWEI"].trigger)

    assert args == [2, "https://zwei/x.png"]
    assert zwei.pfade == [bilddatei]
    assert thumb.upload_host() == "zwei"
    assert thumb.upload_hosts().active_id() == "eins", "gezielt heißt: nur dieses Mal"


def test_hoster_ohne_key_ist_im_menue_gesperrt(qtbot, bilddatei):
    thumb = make(qtbot)
    ohne = _Hoster("ohne", "https://ohne/x.png", api_key="")
    thumb.setUploadHosts(UploadHosts([_Hoster("eins", "https://eins/x.png"), ohne]))
    hochgeladen(qtbot, thumb, lambda: thumb.set_image(bilddatei))

    menu = aktionen(thumb.context_menu())
    assert not menu[f"{ReferenceThumb.UPLOAD_TO_TEXT}/OHNE (kein API-Key)"].isEnabled()
    assert not menu["Hoster: EINS/OHNE (kein API-Key)"].isEnabled()
    assert not thumb.reupload("ohne")


def make_reihe(qtbot, hosts=None, anzahl=3):
    host = QWidget()
    layout = QHBoxLayout(host)
    thumbs = [ReferenceThumb(i, "", upload_hosts=hosts) for i in range(anzahl)]
    for thumb in thumbs:
        layout.addWidget(thumb)
    qtbot.addWidget(host)
    host.show()
    qtbot.waitExposed(host)
    return host, thumbs


def test_alle_bilder_neu_hochladen(qtbot, bilddatei):
    client = _Hoster("eins", "https://eins/x.png")
    hosts = UploadHosts([client])
    host, (erste, zweite, leere) = make_reihe(qtbot, hosts)
    for thumb in (erste, zweite):
        hochgeladen(qtbot, thumb, lambda t=thumb: t.set_image(bilddatei))
    client.pfade.clear()

    gestartet = []
    for thumb in (erste, zweite, leere):
        thumb.upload_started.connect(lambda i, h: gestartet.append((i, h)))
    menu = aktionen(leere.context_menu())
    assert not menu[ReferenceThumb.REUPLOAD_TEXT].isEnabled(), "die leere hat kein Bild"
    assert menu[ReferenceThumb.REUPLOAD_ALL_TEXT].isEnabled()

    menu[ReferenceThumb.REUPLOAD_ALL_TEXT].trigger()
    for thumb in (erste, zweite):
        qtbot.waitUntil(lambda t=thumb: not t.is_uploading(), timeout=3000)
        thumb._worker.wait()

    assert sorted(gestartet) == [(0, "eins"), (1, "eins")]
    assert client.pfade == [bilddatei, bilddatei]


def test_hoster_wahl_gilt_fuer_alle_nebeneinander(qtbot):
    hosts = UploadHosts([ImgBBClient("k"), ImgDBClient()])
    gemeldet = []
    hosts.active_changed.connect(gemeldet.append)
    host, (erste, zweite, dritte) = make_reihe(qtbot, hosts)

    aktionen(zweite.context_menu())["Hoster: ImgBB/imgdb.io"].trigger()

    assert gemeldet == ["imgdb"], "eine gemeinsame Auswahl meldet sich einmal"
    assert all(t.upload_hosts().active_id() == "imgdb" for t in (erste, zweite, dritte))


def test_hoster_wahl_auch_ohne_gemeinsame_auswahl(qtbot):
    host, thumbs = make_reihe(qtbot)        # jede hat ihre eigene Voreinstellung
    thumbs[0].choose_host("imgdb")
    assert [t.upload_hosts().active_id() for t in thumbs] == ["imgdb"] * 3


def test_url_kopieren(qtbot, bilddatei):
    from PyQt6.QtGui import QGuiApplication

    thumb = make(qtbot)
    thumb.setUploadClient(_FakeClient("https://kopie/bild.png"))
    hochgeladen(qtbot, thumb, lambda: thumb.set_image(bilddatei))

    aktionen(thumb.context_menu())[ReferenceThumb.COPY_URL_TEXT].trigger()
    assert QGuiApplication.clipboard().text() == "https://kopie/bild.png"


def test_rechtsklick_oeffnet_das_menue_auch_auf_decke_und_x(qtbot, monkeypatch, bilddatei):
    """Ein echter Rechtsklick, über das Fenster — nur dort erzeugt Qt das
    Kontextmenü-Ereignis. Die Decke nimmt Mausklicks an; das Menü muss
    trotzdem kommen."""
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QMenu

    thumb = make(qtbot)
    geoeffnet = []
    monkeypatch.setattr(QMenu, "exec", lambda self, *a: geoeffnet.append(self) or None)
    fenster = thumb.windowHandle()

    def rechtsklick(pos):
        QTest.mouseClick(fenster, Qt.MouseButton.RightButton, pos=pos)
        qtbot.wait(10)

    rechtsklick(QPoint(12, 12))                 # leere Karte
    thumb.set_image(bilddatei)
    thumb.overlay.reveal()
    rechtsklick(QPoint(12, 12))                 # Decke
    rechtsklick(thumb.overlay.button.geometry().center())   # das X
    assert len(geoeffnet) == 3
    assert thumb.has_image(), "der Rechtsklick auf das X entfernt nichts"


class _Langsam:
    HOST_ID = "langsam"

    def __init__(self):
        import threading

        self.los = threading.Event()

    def upload_image(self, path, progress_callback=None):
        from qt_controls_pyrs.upload import UploadResult

        while not self.los.wait(0.01):
            progress_callback(0.5)
        return UploadResult("https://langsam/x.png")


def test_neues_bild_bricht_den_alten_upload_wirklich_ab(qtbot, bilddatei):
    thumb = make(qtbot)
    thumb.setUploadClient(_Langsam())
    thumb.set_image(bilddatei)
    alt = thumb._worker
    assert thumb.is_uploading()

    with qtbot.assertNotEmitted(thumb.uploaded, wait=100):
        thumb.clear()
        assert alt.is_cancelled()
        # Die Miniatur hat ihn losgelassen; er hält sich, bis er zu Ende ist.
        qtbot.waitUntil(lambda: alt not in UploadWorker._running, timeout=3000)
    assert alt.isFinished()


def test_signale_eines_abgebrochenen_uploads_kommen_nicht_an(qtbot, bilddatei):
    thumb = make(qtbot)
    langsam = _Langsam()
    thumb.setUploadClient(langsam)
    thumb.set_image(bilddatei)
    alt = thumb._worker

    thumb.setUploadClient(_FakeClient("https://neu/x.png"))
    args = hochgeladen(qtbot, thumb, thumb.reupload)
    with qtbot.assertNotEmitted(thumb.uploaded, wait=50):
        alt.finished.emit("https://alt/x.png")      # käme er doch noch …
    assert args == [2, "https://neu/x.png"]
    assert thumb.upload_url == "https://neu/x.png"
    langsam.los.set()


def test_unbekannter_hoster_laedt_nicht_zum_aktiven(qtbot, bilddatei):
    """Bei „Alle Bilder hochladen zu X“ darf eine Miniatur, die X nicht kennt,
    nicht stattdessen zu ihrem aktiven Hoster hochladen."""
    thumb = make(qtbot)
    client = _Hoster("eins", "https://eins/x.png")
    thumb.setUploadClient(client)
    hochgeladen(qtbot, thumb, lambda: thumb.set_image(bilddatei))

    assert not thumb.can_upload("gibt-es-nicht")
    assert not thumb.reupload("gibt-es-nicht")
    assert thumb.reupload_all("gibt-es-nicht") == 0
    assert client.pfade == [bilddatei]
