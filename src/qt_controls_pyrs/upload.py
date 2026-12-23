# upload.py
#
# Was alle Bild-Hoster gemeinsam haben: die Basisklasse UploadClient, die
# Fehlerklassen, die Bausteine der Fehlertexte, ein Rumpf, der beim Senden
# seinen Fortschritt meldet, der Upload-Thread UploadWorker und UploadHosts,
# die Hoster-Auswahl, die sich mehrere Miniaturen teilen.
#
# Ein neuer Hoster ist eine Unterklasse von UploadClient in einer eigenen
# Datei (wie imgbb.py und imgdb.py). Das Programm hängt eine Instanz an seine
# UploadHosts — dann steht der Hoster im Rechtsklickmenü der Miniaturen.

from __future__ import annotations

import logging
import mimetypes
import os
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Sequence

import requests
from PyQt6 import sip
from PyQt6.QtCore import QCoreApplication, QObject, QThread, pyqtSignal as Signal
from urllib3.fields import RequestField

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[float], None]


# ---------------------------------------------------------------------------
# Fehler und Ergebnis
# ---------------------------------------------------------------------------

class UploadError(Exception):
    """Basisklasse für alle Upload-Fehler, egal bei welchem Hoster.

    Der Text ist für den Nutzer gedacht (mehrzeilig, siehe upload_details).
    """


class UploadCancelled(UploadError):
    """Der Upload wurde abgebrochen (UploadWorker.cancel()); keine Meldung nötig."""


@dataclass(frozen=True)
class UploadResult:
    display_url: str
    delete_url: str | None = None


# ---------------------------------------------------------------------------
# Bausteine der Fehlertexte
# ---------------------------------------------------------------------------

def shorten(text: str, limit: int = 300) -> str:
    """Kürzt lange Antworten für die Fehlermeldung."""
    text = text.strip()
    if len(text) <= limit:
        return text
    return text[:limit] + " …"


def upload_details(
    local_path: str,
    sent_as: str,
    sent_size: int,
    endpoint: str,
    timeout_s: float,
    elapsed_s: float,
) -> list[str]:
    """Die Zeilen, die zu jeder Upload-Fehlermeldung gehören.

    sent_as sagt, in welcher Form die Datei gesendet wurde ("Base64", "Datei"),
    sent_size wie viele Bytes das waren.
    """
    file_mb = os.path.getsize(local_path) / 1_000_000
    sent_mb = sent_size / 1_000_000
    return [
        f"Datei: {os.path.basename(local_path)} ({file_mb:.1f} MB, gesendet als "
        f"{sent_as} {sent_mb:.1f} MB)",
        f"Ziel: {endpoint}",
        f"Zeitlimit: {timeout_s:g} s je Netzwerkschritt, Dauer bis zum Fehler: {elapsed_s:.1f} s",
    ]


def network_error_text(
    exc: requests.exceptions.RequestException, timeout_s: float, details: list[str]
) -> str:
    """Mehrzeilige Meldung zu einem Fehler, bei dem keine Antwort ankam."""
    # ConnectTimeout ist zugleich ein ConnectionError — deshalb zuerst prüfen.
    if isinstance(exc, requests.exceptions.ConnectTimeout):
        summary = f"Upload-Timeout: keine Verbindung zum Server innerhalb von {timeout_s:g} s."
    elif isinstance(exc, requests.exceptions.ReadTimeout):
        summary = f"Upload-Timeout: der Server hat nicht innerhalb von {timeout_s:g} s geantwortet."
    elif isinstance(exc, requests.exceptions.Timeout):
        summary = f"Upload-Timeout überschritten ({timeout_s:g} s)."
    elif isinstance(exc, requests.exceptions.ConnectionError):
        summary = "Verbindungsfehler beim Upload."
    else:
        summary = "Netzwerkfehler beim Upload."

    lines = [summary]
    lines += details
    lines.append(f"Ursache: {type(exc).__name__}: {exc}")
    return "\n".join(lines)


def http_error_text(
    response, message: str, details: list[str], extra: Sequence[str] = ()
) -> str:
    """Mehrzeilige Meldung zu einer Antwort mit HTTP-Fehlerstatus.

    Die Meldung des Hosters gehört in die erste Zeile, die rohe Antwort nur
    ganz unten: eine HTML-Fehlerseite in der ersten Zeile würde ein QLabel
    als Rich Text deuten und verstümmeln. extra kommt vor die Antwort.
    """
    first_line = f"HTTP {response.status_code} {response.reason}"
    if message:
        first_line += f": {shorten(message)}"
    lines = [first_line, *details, *extra, f"Antwort: {shorten(response.text)}"]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Rumpf mit Fortschritt
# ---------------------------------------------------------------------------

class ProgressBody:
    """Rumpf einer Anfrage, der beim Senden meldet, wie weit er ist.

    requests liest ihn stückweise mit read(); nach jedem Stück geht der schon
    gelesene Anteil an progress_callback, abgebildet auf start..end. Die Teile
    sind bytes oder ein Path — eine Datei wird erst beim Senden gelesen, nicht
    vorher ganz in den Speicher geholt.

    Wirft der Callback (so bricht UploadWorker.cancel() ab), endet das Senden
    sofort mit dieser Ausnahme.
    """

    STEP = 0.01     # höchstens alle 1 % melden, sonst flutet ein großes Bild die Signale

    def __init__(
        self,
        parts: Sequence[bytes | os.PathLike],
        progress_callback: ProgressCallback | None = None,
        start: float = 0.0,
        end: float = 1.0,
    ) -> None:
        self._parts: list[bytes | Path] = [
            part if isinstance(part, bytes) else Path(part) for part in parts
        ]
        self._total = sum(
            len(part) if isinstance(part, bytes) else part.stat().st_size
            for part in self._parts
        )
        self._callback = progress_callback
        self._start = start
        self._end = end
        self._index = 0         # welcher Teil gerade gelesen wird
        self._offset = 0        # wie weit in einem bytes-Teil
        self._file = None       # offene Datei eines Path-Teils
        self._sent = 0
        self._reported = -1.0

    def __len__(self) -> int:
        # requests setzt damit Content-Length, statt "chunked" zu senden.
        return self._total

    @property
    def sent(self) -> int:
        """Wie viele Bytes schon gelesen (also unterwegs) sind."""
        return self._sent

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            size = self._total - self._sent
        out = bytearray()
        while len(out) < size and self._index < len(self._parts):
            part = self._parts[self._index]
            want = size - len(out)
            if isinstance(part, bytes):
                chunk = part[self._offset:self._offset + want]
                self._offset += len(chunk)
                if self._offset >= len(part):
                    self._next_part()
            else:
                if self._file is None:
                    self._file = open(part, "rb")
                chunk = self._file.read(want)
                if not chunk:
                    self._next_part()
                    continue
            out += chunk
        self._sent += len(out)
        self._report()
        return bytes(out)

    def _next_part(self) -> None:
        if self._file is not None:
            self._file.close()
            self._file = None
        self._index += 1
        self._offset = 0

    def _report(self) -> None:
        if self._callback is None:
            return
        share = self._sent / self._total if self._total else 1.0
        if share < 1.0 and share - self._reported < self.STEP:
            return
        self._reported = share
        self._callback(self._start + (self._end - self._start) * share)

    def close(self) -> None:
        if self._file is not None:
            self._file.close()
            self._file = None

    def __enter__(self) -> ProgressBody:
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def multipart_body(
    fields: dict[str, str],
    file_field: str,
    local_path: str,
    progress_callback: ProgressCallback | None = None,
    start: float = 0.0,
    end: float = 1.0,
) -> tuple[ProgressBody, str]:
    """multipart/form-data mit einer Datei, gestreamt; gibt (Rumpf, Content-Type).

    Aufgebaut wie bei requests (über urllib3) — nur dass die Datei erst beim
    Senden gelesen wird und der Fortschritt mitläuft.
    """
    boundary = uuid.uuid4().hex
    parts: list[bytes | Path] = []
    for name, value in fields.items():
        field = RequestField(name=name, data=value)
        field.make_multipart()
        parts.append(
            f"--{boundary}\r\n".encode("latin-1")
            + field.render_headers().encode("utf-8")
            + str(value).encode("utf-8")
            + b"\r\n"
        )

    file_name = os.path.basename(local_path)
    content_type = mimetypes.guess_type(file_name)[0] or "application/octet-stream"
    field = RequestField(name=file_field, data=b"", filename=file_name)
    field.make_multipart(content_type=content_type)
    parts.append(f"--{boundary}\r\n".encode("latin-1") + field.render_headers().encode("utf-8"))
    parts.append(Path(local_path))
    parts.append(f"\r\n--{boundary}--\r\n".encode("latin-1"))

    body = ProgressBody(parts, progress_callback, start, end)
    return body, f"multipart/form-data; boundary={boundary}"


# ---------------------------------------------------------------------------
# Basisklasse der Hoster
# ---------------------------------------------------------------------------

class UploadClient:
    """Basis für einen Bild-Hoster.

    Eine Unterklasse setzt HOST_ID, HOST_NAME, NEEDS_API_KEY und
    UPLOAD_ENDPOINT und schreibt upload_image(). Zum Senden gibt es _post():
    es misst die Zeit, meldet den Fortschritt und fasst Netzwerkfehler in
    eine mehrzeilige Meldung. Der API-Key gehört in den Rumpf, nie in die URL —
    die steht in jeder Fehlermeldung.
    """

    HOST_ID = ""            # kurz und fest, z. B. "imgbb" — fürs Programm (etwa config.ini)
    HOST_NAME = ""          # für Menüs, z. B. "ImgBB"
    NEEDS_API_KEY = True    # imgdb.io ist die Ausnahme
    UPLOAD_ENDPOINT = ""
    DEFAULT_TIMEOUT = 30    # Sekunden, je Netzwerkschritt (Verbinden, Senden, Antwort)

    api_key: str = ""
    timeout: float = DEFAULT_TIMEOUT
    upload_endpoint: str = ""

    # Bis hierhin zählt der Fortschritt die Vorbereitung, ab SEND_END das
    # Warten auf die Antwort; dazwischen die gesendeten Bytes.
    SEND_START = 0.05
    SEND_END = 0.95

    def is_ready(self) -> bool:
        """Kann dieser Client hochladen? Ohne nötigen API-Key nicht."""
        return not self.NEEDS_API_KEY or bool(self.api_key)

    def upload_image(
        self,
        local_path: str,
        progress_callback: ProgressCallback | None = None,
    ) -> UploadResult:
        raise NotImplementedError

    def _post(
        self,
        body: ProgressBody,
        content_type: str,
        details: Callable[[float], list[str]],
        network_error: type[UploadError],
    ) -> tuple[requests.Response, list[str]]:
        """Sendet body an upload_endpoint; gibt Antwort und Detailzeilen zurück.

        details(Dauer) liefert die Zeilen für Fehlermeldungen. Kommt keine
        Antwort, wird network_error mit der ganzen Meldung geworfen.
        """
        started = time.monotonic()
        try:
            with body:
                response = requests.post(
                    self.upload_endpoint,
                    data=body,
                    headers={"Content-Type": content_type},
                    timeout=self.timeout,
                )
        except requests.exceptions.RequestException as exc:
            lines = details(time.monotonic() - started)
            raise network_error(network_error_text(exc, self.timeout, lines)) from exc
        return response, details(time.monotonic() - started)


def host_id_of(client) -> str:
    """Die HOST_ID eines Clients; ohne eine der Klassenname."""
    return getattr(client, "HOST_ID", "") or type(client).__name__


def host_name_of(client) -> str:
    """Der Name eines Clients für Menüs; ohne einen seine HOST_ID."""
    return getattr(client, "HOST_NAME", "") or host_id_of(client)


def is_ready(client) -> bool:
    """Kann client hochladen? Clients ohne is_ready() gelten als bereit."""
    check = getattr(client, "is_ready", None)
    return bool(check()) if callable(check) else True


# ---------------------------------------------------------------------------
# Hoster-Auswahl
# ---------------------------------------------------------------------------

class UploadHosts(QObject):
    """Die Hoster, zwischen denen Miniaturen wählen, und welcher gerade gilt.

    Gibt das Programm mehreren Miniaturen dieselbe Auswahl, wählen sie
    gemeinsam: ein Rechtsklick auf eine stellt alle um, und active_changed
    meldet es einmal (etwa zum Speichern in der config.ini). Je HOST_ID gibt es
    einen Client; add() mit derselben HOST_ID ersetzt ihn.

    Ein Hoster, dem der API-Key fehlt (is_ready() falsch), darf in der
    Auswahl stehen — das Menü zeigt ihn dann gesperrt.
    """

    active_changed = Signal(str)    # HOST_ID des neuen aktiven Hosters

    def __init__(
        self, clients: Iterable = (), active: str = "", parent: QObject | None = None
    ) -> None:
        super().__init__(parent)
        self._clients: dict[str, object] = {}
        for client in clients:
            self._clients[host_id_of(client)] = client
        if active and active not in self._clients:
            raise ValueError(f"Unbekannter Hoster {active!r}; vorhanden: {self.ids()}")
        self._active = active or next(iter(self._clients), "")

    def clients(self) -> list:
        return list(self._clients.values())

    def ids(self) -> list[str]:
        return list(self._clients)

    def client(self, host_id: str):
        """Der Client mit dieser HOST_ID, oder None."""
        return self._clients.get(host_id)

    def add(self, client) -> None:
        """Nimmt client auf; einen mit derselben HOST_ID ersetzt er."""
        host_id = host_id_of(client)
        self._clients[host_id] = client
        if not self._active:
            self._active = host_id
            self.active_changed.emit(host_id)

    def remove(self, host_id: str) -> None:
        """Nimmt einen Hoster heraus; war er aktiv, wird es der erste übrige."""
        if self._clients.pop(host_id, None) is None:
            return
        if host_id == self._active:
            self._active = next(iter(self._clients), "")
            self.active_changed.emit(self._active)

    def active_id(self) -> str:
        return self._active

    def active_client(self):
        """Der Client, zu dem gerade hochgeladen wird, oder None."""
        return self._clients.get(self._active)

    def set_active(self, host_id: str) -> None:
        """Macht host_id zum aktiven Hoster. Unbekannt: ValueError."""
        if host_id not in self._clients:
            raise ValueError(f"Unbekannter Hoster {host_id!r}; vorhanden: {self.ids()}")
        if host_id != self._active:
            self._active = host_id
            self.active_changed.emit(host_id)


# ---------------------------------------------------------------------------
# Worker
# ---------------------------------------------------------------------------

class UploadWorker(QThread):
    """QThread, der einen Upload asynchron durchführt.

    `client` ist ein UploadClient (ImgBBClient, ImgDBClient …) oder etwas mit
    derselben Methode upload_image(local_path, progress_callback), das
    UploadError wirft.

    cancel() bricht ab: der nächste Fortschritts-Callback wirft
    UploadCancelled, ein Rumpf aus ProgressBody hört damit mitten im Senden
    auf. Danach kommt kein Signal mehr.

    Der Worker hält sich selbst am Leben, bis sein Thread wirklich zu Ende ist.
    Ein QThread, den Python zerstört, während er noch läuft, reißt das ganze
    Programm mit — so darf ihn der Aufrufer jederzeit fallen lassen.

    Signals:
        progress(float):  Fortschritt 0.0 - 1.0.
        finished(str):    Bild-URL nach erfolgreichem Upload.
        error(str):       Fehlermeldung bei Misserfolg.
    """

    progress = Signal(float)
    finished = Signal(str)
    error = Signal(str)
    _ended = Signal()

    QUIT_WAIT_MS = 2000     # so lange wartet das Programmende auf laufende Uploads

    _running: set[UploadWorker] = set()

    def __init__(self, client, local_path: str) -> None:
        super().__init__()
        self.client = client
        self.local_path = local_path
        self._cancel_event = threading.Event()
        # Läuft im Thread des Workers ab — also im Hauptthread, nach dem Ende.
        self._ended.connect(self._release)

    def cancel(self) -> None:
        """Signalisiert dem Worker, den Upload abzubrechen."""
        self._cancel_event.set()

    def is_cancelled(self) -> bool:
        return self._cancel_event.is_set()

    def start(self, *args) -> None:
        UploadWorker._running.add(self)
        UploadWorker._hook_quit()
        super().start(*args)

    def run(self) -> None:
        try:
            self._upload()
        finally:
            self._ended.emit()

    def _upload(self) -> None:
        if self.is_cancelled():
            return
        self.progress.emit(0.0)

        try:
            result = self.client.upload_image(
                self.local_path,
                progress_callback=self._report,
            )
        except UploadCancelled:
            return
        except UploadError as exc:
            if self.is_cancelled():
                return
            # Datei fehlt, Netzwerk, HTTP oder API — der Text sagt, was.
            logger.error("Upload fehlgeschlagen (%s): %s", type(exc).__name__, exc)
            self.error.emit(str(exc))
            return
        except Exception as exc:
            if self.is_cancelled():
                return
            logger.exception("Unerwarteter Fehler beim Upload: %s", exc)
            self.error.emit(f"Unerwarteter Fehler: {exc}")
            return

        if self.is_cancelled():
            return
        self.progress.emit(1.0)
        self.finished.emit(result.display_url)

    def _report(self, value: float) -> None:
        if self.is_cancelled():
            raise UploadCancelled("Upload abgebrochen.")
        self.progress.emit(value)

    def _release(self) -> None:
        self.wait()
        UploadWorker._running.discard(self)

    # ------------------------------------------------------------------
    # Programmende
    # ------------------------------------------------------------------

    @classmethod
    def _hook_quit(cls) -> None:
        app = QCoreApplication.instance()
        if app is None or app.property("qt_controls_pyrs_upload_quit"):
            return
        app.setProperty("qt_controls_pyrs_upload_quit", True)
        app.aboutToQuit.connect(cls._shutdown)

    @classmethod
    def _shutdown(cls) -> None:
        """Beim Beenden: laufende Uploads abbrechen und kurz auf sie warten.

        Wer nach QUIT_WAIT_MS noch hängt — etwa beim Warten auf die Antwort des
        Servers —, geht an Qt über und wird nicht mehr zerstört; das
        Betriebssystem räumt ihn mit dem Prozess ab.
        """
        workers = list(cls._running)
        for worker in workers:
            worker.cancel()
        deadline = time.monotonic() + cls.QUIT_WAIT_MS / 1000
        for worker in workers:
            left_ms = max(0, int((deadline - time.monotonic()) * 1000))
            if not worker.wait(left_ms):
                sip.transferto(worker, None)
