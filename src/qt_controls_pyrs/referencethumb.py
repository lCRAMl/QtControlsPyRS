# referencethumb.py
#
# Bild-Miniatur im Stil einer Karte, deren Rahmen dort aufleuchtet, wo der
# Mauszeiger steht — nachgebaut nach dem bekannten CSS-Muster mit dem
# `radial-gradient`, der dem Zeiger folgt. Liegt ein Bild darin, wandert das
# Leuchten auf den Rahmen; darüber legt sich unter der Maus eine halbdurch-
# sichtige Decke mit einem runden X-Knopf. Das Bild wird zu einem wählbaren
# Hoster hochgeladen (upload.py); der Rechtsklick lädt neu hoch.

from __future__ import annotations

import logging

from PyQt6.QtCore import (
    QAbstractAnimation, QEasingCurve, QPointF, QPropertyAnimation, QRectF, QSize,
    QSizeF, Qt, pyqtProperty, pyqtSignal as Signal
)
from PyQt6.QtGui import (
    QAction, QActionGroup, QBrush, QColor, QCursor, QGuiApplication, QImageReader, QPainter,
    QPainterPath, QPalette, QPen, QPixmap, QRadialGradient
)
from PyQt6.QtWidgets import QFileDialog, QLabel, QMenu, QPushButton, QWidget

from .imgbb import ImgBBClient
from .imgdb import ImgDBClient
from .upload import UploadHosts, UploadWorker, host_id_of, host_name_of, is_ready

logger = logging.getLogger(__name__)


def _faded(color: QColor, alpha: float) -> QColor:
    """Dieselbe Farbe mit anderer Deckkraft (0..1)."""
    out = QColor(color)
    out.setAlpha(max(0, min(255, round(alpha * 255))))
    return out


# ---------------------------------------------------------------------------
# Hilfklassen
# ---------------------------------------------------------------------------

class ClickableLabel(QLabel):
    """QLabel, das Mausklicks als Qt-konformes Signal weitergibt."""
    clicked = Signal()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class CloseButton(QPushButton):
    """Runder X-Knopf, der sich beim Erscheinen einmal ausdreht.

    `spin_up()` dreht ihn zwei Umdrehungen weit: schnell los und dann immer
    langsamer, bis er still steht. Unter der Maus färbt er sich rot ein, damit
    klar ist, dass er etwas wegnimmt.
    """

    SIZE       = 34
    RING_W     = 1.4
    ARM        = 0.30     # Länge der X-Arme, Anteil der Größe
    SPIN_MS    = 1100
    SPIN_TURNS = 2
    DANGER     = "#dc3232"

    def __init__(self, parent: QWidget | None = None) -> None:
        self._spin = 0.0
        self._fade = 1.0
        super().__init__(parent)

        self.setFixedSize(self.SIZE, self.SIZE)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setToolTip("Bild entfernen")

        self._spin_anim = QPropertyAnimation(self, b"spin", self)
        self._spin_anim.setDuration(self.SPIN_MS)
        # Schnell anlaufen, weich auslaufen.
        self._spin_anim.setEasingCurve(QEasingCurve.Type.OutExpo)

    def spin_up(self) -> None:
        """Dreht einmal durch und kommt zum Stillstand."""
        self._spin_anim.stop()
        self._spin_anim.setStartValue(0.0)
        self._spin_anim.setEndValue(360.0 * self.SPIN_TURNS)
        self._spin_anim.start()

    @pyqtProperty(float)
    def spin(self) -> float:
        return self._spin

    @spin.setter
    def spin(self, value: float) -> None:
        self._spin = value
        self.update()

    @pyqtProperty(float)
    def fade(self) -> float:
        return self._fade

    @fade.setter
    def fade(self, value: float) -> None:
        self._fade = value
        self.update()

    def paintEvent(self, event) -> None:
        if self._fade <= 0.0:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setOpacity(max(0.0, min(1.0, self._fade)))

        ink = self.palette().color(
            QPalette.ColorGroup.Normal, QPalette.ColorRole.ButtonText
        )
        warm = self.underMouse() and self.isEnabled()

        disc = QColor(self.DANGER) if warm else QColor(0, 0, 0)
        disc.setAlpha(225 if warm else 150)
        if self.isDown():
            disc = disc.darker(115)

        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        painter.setBrush(QBrush(disc))
        painter.setPen(QPen(_faded(ink, 0.85 if warm else 0.45), self.RING_W))
        painter.drawEllipse(rect)

        painter.translate(rect.center())
        painter.rotate(self._spin)

        arm = self.SIZE * self.ARM / 2
        pen = QPen(_faded(ink, 1.0 if warm else 0.85), 2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(-arm, -arm), QPointF(arm, arm))
        painter.drawLine(QPointF(arm, -arm), QPointF(-arm, arm))

        painter.end()


class ThumbOverlay(QWidget):
    """Halbdurchsichtige Decke über einer Miniatur, mit rundem X in der Mitte.

    `reveal()` blendet sie auf und lässt das X einmal ausdrehen, `conceal()`
    nimmt sie wieder weg. Ein Klick neben das X meldet sich als `clicked` —
    die Miniatur öffnet damit den Dateidialog, tauscht das Bild also aus.
    """

    clicked = Signal()

    DIM     = 0.55    # Deckkraft der Decke
    FADE_MS = 180
    RADIUS  = 8

    def __init__(self, parent: QWidget | None = None) -> None:
        self._fade = 0.0
        super().__init__(parent)

        self.setMouseTracking(True)
        self.button = CloseButton(self)
        self.button.fade = 0.0

        # Ein QGraphicsOpacityEffect wäre der kürzere Weg, aber `render()`
        # überspringt Kinder mit Effekt — dann fehlte die Decke auf jedem
        # Bildschirmfoto. Decke und Knopf blenden sich deshalb selbst aus.
        self._anim = QPropertyAnimation(self, b"fade", self)
        self._anim.setDuration(self.FADE_MS)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self._anim.finished.connect(self._on_fade_finished)

        self.hide()

    @pyqtProperty(float)
    def fade(self) -> float:
        return self._fade

    @fade.setter
    def fade(self, value: float) -> None:
        self._fade = value
        self.button.fade = value
        self.update()

    # ------------------------------------------------------------------
    # Auf- und Zudecken
    # ------------------------------------------------------------------

    def reveal(self) -> None:
        if not self.isVisible():
            self.show()
            self.raise_()
        self.button.spin_up()
        self._animate(1.0)

    def conceal(self) -> None:
        if self.isVisible():
            self._animate(0.0)

    def _animate(self, target: float) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._fade)
        self._anim.setEndValue(target)
        self._anim.start()

    def _on_fade_finished(self) -> None:
        # Unsichtbar allein genügt nicht — sonst fängt sie weiter Mausklicks.
        if self._fade <= 0.0:
            self.hide()

    # ------------------------------------------------------------------
    # Ereignisse
    # ------------------------------------------------------------------

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.button.move(
            (self.width() - self.button.width()) // 2,
            (self.height() - self.button.height()) // 2,
        )

    def _thumb(self) -> QWidget | None:
        """Die Miniatur darunter — sie führt Licht und Decke."""
        parent = self.parentWidget()
        return parent if hasattr(parent, "pointer_moved") else None

    def mouseMoveEvent(self, event) -> None:
        super().mouseMoveEvent(event)
        # Die Decke liegt über der Karte, sonst bekäme die keine Bewegung mehr.
        thumb = self._thumb()
        if thumb is not None:
            thumb.pointer_moved(event.globalPosition())

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        thumb = self._thumb()
        if thumb is not None:
            thumb.pointer_left()

    def mousePressEvent(self, event) -> None:
        # Angenommen — und nicht an die Karte darunter weitergereicht. Qt gibt
        # einen Mausklick, den ein Widget nicht annimmt, an das Elternwidget
        # weiter; die Karte sähe ihn sonst ebenfalls und öffnete den
        # Dateidialog gleich ein zweites Mal.
        event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        event.accept()

    def paintEvent(self, event) -> None:
        if self._fade <= 0.0:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setOpacity(max(0.0, min(1.0, self._fade)))

        shape = QPainterPath()
        shape.addRoundedRect(QRectF(self.rect()), self.RADIUS, self.RADIUS)
        painter.fillPath(shape, QBrush(_faded(QColor(0, 0, 0), self.DIM)))

        painter.end()


# ---------------------------------------------------------------------------
# Hauptklasse
# ---------------------------------------------------------------------------

class ReferenceThumb(QWidget):
    """Bild-Miniatur zum Anklicken, mit Upload-Fortschritt und Löschknopf.

    Leer ist sie eine dunkle Karte, deren feiner Rahmen dort aufleuchtet, wo
    der Mauszeiger steht; innen liegt dann zusätzlich ein weicher Schein. Zieht
    der Zeiger über eine Nachbarin, leuchten alle mit — wie im Vorbild, wo die
    Karten gemeinsam auf die Maus reagieren. Unter der Maus schrumpft die Karte
    eine Spur.

    Liegt ein Bild darin, bleibt das Leuchten auf dem Rahmen, und unter der
    Maus legt sich eine halbdurchsichtige Decke mit einem runden X darüber:
    das X entfernt das Bild, ein Klick daneben tauscht es aus.

    Ein gewähltes Bild wird sofort hochgeladen, zum aktiven Hoster der
    `UploadHosts` (setUploadHosts). Ohne eigene Auswahl hat jede Miniatur ImgBB
    mit `imgbb_api_key` (aktiv) und imgdb.io ohne Key; `upload_endpoint` gilt
    dann für ImgBB, `upload_timeout_s` für beide. Fehlt dem aktiven Hoster der
    Key, bleibt es bei der Vorschau.

    Rechtsklick: dieses Bild oder alle neu hochladen, gezielt zu einem Hoster
    hochladen, den aktiven Hoster wählen (für alle Miniaturen nebeneinander)
    und die URL kopieren. Eigene Einträge über extend_context_menu().

    Ein Bild, das schon hochgeladen ist, behält seine URL, auch wenn danach
    ein anderer Hoster gewählt wird. Schlägt der Upload fehl, meldet
    `upload_failed` eine mehrzeilige Beschreibung (Ursache, Datei, Ziel,
    Zeitlimit, Dauer).

    `image_selected` meldet den Pfad jedes geladenen Bildes. Damit kann das
    Programm etwa den Startordner des Dialogs nachführen (`setStartDir`).
    """

    cleared = Signal(int)
    image_selected = Signal(int, str)   # Index, Pfad der gewählten Datei
    upload_started = Signal(int, str)   # Index, HOST_ID des Hosters
    uploaded = Signal(int, str)
    upload_failed = Signal(int, str)

    # --- Layout-Konstanten ---
    THUMB_SIZE = 100
    WIDGET_HEIGHT = 110
    PROGRESS_HEIGHT = 2
    RADIUS = 8              # Eckenradius der Karte

    # --- Bewegung ---
    HOVER_SCALE = 0.98      # so weit schrumpft die Karte unter der Maus
    HOVER_MS = 150
    GLOW_MS = 220

    # --- Style ---
    GLOW_COLOR = "#5a8cff"  # Farbe des Scheins
    GLOW_SPREAD = 0.25      # Grundradius des Scheins, Anteil der Kartenseite
    GLOW_REACH = 1.5        # Reichweite des Scheins, Vielfaches des Grundradius
    INNER_REACH = 3.0       # Reichweite des Scheins innen (nur wenn leer)
    INNER_ALPHA = 0.18
    RIM_ALPHA = 0.16        # ruhiger Rahmen, wenn der Zeiger weit weg ist
    _COLOR_PROGRESS = "#4caf50"
    _COLOR_UPLOADING = "#00bfff"
    _COLOR_ERROR = "#ff0000"

    # --- Texte ---
    FAILED_TEXT = "Upload\nfehlgeschlagen"
    UNREADABLE_TEXT = "Bild nicht\nlesbar"
    REUPLOAD_TEXT = "Dieses Bild neu hochladen"
    REUPLOAD_ALL_TEXT = "Alle Bilder neu hochladen"
    UPLOAD_TO_TEXT = "Dieses Bild hochladen zu"
    UPLOAD_ALL_TO_TEXT = "Alle Bilder hochladen zu"
    HOST_TEXT = "Hoster"
    COPY_URL_TEXT = "URL kopieren"
    NO_KEY_TEXT = "kein API-Key"

    def __init__(
        self, index: int, imgbb_api_key: str = "", parent: QWidget | None = None,
        start_dir: str = "",
        upload_endpoint: str = ImgBBClient.UPLOAD_ENDPOINT,
        upload_timeout_s: float = ImgBBClient.DEFAULT_TIMEOUT,
        upload_hosts: UploadHosts | None = None,
    ) -> None:
        self._hover = 0.0
        self._glow = 0.0
        super().__init__(parent)

        self.index = index
        self._start_dir = str(start_dir)
        self.upload_url: str | None = None      # Ergebnis: Adresse des hochgeladenen Bildes
        self._upload_host: str | None = None    # HOST_ID, bei dem upload_url liegt
        self._pending_host: str | None = None   # HOST_ID des laufenden Uploads

        # Die eigene Voreinstellung: ImgBB mit Key (aktiv) und imgdb.io ohne.
        self._imgbb = ImgBBClient(
            imgbb_api_key, timeout=upload_timeout_s, upload_endpoint=upload_endpoint
        )
        self._own_hosts = UploadHosts(
            [self._imgbb, ImgDBClient(timeout=upload_timeout_s)],
            active=host_id_of(self._imgbb),
            parent=self,
        )
        self._hosts = upload_hosts if upload_hosts is not None else self._own_hosts

        self._worker: UploadWorker | None = None
        self._uploading = False
        self._path: str | None = None
        self._pixmap: QPixmap | None = None
        self._message = ""
        self._progress_color = ""
        self._glow_color = QColor(self.GLOW_COLOR)
        self._light = QPointF(self.THUMB_SIZE / 2, self.THUMB_SIZE / 2)

        self.setFixedSize(self.THUMB_SIZE, self.WIDGET_HEIGHT)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._build_ui()

        self._hover_anim = self._animation(b"hover", self.HOVER_MS)
        self._glow_anim = self._animation(b"glow", self.GLOW_MS)

    def _animation(self, name: bytes, duration: int) -> QPropertyAnimation:
        anim = QPropertyAnimation(self, name, self)
        anim.setDuration(duration)
        anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        return anim

    # ------------------------------------------------------------------
    # UI-Aufbau
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        # Fortschrittsbalken unter der Karte
        self.progress = QLabel(self)
        self.progress.setGeometry(0, self.THUMB_SIZE, 0, self.PROGRESS_HEIGHT)
        self._set_progress_color(self._COLOR_PROGRESS)

        # Decke mit dem X, genau über der Karte
        self.overlay = ThumbOverlay(self)
        self.overlay.RADIUS = self.RADIUS
        self.overlay.setGeometry(0, 0, self.THUMB_SIZE, self.THUMB_SIZE)
        self.overlay.button.clicked.connect(self.clear)
        self.overlay.clicked.connect(self.load_image_dialog)

    # ------------------------------------------------------------------
    # Öffentliche API
    # ------------------------------------------------------------------

    def set_image(self, path: str) -> None:
        """Lädt ein Bild aus einem Dateipfad und startet den Upload."""
        path = str(path)
        self._cancel_worker()

        self._path = path
        self._pixmap = self._load_preview(path)
        # Die URL des vorigen Bildes gilt für das neue nicht mehr.
        self.upload_url = None
        self._upload_host = None
        self._message = "" if self.has_image() else self.UNREADABLE_TEXT
        self._reset_progress()
        self.update()
        # Steht die Maus wirklich darauf, deckt sie sich gleich auf — das X
        # dreht sich dann direkt nach dem Laden aus.
        self._sync_pointer()
        self.image_selected.emit(self.index, path)
        if self.has_image():
            self._start_upload(path)

    def clear(self) -> None:
        """Setzt das Thumbnail zurück und bricht einen laufenden Upload ab."""
        self._cancel_worker()
        self._path = None
        self._pixmap = None
        self._message = ""
        self._reset_progress()
        self.overlay.conceal()
        self.upload_url = None
        self._upload_host = None
        self.update()
        self.cleared.emit(self.index)

    def has_image(self) -> bool:
        return self._pixmap is not None and not self._pixmap.isNull()

    def image_path(self) -> str | None:
        """Der Pfad des angezeigten Bildes, oder nichts."""
        return self._path

    def pixmap(self) -> QPixmap | None:
        """Die angezeigte Vorschau, oder nichts."""
        return self._pixmap

    def message(self) -> str:
        """Der Text, der gerade statt eines Bildes in der Karte steht."""
        return self._message

    def is_uploading(self) -> bool:
        return self._uploading

    def upload_host(self) -> str | None:
        """Die HOST_ID des Hosters, bei dem upload_url liegt, oder nichts."""
        return self._upload_host

    def set_progress(self, value: float, color: str | None = None) -> None:
        """Setzt den Fortschrittsbalken. value wird auf [0.0, 1.0] geclampt."""
        value = max(0.0, min(1.0, value))
        width = int(self.THUMB_SIZE * value)
        self.progress.setGeometry(0, self.THUMB_SIZE, width, self.PROGRESS_HEIGHT)
        self._set_progress_color(color or self._COLOR_PROGRESS)

    def start_dir(self) -> str:
        """Der Ordner, den der Dateidialog zuerst zeigt."""
        return self._start_dir

    def setStartDir(self, path) -> None:
        """Legt fest, wo der Dateidialog aufgeht. Leer heißt: wie Qt es zuletzt hielt."""
        self._start_dir = str(path)

    def glow_color(self) -> QColor:
        return QColor(self._glow_color)

    def setGlowColor(self, color) -> None:
        """Die Farbe, in der Rahmen und Innenschein leuchten."""
        self._glow_color = QColor(color)
        self.update()

    # ------------------------------------------------------------------
    # Hoster
    # ------------------------------------------------------------------

    def upload_hosts(self) -> UploadHosts:
        """Die Hoster-Auswahl, aus der diese Miniatur hochlädt."""
        return self._hosts

    def setUploadHosts(self, hosts: UploadHosts | None) -> None:
        """Legt die Hoster-Auswahl fest; None heißt: die eigene Voreinstellung.

        Mehrere Miniaturen mit derselben Auswahl wählen gemeinsam. Ein schon
        hochgeladenes Bild behält seine URL.
        """
        self._hosts = hosts if hosts is not None else self._own_hosts

    @property
    def imgbb_api_key(self) -> str:
        """Der Key des ImgBB-Clients der eigenen Voreinstellung."""
        return getattr(self._imgbb, "api_key", "")

    @imgbb_api_key.setter
    def imgbb_api_key(self, key: str) -> None:
        self._imgbb.api_key = key

    def upload_client(self):
        """Der Client, zu dem gerade hochgeladen wird (aktiver Hoster), oder None."""
        return self._hosts.active_client()

    def setUploadClient(self, client) -> None:
        """Macht client zum aktiven Hoster der Auswahl dieser Miniatur.

        Ein Client mit derselben HOST_ID wird dabei ersetzt — etwa ein
        ImgDBClient mit anderer Lebensdauer. None heißt: wieder ImgBB mit
        imgbb_api_key. Ein schon hochgeladenes Bild behält seine URL.
        """
        if client is None:
            client = self._imgbb
        self._hosts.add(client)
        self._hosts.set_active(host_id_of(client))

    def choose_host(self, host_id: str) -> None:
        """Macht host_id zum aktiven Hoster — für alle Miniaturen nebeneinander.

        Teilen sie eine Auswahl, wird sie einmal umgestellt; sonst jede, die
        den Hoster kennt.
        """
        seen: set[int] = set()
        for thumb in self._family():
            hosts = thumb._hosts
            if id(hosts) in seen:
                continue
            seen.add(id(hosts))
            if hosts.client(host_id) is not None:
                hosts.set_active(host_id)

    # ------------------------------------------------------------------
    # Neu hochladen
    # ------------------------------------------------------------------

    def can_upload(self, host_id: str | None = None) -> bool:
        """Lässt sich das Bild jetzt hochladen — zum aktiven Hoster oder zu host_id?

        Nein, wenn diese Miniatur den Hoster nicht kennt oder ihm der Key fehlt.
        """
        client = self._client_for(host_id)
        return self.has_image() and client is not None and is_ready(client)

    def reupload(self, host_id: str | None = None) -> bool:
        """Lädt das Bild noch einmal hoch — zum aktiven Hoster oder zu host_id.

        Ein laufender Upload wird dabei abgebrochen. False, wenn es nichts
        hochzuladen gibt oder dem Hoster der Key fehlt.
        """
        if not self.can_upload(host_id):
            return False
        return self._start_upload(self._path, self._client_for(host_id))

    def reupload_all(self, host_id: str | None = None) -> int:
        """Lädt die Bilder aller Miniaturen nebeneinander neu hoch.

        Jede nimmt ihren aktiven Hoster, oder host_id. Gibt zurück, wie viele
        Uploads gestartet wurden.
        """
        return sum(1 for thumb in self._family() if thumb.reupload(host_id))

    def copy_url(self) -> None:
        """Legt die Adresse des hochgeladenen Bildes in die Zwischenablage."""
        clipboard = QGuiApplication.clipboard()
        if self.upload_url and clipboard is not None:
            clipboard.setText(self.upload_url)

    def _client_for(self, host_id: str | None):
        if host_id is None:
            return self._hosts.active_client()
        return self._hosts.client(host_id)

    # ------------------------------------------------------------------
    # Rechtsklickmenü
    # ------------------------------------------------------------------

    def _host_label(self, client) -> str:
        name = host_name_of(client)
        return name if is_ready(client) else f"{name} ({self.NO_KEY_TEXT})"

    @staticmethod
    def _add_action(menu: QMenu, text: str, enabled: bool, slot) -> QAction:
        action = QAction(text, menu)
        action.setEnabled(enabled)
        action.triggered.connect(lambda _checked=False: slot())
        menu.addAction(action)
        return action

    @staticmethod
    def _add_menu(menu: QMenu, title: str) -> QMenu:
        sub = QMenu(title, menu)
        menu.addMenu(sub)
        return sub

    def context_menu(self) -> QMenu:
        """Das Menü für einen Rechtsklick. Unterklassen erweitern es über
        extend_context_menu()."""
        menu = QMenu(self)
        family = self._family()
        clients = self._hosts.clients()
        active = self._hosts.active_client()

        self._add_action(menu, self.REUPLOAD_TEXT, self.can_upload(), self.reupload)
        self._add_action(
            menu, self.REUPLOAD_ALL_TEXT,
            any(thumb.can_upload() for thumb in family), self.reupload_all,
        )

        # Gezielt zu einem Hoster — erst sinnvoll, wenn es mehrere gibt.
        if len(clients) > 1:
            one = self._add_menu(menu, self.UPLOAD_TO_TEXT)
            every = self._add_menu(menu, self.UPLOAD_ALL_TO_TEXT)
            for client in clients:
                host_id = host_id_of(client)
                label = self._host_label(client)
                self._add_action(
                    one, label, self.can_upload(host_id),
                    lambda h=host_id: self.reupload(h),
                )
                self._add_action(
                    every, label, any(thumb.can_upload(host_id) for thumb in family),
                    lambda h=host_id: self.reupload_all(h),
                )

        menu.addSeparator()
        title = self.HOST_TEXT if active is None else f"{self.HOST_TEXT}: {host_name_of(active)}"
        choice = self._add_menu(menu, title)
        choice.setEnabled(bool(clients))
        group = QActionGroup(choice)
        for client in clients:
            action = self._add_action(
                choice, self._host_label(client), is_ready(client),
                lambda h=host_id_of(client): self.choose_host(h),
            )
            action.setCheckable(True)
            action.setChecked(client is active)
            group.addAction(action)

        menu.addSeparator()
        self._add_action(menu, self.COPY_URL_TEXT, bool(self.upload_url), self.copy_url)

        self.extend_context_menu(menu)
        return menu

    def extend_context_menu(self, menu: QMenu) -> None:
        """Platz für eigene Einträge im Rechtsklickmenü. Hier: nichts."""

    def contextMenuEvent(self, event) -> None:
        # Kommt auch von der Decke und dem X: die nehmen ihn nicht an.
        menu = self.context_menu()
        menu.exec(event.globalPos())
        menu.deleteLater()
        event.accept()
        # Solange das Menü offen war, hat Qt keine Maus-Ereignisse geschickt.
        self._sync_pointer()

    # ------------------------------------------------------------------
    # Upload-Logik
    # ------------------------------------------------------------------

    def load_image_dialog(self) -> None:
        file, _ = QFileDialog.getOpenFileName(
            self, "Bild auswählen", self._start_dir, "Images (*.png *.jpg *.jpeg)"
        )
        if file:
            self.set_image(file)
        # Während der Dialog offen war, hat Qt keine Maus-Ereignisse geschickt.
        # Wo der Zeiger jetzt steht, muss die Karte selbst nachsehen.
        self._sync_pointer()

    def _load_preview(self, path: str) -> QPixmap | None:
        """Die Vorschau, scharf auch auf skalierten Bildschirmen.

        Gelesen wird gleich in der Größe, die die Karte in echten Pixeln
        braucht — bei JPEG spart das den Großteil des Dekodierens. Die
        Ausrichtung aus den EXIF-Daten wird beachtet, ein Handyfoto steht also
        nicht quer. Kleine Bilder werden nicht hochgerechnet.
        """
        ratio = self.devicePixelRatioF()
        side = max(1, round(self.THUMB_SIZE * ratio))
        reader = QImageReader(path)
        reader.setAutoTransform(True)
        size = reader.size()
        if size.isValid() and (size.width() > side or size.height() > side):
            fit = size.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio)
            reader.setScaledSize(QSize(max(1, fit.width()), max(1, fit.height())))
        image = reader.read()
        if image.isNull():
            logger.warning("Bild nicht lesbar: %s (%s)", path, reader.errorString())
            return None
        if image.width() > side or image.height() > side:
            image = image.scaled(
                side, side,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        pixmap = QPixmap.fromImage(image)
        pixmap.setDevicePixelRatio(ratio)
        return pixmap

    def _refresh_preview(self) -> None:
        """Neu lesen, wenn die Karte auf einen anders skalierten Bildschirm kam."""
        if self._pixmap is None or not self._path:
            return
        ratio = self.devicePixelRatioF()
        if abs(self._pixmap.devicePixelRatio() - ratio) < 0.01:
            return
        fresh = self._load_preview(self._path)
        if fresh is not None:
            self._pixmap = fresh
        else:
            # Datei weg: die alte Vorschau bleibt — und es wird nicht bei jedem
            # Zeichnen wieder versucht.
            self._pixmap.setDevicePixelRatio(ratio)

    def _start_upload(self, path: str, client=None) -> bool:
        """Startet den Upload; False, wenn kein bereiter Hoster da ist."""
        if client is None:
            client = self._hosts.active_client()
        if client is None or not is_ready(client):
            name = host_name_of(client) if client is not None else "keiner"
            logger.debug("Hoster %s nicht bereit (API-Key fehlt) – Upload wird übersprungen.", name)
            return False

        self._cancel_worker()
        self._message = ""
        self._uploading = True
        self._pending_host = host_id_of(client)
        self.set_progress(0.0, self._COLOR_UPLOADING)
        self.update()

        worker = UploadWorker(client, path)
        worker.progress.connect(self._on_upload_progress)
        worker.finished.connect(self._on_upload_finished)
        worker.error.connect(self._on_upload_failed)
        self._worker = worker
        worker.start()
        self.upload_started.emit(self.index, self._pending_host)
        return True

    def _cancel_worker(self) -> None:
        """Bricht den laufenden Upload ab; von ihm kommt danach nichts mehr an.

        Fallen lassen darf die Miniatur ihn: der Worker hält sich selbst, bis
        sein Thread zu Ende ist.
        """
        worker = self._worker
        if worker is not None:
            worker.cancel()
            for signal, slot in (
                (worker.progress, self._on_upload_progress),
                (worker.finished, self._on_upload_finished),
                (worker.error, self._on_upload_failed),
            ):
                try:
                    signal.disconnect(slot)
                except (TypeError, RuntimeError):
                    pass  # bereits getrennt
            self._worker = None
        self._uploading = False

    def _reset_progress(self) -> None:
        self.set_progress(0.0, self._COLOR_PROGRESS)

    def _set_progress_color(self, color: str) -> None:
        # Ein Stylesheet zu setzen kostet; der Fortschritt ändert sich oft,
        # die Farbe selten.
        if color != self._progress_color:
            self._progress_color = color
            self.progress.setStyleSheet(f"background-color: {color};")

    # ------------------------------------------------------------------
    # Upload-Callbacks
    # ------------------------------------------------------------------

    def _from_current_worker(self) -> bool:
        """Kommt das Signal vom laufenden Upload? Von einem abgebrochenen nicht.

        Ohne Absender (direkter Aufruf) zählt es.
        """
        sender = self.sender()
        return sender is None or sender is self._worker

    def _on_upload_progress(self, value: float) -> None:
        if self._from_current_worker():
            self.set_progress(value, self._COLOR_UPLOADING)

    def _on_upload_finished(self, url: str) -> None:
        if not self._from_current_worker():
            return
        self._uploading = False
        self.upload_url = url
        self._upload_host = self._pending_host
        self.set_progress(1.0, self._COLOR_PROGRESS)
        self.uploaded.emit(self.index, url)

    def _on_upload_failed(self, error: str) -> None:
        if not self._from_current_worker():
            return
        self._uploading = False
        self.set_progress(1.0, self._COLOR_ERROR)
        logger.error("Upload Thumb %d fehlgeschlagen: %s", self.index, error)
        self._message = self.FAILED_TEXT
        self.update()
        self.upload_failed.emit(self.index, error)

    # ------------------------------------------------------------------
    # Mauszeiger: Licht setzen, Decke auf und zu
    # ------------------------------------------------------------------

    @pyqtProperty(float)
    def hover(self) -> float:
        return self._hover

    @hover.setter
    def hover(self, value: float) -> None:
        self._hover = value
        self.update()

    @pyqtProperty(float)
    def glow(self) -> float:
        return self._glow

    @glow.setter
    def glow(self, value: float) -> None:
        self._glow = value
        self.update()

    def _animate(self, anim: QPropertyAnimation, current: float, target: float) -> None:
        running = anim.state() == QAbstractAnimation.State.Running
        if running and anim.endValue() == target:
            return
        anim.stop()
        anim.setStartValue(current)
        anim.setEndValue(target)
        anim.start()

    def _under_cursor(self) -> bool:
        """Liegt die Karte an der Stelle, an der der Zeiger gerade steht?"""
        return self.rect().contains(self.mapFromGlobal(QCursor.pos()))

    def _pointer_inside(self) -> bool:
        """Steht der Zeiger auf der Karte — die Decke darüber zählt mit dazu?

        Für den Weg von der Karte auf ihre eigene Decke: dort ist `underMouse`
        noch nicht gesetzt, deshalb zählt auch die Lage.
        """
        if self.underMouse() or self.overlay.underMouse():
            return True
        return self._under_cursor()

    def _pointer_over(self) -> bool:
        """Dasselbe, aber streng — beide Auskünfte müssen übereinstimmen.

        `underMouse()` allein genügt nach einem Dateidialog nicht: es steht
        weiter auf wahr, obwohl der Zeiger längst woanders ist. Qt schickt für
        den Weg über einen modalen Dialog kein Leave, also wird zusätzlich
        nachgesehen, wo der Zeiger wirklich steht.
        """
        return (self.underMouse() or self.overlay.underMouse()) and self._under_cursor()

    def _sync_pointer(self) -> None:
        """Den Zustand nachziehen, wenn Qt keine Maus-Ereignisse geschickt hat."""
        if self._pointer_over():
            self.pointer_entered()
            return

        self._animate(self._hover_anim, self._hover, 0.0)
        self.overlay.conceal()
        for thumb in self._family():
            thumb._dim()

    def _family(self) -> list["ReferenceThumb"]:
        """Alle Miniaturen nebenan — sie leuchten gemeinsam auf."""
        parent = self.parentWidget()
        if parent is None:
            return [self]
        family = parent.findChildren(ReferenceThumb)
        return family if self in family else [*family, self]

    def _aim(self, global_pos: QPointF) -> None:
        """Setzt das Licht auf die Stelle, an der der Zeiger steht."""
        self._light = QPointF(self.mapFromGlobal(global_pos.toPoint()))
        self._animate(self._glow_anim, self._glow, 1.0)
        self.update()

    def _dim(self) -> None:
        self._animate(self._glow_anim, self._glow, 0.0)

    def pointer_moved(self, global_pos: QPointF) -> None:
        """Wird auch von der Decke gerufen, die ja über der Karte liegt."""
        for thumb in self._family():
            thumb._aim(global_pos)

    def pointer_entered(self) -> None:
        self._animate(self._hover_anim, self._hover, 1.0)
        if self.has_image():
            self.overlay.reveal()

    def pointer_left(self) -> None:
        # Der Weg auf die Decke zählt nicht als Verlassen — sie gehört dazu.
        if self._pointer_inside():
            return
        self._animate(self._hover_anim, self._hover, 0.0)
        self.overlay.conceal()
        for thumb in self._family():
            thumb._dim()

    def release_pointer(self) -> None:
        """Licht und Decke aus, auch wenn der Zeiger noch über der Karte steht.

        Für ein Widget, das über der Karte liegt und die Maus übernimmt.
        """
        self._animate(self._hover_anim, self._hover, 0.0)
        self.overlay.conceal()
        self._dim()

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self.pointer_entered()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self.pointer_left()

    def mouseMoveEvent(self, event) -> None:
        super().mouseMoveEvent(event)
        self.pointer_moved(event.globalPosition())

    def mouseReleaseEvent(self, event) -> None:
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(
            event.position().toPoint()
        ):
            self.load_image_dialog()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if not self.isEnabled():
            self.overlay.conceal()

    # ------------------------------------------------------------------
    # Darstellung
    # ------------------------------------------------------------------

    def _card_rect(self) -> QRectF:
        """Die Karte — unter der Maus eine Spur kleiner, wie im Vorbild."""
        card = QRectF(0, 0, self.THUMB_SIZE, self.THUMB_SIZE)
        shrink = self.THUMB_SIZE * (1.0 - self.HOVER_SCALE) / 2 * max(0.0, min(1.0, self._hover))
        return card.adjusted(shrink, shrink, -shrink, -shrink)

    def _spotlight(self, card: QRectF, reach: float, alpha: float) -> QRadialGradient:
        """Der Schein, der dem Zeiger folgt.

        Der Radius hängt an der Kartenseite, nicht an festen Pixeln: eine
        doppelt so große Karte bekommt denselben Schein, nur doppelt so groß.
        Wie weit er reicht, stellt `GLOW_SPREAD` ein — bei 0.25 und der
        voreingestellten Kartenseite von 100 Pixeln sind das 25 Pixel
        Grundradius, den `reach` je Schicht noch streckt.
        """
        side = max(card.width(), card.height())
        radius = max(side * self.GLOW_SPREAD * reach, 1.0)
        gradient = QRadialGradient(self._light, radius)
        gradient.setColorAt(0.0, _faded(self._glow_color, alpha))
        gradient.setColorAt(1.0, _faded(self._glow_color, 0.0))
        return gradient

    def _rounded(self, rect: QRectF, radius: float) -> QPainterPath:
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)
        return path

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            painter.setOpacity(0.4)

        palette = self.palette()
        ink = palette.color(QPalette.ColorGroup.Normal, QPalette.ColorRole.WindowText)
        glow = max(0.0, min(1.0, self._glow))

        card = self._card_rect()
        shape = self._rounded(card, self.RADIUS)

        # Der Rahmen ist die ganze Fläche — gleich darauf deckt sie der Inhalt
        # bis auf einen Streifen von einem Pixel wieder zu.
        painter.fillPath(shape, QBrush(_faded(ink, self.RIM_ALPHA)))
        if glow > 0.0:
            painter.fillPath(shape, QBrush(self._spotlight(card, self.GLOW_REACH, glow)))

        inner = card.adjusted(1, 1, -1, -1)
        inner_shape = self._rounded(inner, max(self.RADIUS - 1, 0))
        painter.fillPath(inner_shape, QBrush(palette.color(QPalette.ColorRole.Base)))

        self._refresh_preview()
        if self.has_image():
            painter.save()
            painter.setClipPath(inner_shape)
            size = QSizeF(self._pixmap.size().scaled(
                inner.size().toSize(), Qt.AspectRatioMode.KeepAspectRatio
            ))
            target = QRectF(QPointF(0, 0), size)
            target.moveCenter(inner.center())
            painter.drawPixmap(target, self._pixmap, QRectF(self._pixmap.rect()))
            painter.restore()
        else:
            # Leer: der Schein liegt auch innen, dazu ein Pluszeichen.
            if glow > 0.0:
                painter.fillPath(
                    inner_shape,
                    QBrush(self._spotlight(card, self.INNER_REACH, self.INNER_ALPHA * glow)),
                )
            self._paint_plus(painter, inner, ink, glow)

        if self._message:
            painter.setPen(QPen(QColor(self._COLOR_ERROR)))
            painter.drawText(
                inner,
                int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap),
                self._message,
            )

        painter.end()

    def _paint_plus(self, painter: QPainter, inner: QRectF, ink: QColor, glow: float) -> None:
        arm = inner.width() * 0.11
        center = inner.center()
        pen = QPen(_faded(ink, 0.22 + 0.45 * glow), 1.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(
            QPointF(center.x() - arm, center.y()), QPointF(center.x() + arm, center.y())
        )
        painter.drawLine(
            QPointF(center.x(), center.y() - arm), QPointF(center.x(), center.y() + arm)
        )
