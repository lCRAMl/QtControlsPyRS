from email.parser import BytesParser
from email.policy import HTTP
from pathlib import Path

import pytest
import requests

from qt_controls_pyrs.imgbb import UploadError
from qt_controls_pyrs.imgdb import ImgDBApiError, ImgDBClient, ImgDBError, ImgDBNetworkError


@pytest.fixture
def bild(tmp_path):
    pfad = tmp_path / "referenz.png"
    pfad.write_bytes(b"\x89PNG" + b"\x00" * 1_000_000)   # 1 MB
    return str(pfad)


class Antwort:
    def __init__(self, status_code=201, body=None, text="", reason="Created", headers=None):
        self.status_code = status_code
        self.reason = reason
        self._body = body
        self.text = text or (str(body) if body is not None else "")
        self.headers = headers or {}

    def json(self):
        if self._body is None:
            raise ValueError("kein JSON")
        return self._body


ERFOLG = {"url": "https://imgdb.io/i/Ym5TEo4.png", "id": "Ym5TEo4.png", "kind": "image",
          "type": "image/png", "size": 12345, "expires": 1782509812, "description": None}


def multipart_teile(rumpf: bytes, content_type: str) -> dict:
    """Zerlegt multipart/form-data: Feldname -> (Dateiname, Typ, Inhalt)."""
    kopf = f"Content-Type: {content_type}\r\n\r\n".encode()
    nachricht = BytesParser(policy=HTTP).parsebytes(kopf + rumpf)
    assert nachricht.is_multipart()
    return {
        teil.get_param("name", header="content-disposition"):
            (teil.get_filename(), teil.get_content_type(), teil.get_payload(decode=True))
        for teil in nachricht.iter_parts()
    }


def test_upload_sendet_datei_und_lebensdauer(monkeypatch, bild):
    gesendet = {}

    def post(url, data, headers, timeout):
        rumpf = data.read()
        assert len(rumpf) == len(data)          # Content-Length stimmt
        gesendet.update(url=url, teile=multipart_teile(rumpf, headers["Content-Type"]),
                        timeout=timeout)
        return Antwort(body=ERFOLG)

    monkeypatch.setattr(requests, "post", post)
    client = ImgDBClient(ttl_s=3_600, timeout=45, upload_endpoint="https://example.org/upload")
    ergebnis = client.upload_image(bild)

    assert ergebnis.display_url == "https://imgdb.io/i/Ym5TEo4.png"
    assert gesendet["url"] == "https://example.org/upload"
    teile = gesendet["teile"]
    assert set(teile) == {"file", "ttl"}
    name, typ, inhalt = teile["file"]
    assert (name, typ) == ("referenz.png", "image/png")
    assert inhalt == Path(bild).read_bytes()
    assert teile["ttl"][2] == b"3600"
    assert gesendet["timeout"] == 45


def test_voreinstellungen():
    client = ImgDBClient()
    assert client.upload_endpoint == "https://imgdb.io/api/v1/upload"
    assert client.ttl_s == 259_200
    assert client.timeout == 30


@pytest.mark.parametrize("ttl", [3_600, 86_400, 604_800, 0])
def test_erlaubte_lebensdauern(ttl):
    assert ImgDBClient(ttl_s=ttl).ttl_s == ttl


@pytest.mark.parametrize("ttl", [60, 3_601, -1])
def test_unerlaubte_lebensdauer_wird_abgelehnt(ttl):
    # imgdb.io würde sie still auf 72 h setzen — lieber gleich auffallen.
    with pytest.raises(ValueError):
        ImgDBClient(ttl_s=ttl)


def test_fehlende_datei(tmp_path):
    with pytest.raises(ImgDBError, match="Datei nicht gefunden"):
        ImgDBClient().upload_image(str(tmp_path / "gibt-es-nicht.png"))


def test_timeout_ist_ausfuehrlich(monkeypatch, bild):
    def post(*args, **kwargs):
        raise requests.exceptions.ReadTimeout("Read timed out. (read timeout=30)")

    monkeypatch.setattr(requests, "post", post)
    with pytest.raises(ImgDBNetworkError) as info:
        ImgDBClient(ttl_s=3_600).upload_image(bild)

    zeilen = str(info.value).splitlines()
    assert zeilen[0] == "Upload-Timeout: der Server hat nicht innerhalb von 30 s geantwortet."
    assert "Datei: referenz.png (1.0 MB, gesendet als Datei 1.0 MB)" in zeilen
    assert "Ziel: https://imgdb.io/api/v1/upload" in zeilen
    assert "Lebensdauer: 1 h" in zeilen
    assert zeilen[-1].startswith("Ursache: ReadTimeout:")


def test_http_fehler_mit_meldung_von_imgdb(monkeypatch, bild):
    antwort = Antwort(413, body={"error": "file too large"}, reason="Payload Too Large")
    monkeypatch.setattr(requests, "post", lambda *a, **k: antwort)
    with pytest.raises(ImgDBNetworkError) as info:
        ImgDBClient().upload_image(bild)
    assert str(info.value).splitlines()[0] == "HTTP 413 Payload Too Large: file too large"


def test_zu_viele_uploads_nennt_wartezeit(monkeypatch, bild):
    antwort = Antwort(429, body={"error": "rate limited"}, reason="Too Many Requests",
                      headers={"Retry-After": "42"})
    monkeypatch.setattr(requests, "post", lambda *a, **k: antwort)
    with pytest.raises(ImgDBNetworkError) as info:
        ImgDBClient().upload_image(bild)
    assert "Zu viele Uploads — erneut möglich in 42 s" in str(info.value).splitlines()


def test_html_fehlerseite_nicht_in_der_ersten_zeile(monkeypatch, bild):
    antwort = Antwort(502, text="<html>Bad Gateway</html>", reason="Bad Gateway")
    monkeypatch.setattr(requests, "post", lambda *a, **k: antwort)
    with pytest.raises(ImgDBNetworkError) as info:
        ImgDBClient().upload_image(bild)
    assert str(info.value).splitlines()[0] == "HTTP 502 Bad Gateway"


def test_antwort_ohne_url(monkeypatch, bild):
    monkeypatch.setattr(requests, "post", lambda *a, **k: Antwort(201, body={"id": "x"}))
    with pytest.raises(ImgDBApiError, match="keine Bild-URL"):
        ImgDBClient().upload_image(bild)


def test_antwort_ohne_json(monkeypatch, bild):
    monkeypatch.setattr(requests, "post", lambda *a, **k: Antwort(201, text="<html>"))
    with pytest.raises(ImgDBApiError, match="kein JSON"):
        ImgDBClient().upload_image(bild)


def test_alle_fehler_sind_upload_fehler():
    # Der gemeinsame Upload-Thread fängt UploadError — egal von welchem Hoster.
    for fehler in (ImgDBError, ImgDBNetworkError, ImgDBApiError):
        assert issubclass(fehler, UploadError)
