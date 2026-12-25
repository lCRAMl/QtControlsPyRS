"""qt_controls_pyrs – Bedienelemente für PyQt6-Anwendungen.

Eigenständige Widgets und Helfer, die sich wie ihre Qt-Vorbilder verhalten:

* :class:`GlowButton` – Knopf, der während einer laufenden Aufgabe die
  Beschriftung überblendet und den Rahmen in wandernden Regenbogenfarben
  leuchten lässt.
* :class:`FrameButton` – Knopf, der unter der Maus seinen Schleier abgibt und
  einen feinen Rahmen von außen hereinfahren lässt.
* :class:`DashBorderButton`, :class:`SpreadButton`, :class:`RaisedButton`,
  :class:`ShineButton`, :class:`HaloButton` – fünf Knöpfe aus einer
  CSS-Sammlung, jeder mit einer eigenen Bewegung unter der Maus.
* :class:`PulseHaloButton` – wie :class:`HaloButton`, lässt während einer
  laufenden Aufgabe aber Striche aus dem Rahmen wandern.
* :class:`FiberHaloButton` – dasselbe auffälliger: ziehende Farbflächen
  und schwingende Fasern füllen die ganze Fläche.
* :class:`HaloDropdown` – Auswahlfeld statt ``QComboBox`` im Stil der
  Halo-Knöpfe; die Liste kommt beim Aufklappen aus der Tiefe herein.
* :class:`HaloLineEdit` – einzeilige Eingabe statt ``QLineEdit`` mit
  derselben Leiste; hell, solange die Maus darauf steht oder darin
  geschrieben wird.
* :class:`HaloSpinBox`, :class:`HaloDoubleSpinBox` – Zahlenfelder statt
  ``QSpinBox`` und ``QDoubleSpinBox``, mit zwei feinen Pfeilen rechts.
* :class:`HaloCommandBar` – Befehlsleiste wie ein Menüband: Gruppen mit
  Überschrift, große und kleine Knöpfe (:class:`HaloToolButton`), alle an
  einer ``QAction``; wird das Fenster schmal, fallen erst die Beschriftungen.
* :class:`HaloDialog`, :class:`HaloMessageBox` – Dialog und Rückfrage ohne
  Windows-Rahmen: eigene Titelleiste, feiner Rahmen mit Schein, Knöpfe mit
  eigener Beschriftung.
* :class:`HaloGroupBox` – Gruppenrahmen statt ``QGroupBox``; die
  Überschrift sitzt in einer Lücke im oberen Strich.
* :class:`HaloImageView` – Bildvorschau mit dem Rahmen der HaloPromptBox,
  Platzhaltertext und eingebauter Warte-Animation (pulsierende Symbole über
  dem weichgezeichneten Bild).
* :class:`HaloPromptBox` – mehrzeilige Eingabe im Halo-Stil, die sich über
  den Inhalt darunter ausfahren lässt.
* :class:`HaloChart` – Liniendiagramm mit glühenden Kurven, Gitter und
  Lineal unter der Maus; dazu Markierungslinien und Bänder, waagerecht
  wie senkrecht.
* :class:`HaloSlider` – Schieberegler statt ``QSlider``: ein glühendes Band
  vom Anfang bis zum Griff, der Griff ein Ring, der unter der Maus und beim
  Ziehen heller wird.
* :class:`HaloScrollBar` – Bildlaufleiste als glühendes Band, das sich beim
  Scrollen wellt; senkrecht wie waagerecht.
* :class:`HaloTabWidget` – Reiter statt ``QTabWidget``; beim Wechsel gleitet
  ein Strich zum neuen Reiter, und der Inhalt schiebt sich seitlich hinaus,
  während der nächste hereinkommt.
* :class:`HaloFolderList` – Ordnerbaum als feste Liste im Stil der
  aufgeklappten HaloDropdown-Liste: gleitende Markierung, weiches Rollen,
  Unterordner rollen beim Aufklappen auf; mit HaloScrollBar.
* :class:`HaloTreeWidget` – Baum zum Auswählen statt ``QTreeWidget``: Gruppen
  und Einträge mit Häkchen im Halo-Stil, eine Gruppe hakt alles darunter an
  oder ab; Hervorhebung mit Mitscrollen und per Rechtsklick "Im Explorer
  öffnen" für Einträge mit Ordner.
* :class:`AnimatedToggle` – Schiebeschalter als Ersatz für ``QCheckBox``.
* :class:`FrameToggle`, :class:`LineToggle`, :class:`HaloCheckBox` – Schalter im
  Halo-Stil: ein Rahmen mit gleitender Kugel, ein Strich mit laufender Kugel
  und ein Kästchen, aus dem beim Anhaken ein Strich nach außen läuft.
* :class:`HaloRadioButton` – Auswahlknopf statt ``QRadioButton``: ein
  Ring, der sich beim Wählen füllt und einmal einen Ring nach außen
  schickt.
* :class:`HeartCheckBox` – Herz zum Anhaken, das sich mit einem Hüpfer
  füllt und Funken wegstieben lässt.
* :class:`NumberField`, :class:`IntField` – Zahl und Stückzahl mit Einheit
  daneben; das Zahlenfeld hält darunter Platz für eine Meldung und färbt
  bei :meth:`NumberField.set_error` den Rahmen.
* :class:`ResultGrid` – beschriftete Ergebniswerte in zwei Spalten, in
  einem Halo-Rahmen; die Zahlen stehen in fester Laufweite untereinander.
* :class:`StaleBanner` – Band über einer Anzeige, die nicht mehr zu den
  aktuellen Eingaben gehört.
* :class:`StatusBar` – Statuszeile, die lange Meldungen kurz aufklappt, ohne
  die Fensteraufteilung zu verändern.
* :class:`ReferenceStrip` – waagerecht scrollbare Leiste aus ReferenceThumbs:
  so viele Plätze, wie erlaubt sind; am Rand unter der Maus geht es weiter.
* :class:`ReferenceThumb` – Bild-Miniatur als Karte, deren Rahmen dem Zeiger
  nachleuchtet; lädt die gewählte Datei zum aktiven Hoster einer
  :class:`UploadHosts` hoch (ImgBB, imgdb.io oder ein eigener
  :class:`UploadClient`) und zeigt den Fortschritt. Rechtsklick: neu
  hochladen, Hoster wählen, URL kopieren.
* :class:`PromptEditor` – Eingabefeld, das Abschnittsüberschriften hervorhebt.
* :func:`flash_taskbar` – lässt den Taskleisten-Eintrag blinken (Windows).
* ``Compact…`` – dichter gesetzte Fassungen von Knopf, Auswahlfeld,
  Eingabefeld, Zahlenfeld, Gruppenrahmen, Kästchen, Auswahlknopf und
  Ergebnisraster, dazu :class:`StatusBarButton` und :class:`WideResultGrid`.
  Für Formulare mit dreißig Zeilen untereinander, wo die großzügigen Vorgaben
  zur Verschwendung werden. Die Vorbilder selbst bleiben unverändert.
* :func:`compact_combo` – begrenzt die Breite eines Auswahlfeldes auf eine
  Zeichenzahl, damit ein langer Eintrag nicht das ganze Formular aufzieht.
"""

from .buttons import (
    BusyHaloButton, DashBorderButton, FiberHaloButton, FrameButton,
    GenerateButton, GlowButton, HaloButton, PulseHaloButton, RaisedButton,
    ShineButton, SpreadButton
)
from .checkboxes import (
    AnimatedToggle, FrameToggle, HaloCheckBox, HaloRadioButton, HeartCheckBox,
    LineToggle
)
from .compact import (
    COMPACT_GROUP_SPACING, COMPACT_HEIGHT, COMPACT_PAD, COMPACT_ROOM,
    COMPACT_SPACING, COMPACT_SPACING_X, COMPACT_WRAP_WIDTH, CompactButton, CompactCheckBox, CompactDoubleSpinBox,
    CompactDropdown, CompactGroupBox, CompactIntField, CompactLineEdit,
    CompactNumberField, CompactRadioButton, CompactResultGrid,
    CompactSpinBox, StatusBarButton, WideResultGrid, compact_combo
)
from .dropdowns import HaloDropdown
from .flashtaskbar import flash_taskbar, stop_flashing
from .formfields import (
    IntField, MONO_FAMILY, NumberField, ResultGrid, StaleBanner, mono_font
)
from .halocommandbar import HaloCommandBar, HaloCommandGroup, HaloToolButton, tinted_pixmap
from .halodialog import HaloDialog, HaloMessageBox
from .halofolderlist import HaloFolderList
from .halogroupbox import HaloGroupBox
from .haloimageview import HaloImageView
from .halolineedit import HaloLineEdit
from .halopromptbox import ExpandBar, HaloPromptBox
from .charts import HaloChart
from .haloscrollbar import HaloScrollBar
from .sliders import HaloSlider
from .prompt_editor import PromptEditor, PromptHighlighter
from .spinboxes import HaloDoubleSpinBox, HaloSpinBox
from .statusbar import StatusBar
from .tabs import HaloTabWidget
from .halotreewidget import HaloTreeWidget

# Der Upload (ImgBB, imgdb.io) und die Miniatur, die ihn benutzt, werden erst beim ersten
# Zugriff geladen. Sie ziehen `requests` nach, und das allein kostet beim Start
# rund 180 ms — mehr als der ganze Rest der Sammlung. Wer sie nicht benutzt,
# soll das nicht bezahlen. Von außen ändert sich nichts:
# `from qt_controls_pyrs import ReferenceThumb` geht weiterhin (PEP 562).
_LAZY = {
    "ImgBBApiError": "imgbb",
    "ImgBBClient": "imgbb",
    "ImgBBError": "imgbb",
    "ImgBBFileNotFoundError": "imgbb",
    "ImgBBNetworkError": "imgbb",
    "ImgBBUploadWorker": "imgbb",
    "ProgressBody": "upload",
    "UploadCancelled": "upload",
    "UploadClient": "upload",
    "UploadError": "upload",
    "UploadHosts": "upload",
    "UploadResult": "upload",
    "UploadWorker": "upload",
    "ImgDBApiError": "imgdb",
    "ImgDBClient": "imgdb",
    "ImgDBError": "imgdb",
    "ImgDBNetworkError": "imgdb",
    "ClickableLabel": "referencethumb",
    "CloseButton": "referencethumb",
    "ReferenceThumb": "referencethumb",
    "ReferenceStrip": "referencestrip",
    "ThumbOverlay": "referencethumb",
}


def __getattr__(name: str):
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module
    value = getattr(import_module(f".{module}", __name__), name)
    globals()[name] = value      # beim nächsten Zugriff ohne Umweg
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(_LAZY))


__version__ = "0.5.0"

__all__ = [
    "AnimatedToggle",
    "BusyHaloButton",
    "COMPACT_GROUP_SPACING",
    "COMPACT_HEIGHT",
    "COMPACT_PAD",
    "COMPACT_ROOM",
    "COMPACT_SPACING",
    "COMPACT_SPACING_X",
    "COMPACT_WRAP_WIDTH",
    "ClickableLabel",
    "CloseButton",
    "CompactButton",
    "CompactCheckBox",
    "CompactDoubleSpinBox",
    "CompactDropdown",
    "CompactGroupBox",
    "CompactIntField",
    "CompactLineEdit",
    "CompactNumberField",
    "CompactRadioButton",
    "CompactResultGrid",
    "CompactSpinBox",
    "DashBorderButton",
    "ExpandBar",
    "FiberHaloButton",
    "FrameButton",
    "FrameToggle",
    "GenerateButton",
    "GlowButton",
    "HaloButton",
    "HaloCheckBox",
    "HaloCommandBar",
    "HaloCommandGroup",
    "HaloDialog",
    "HaloDoubleSpinBox",
    "HaloDropdown",
    "HaloFolderList",
    "HaloGroupBox",
    "HaloImageView",
    "HaloLineEdit",
    "HaloMessageBox",
    "HaloPromptBox",
    "HaloRadioButton",
    "HaloChart",
    "HaloScrollBar",
    "HaloSlider",
    "HaloSpinBox",
    "HaloTabWidget",
    "HaloToolButton",
    "HaloTreeWidget",
    "HeartCheckBox",
    "ImgBBApiError",
    "ImgBBClient",
    "ImgBBError",
    "ImgBBFileNotFoundError",
    "ImgBBNetworkError",
    "ImgBBUploadWorker",
    "ImgDBApiError",
    "ImgDBClient",
    "ImgDBError",
    "ImgDBNetworkError",
    "IntField",
    "LineToggle",
    "MONO_FAMILY",
    "NumberField",
    "PromptEditor",
    "ProgressBody",
    "PromptHighlighter",
    "PulseHaloButton",
    "RaisedButton",
    "ReferenceStrip",
    "ReferenceThumb",
    "ResultGrid",
    "ShineButton",
    "SpreadButton",
    "StaleBanner",
    "StatusBar",
    "StatusBarButton",
    "ThumbOverlay",
    "UploadCancelled",
    "UploadClient",
    "UploadError",
    "UploadHosts",
    "UploadResult",
    "UploadWorker",
    "WideResultGrid",
    "__version__",
    "compact_combo",
    "flash_taskbar",
    "mono_font",
    "stop_flashing",
    "tinted_pixmap",
]
