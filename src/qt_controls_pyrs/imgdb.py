# imgdb.py
#
# Upload zu imgdb.io (https://imgdb.io/docs). Anders als bei ImgBB gibt es
# keinen API-Key — der einzige Hoster ohne; dafür legt man fest, wie lange das
# Bild bleibt (ttl).
#
#   POST https://imgdb.io/api/v1/upload
#   multipart/form-data: file=<Bild>, ttl=<Sekunden>
#   Antwort 201: {"url": "https://imgdb.io/i/<id>.png", "id": ..., "expires": ...}
#   Fehler:      {"error": "..."} mit HTTP-Status (413 zu groß, 429 zu oft ...)

from __future__ import annotations

import os

from .upload import (
    ProgressCallback,
    UploadClient,
    UploadError,
    UploadResult,
    http_error_text,
    multipart_body,
    shorten,
    upload_details,
)


class ImgDBError(UploadError):
    """Basisklasse für alle imgdb.io-Fehler (auch: Datei nicht gefunden)."""


class ImgDBNetworkError(ImgDBError):
    """Netzwerk- oder HTTP-Fehler beim Upload."""


class ImgDBApiError(ImgDBError):
    """imgdb.io hat geantwortet, aber nicht mit einer Bild-URL."""


class ImgDBClient(UploadClient):
    """Lädt Bilder zu imgdb.io hoch.

    ttl_s ist die Lebensdauer in Sekunden; erlaubt sind nur die Werte in
    TTL_CHOICES (0 = läuft nie ab). Einen anderen Wert würde imgdb.io still
    auf 72 h setzen — deshalb wird er hier gleich abgelehnt.
    """

    HOST_ID = "imgdb"
    HOST_NAME = "imgdb.io"
    NEEDS_API_KEY = False
    UPLOAD_ENDPOINT = "https://imgdb.io/api/v1/upload"
    DEFAULT_TIMEOUT = 30            # Sekunden, je Netzwerkschritt
    DEFAULT_TTL_S = 259_200         # 72 h, die Voreinstellung von imgdb.io

    # Erlaubte Lebensdauern laut Doku: Sekunden -> Text für Meldungen
    TTL_CHOICES = {
        3_600: "1 h",
        7_200: "2 h",
        18_000: "5 h",
        43_200: "12 h",
        86_400: "24 h",
        259_200: "72 h",
        604_800: "7 Tage",
        1_209_600: "14 Tage",
        2_592_000: "30 Tage",
        7_776_000: "90 Tage",
        0: "läuft nie ab",
    }

    def __init__(
        self,
        ttl_s: int = DEFAULT_TTL_S,
        timeout: float = DEFAULT_TIMEOUT,
        upload_endpoint: str = UPLOAD_ENDPOINT,
    ) -> None:
        if ttl_s not in self.TTL_CHOICES:
            raise ValueError(
                f"ttl_s={ttl_s} ist bei imgdb.io nicht erlaubt; erlaubt: {list(self.TTL_CHOICES)}"
            )
        self.ttl_s = ttl_s
        self.timeout = timeout
        self.upload_endpoint = upload_endpoint

    def upload_image(
        self,
        local_path: str,
        progress_callback: ProgressCallback | None = None,
    ) -> UploadResult:
        """Lädt ein Bild zu imgdb.io hoch und gibt das Ergebnis zurück.

        Die Datei wird beim Senden gelesen, nicht vorher ganz in den Speicher;
        der Fortschritt folgt den gesendeten Bytes. Die Fehlermeldungen sind
        mehrzeilig wie bei ImgBBClient: oben, was schiefging, darunter Datei,
        Ziel, Lebensdauer, Zeitlimit, Dauer und die technische Ursache.

        Raises:
            ImgDBError:        Datei nicht gefunden.
            ImgDBNetworkError: Netzwerk- oder HTTP-Fehler.
            ImgDBApiError:     Antwort ohne Bild-URL.
        """
        if not os.path.isfile(local_path):
            raise ImgDBError(f"Datei nicht gefunden: {local_path}")

        file_size = os.path.getsize(local_path)
        body, content_type = multipart_body(
            {"ttl": str(self.ttl_s)}, "file", local_path,
            progress_callback, self.SEND_START, self.SEND_END,
        )

        if progress_callback:
            progress_callback(self.SEND_START)

        response, details = self._post(
            body,
            content_type,
            lambda elapsed_s: self._details(local_path, file_size, elapsed_s),
            ImgDBNetworkError,
        )

        # Erfolg ist 201 (Created). Alles andere: {"error": "..."}.
        if response.status_code not in (200, 201):
            message = ""
            try:
                message = str(response.json().get("error", ""))
            except (ValueError, AttributeError):
                pass
            extra = []
            retry_after = response.headers.get("Retry-After")
            if response.status_code == 429 and retry_after:
                extra.append(f"Zu viele Uploads — erneut möglich in {retry_after} s")
            raise ImgDBNetworkError(http_error_text(response, message, details, extra))

        try:
            result = response.json()
        except ValueError as exc:
            lines = [f"imgdb.io hat mit HTTP {response.status_code} geantwortet, "
                     "aber kein JSON geliefert."]
            lines += details
            lines.append(f"Antwort: {shorten(response.text)}")
            raise ImgDBApiError("\n".join(lines)) from exc

        url = result.get("url") if isinstance(result, dict) else None
        if not url:
            lines = ["imgdb.io hat keine Bild-URL geliefert."]
            lines += details
            lines.append(f"Antwort: {shorten(str(result))}")
            raise ImgDBApiError("\n".join(lines))

        return UploadResult(display_url=url)

    def _details(self, local_path: str, file_size: int, elapsed_s: float) -> list[str]:
        """Die gemeinsamen Zeilen, dazu die Lebensdauer."""
        lines = upload_details(local_path, "Datei", file_size,
                               self.upload_endpoint, self.timeout, elapsed_s)
        lines.append(f"Lebensdauer: {self.TTL_CHOICES[self.ttl_s]}")
        return lines
