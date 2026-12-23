# imgbb.py
#
# Upload zu ImgBB (https://api.imgbb.com). Braucht einen API-Key.
#
#   POST https://api.imgbb.com/1/upload
#   application/x-www-form-urlencoded: key=<API-Key>, image=<Base64>
#   Antwort 200: {"success": true, "data": {"display_url": ..., "delete_url": ...}}
#
# Was alle Hoster teilen, steht in upload.py. Die Namen von dort gibt es hier
# weiter, damit älterer Code (from .imgbb import UploadWorker …) läuft.

from __future__ import annotations

import base64
import os
from urllib.parse import quote_plus

from .upload import (  # noqa: F401  (auch Wiederausgabe für älteren Code)
    ProgressBody,
    ProgressCallback,
    UploadClient,
    UploadError,
    UploadResult,
    UploadWorker,
    http_error_text,
    network_error_text,
    shorten,
    upload_details,
)


# ---------------------------------------------------------------------------
# Eigene Fehlerklassen – damit Aufrufer gezielt fangen können
# ---------------------------------------------------------------------------

class ImgBBError(UploadError):
    """Basisklasse für alle ImgBB-Fehler."""


class ImgBBFileNotFoundError(ImgBBError):
    """Die zu uploadende Datei existiert nicht."""


class ImgBBNetworkError(ImgBBError):
    """Netzwerk- oder HTTP-Fehler beim Upload."""


class ImgBBApiError(ImgBBError):
    """ImgBB hat einen API-seitigen Fehler zurückgemeldet."""


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class ImgBBClient(UploadClient):
    """Lädt Bilder zu ImgBB hoch.

    Upload-URL und Zeitlimit gibt das Programm vor (bei APIImageGenerator aus
    dessen config.ini); ohne Angabe gelten UPLOAD_ENDPOINT und DEFAULT_TIMEOUT.
    Ohne API-Key ist der Client nicht bereit (is_ready()).
    """

    HOST_ID = "imgbb"
    HOST_NAME = "ImgBB"
    NEEDS_API_KEY = True
    UPLOAD_ENDPOINT = "https://api.imgbb.com/1/upload"
    DEFAULT_TIMEOUT = 30

    def __init__(
        self,
        api_key: str,
        timeout: float = DEFAULT_TIMEOUT,
        upload_endpoint: str = UPLOAD_ENDPOINT,
    ) -> None:
        self.api_key = api_key
        self.timeout = timeout
        self.upload_endpoint = upload_endpoint

    def upload_image(
        self,
        local_path: str,
        progress_callback: ProgressCallback | None = None,
    ) -> UploadResult:
        """Lädt ein Bild auf ImgBB hoch und gibt das Ergebnis zurück.

        Die Fehlermeldungen sind mehrzeilig: oben, was schiefging, darunter
        Datei, Ziel, Zeitlimit, Dauer und die technische Ursache. Der API-Key
        steht nie darin.

        Args:
            local_path:         Dateipfad des lokalen Bildes.
            progress_callback:  Optionaler Callback mit Fortschritt [0.0 - 1.0],
                                beim Senden nach den gesendeten Bytes.

        Raises:
            ImgBBFileNotFoundError: Datei nicht gefunden.
            ImgBBNetworkError:      Netzwerk- oder HTTP-Fehler.
            ImgBBApiError:          API-seitiger Fehler.
        """
        if not os.path.isfile(local_path):
            raise ImgBBFileNotFoundError(f"Datei nicht gefunden: {local_path}")

        encoded = self._encode_file(local_path)
        sent_size = len(encoded)
        body = self._form_body(self.api_key, encoded)
        del encoded

        if progress_callback:
            progress_callback(self.SEND_START)  # Kodierung abgeschlossen

        def details(elapsed_s: float) -> list[str]:
            return upload_details(local_path, "Base64", sent_size,
                                  self.upload_endpoint, self.timeout, elapsed_s)

        response, lines = self._post(
            ProgressBody([body], progress_callback, self.SEND_START, self.SEND_END),
            "application/x-www-form-urlencoded",
            details,
            ImgBBNetworkError,
        )

        if response.status_code != 200:
            message = ""
            try:
                message = str(response.json().get("error", {}).get("message", ""))
            except (ValueError, AttributeError):
                pass
            raise ImgBBNetworkError(http_error_text(response, message, lines))

        try:
            result = response.json()
        except ValueError as exc:
            text = ["ImgBB hat mit HTTP 200 geantwortet, aber kein JSON geliefert."]
            text += lines
            text.append(f"Antwort: {shorten(response.text)}")
            raise ImgBBApiError("\n".join(text)) from exc

        if not result.get("success"):
            text = ["ImgBB meldet einen Fehler (success = false)."]
            text += lines
            text.append(f"Antwort: {shorten(str(result))}")
            raise ImgBBApiError("\n".join(text))

        return UploadResult(
            display_url=result["data"]["display_url"],
            delete_url=result["data"].get("delete_url"),
        )

    # ------------------------------------------------------------------
    # Hilfsmethoden
    # ------------------------------------------------------------------

    @staticmethod
    def _encode_file(path: str) -> str:
        """Liest eine Datei und gibt sie Base64-kodiert zurück."""
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")

    @staticmethod
    def _form_body(api_key: str, encoded: str) -> bytes:
        """Der Rumpf wie bei urlencode({"key": …, "image": …}) — nur schneller.

        Im Base64-Alphabet müssen nur +, / und = maskiert werden; urlencode
        ginge dafür Zeichen für Zeichen durch: bei 30 MB 0,5 s statt 0,06 s.
        """
        image = encoded.replace("+", "%2B").replace("/", "%2F").replace("=", "%3D")
        return f"key={quote_plus(api_key)}&image={image}".encode("ascii")


# Früherer Name, als es nur ImgBB gab — bleibt, damit vorhandener Code läuft.
ImgBBUploadWorker = UploadWorker
