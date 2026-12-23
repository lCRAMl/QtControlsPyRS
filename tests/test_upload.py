import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs

import pytest

from qt_controls_pyrs.imgbb import ImgBBClient
from qt_controls_pyrs.imgdb import ImgDBClient
from qt_controls_pyrs.upload import (
    ProgressBody,
    UploadCancelled,
    UploadClient,
    UploadHosts,
    UploadResult,
    UploadWorker,
    host_id_of,
    host_name_of,
    is_ready,
    multipart_body,
)

from test_imgdb import multipart_teile


@pytest.fixture
def datei(tmp_path):
    pfad = tmp_path / "groß.png"
    pfad.write_bytes(b"\x89PNG" + bytes(range(256)) * 12_000)     # gut 3 MB
    return pfad


# ---------------------------------------------------------------------------
# ProgressBody
# ---------------------------------------------------------------------------

def test_rumpf_setzt_die_teile_zusammen(datei):
    body = ProgressBody([b"vorne-", datei, b"-hinten"])
    assert len(body) == 6 + datei.stat().st_size + 7

    stuecke = []
    while chunk := body.read(16_384):
        stuecke.append(chunk)
    body.close()

    assert b"".join(stuecke) == b"vorne-" + datei.read_bytes() + b"-hinten"
    assert body.sent == len(body)


def test_rumpf_ohne_groesse_liest_alles(datei):
    with ProgressBody([b"a", datei]) as body:
        assert body.read() == b"a" + datei.read_bytes()
        assert body.read() == b""


def test_rumpf_meldet_fortschritt_selten_und_bis_zum_ende(datei):
    werte = []
    with ProgressBody([datei], werte.append, start=0.05, end=0.95) as body:
        while body.read(8_192):
            pass

    assert werte == sorted(werte)
    assert werte[-1] == pytest.approx(0.95)
    assert werte[0] >= 0.05
    # gut 3 MB in 8-KB-Stücken wären ~370 Meldungen; höchstens alle 1 % sind ~100.
    assert 50 <= len(werte) <= 102


def test_rumpf_bricht_ab_wenn_der_callback_wirft(datei):
    def callback(wert):
        if wert > 0.3:
            raise UploadCancelled("halt")

    with ProgressBody([datei], callback) as body:
        with pytest.raises(UploadCancelled):
            while body.read(16_384):
                pass
        assert 0 < body.sent < len(body)


def test_multipart_mit_umlaut_im_dateinamen(datei):
    body, typ = multipart_body({"ttl": "3600"}, "file", str(datei))
    with body:
        teile = multipart_teile(body.read(), typ)
    assert teile["file"] == ("groß.png", "image/png", datei.read_bytes())
    assert teile["ttl"][2] == b"3600"


# ---------------------------------------------------------------------------
# Echter Server: der Rumpf geht wirklich so über die Leitung
# ---------------------------------------------------------------------------

@pytest.fixture
def server(monkeypatch):
    # Ein Proxy aus der Umgebung darf die Anfrage an 127.0.0.1 nicht umleiten.
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    empfangen = []
    antwort = {"status": 200, "body": {}}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            laenge = int(self.headers["Content-Length"])
            empfangen.append((dict(self.headers), self.rfile.read(laenge)))
            daten = json.dumps(antwort["body"]).encode()
            self.send_response(antwort["status"])
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(daten)))
            self.end_headers()
            self.wfile.write(daten)

        def log_message(self, *args):
            pass

    class Server(ThreadingHTTPServer):
        def handle_error(self, request, client_address):
            pass        # abgebrochene Uploads: der Client hat aufgelegt

    srv = Server(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield SimpleNamespace(
        url=f"http://127.0.0.1:{srv.server_port}/upload", empfangen=empfangen, antwort=antwort
    )
    srv.shutdown()
    srv.server_close()


def test_imgdb_streamt_die_datei_zum_server(server, datei):
    server.antwort.update(status=201, body={"url": "https://imgdb.io/i/abc.png"})
    werte = []
    client = ImgDBClient(ttl_s=3_600, upload_endpoint=server.url)

    assert client.upload_image(str(datei), werte.append).display_url == "https://imgdb.io/i/abc.png"

    kopf, rumpf = server.empfangen[-1]
    assert int(kopf["Content-Length"]) == len(rumpf)
    teile = multipart_teile(rumpf, kopf["Content-Type"])
    assert teile["file"][2] == datei.read_bytes()
    assert teile["ttl"][2] == b"3600"
    # Echter Fortschritt: viele Zwischenwerte zwischen Vorbereitung und Antwort.
    zwischen = [w for w in werte if UploadClient.SEND_START < w < UploadClient.SEND_END]
    assert len(zwischen) > 20
    assert werte[-1] == pytest.approx(UploadClient.SEND_END)


def test_imgbb_sendet_dasselbe_formular_wie_frueher(server, datei):
    server.antwort.update(status=200, body={"success": True, "data": {"display_url": "https://i.ibb.co/x.png"}})
    client = ImgBBClient("geheim", upload_endpoint=server.url)

    assert client.upload_image(str(datei)).display_url == "https://i.ibb.co/x.png"

    kopf, rumpf = server.empfangen[-1]
    assert kopf["Content-Type"] == "application/x-www-form-urlencoded"
    formular = parse_qs(rumpf.decode("ascii"))
    assert formular["key"] == ["geheim"]
    import base64
    assert base64.b64decode(formular["image"][0]) == datei.read_bytes()


def test_abbruch_mitten_im_senden(server, datei):
    aufrufe = []

    def callback(wert):
        aufrufe.append(wert)
        if len(aufrufe) >= 3:           # Vorbereitung, zwei Stücke — dann Schluss
            raise UploadCancelled("halt")

    client = ImgDBClient(upload_endpoint=server.url)
    with pytest.raises(UploadCancelled):
        client.upload_image(str(datei), callback)
    assert aufrufe[-1] < UploadClient.SEND_END


# ---------------------------------------------------------------------------
# UploadHosts
# ---------------------------------------------------------------------------

class Gast:
    """Ein Client ohne HOST_ID und ohne is_ready() — wie ein Test-Double."""

    def upload_image(self, path, progress_callback=None):
        return UploadResult("https://gast/x.png")


def test_kennungen_auch_ohne_angaben():
    assert host_id_of(Gast()) == "Gast"
    assert host_name_of(Gast()) == "Gast"
    assert is_ready(Gast())

    assert (host_id_of(ImgBBClient("")), host_name_of(ImgBBClient(""))) == ("imgbb", "ImgBB")
    assert not is_ready(ImgBBClient(""))
    assert is_ready(ImgBBClient("k"))
    assert is_ready(ImgDBClient()), "imgdb.io braucht keinen Key"


def test_auswahl_ohne_angabe_nimmt_den_ersten(qtbot):
    hosts = UploadHosts([ImgBBClient("k"), ImgDBClient()])
    assert hosts.ids() == ["imgbb", "imgdb"]
    assert hosts.active_id() == "imgbb"
    assert UploadHosts().active_client() is None


def test_unbekannter_hoster_wird_abgelehnt(qtbot):
    with pytest.raises(ValueError):
        UploadHosts([ImgDBClient()], active="imgbb")
    with pytest.raises(ValueError):
        UploadHosts([ImgDBClient()]).set_active("imgbb")


def test_wechsel_meldet_sich_einmal(qtbot):
    hosts = UploadHosts([ImgBBClient("k"), ImgDBClient()])
    gemeldet = []
    hosts.active_changed.connect(gemeldet.append)

    hosts.set_active("imgdb")
    hosts.set_active("imgdb")
    assert gemeldet == ["imgdb"]
    assert isinstance(hosts.active_client(), ImgDBClient)


def test_gleiche_kennung_ersetzt(qtbot):
    kurz = ImgDBClient(ttl_s=3_600)
    hosts = UploadHosts([ImgBBClient("k"), ImgDBClient()])
    hosts.add(kurz)
    assert hosts.client("imgdb") is kurz
    assert len(hosts.clients()) == 2


def test_aktiver_hoster_entfernt(qtbot):
    hosts = UploadHosts([ImgBBClient("k"), ImgDBClient()])
    gemeldet = []
    hosts.active_changed.connect(gemeldet.append)

    hosts.remove("imgbb")
    assert hosts.active_id() == "imgdb"
    assert gemeldet == ["imgdb"]

    leer = UploadHosts()
    leer.add(ImgDBClient())
    assert leer.active_id() == "imgdb"


# ---------------------------------------------------------------------------
# UploadWorker
# ---------------------------------------------------------------------------

class Langsam:
    """Lädt erst hoch, wenn `los` gesetzt ist; meldet bis dahin Fortschritt."""

    HOST_ID = "langsam"

    def __init__(self):
        self.los = threading.Event()

    def upload_image(self, path, progress_callback=None):
        while not self.los.wait(0.01):
            if progress_callback:
                progress_callback(0.5)      # wirft UploadCancelled nach cancel()
        return UploadResult("https://langsam/x.png")


def test_abgebrochener_worker_meldet_nichts_und_haelt_sich_bis_zum_ende(qtbot):
    client = Langsam()
    worker = UploadWorker(client, "egal.png")
    signale = []
    worker.finished.connect(signale.append)
    worker.error.connect(signale.append)

    worker.start()
    assert worker in UploadWorker._running
    worker.cancel()

    # Der Aufrufer darf ihn fallen lassen — der Thread läuft sauber aus.
    qtbot.waitUntil(lambda: worker not in UploadWorker._running, timeout=3000)
    assert worker.isFinished()
    assert signale == []


def test_fertiger_worker_meldet_die_url(qtbot):
    client = Langsam()
    client.los.set()
    worker = UploadWorker(client, "egal.png")
    with qtbot.waitSignal(worker.finished, timeout=3000) as signal:
        worker.start()
    assert signal.args == ["https://langsam/x.png"]
    qtbot.waitUntil(lambda: worker not in UploadWorker._running, timeout=3000)


def test_programmende_bricht_laufende_uploads_ab(qtbot):
    worker = UploadWorker(Langsam(), "egal.png")
    worker.start()
    qtbot.waitUntil(worker.isRunning, timeout=1000)

    UploadWorker._shutdown()

    assert worker.is_cancelled()
    assert worker.isFinished(), "der Abbruch greift beim nächsten Fortschritt"
    qtbot.waitUntil(lambda: worker not in UploadWorker._running, timeout=3000)


# ---------------------------------------------------------------------------
# Eigener Hoster — wie im README
# ---------------------------------------------------------------------------

def test_eigener_hoster_wie_im_readme(server, datei):
    from qt_controls_pyrs import UploadError
    from qt_controls_pyrs.upload import http_error_text, upload_details

    class FreeHostError(UploadError):
        pass

    class FreeHostClient(UploadClient):
        HOST_ID = "freehost"
        HOST_NAME = "FreeHost"
        NEEDS_API_KEY = True
        UPLOAD_ENDPOINT = "https://freehost.example/api/upload"

        def __init__(self, api_key, timeout=UploadClient.DEFAULT_TIMEOUT,
                     upload_endpoint=UPLOAD_ENDPOINT):
            self.api_key, self.timeout, self.upload_endpoint = api_key, timeout, upload_endpoint

        def upload_image(self, local_path, progress_callback=None):
            body, content_type = multipart_body(
                {"key": self.api_key}, "image", local_path,
                progress_callback, self.SEND_START, self.SEND_END,
            )
            response, details = self._post(
                body, content_type,
                lambda dauer: upload_details(local_path, "Datei", len(body),
                                             self.upload_endpoint, self.timeout, dauer),
                FreeHostError,
            )
            if response.status_code != 200:
                raise FreeHostError(http_error_text(response, "", details))
            return UploadResult(display_url=response.json()["url"])

    assert not FreeHostClient("").is_ready()

    server.antwort.update(status=200, body={"url": "https://freehost/x.png"})
    client = FreeHostClient("geheim", upload_endpoint=server.url)
    assert client.upload_image(str(datei)).display_url == "https://freehost/x.png"
    kopf, rumpf = server.empfangen[-1]
    teile = multipart_teile(rumpf, kopf["Content-Type"])
    assert teile["key"][2] == b"geheim"
    assert teile["image"][2] == datei.read_bytes()

    server.antwort.update(status=500, body={"error": "kaputt"})
    with pytest.raises(FreeHostError) as info:
        client.upload_image(str(datei))
    assert str(info.value).startswith("HTTP 500")
    assert "geheim" not in str(info.value)

    hosts = UploadHosts([ImgDBClient()])
    hosts.add(client)
    assert hosts.ids() == ["imgdb", "freehost"]
