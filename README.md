# qt-controls-pyrs

Bedienelemente für PyQt6, die sich nach außen wie ihre Qt-Vorbilder verhalten.

| Baustein | Ersetzt | Wofür |
| --- | --- | --- |
| `GlowButton` | `QPushButton` | Zeigt an, dass eine Aufgabe läuft: Beschriftung blendet über, Rahmen leuchtet in wandernden Regenbogenfarben |
| `FrameButton` | `QPushButton` | Gibt unter der Maus seinen Schleier ab und fängt dafür einen feinen Rahmen ein, der von außen hereinfährt |
| `DashBorderButton`, `SpreadButton`, `RaisedButton`, `ShineButton`, `HaloButton` | `QPushButton` | Fünf Knöpfe aus einer CSS-Sammlung, jeder mit einer eigenen Bewegung unter der Maus |
| `PulseHaloButton` | `QPushButton` | Wie `HaloButton`, lässt während der laufenden Aufgabe ruhig Striche aus dem Rahmen wandern |
| `FiberHaloButton` | `QPushButton` | Dasselbe auffälliger: ziehende Farbflächen und schwingende Fasern füllen die ganze Fläche |
| `HaloDropdown` | `QComboBox` | Auswahlfeld im Stil der Halo-Knöpfe; die Liste rollt weich auf, Buchstaben springen zum Eintrag |
| `HaloLineEdit` | `QLineEdit` | Einzeilige Eingabe mit derselben Leiste; hell, solange die Maus darauf steht oder darin geschrieben wird |
| `HaloSpinBox`, `HaloDoubleSpinBox` | `QSpinBox`, `QDoubleSpinBox` | Zahlenfelder mit zwei feinen Pfeilen rechts; der benutzte blitzt in der Signalfarbe auf |
| `HaloGroupBox` | `QGroupBox` | Rahmen um eine Gruppe; die Überschrift sitzt in einer Lücke im oberen Strich |
| `HaloCommandBar` | `QToolBar` | Befehlsleiste wie ein Menüband: Gruppen mit Überschrift, große und kleine Knöpfe an `QAction`s; wird das Fenster schmal, fallen erst die Beschriftungen |
| `HaloDialog`, `HaloMessageBox` | `QDialog`, `QMessageBox` | Dialog und Rückfrage ohne Windows-Rahmen: eigene Titelleiste zum Verschieben, feiner Rahmen mit Schein, Knöpfe mit eigener Beschriftung |
| `HaloTabWidget` | `QTabWidget` | Reiter mit gleitendem Strich; beim Wechsel schiebt sich der Inhalt seitlich hinaus und der nächste herein; auf Wunsch schließbar wie im Browser |
| `HaloFolderList` | `QTreeView` für Ordner | Ordnerbaum als feste Liste im Stil der aufgeklappten HaloDropdown-Liste: gleitende Markierung, weiches Rollen, Unterordner rollen beim Aufklappen auf, mit HaloScrollBar |
| `HaloTreeWidget` | `QTreeWidget` | Baum zum Auswählen: Gruppen und Einträge mit Häkchen im Halo-Stil, eine Gruppe hakt alles darunter an oder ab; Hervorhebung mit Mitscrollen, Rechtsklick „Im Explorer öffnen“ |
| `HaloPromptBox` | `QPlainTextEdit` | Eingabefeld im Halo-Stil, das sich über Leisten mit Pfeil über den Inhalt darunter ausfährt |
| `HaloChart` | — | Liniendiagramm: glühende Kurven über zurückhaltendem Gitter, Markierungslinien und Bänder für Soll- und Bereichswerte, unter der Maus ein Lineal mit den Werten aller Kurven |
| `HaloSlider` | `QSlider` | Schieberegler: glühendes Band vom Anfang bis zum Griff, der Griff ein Ring, der unter der Maus und beim Ziehen heller wird; senkrecht wie waagerecht |
| `HaloScrollBar` | `QScrollBar` | Bildlaufleiste als glühendes Band, das sich beim Scrollen wellt; senkrecht wie waagerecht |
| `HaloSpectrum` | — | Echtzeit-Spektrum des Systemtons: links der linke Kanal, rechts der rechte, 0 Hz in der Mitte |
| `AnimatedToggle` | `QCheckBox` | Schiebeschalter mit gleitendem Knopf |
| `FrameToggle`, `LineToggle`, `HaloCheckBox` | `QCheckBox` | Schalter im Halo-Stil: Rahmen mit gleitender Kugel, Strich mit laufender Kugel, Kästchen mit auslaufendem Strich |
| `HaloRadioButton` | `QRadioButton` | Auswahlknopf: ein Ring, der sich beim Wählen füllt und einmal einen Ring nach außen schickt |
| `HeartCheckBox` | `QCheckBox` | Herz zum Anhaken: es füllt sich mit einem Hüpfer, sechs Funken stieben weg |
| `NumberField`, `IntField` | — | Zahl und Stückzahl mit Einheit daneben; das Zahlenfeld hält Platz für eine Meldung und färbt bei `set_error()` den Rahmen |
| `ResultGrid` | — | Beschriftete Ergebniswerte in zwei Spalten im Halo-Rahmen; Zahlen in fester Laufweite untereinander |
| `StaleBanner` | — | Band über einer Anzeige, die nicht mehr zu den aktuellen Eingaben gehört |
| `StatusBar` | `QLabel` in einer Statuszeile | Klappt lange Meldungen kurz auf, ohne das Fenster zu verschieben; Warnungen und Fehler farbig, mit Knopf für Einzelheiten |
| `ReferenceThumb` | — | Bild-Miniatur als Karte, deren Rahmen dem Mauszeiger nachleuchtet; lädt die Datei zum gewählten Hoster hoch (ImgBB, imgdb.io oder ein eigener) und zeigt den Fortschritt; Rechtsklick lädt neu hoch |
| `ReferenceStrip` | — | Waagerecht scrollbare Leiste aus ReferenceThumbs: so viele Plätze, wie erlaubt sind; Ziehen, Mausrad, und am Rand ein Dreieck zum Weiterklicken |
| `PromptEditor` | `QTextEdit` | Hebt Abschnittsüberschriften im Text hervor |
| `flash_taskbar()` | — | Lässt den Taskleisten-Eintrag blinken (Windows) |

Die animierten Widgets holen ihre Farben aus der Palette und sehen deshalb im
Hell- wie im Dunkelmodus richtig aus.

Abhängigkeiten: PyQt6, dazu `requests` — das braucht nur der Upload von
`ReferenceThumb`, und es wird erst geladen, wenn jemand `ReferenceThumb` oder
einen Upload-Client tatsächlich anfasst. Der Import der Sammlung bleibt dadurch
bei rund 100 ms statt 280 ms. Für `HaloSpectrum` kommen `numpy` und `soundcard` dazu, zu
haben über `pip install -e .[audio]`; ohne sie bleibt der Rest der Sammlung
unberührt.

## Aufbau

Knöpfe, Kästchen, Auswahlfelder und Reiter liegen in eigenen Ordnern, weil es
von ihnen mehrere gibt oder geben wird:

```
qt_controls_pyrs/
    buttons/      GlowButton, FrameButton, die fünf aus hoverbuttons.py
    checkboxes/   AnimatedToggle, HeartCheckBox, FrameToggle, LineToggle,
                  HaloCheckBox, HaloRadioButton
    dropdowns/    HaloDropdown
    spinboxes/    HaloSpinBox, HaloDoubleSpinBox
    tabs/         HaloTabWidget
    formfields.py, halocommandbar.py, halodialog.py, halofolderlist.py, halogroupbox.py,
    halolineedit.py, halotreewidget.py, statusbar.py,
    referencethumb.py, halopromptbox.py, haloscrollbar.py, halospectrum.py,
    audiosource.py, upload.py, imgbb.py, imgdb.py, prompt_editor.py, flashtaskbar.py
```

`formfields.py` fasst zusammen, woraus ein Eingabeformular besteht:
`NumberField`, `IntField`, `ResultGrid` und `StaleBanner`. Sie sind keine
Ersatzteile für ein einzelnes Qt-Vorbild, sondern zusammengesetzt — und bauen
ihrerseits auf `HaloSpinBox`, `HaloDoubleSpinBox` und `HaloGroupBox` auf.

Der `HaloRadioButton` liegt bei den Kästchen, obwohl er nach außen ein
`QRadioButton` ist und kein `QCheckBox`: er stellt dieselbe Frage — angekreuzt
oder nicht — und teilt sich mit den Schaltern die Grundform `_HaloTick`.

Importiert wird weiterhin aus dem Paket selbst — `from qt_controls_pyrs import
GlowButton` —, die Ordner sind also nur innen sichtbar. Einzige Ausnahme ist
`HaloSpectrum`: es braucht numpy und soundcard und wird deshalb eigens geholt
(`from qt_controls_pyrs.halospectrum import HaloSpectrum`), damit niemand die
beiden Pakete mitschleppt, der das Spektrum nicht benutzt. Wer mag, greift auch
direkt zu: `from qt_controls_pyrs.buttons import GlowButton`.

## Installation

Direkt von GitHub (das Paket liegt nicht auf PyPI):

```
pip install "qt-controls-pyrs @ git+https://github.com/lCRAMl/QtControlsPyRS.git"
```

Wer an der Sammlung selbst arbeitet, klont sie und installiert sie editierbar.
Änderungen wirken dann sofort in allen Projekten, die sie benutzen:

```
git clone https://github.com/lCRAMl/QtControlsPyRS.git
pip install -e QtControlsPyRS
```

PyInstaller findet das Paket danach von allein — es enthält keine Bilddateien,
also braucht die `.spec` keine Zusatzeinträge.

## In eine bestehende Anwendung einbinden

Die Widgets zeichnen sich selbst und holen ihre Farben aus der Palette. Wer in
seiner Anwendung eine Palette setzt — üblich ist `app.setStyle("Fusion")` und
ein `QPalette` gleich beim Start —, bekommt sie also ohne Zutun im Stil des
Programms. Wichtig ist nur die Reihenfolge: erst die Palette setzen, dann die
Fenster bauen.

Ein Stylesheet (`setStyleSheet`) wirkt dagegen **nicht** auf sie. Das ist keine
Lücke, sondern der Preis dafür, dass sie ihr Aussehen selbst in die Hand nehmen:
Qt fragt bei einem selbstgezeichneten Widget keine QSS-Regeln ab. Was eine
Anwendung im Stylesheet stehen hat, gehört für diese Widgets also in die Palette
oder in eine eigene Unterklasse mit den passenden Konstanten.

Wo ein Widget etwas auf Palettenfarben nicht abbilden kann — die Signalfarbe des
`FiberHaloButton`, die Herzfarbe der `HeartCheckBox` —, gibt es einen Setter und
eine Klassenkonstante dafür.

## Ausprobieren

```
python examples/demo.py
```

Zeigt das Prompt-Feld, Schalter, Reiter, Auswahlfeld, Herz, alle Knöpfe, die
Bild-Miniatur und die Statuszeile in einem Fenster, im Dunkelmodus. Mit gesetztem `IMGBB_API_KEY` lädt die Miniatur
zu ImgBB hoch, sonst bleibt es bei der Vorschau — bis man per Rechtsklick
imgdb.io wählt, das ohne Key auskommt.

## GlowButton

```python
from qt_controls_pyrs import GlowButton

button = GlowButton("✨ Generate AI", busy_text="Generating")
button.setFixedHeight(50)
button.clicked.connect(start)

def start():
    button.setEnabled(False)
    button.start_busy()          # Text blendet über, Rahmen wird zum Regenbogen

def done():
    button.stop_busy()           # blendet zurück
    button.setEnabled(True)
```

Im Ruhezustand eine abgerundete Fläche mit ruhigem Rahmen in der Akzentfarbe.
Nach `start_busy()` zoomt die Ruhe-Beschriftung heraus und verblasst, während
die Arbeits-Beschriftung hereinzoomt — beide werden währenddessen gleichzeitig
gezeichnet, der Übergang ist also weich. Gleichzeitig wandern sieben Farben
waagrecht durch den Rahmen; darunter liegt derselbe Verlauf als breiterer,
halbtransparenter Strich, was das Leuchten ergibt.

Weil der Knopf sich selbst zeichnet, bleibt die Schrift auch im gesperrten
Zustand gut lesbar, statt grau zu verblassen.

Einstellbar über Klassenkonstanten: `RADIUS`, `BORDER_W`, `GLOW_W`, `GLOW_A`,
`MORPH_MS` (Dauer der Überblendung), `CYCLE_MS` (Dauer eines Farbdurchlaufs),
`ZOOM` (Zoomweite) und `RAINBOW` (die Farbfolge; erste und letzte Farbe sollten
gleich sein, damit das Band nahtlos umläuft).

`GenerateButton` ist ein Alias auf `GlowButton` für älteren Code.

## FrameButton

```python
from qt_controls_pyrs import FrameButton

button = FrameButton("Mit Rahmen")
button.setFixedHeight(44)
button.clicked.connect(los)
```

Nachbau des CSS-Musters `.btn-three`: im Ruhezustand liegt ein hauchdünner
Schleier (10 %) über der ganzen Fläche und kein Rahmen ist zu sehen. Kommt die
Maus darauf, schrumpft der Schleier in 300 ms zur Mitte und verblasst, während
gleichzeitig ein feiner Rahmen (50 %) von außen hereinfährt und sichtbar wird.
Beim Verlassen läuft beides rückwärts. Die Fläche darunter hellt in 500 ms leicht
auf — das ist das `transition: all 0.5s` der Vorlage.

Schleier und Rahmen nehmen die Textfarbe aus der Palette, nicht fest Weiß: im
Dunkelmodus ist das dasselbe wie im CSS, im Hellmodus wären weiße Schichten auf
hellem Grund unsichtbar. Der Knopf zeichnet auch seine Beschriftung selbst,
damit Schleier und Rahmen darüber liegen (in CSS haben beide `z-index: 1`) und
die Schrift im gesperrten Zustand lesbar bleibt.

Der Rahmen startet außerhalb der Fläche, und Qt zeichnet nicht über den
Widget-Rand hinaus. Deshalb hält der Knopf `RING_ROOM` Pixel Rand frei: die
sichtbare Fläche ist etwas kleiner als die Widget-Geometrie, `sizeHint()` rechnet
den Rand mit ein. Bei kleinen Knöpfen entspricht der Weg genau `scale(1.2)`, bei
breiten bleibt er bei `RING_ROOM` Pixeln stehen, statt mit der Breite
mitzuwachsen — sonst käme der Rahmen bei einem breiten Knopf von sehr weit außen
und die Fläche müsste ein Fünftel der Breite dafür hergeben.

Wird der Knopf gesperrt, während die Maus darauf steht, nimmt er Schleier und
Rahmen selbst zurück — ein gesperrtes Widget bekommt kein `leaveEvent` mehr.

Einstellbar über Klassenkonstanten: `RADIUS` (0 = eckig wie im CSS), `VEIL_A`
und `VEIL_END` (Deckkraft und Endgröße des Schleiers), `RING_A`, `RING_W`,
`RING_START` und `RING_ROOM` (Rahmen), `HOVER_MS`, `TINT_MS` und `TINT`
(Aufhellung der Fläche, 100 = keine).

## HaloDropdown

```python
from qt_controls_pyrs import HaloDropdown

dropdown = HaloDropdown()
dropdown.setPlaceholderText("Ordner wählen")
dropdown.addItems(["Portraits", "Landschaft", "Produkte"])
dropdown.setCurrentIndex(-1)                  # noch nichts gewählt
dropdown.currentTextChanged.connect(ordner_gewählt)

if dropdown.currentIndex() < 0:
    dropdown.flash()                          # Rahmen blinkt rot
```

Eine `QComboBox` mit eigenem Aussehen: `addItem()`, `addItems()`, `clear()`,
`currentText()`, `setCurrentIndex()`, `setPlaceholderText()` und die Signale
`currentIndexChanged`, `currentTextChanged` und `activated` funktionieren
unverändert, auch `isinstance(w, QComboBox)` bleibt wahr. Ein Austausch gegen
eine vorhandene `QComboBox` ist also eine Zeile.

### Die Leiste

Sie sieht aus wie ein `PulseHaloButton` in Ruhe: ein feiner, halbdurchsichtiger
Rahmen, innen nichts — dort steht der Hintergrund des Programms. Unter der Maus
wird der Rahmen weiß und innen glimmt es auf, ohne den Strich, der beim Halo
nach außen wandert. Rechts zeigt ein Pfeil nach unten; ist die Liste offen,
dreht er sich in 200 ms nach links. Wechselt die Auswahl, blendet der alte Text
aus und der neue ein. Solange nichts gewählt ist (`currentIndex() == -1`), steht
der Platzhalter gedimmt da.

Links und rechts hält sie denselben Rand frei wie die Halo-Knöpfe (`ROOM`),
sodass Leiste und Knopf in einer Spalte bündig untereinander stehen.

`flash()` lässt den Rahmen kurz rot blinken, dreimal in 600 ms — etwa, wenn
noch eine Wahl fehlt. Auch ein gesperrtes Feld blinkt kräftig, gerade dann soll
man es sehen. Ein Stylesheet wirkt auf das selbstgezeichnete Feld nicht; das
ist der Ersatz dafür.

### Die Liste

Ein dunkles Feld in der Eingabefarbe des Programms (`Base`) mit demselben
Rahmen. Beim Aufklappen rollt es von der Leiste aus auf (`UNFOLD_MS`, schnell
los und weich aus); jeder Eintrag blendet ein und gleitet 8 Pixel nach
(`SLIDE`, `ITEM_MS`), sobald die Kante ihn erreicht. Der Versatz ergibt sich
aus der Kante, nicht aus einer Wartezeit je Eintrag — deshalb dauert es bei 3
wie bei 10 Einträgen rund 250 ms. Klappt die Liste nach oben auf, läuft alles
spiegelbildlich: die Kante wandert nach oben, der Eintrag an der Leiste kommt
zuerst.

Bewegt werden nur Lage, Deckkraft und die Kante — skaliert wird nichts. Das
ist Absicht: Qt zeichnet Schrift bei jeder Zwischengröße neu, und die
Buchstaben rasten dabei auf andere Pixel. Skalierte Schrift wirkt deshalb
unruhig, verschobene nicht. Die Einträge verlassen dabei nie das Feld.

Die Markierung gleitet von Eintrag zu Eintrag, statt zu springen — mit Maus,
Pfeiltasten und Buchstaben. Lange Listen rollen mit dem Mausrad weich; ein
schmaler Balken rechts zeigt, wo man ist. Nach einem Klick leuchtet der gewählte
Eintrag kurz auf, dann blendet die ganze Liste in 150 ms aus und gleitet dabei
ein paar Pixel zur Leiste zurück. Escape oder ein Klick daneben klappen sie ohne
Änderung zu.

### Buchstaben und Sortierung

Ein Buchstabe springt zum ersten Eintrag, der damit beginnt — offen wie
geschlossen. Derselbe Buchstabe noch einmal springt zum nächsten, schnell
hintereinander getippt zählt der ganze Anfang: „sc" findet „Schatten", nicht
das nächste „S…". Groß/Klein und Akzente zählen nicht, „a" findet auch
„Äpfel". So verhalten sich Listen in Qt überall.

`SORTED = True` sortiert die Einträge dazu deutsch: Ä bei A, ohne Groß/Klein,
Zahlen nach ihrer Größe („Ordner 2" vor „Ordner 10"). Die Auswahl bleibt beim
Sortieren am selben Eintrag. Ein Platzhalter-Eintrag wie „Bitte wählen" würde
dabei mitsortiert — dafür gibt es `setPlaceholderText()`.

### Einstellen

Wie bei den Knöpfen über eine eigene Klasse, die alle Abweichungen an einer
Stelle sammelt:

```python
class OrdnerAuswahl(HaloDropdown):
    SORTED    = True
    UNFOLD_MS = 200        # so lange rollt das Feld auf
    ITEM_MS   = 160        # so lange gleitet ein Eintrag an seinen Platz
    CLOSE_MS  = 150        # Zuklappen
    RADIUS    = 8          # Ecken von Leiste und Liste
    HIGHLIGHT = "#5a8cff"
```

Außerdem `SLIDE` (wie weit ein Eintrag gleitet). Der Feinschliff steht in
`GLIDE_MS`, `SCROLL_MS`, `CONFIRM_MS`, `SWAP_MS` und `CLOSE_SLIDE`, das Blinken
in `FLASH_COLOR`, `FLASH_MS` und `FLASH_COUNT`. Außerdem: `HEIGHT`,
`ROOM`, `ROOM_Y`, `PAD`, `ALIGN`, `UPPERCASE`, `OUTLINE_ALPHA`, `INNER_GLOW`,
`HOVER_MS`, `ARROW`, `ARROW_MS`, `ITEM_HEIGHT`, `LIST_PAD` und `GAP`.

Nicht unterstützt ist `setEditable(True)` — dafür bräuchte es ein Eingabefeld
in der Leiste.

## HaloCommandBar

```python
from qt_controls_pyrs import HaloCommandBar

bar = HaloCommandBar()
datei = bar.add_group("Datei")
datei.add_action(neu_action)                    # groß: Symbol über der Schrift
datei.add_action(oeffnen_action)
datei.add_action(speichern_action, "small")     # klein: zu zweit übereinander
datei.add_action(speichern_unter_action, "small")
bar.add_stretch()                               # alles danach steht rechts
bar.add_group("Hilfe").add_action(hilfe_action)
layout.addWidget(bar)
```

Ein Menüband im Halo-Stil. Die Leiste besteht aus Gruppen mit einer blassen
Überschrift darunter; zwischen zwei sichtbaren Gruppen steht ein feiner
Trennstrich, unten läuft eine Grundlinie über die ganze Breite.

### Alles hängt an der QAction

Jeder Knopf (`HaloToolButton`) zeigt eine `QAction`: Text, Symbol, gesperrt,
angehakt und ein angehängtes Menü kommen von dort und folgen ihr, wenn sie sich
ändert. Die Anwendung schaltet also Aktionen, nie Knöpfe — dieselbe Aktion kann
gleichzeitig im Kontextmenü stehen und über ihren Kurzbefehl auslösen. Der
Tooltip nennt den Kurzbefehl („Save (Ctrl+S)“) und darunter den Statustext.
Hat die Aktion ein Menü (`setMenu`), öffnet ein Klick es sofort, und neben der
Schrift steht ein kleiner Pfeil.

Die Knöpfe nehmen nie den Tastaturfokus. Kurzbefehle sollen dort wirken, wo
gerade gearbeitet wird — in einem Zeichenfeld etwa —, nicht in der Leiste.

Kleine Knöpfe füllen eine Spalte mit `SMALL_ROWS` (2) Plätzen, bevor die
nächste beginnt; ein großer Knopf ist immer eine eigene Spalte.
`add_widget(widget)` stellt ein beliebiges Widget als Spalte dazu, etwa einen
Schalter oder ein Auswahlfeld. Eine Gruppe blendet man mit `setVisible(False)`
aus; die Leiste rückt nach und nimmt den Trennstrich mit — so lassen sich je
nach Arbeitsbereich andere Gruppen zeigen.

### Wie sie aussieht

In Ruhe ist ein Knopf flach: Symbol und Schrift, kein Rahmen. Unter der Maus
glimmt er innen auf und bekommt einen feinen Rahmen, wie die Leiste des
`HaloDropdown`. Ein angehakter Knopf (ein Werkzeugmodus) nimmt die
Signalfarbe an und trägt unten denselben Strich wie der aktive Reiter des
`HaloTabWidget` — bewusst zurückhaltend, denn ein Modus steht oft lange an.
Gesperrte Knöpfe blassen ab.

Symbole werden in der Schriftfarbe eingefärbt (`TINT_ICONS = True`): man
zeichnet sie einfarbig schwarz, und sie passen zu Hell wie Dunkel, ohne zwei
Sätze zu pflegen. Wer farbige Symbole zeigen will, setzt `TINT_ICONS = False`.
Die eingefärbten Bilder werden zwischengespeichert; `tinted_pixmap()` steht
auch für eigene Zwecke bereit.

### Wenn der Platz knapp wird

Die Leiste hält das Fenster nicht breit. Reicht die Breite nicht, gibt sie in
zwei Stufen nach (`density()`): zuerst verlieren die kleinen Knöpfe ihre
Schrift, dann auch die großen, und die Überschriften werden gekürzt. Was ohne
Schrift dasteht, erklärt sein Tooltip. Die Höhe bleibt in jeder Stufe gleich,
nichts darunter springt. Ein Knopf ohne Symbol behält seine Schrift immer.

### Einstellen

Am Knopf (`HaloToolButton`): `ICON_LARGE`, `ICON_SMALL`, `LARGE_H`, `SMALL_H`,
`LARGE_MIN_W`, `PAD`, `GAP`, `RADIUS`, `INNER_GLOW`, `HOVER_ALPHA`, `HOVER_MS`,
`ACCENT` bzw. `setAccentColor()`, `CHECKED_FILL`, `CHECKED_GLOW`,
`CHECKED_SPREAD` und `TINT_ICONS`. An der Gruppe (`HaloCommandGroup`):
`SMALL_ROWS`, `COLUMN_GAP`, `ROW_GAP`, `CAPTION_H`, `CAPTION_ALPHA`,
`CAPTION_SCALE`. An der Leiste: `PAD_X`, `PAD_Y`, `GROUP_SPACING`,
`SEPARATOR_ALPHA`, `BASE_ALPHA`.

## HaloDialog und HaloMessageBox

```python
from qt_controls_pyrs import HaloDialog, HaloMessageBox

answer = HaloMessageBox.ask(
    self, "Muster löschen", "Muster 7 löschen?",
    "Die SPS kann PatternId 7 verwenden.", kind="warning",
    buttons=(("delete", "Löschen"), ("cancel", "Abbrechen")), default="cancel")
if answer == "delete":
    ...
```

Dialoge ohne den Fensterrahmen des Betriebssystems. `HaloDialog` ist ein
`QDialog` mit eigener schmaler Titelleiste - Überschrift links, ein X rechts,
das unter der Maus rot hinterlegt wird -, darunter die Fläche für den Inhalt
und ringsum ein feiner Rahmen mit weichem Schein, derselbe Strich wie bei den
Halo-Knöpfen. Verschoben wird an der Titelleiste. `exec()`, `accept()` und
`reject()` bleiben die von `QDialog`: Escape und das X brechen ab, Enter löst
den Standardknopf aus.

Der Inhalt gehört auf `dialog.body`, nicht auf den Dialog selbst - um die
Fläche liegen Titelleiste, Rahmen und der durchsichtige Rand für den Schein:

```python
dialog = HaloDialog("Optionen", self)
form = QFormLayout(dialog.body)
form.addRow("Raster", feld)
```

`HaloMessageBox` ist darauf die Rückfrage, die sonst `QMessageBox` wäre: ein
Symbol für die Art (`"info"`, `"question"`, `"warning"`, `"error"`), fett der
Text, darunter der Zusatztext, rechts unten die Knöpfe. Knöpfe sind Paare aus
Schlüssel und Beschriftung; `ask()` gibt den Schlüssel zurück, oder `None`,
wenn mit Escape oder X geschlossen wurde - das zählt wie Abbrechen. Mit
`details` (etwa einem Traceback) erscheint links ein Knopf, der die
Einzelheiten in fester Laufweite aufklappt.

Dateidialoge bleiben bewusst die des Betriebssystems: Favoriten,
Netzlaufwerke und Suche bietet nur er.

Einstellbar: am Dialog `SHADOW`, `RADIUS`, `OUTLINE_ALPHA`, `GLOW_ALPHA`,
`BASE_ALPHA`, `PAD`; an der Rückfrage `KINDS` (Zeichen und Farbe je Art),
`TEXT_WIDTH` und `DETAILS_TEXT`.

## HaloTabWidget

```python
from qt_controls_pyrs import HaloTabWidget

tabs = HaloTabWidget()
tabs.addTab(einstellungen, "Einstellungen")
tabs.addTab(prompt_seite, "Prompt")
tabs.currentChanged.connect(reiter_gewechselt)
```

Ein `QTabWidget` mit eigener Leiste und eigenem Übergang: `addTab()`,
`insertTab()`, `removeTab()`, `setCurrentIndex()`, `currentWidget()`,
`setTabText()`, `setTabEnabled()` und das Signal `currentChanged`
funktionieren unverändert, auch `isinstance(w, QTabWidget)` bleibt wahr.
`currentWidget()` ist sofort die neue Seite — das Gleiten ist nur die Anzeige.

### Die Leiste

Die Reiter teilen sich die ganze Breite, jeder bekommt gleich viel. Unter dem
aktiven liegt ein dünner Strich in der Signalfarbe auf einer blassen
Grundlinie, die über die ganze Breite läuft. Beim Wechsel gleitet der Strich
hinüber, und die Beschriftungen blenden mit ihm um: der aktive Reiter steht
weiß, die anderen gedimmt, und unter der Maus hellt ein inaktiver Reiter auf.
Zu lange Namen werden mit „…" gekürzt.

### Der Übergang

Der ganze Inhalt schiebt sich zur Seite hinaus und wird dabei unscharf, der
neue kommt von der anderen Seite herein und wird scharf. Liegt der neue Reiter
rechts, wandert alles nach links, sonst spiegelbildlich. Inhalt und Strich
laufen auf Federn wie im Vorbild [animate-ui](https://animate-ui.com/docs/primitives/animate/tabs):
schnell los, weich aus, ohne sichtbares Nachschwingen; der Strich ist dabei
etwas gemächlicher als der Inhalt. Wer mitten im Gleiten zurückklickt, lenkt
die Bewegung mit dem Schwung von eben um. Ein dritter Reiter lässt den
Zwischenstand als Ganzes hinausgleiten.

Während des Gleitens liegt über dem Inhalt eine Decke mit zwei Aufnahmen: der
alten Seite und der neuen. Die echten Seiten bewegen sich nicht. Das hält den
Übergang ruckfrei, egal wie viel auf einer Seite steht, und die Unschärfe wird
nur einmal berechnet. Zwei Folgen davon: Was sich in diesen gut 400 ms auf
einer Seite ändert, sieht man erst danach, und Klicks auf den Inhalt kommen so
lange nicht durch. Die Leiste bleibt bedienbar.

Die Höhe ist fest: alle Seiten bekommen dieselbe Fläche, und nichts unterhalb
des Widgets verschiebt sich beim Wechsel. Wird der Reiter gesetzt, bevor das
Widget zu sehen ist — etwa beim Einlesen der zuletzt gewählten Seite —, steht
er sofort da, ohne Gleiten.

### Einstellen

```python
class Reiter(HaloTabWidget):
    ACCENT   = "#5a8cff"   # Farbe des Strichs
    SLIDE_MS = 430         # so lange gleitet der Inhalt (0 = sofort)
    LINE_MS  = 550         # so lange gleitet der Strich
    BLUR     = 8           # Unschärfe der gleitenden Seiten (0 = keine)
```

Außerdem `HEIGHT` (Höhe der Leiste), `PAD`, `LINE` (Dicke des Strichs),
`BASE_ALPHA` (Grundlinie), `IDLE_ALPHA` und `HOVER_ALPHA` (Beschriftung der
inaktiven Reiter) und `HOVER_MS`. `setAccentColor()` ändert die Farbe für ein
einzelnes Widget.

`ROOM` rückt Leiste und Gleiten links und rechts ein (Voreinstellung 0). Steht
das Widget in einer Spalte mit Halo-Knöpfen, setzt man es auf deren Rand —
`ROOM = HaloButton.ROOM` —, dann enden Grundlinie und gleitender Inhalt genau
an ihrem Rahmen. Die Seiten selbst behalten die ganze Breite: ein
`HaloDropdown` darauf hält seinen Rand selbst frei, alles andere bekommt ihn
als Rand im Layout der Seite.

### Schließbare Reiter

```python
tabs.setTabsClosable(True)
tabs.setTabClosable(0, False)                 # die Startseite bleibt fest
tabs.tabCloseRequested.connect(tabs.removeTab)
```

Wie im Browser: jeder Reiter trägt rechts ein ×, das unter der Maus auf einem
roten Kreis steht — dasselbe Rot wie das X der `HaloDialog`. Ein Klick darauf
oder ein Mittelklick auf den Reiter meldet `tabCloseRequested(index)`;
entfernt wird der Reiter erst vom Programm, wie bei `QTabWidget`. Ein Klick
aufs × wechselt nicht erst zu dem Reiter, und wer mit gedrückter Taste vom ×
wegzieht, schließt nichts.

Das × zeichnet die Leiste selbst, so wie die Beschriftung. Qt legt sonst je
Reiter einen eigenen Knopf als Kind-Widget an, und der würde beim Schließen
mitten in seinem eigenen Klick gelöscht. Hier gibt es nur die Leiste, und die
lebt weiter.

Schließbare Reiter sind so breit wie ihre Beschriftung und stehen links — gleich
breit über die ganze Leiste hieße, dass jeder neue Reiter alle anderen schmaler
zieht und das × bei jedem Öffnen wandert. Wird es eng, kürzt die Leiste die
Beschriftungen (der ganze Name steht dann im Tooltip), und reicht auch das
nicht, blättern Pfeile weiter.

`setTabClosable(index, False)` macht einen Reiter fest. Gemerkt wird das an der
Seite, nicht an der Nummer: es bleibt richtig, wenn davor Reiter dazukommen
oder verschwinden. `isTabClosable(index)` fragt es ab.

Einstellbar: `CLOSE_SIZE` (Trefferfläche und roter Kreis), `CLOSE_X` (halbe
Länge der Striche), `CLOSE_GAP`, `CLOSE_ALPHA` (Deckkraft des × im Verhältnis
zur Beschriftung) und `CLOSE_HOT`.

Nicht unterstützt: Reiter an der Seite oder unten, Symbole und verschiebbare
Reiter — die Leiste zeichnet nur Beschriftung und ×. Den Dokumentmodus
schaltet das Widget selbst ein; ohne ihn käme der Qt-Rahmen um die Seiten
zurück.

## HaloFolderList

```python
from qt_controls_pyrs import HaloFolderList

ordner = HaloFolderList()
ordner.setPlaceholderText("Kein Ordner eingebunden")
for node in knoten:                                   # Eltern vor ihren Kindern
    ordner.add_item(node.id, node.name, parent=node.parent_id,
                    detail=str(node.anzahl), tooltip=node.pfad, data=node)
ordner.item_selected.connect(zeige_ordner)            # data des Eintrags
ordner.context_menu_requested.connect(zeige_menue)    # data, globale Position
```

Die aufgeklappte Liste des `HaloDropdown`, fest im Fenster und mit
Unterordnern — gebaut für den Ordnerbaum des PicPromptEditor. Dieselbe Fläche
in der Eingabefarbe (`Base`) mit feinem Rahmen, dieselbe Markierung, die von
Eintrag zu Eintrag gleitet, dasselbe weiche Rollen; als Bildlaufleiste steht
die `HaloScrollBar` daneben.

**Einträge** haben einen Schlüssel, eine Beschriftung, rechts daneben blass eine
Angabe (`detail`, etwa eine Anzahl), einen Tooltip und beliebige Daten.
`parent` ist der Schlüssel des Elternordners. Geschwister stehen deutsch
sortiert wie bei `HaloDropdown.SORTED` (Ä bei A, „Ordner 2“ vor „Ordner 10“);
`SORTED = False` lässt die Reihenfolge, in der sie dazukamen. Ein Neuaufbau mit
tausend Einträgen kostet einen Durchlauf, nicht tausend: gezählt wird erst,
wenn jemand fragt.

**Aufklappen.** Ein Eintrag mit Unterordnern trägt links den Pfeil des
Dropdowns; zu zeigt er nach rechts, auf dreht er sich nach unten. Ein Klick auf
den Pfeil klappt nur, ohne zu wählen; ein Doppelklick, die Leertaste oder →/←
klappen ebenso. Beim Aufklappen rollt der Block der Unterordner von seinem
Eintrag aus auf, wie die Liste von der Leiste: die Kante wandert nach unten,
jeder Eintrag blendet ein und gleitet ein paar Pixel nach, sobald sie ihn
erreicht, und was darunter steht, rückt mit. Zuklappen läuft rückwärts.
`set_expanded(key, offen, animated=False)` springt.

**Markierung.** Sie folgt der Maus und gleitet, wenn die Maus die Liste
verlässt, zum gewählten Eintrag zurück; die Tastatur übernimmt sie wie in der
Dropdown-Liste. Der gewählte Eintrag steht fett und behält einen blassen Grund,
solange die Markierung woanders steht. Während ein Kontextmenü offen ist,
bleibt sie bei dessen Eintrag.

**Signale.** `item_selected(data)` kommt bei jedem Klick auf einen Eintrag —
auch auf den schon gewählten, damit ein Programm neu laden kann — und wenn die
Tastatur den gewählten Eintrag wechselt. `set_current()` aus dem Programm
meldet es nicht. `current_changed(data)` kommt bei jedem Wechsel, gleich
woher; `item_activated(data)` bei Doppelklick und Enter;
`context_menu_requested(data, globale_position)` beim Rechtsklick — das Menü
baut das Programm. Ein Rechtsklick wählt nicht, wie im Explorer.

**Neuaufbau.** Aufklappzustand und gewählter Eintrag überstehen `clear()`:
kommen danach dieselben Schlüssel wieder, steht alles wie vorher. `reset()`
vergisst auch das. Zum Abfragen und Setzen: `current_key()`, `current_data()`,
`set_current(key)` (klappt die Eltern auf und rollt den Eintrag ins Bild),
`expanded_keys()`, `set_expanded_keys()`, `expand_to()`, `expand_all()`,
`collapse_all()`, `visible_keys()`, `key_at(pos)` und `scroll_to(key)`.
Buchstaben springen zum nächsten sichtbaren Eintrag, der damit beginnt.

Einstellbar: `ITEM_HEIGHT`, `INDENT`, `PAD`, `LIST_PAD`, `RADIUS`,
`OUTLINE_ALPHA`, `HIGHLIGHT`, `CURRENT_ALPHA`, `DETAIL_ALPHA`, `SORTED`,
`ARROW`, `ARROW_W`, `ARROW_MS`, `GLIDE_MS`, `SCROLL_MS`, `UNFOLD_MS`, `ITEM_MS`,
`SLIDE` und `WHEEL_ROWS`. Die Farben kommen sonst aus der Palette (`Base`,
`ButtonText`), wie bei der Dropdown-Liste.

## HaloTreeWidget

```python
from qt_controls_pyrs import HaloTreeWidget

tree = HaloTreeWidget()
for album in alben:
    tree.add_entry(album.url, album.name, ["Events", "2024"],
                   checked=album.neu, data=album, folder=album.ordner)
tree.checked_changed.connect(lambda gewaehlt, alle: label.setText(f"{gewaehlt} von {alle}"))

auswahl = tree.checked_data()        # die Daten der angehakten Einträge
```

Ein `QTreeWidget` zum Auswählen aus einer Struktur – gebaut für den Gallery
Downloader, wo man nach dem Laden einer Galerie anhakt, welche Alben
heruntergeladen werden.

**Gruppen und Einträge.** Eine Gruppe entsteht über ihren Pfad
(`group(["Events", "2024"])`, Eltern gleich mit) und ist aufgeklappt. Ein
Eintrag hat einen eindeutigen Schlüssel und beliebige Daten (`add_entry`);
`entry(key)` liefert das `QTreeWidgetItem`, an dem Text, Farbe und Tooltip
wie gewohnt gesetzt werden. Das Aussehen neuer Gruppen bestimmt
`decorate_group()` – hier oberste Ebene fett, eine Unterklasse setzt etwa
ein Ordnersymbol davor.

**Häkchen.** Die Kästchen sehen aus wie die der `HaloCheckBox`: feiner
Rahmen, angehakt ein gefüllter Kern in der Signalfarbe, „teilweise“ ein
blasser Kern. Das Häkchen einer Gruppe folgt ihren Einträgen, ein Klick
darauf hakt alles darunter an oder ab. Gefragt wird mit `checked_keys()` oder
`checked_data()` – in der Reihenfolge, in der die Einträge dazukamen –,
gesetzt mit `set_checked()`, `check_all()` und `check_where(lambda key, data:
…)`. `checked_changed(gewählt, insgesamt)` kommt einmal nach einer Reihe von
Änderungen, nicht für jedes Häkchen. `set_checkable(False)` sperrt die
Häkchen, solange die Auswahl nicht geändert werden darf; sichtbar bleiben sie.

**Wo gerade gearbeitet wird.** `highlight(item)` legt einen Hintergrund in
der Signalfarbe unter den Eintrag (die vorige Hervorhebung verschwindet) und
scrollt ihn in die Mitte; `reveal(item)` scrollt nur. Beides geschieht einmal
pro Durchlauf der Ereignisschleife: `scrollToItem` rechnet das Layout des
ganzen Baums neu, und bei Hunderten neuer Einträge in kurzer Folge wäre das
bei jedem einzelnen zu teuer (1400 Einträge: 0,2 s statt 9 s).

**Ordner.** `add_entry(…, folder=…)` oder `set_folder(item, ordner,
parents=True)` geben einem Eintrag seinen Ordner auf der Platte; mit
`parents=True` bekommen die Gruppen darüber die Elternordner, der Baum bildet
also die Ordner ab. Gibt es den Ordner schon, bietet ein Rechtsklick
„📂 Im Explorer öffnen“ (über `QDesktopServices`, auf anderen Systemen der
jeweilige Dateimanager). Eigene Menüeinträge kommen über
`extend_context_menu(menu, item)` dazu.

Die Farben kommen aus der Palette (`Text`) und `ACCENT`; gezeichnet wird über
ein Stylesheet, das der Baum selbst baut und bei einem Wechsel der Palette
erneuert. Ein eigenes `setStyleSheet()` ersetzt es.

Einstellbar: `ACCENT` (auch je Baum mit `setAccentColor()`), `BOX`,
`FILL_PAD`, `RADIUS`, `OUTLINE_ALPHA`, `PARTIAL_ALPHA`, `BORDER_ALPHA`,
`SELECT_ALPHA`, `HIGHLIGHT_ALPHA`, `ITEM_PAD` und `OPEN_TEXT`.

## HaloPromptBox

```python
from qt_controls_pyrs import HaloPromptBox

# Im Layout steht nur ein Platzhalter, das Feld schwebt darüber.
slot = QWidget()
slot.setMinimumHeight(180)
layout.addWidget(slot, 1)

prompt = HaloPromptBox(slot, fenster)
prompt.setPlaceholderText("Prompt eingeben ...")
prompt.set_expand_stop(generate_btn)      # so weit fährt es aus
```

Ein mehrzeiliges Eingabefeld im Stil der Halo-Widgets: ein feiner Rahmen, innen
der Fensterhintergrund, und unter der Maus wie beim Tippen wird der Rahmen weiß
und glimmt innen auf. Oben und unten im Feld liegt je eine dünne Leiste mit
einem Pfeil in der Mitte; die ganze Leiste ist die Klickfläche und wird unter
der Maus hell. Ein Klick fährt das Feld aus und legt es über das, was darunter
liegt, nach unten oder über das ganze Fenster — dabei drehen sich beide Pfeile um: eingefahren zeigen sie
nach außen, ausgefahren nach innen. Auch ein Doppelklick ins eingefahrene Feld
fährt es aus. Ein zweiter Klick auf eine Leiste oder Escape fährt es
wieder ein, in 300 ms (`GROW_MS`). `BOTTOM_BAR = False` lässt die untere Leiste
weg.

Gescrollt wird mit der [`HaloScrollBar`](#haloscrollbar), dem glühenden Band.

### Platzhalter statt Layout

Das Feld hängt nicht im Layout. Dort steht ein Platzhalter (`slot`), der Lage
und Breite vorgibt, und das Feld schwebt darüber — wie die `StatusBar`. Nur so
kann es beim Ausfahren über seine Nachbarn wachsen, ohne die Aufteilung
darunter zu verschieben. Dafür muss das Fenster zwei Dinge tun:

```python
    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.prompt.sync_geometry()       # dem Platzhalter folgen
```

und mit `set_expand_stop(widget)` sagen, wo unten Schluss ist: ausgefahren
reicht das Feld bis an die Oberkante dieses Widgets. Das
kann ein Knopf sein — die Einstellungen darüber sind dann zugedeckt, der Knopf
bleibt bedienbar. Ohne Angabe geht es bis an die Unterkante des Elternfensters.

Soll es stattdessen das ganze Fenster zudecken:

```python
prompt.set_expand_over(fenster)          # statt set_expand_stop()
```

Der Rahmen hält dann ringsum `EXPANDED_ROOM` Abstand zum Fensterrand. Andere
schwebende Widgets, die sich selbst nach vorne holen (wie die `StatusBar`),
blendet das Programm solange am besten über `expanded_changed` aus.

Solange das Feld ausgefahren ist, deckt es zu, was darunter liegt: dort lässt
sich nichts mehr anklicken, und was sich dort ändert, sieht man erst nach dem
Einfahren. Wer von außen einfahren muss — etwa um auf ein verdecktes Feld
hinzuweisen —, ruft `collapse()`; `is_expanded()` sagt, wie es gerade steht,
und `expanded_changed` meldet jede Änderung.

### Text

Der Text liegt in einem ganz normalen `QPlainTextEdit` unter `prompt.text`;
Zeilenumbruch, Auswahl, Kontextmenü und Tastenkürzel sind also die gewohnten.
Direkt am Widget liegen `toPlainText()`, `setPlainText()`,
`setPlaceholderText()`, `clear()` und das Signal `textChanged`. Ein- und
ausgefahren ist es dasselbe Textfeld; Text, Schreibmarke und Rückgängig-Schritte
bleiben erhalten.

### Suchen

Ausgefahren öffnet **Strg+F** eine Suchleiste über dem Text (`open_search()`);
markierter Text wird gleich zum Suchbegriff. Alle Treffer sind hinterlegt, der
aktuelle ist markiert, daneben steht etwa „3 / 12“. **Enter** oder **F3** geht
weiter, mit **Umschalt** zurück, am Ende geht es vorne weiter. Groß- und
Kleinschreibung zählt nicht; ohne Treffer wird der Rahmen des Suchfelds rot.
**Escape** schließt erst die Suche, das nächste Escape fährt das Feld ein.

### Schriftgröße

Ein- und ausgefahren hat die Schrift je eine eigene Größe, beim Ausfahren wächst
sie mit. **Alt oder Strg + Mausrad** ändert die des gerade gezeigten Zustands um
1 pt je Rastung (`MIN_FONT_PT` bis `MAX_FONT_PT`), **Strg+0** stellt den Standard
wieder her: eingefahren die Schrift des Widgets, ausgefahren `LARGE_FONT_PT` (16).

```python
prompt.set_font_size(11, expanded=False)      # 0 = Standard
prompt.set_font_size(18, expanded=True)
prompt.font_size_changed.connect(speichern)   # (expanded, size), nur bei Bedienung
```

### Einstellen

```python
class PromptBox(HaloPromptBox):
    ROOM    = 16       # Rand links und rechts, bündig mit den Halo-Knöpfen
    GROW_MS = 300      # Aus- und Einfahren (0 = ohne Bewegung)
    RADIUS  = 0        # Ecken des Rahmens
```

Außerdem `BOTTOM_BAR`, `EXPANDED_ROOM`, `LARGE_FONT_PT`, `MIN_FONT_PT`,
`MAX_FONT_PT`, `ROOM_Y`, `PAD` (Abstand des Inhalts zum Rahmen), `GAP`
(Abstand zwischen Leiste und Text), `OUTLINE_ALPHA`, `INNER_GLOW` und
`HOVER_MS`. Die Leisten selbst sind eigene Knöpfe (`ExpandBar`) mit `HEIGHT`,
`ARROW`, `GAP`, `WIDTH`, `TURN_MS`, `HOVER_MS` und den beiden Deckkraft-Werten.

## HaloScrollBar

```python
from qt_controls_pyrs import HaloScrollBar

text_edit.setVerticalScrollBar(HaloScrollBar(text_edit))
liste.setHorizontalScrollBar(HaloScrollBar(liste))
```

Eine Bildlaufleiste als glühendes Band in einer vertieften Schiene, nach einem
Vorbild von CodePen (designfenix). Beim Scrollen wellt sich das Band und wird
heller, danach läuft die Bewegung aus. Nach außen bleibt es eine `QScrollBar` —
`value()`, `setValue()`, `valueChanged` und das Mausrad funktionieren
unverändert, und sie lässt sich überall einsetzen, wo Qt eine Bildlaufleiste
annimmt. Die `HaloPromptBox` bringt sie schon mit; gebraucht wird sie dort
nicht — jedes andere Widget mit Bildlauf geht genauso.

Sie ist 18 Pixel dick und funktioniert senkrecht wie waagerecht. Gezeichnet
wird immer senkrecht gedacht; für eine waagerechte Leiste dreht der Maler zu
Beginn um 90 Grad, alles Übrige bleibt gleich.

Gezeichnet wird in vier Schichten übereinander (Schein, Saum, Hitze, Kern),
jede schmaler und kräftiger als die davor. Qt kennt keinen Weichzeichner beim
Zeichnen — das Glühen entsteht, indem die Schichten addiert werden.

Gerechnet wird nur, solange etwas passiert: Nach dem Scrollen klingt die
Bewegung in etwa einer halben Sekunde ab, dann bleibt der Bildtakt stehen und
kostet nichts mehr. Wer weiterscrollt, hält sie oben.

Einstellbar über Klassenkonstanten: `THICKNESS` (Dicke der Leiste), `TRACK_W`,
`PADDING`, `MIN_THUMB`, `TRACK_FILL` und `TRACK_LINE` für die Schiene, `LAYERS`
und `TIP` für das Band sowie `IDLE_WAVE`, `ACTIVE_WAVE`, `DECAY`, `SENSITIVITY`
und `FRAME_MS` für die Bewegung. Die Farbe kommt aus der Palette
(`ButtonText`).

## HaloSpectrum

```python
from qt_controls_pyrs.audiosource import available_sources
from qt_controls_pyrs.halospectrum import HaloSpectrum

spectrum = HaloSpectrum()
spectrum.failed.connect(melden)
spectrum.start()                          # den Systemton mithören
spectrum.start(available_sources()[3])    # oder eine bestimmte Quelle
spectrum.stop()
```

Ein Spektrum in Echtzeit, im Halo-Stil mit feinem weißem Rahmen: **in der
Mitte liegen 0 Hz**, nach links wächst die Frequenz des linken Kanals, nach
rechts die des rechten. Die Bänder sind logarithmisch geteilt, jede Oktave
bekommt also gleich viel Platz; der Pegel ist in dB. Jeder Balken steigt
schnell und fällt ruhig, darüber steht ein Spitzenwert, der kurz hält und dann
absinkt. Am Boden stehen Markierungen bei 100 Hz, 1 kHz und 10 kHz, und die
Grundlinie bleibt auch ohne Ton stehen, damit das Widget nie leer wirkt.

Ganz außen steht je Kanal ein schmaler Pegelbalken: gefüllt die Lautstärke
(Effektivwert), darüber als Strich der lauteste Wert des Blocks. Daran sieht
man Lautheit und Balance auf einen Blick — `meters()` und `meter_peaks()`
geben beides auch als Zahl zurück. Steht der Strich ganz oben, ist die Quelle
an der Aussteuerungsgrenze.

Damit das Bild nicht zappelt, werden mehrere Blöcke gemittelt (`AVERAGE`,
Voreinstellung 3). Ein einzelner Block prägt das Bild dann nicht mehr allein;
`AVERAGE = 1` schaltet die Mittelung ab.

### Zwei Zusatzpakete

Dieses Widget braucht `numpy` (FFT) und `soundcard` (Aufnahme). Der Rest der
Sammlung braucht beides nicht, deshalb hängt es nicht am Paket-Import, sondern
wird eigens geholt — und die Pakete stehen in einer eigenen Gruppe:

```
pip install -e .[audio]
```

```python
from qt_controls_pyrs.halospectrum import HaloSpectrum     # nicht aus qt_controls_pyrs
```

Fehlt `soundcard`, bleibt alles Übrige benutzbar: `available_sources()`
liefert dann eine leere Liste, und `start()` meldet den Grund über `failed`.

### Woher der Ton kommt

`qt_controls_pyrs.audiosource` listet die Quellen: zuerst die Ausgaben, die
mitgehört werden („Systemton", unter Windows über WASAPI-Loopback — dafür muss
„Stereomix" *nicht* freigeschaltet sein), dann die Eingänge wie Mikrofon oder
Line-In. `default_source()` ist die Standard-Ausgabe.

Aufgenommen wird in einem eigenen Thread (`AudioCaptureWorker`), gerechnet wird
die FFT im GUI-Thread — für 2048 Werte sind das mit numpy ein paar Dutzend
Mikrosekunden. Geglättet und gezeichnet wird in einem festen Bildtakt, damit
die Balken auch dann ruhig absinken, wenn gerade keine Blöcke kommen. Ist das
Widget verborgen, steht der Bildtakt; die Aufnahme läuft, bis jemand `stop()`
ruft. Vor dem Schließen gehört `stop()` aufgerufen, damit der Thread sauber
endet — im `closeEvent` des Widgets geschieht das schon.

Wer den Ton anderswoher hat (eigene Aufnahme, Datei, Prüfsignal), braucht die
Aufnahme gar nicht und ruft einfach `feed(links, rechts)` mit zwei Blöcken.
`levels()` und `peaks()` geben zurück, was gerade zu sehen ist.

### Einstellen

```python
class Spektrum(HaloSpectrum):
    BANDS      = 36         # Bänder je Kanal
    FREQ_MIN   = 40.0       # innen, an der Mitte
    FREQ_MAX   = 16000.0    # außen, am Rand
    DB_FLOOR   = -70.0      # dieser Pegel ist ein leerer Balken
    DB_CEILING = -6.0       # ... und dieser ein voller
    SAMPLERATE = 44100      # Abtastrate
    BLOCK      = 2048       # Werte je Block, also die Auflösung der FFT
    AVERAGE    = 3          # so viele Blöcke werden gemittelt (1 = keine Mittelung)
    COLOR_LOW  = "#5a8cff"  # Farbverlauf: unten am Balken
    COLOR_HIGH = "#ffffff"  # ... und an der Spitze
```

`setColors(unten, oben)` ändert den Verlauf auch zur Laufzeit. Dazu die
Bewegung (`FRAME_MS`, `ATTACK_MS`, `RELEASE_MS`, `PEAK_HOLD_MS`,
`PEAK_FALL_S`), das Aussehen (`BAR_GAP`, `BAR_MIN_W`, `CENTER_GAP`,
`PEAK_HEIGHT`, `PEAK_ALPHA`, `FLOOR_ALPHA`, `TICK_ALPHA`, `LABEL_HZ`,
`LABEL_H`), die Pegelbalken (`METER_W`, `METER_GAP`, `METER_DB_FLOOR`,
`METER_DB_CEILING`) und der Rahmen (`ROOM`, `ROOM_Y`, `PAD`, `RADIUS`,
`OUTLINE_ALPHA`). `LABEL_H = 0` lässt die Beschriftung weg, `METER_W = 0` die
Pegelbalken — dann bekommt das Spektrum deren Platz.

Zum Ausprobieren mit echtem Ton:

```
python examples/spectrum.py
```

## AnimatedToggle

```python
from qt_controls_pyrs import AnimatedToggle

toggle = AnimatedToggle("Autoretry")
toggle.setChecked(True)
toggle.toggled.connect(speichern)
```

Eine `QCheckBox` mit eigenem Aussehen: `isChecked()`, `setChecked()` und das
`toggled`-Signal funktionieren unverändert. Der Knopf gleitet in 200 ms
herüber. Die Beschriftung wird mitgezeichnet, ein Klick darauf schaltet
ebenfalls um.

Einstellbar: `TRACK_W`, `TRACK_H`, `GAP`, `SLIDE_MS`.

Grundlage ist `AnimatedToggle` aus dem Paket
[qtwidgets](http://github.com/learnpyqt/python-qtwidgets) von Martin Fitzpatrick
(MIT). Diese Fassung ist nach PyQt6 portiert, zeichnet zusätzlich die
Beschriftung und nimmt die Farben aus der Palette. Den Puls-Ring der Vorlage
gibt es hier nicht mehr.

## Fünf Knöpfe aus einer CSS-Sammlung

```python
from qt_controls_pyrs import (
    DashBorderButton, HaloButton, RaisedButton, ShineButton, SpreadButton
)

button = ShineButton("Hover me")
button.clicked.connect(los)
```

Die `.btn-1` bis `.btn-5` einer bekannten CSS-Sammlung, jeder mit einer eigenen
Bewegung unter der Maus:

| Klasse | Vorlage | Unter der Maus |
| --- | --- | --- |
| `DashBorderButton` | `.btn-1` | Der geschlossene Rahmen schnurrt zu einem kurzen, dicken Strich zusammen, die Füllung verschwindet, die Schrift geht von hauchdünn auf fett |
| `SpreadButton` | `.btn-2` | Die Schrift sperrt sich auf 5 Pixel, über und unter ihr wächst je ein feiner Strich aus der Mitte auf 70 % der Breite |
| `RaisedButton` | `.btn-3` | Steht mit harter Kante und Schatten erhaben da und legt sich flach, die Schrift nimmt dabei die Farbe der Fläche an |
| `ShineButton` | `.btn-4` | Ein schräger Lichtstreifen wischt einmal über die Fläche; der Rand schneidet ihn ab |
| `HaloButton` | `.btn-5` | Der Strich um den Knopf wandert nach außen und verblasst, während der Knopf innen wie außen zu leuchten anfängt |

Gemeinsam ist ihnen die Grundform `_HoverButton`: 45 Pixel hoch, Beschriftung in
Großbuchstaben (`UPPERCASE = False` schaltet das ab) und ein Weg `hover` von 0
nach 1, den die Maus vorwärts und beim Verlassen rückwärts laufen lässt. Hin-
und Rückweg dürfen verschieden sein — `DashBorderButton` braucht hin 1350 ms mit
weitem Ausschwingen und zurück 350 ms geradlinig, genau wie die Vorlage. Wer
eine zweite, anders getaktete Bewegung braucht, meldet sie mit `_track()` an;
`SpreadButton` macht das für seine Striche, die schneller sind als die Schrift.

Auch hier kommen die Farben aus der Palette: die Fläche aus `Button`, alles
Weiße der Vorlage aus `ButtonText`. Wo die Vorlage den Seitengrund durchscheinen
lässt, zeichnet der Knopf schlicht nichts — dort steht das Elternteil. Damit
sehen die fünf im Hell- wie im Dunkelmodus richtig aus, statt nur auf Rot.

Zwei Stellen weichen bewusst ab:

* `box-shadow` hat in Qt keine Entsprechung, weil beim Zeichnen kein
  Weichzeichner zur Verfügung steht. Schatten und Schein entstehen hier aus
  mehreren immer blasseren Strichen übereinander.
* Was außerhalb der Fläche liegt — der Schatten von `RaisedButton`, der
  auswandernde Strich von `HaloButton` — braucht Platz, denn ein Widget
  zeichnet nicht über seinen Rand hinaus. Beide halten sich über `ROOM` einen
  Rand frei, den `sizeHint()` mitrechnet.

Einstellbar über Klassenkonstanten: `HEIGHT`, `PAD`, `ROOM`, `IN_MS`/`OUT_MS`
samt Kurven, `UPPERCASE`, `WEIGHT_REST`/`WEIGHT_HOVER` und
`SPACING_REST`/`SPACING_HOVER`. Dazu je Knopf die eigenen Werte, etwa `DASH`,
`GAP` und `OFFSET` beim `DashBorderButton` oder `INNER_GLOW` und `OUTER_GLOW`
beim `HaloButton`.

## PulseHaloButton

```python
from qt_controls_pyrs import PulseHaloButton

button = PulseHaloButton("Generate", busy_text="Generating")
button.clicked.connect(start)

def start():
    # Der Klick hat die Anzeige schon gestartet (AUTO_BUSY).
    starte_aufgabe()

def done():
    button.stop_busy()
```

Der `HaloButton` mit einer zurückhaltenden Arbeitsanzeige: unter der Maus
verhält er sich unverändert, und solange etwas läuft, lösen sich Striche aus
seinem Rahmen und wandern nach außen, wo sie verblassen. `RINGS` davon sind
gleichzeitig unterwegs, gegeneinander versetzt, damit nie eine Lücke entsteht;
auf halbem Weg sind sie am kräftigsten. Die Fläche bleibt dabei leer — gedacht
für Stellen, an denen eine Anzeige nötig ist, aber nichts blinken oder flimmern
soll.

Gleichzeitig blendet die Ruhe-Beschriftung aus und die Arbeits-Beschriftung an
derselben Stelle ein; beim Anhalten umgekehrt. Ohne `busy_text` bleibt die
Beschriftung einfach stehen.

### Steuerung

Dieselbe wie beim `GlowButton`, ein Austausch ist also unauffällig:

```python
button.start_busy("Generating")   # Beschriftung blendet mit über
button.stop_busy()
button.is_busy()
```

`AUTO_BUSY = True` heißt: ein Klick startet die Anzeige von allein, beendet wird
sie von der Anwendung. Wer das nicht will — etwa weil die Anwendung nach dem
Klick noch prüft und abbrechen kann —, setzt die Konstante auf `False` und ruft
`start_busy()` selbst auf.

Sperrt die Anwendung den Knopf, solange sie arbeitet (`setEnabled(False)`),
bleibt die Anzeige trotzdem kräftig — gerade sie soll man ja sehen, während man
wartet. Alles andere am Knopf blasst wie gewohnt ab. `sizeHint()` rechnet immer
mit der breiteren der beiden Beschriftungen, damit der Knopf nicht springt,
sobald die Aufgabe losläuft.

Die Ecken rundet `RADIUS` ab (0 = eckig, die Voreinstellung). Er gilt für alle
Halo-Knöpfe — `HaloButton`, `PulseHaloButton`, `FiberHaloButton` — und für
alles, was sie zeichnen: der Rahmen, der nach außen wandernde Strich, die
Striche der Arbeitsanzeige und die Faser-Animation, die in den abgerundeten
Ecken bleibt. Nach außen wächst die Rundung mit, damit alle Striche parallel
laufen.

Einstellbar: `RINGS`, `RING_W` und `RING_ALPHA` (die wandernden Striche),
`CYCLE_MS` (Dauer eines Durchlaufs, länger heißt ruhiger), `FADE_MS` (Ein- und
Ausblenden), `SWAP_MS` (Überblenden der Beschriftung), `ACCENT` und alles vom
`HaloButton`.

### Die gemeinsame Grundlage

Zustand, Takt und die überblendende Beschriftung stehen in `BusyHaloButton`;
`PulseHaloButton` und `FiberHaloButton` erben davon und unterscheiden sich nur
darin, was sie damit zeichnen. Wer eine eigene Anzeige will, erbt ebenfalls und
überschreibt eine einzige Methode:

```python
from qt_controls_pyrs import BusyHaloButton

class BalkenButton(BusyHaloButton):
    def _paint_busy(self, painter, rect, ink):
        # `self.phase` läuft in CYCLE_MS von 0 nach 1 und wieder von vorn;
        # die Deckkraft hat der Aufrufer schon gesetzt.
        ...
```

## FiberHaloButton

```python
from qt_controls_pyrs import FiberHaloButton

button = FiberHaloButton("Generate", busy_text="Generating")
button.clicked.connect(start)

def start():
    # Der Klick blendet die Animation schon auf (AUTO_BUSY).
    starte_aufgabe()

def done():
    button.stop_busy()
```

Der `HaloButton` mit Arbeitsanzeige: unter der Maus verhält er sich
unverändert, nach dem Klick füllt sich seine ganze Fläche.

Zuunterst liegt ein tiefer Ton der Grundfarbe. Darüber ziehen vier weiche
Flächen in verschiedenen Nuancen davon durch den Knopf — jede in ihrem eigenen
Tempo, teils von links, teils von rechts, dabei langsam auf und ab wandernd.
Dazwischen blitzen drei helle Lichter auf, die an- und abschwellen. Ganz oben
schwingen fünf dünne Glasfasern von Rand zu Rand: sie laufen an den Rändern aus,
sind in der Mitte am weitesten ausgelenkt, haben je eigene Wellenlängen und
driften abwechselnd in beide Richtungen; in jeder wandert ein Lichtpaket entlang.

Ein voller Durchlauf dauert `CYCLE_MS` (9 Sekunden), und weil alle Bewegungen
gegeneinander verschoben sind, wiederholt sich das Bild nie sichtbar. Beim Ein-
und Ausblenden liegt ein kurzer Übergang, und die Bewegung hält erst an, wenn
nichts mehr davon zu sehen ist. Der Halo-Strich und sein Schein liegen über der
Animation, nicht darunter.

Gesteuert wird er genau wie der `PulseHaloButton` — `start_busy()`,
`stop_busy()`, `is_busy()`, `AUTO_BUSY`, die überblendende Beschriftung und das
Verhalten im gesperrten Zustand stehen dort beschrieben. Beide erben das von
`BusyHaloButton`, ein Austausch untereinander ist also eine Zeile.

### Farben ändern

Im Ruhezustand kommen die Farben wie überall in dieser Sammlung aus der Palette:
die Fläche aus `Button`, Schrift und Strich aus `ButtonText`. Ein Knopf in einer
fremden Anwendung übernimmt deren Aussehen also von selbst, sobald dort eine
Palette gesetzt ist.

Die laufende Animation hat dagegen eine eigene Grundfarbe — sie soll auffallen
und gerade nicht mit dem Rest verschwimmen. Aus ihr leitet sich alles ab: der
tiefe Grund, die Nuancen der ziehenden Flächen, die Lichter und die äußeren
Fasern. Gerechnet wird in HSV, verschoben werden Farbton, Sättigung und
Helligkeit — ein Wechsel der Grundfarbe färbt deshalb das ganze Bild stimmig um,
auf drei Wegen:

```python
# 1. für die ganze Anwendung, vor dem Erzeugen der Knöpfe
FiberHaloButton.ACCENT = "#ffb703"

# 2. für einen einzelnen Knopf, auch zur Laufzeit
button.setAccentColor("#ffb703")
button.setAccentColor(palette.color(QPalette.ColorRole.Highlight))

# 3. dauerhaft in einer eigenen Klasse
class ProjektButton(FiberHaloButton):
    ACCENT = "#ffb703"
    CYCLE_MS = 6000
```

Der dritte Weg ist der saubere, wenn eine Anwendung mehrere solcher Knöpfe hat:
alle Abweichungen stehen an einer Stelle, und die Anwendung benutzt nur noch
ihre eigene Klasse.

Einstellbar sind außerdem `FIBERS` (Anzahl der Fasern), `SWING` (wie weit sie
ausschlagen), `CYCLE_MS`, `FADE_MS` und `PACKET` (Länge des Lichtpakets). Das
Bild selbst steht in drei Tabellen: `GROUND` ist der tiefe Grundton, `CLOUDS`
beschreibt je Fläche Farbton-Versatz, Sättigung, Helligkeit, Deckkraft, Größe,
Lage und Tempo, `SPARKS` dasselbe knapper für die Lichter. Wer das Bild
umbauen will, ändert dort Zeilen, statt Zeichencode anzufassen. Alles vom
`HaloButton` gilt weiter.

## Schalter im Halo-Stil

```python
from qt_controls_pyrs import FrameToggle, HaloCheckBox, LineToggle

toggle = FrameToggle("Autoretry")
toggle.setChecked(True)
toggle.toggled.connect(speichern)
```

Drei Schalter, die zu den Halo-Knöpfen und zum `HaloDropdown` passen: feine
Linien, innen leer, weiß unter der Maus, und eingeschaltet ein Kern in der
Signalfarbe mit weichem Schein. Alle drei bleiben eine `QCheckBox` —
`isChecked()`, `setChecked()` und `toggled` funktionieren unverändert, ein
Klick auf die Beschriftung schaltet ebenfalls um. Man wählt die Form, indem man
die Klasse wählt:

| Klasse | Aus | An |
| --- | --- | --- |
| `FrameToggle` | ein feiner Rahmen, links ein hohler Ring — die Dropdown-Leiste im Kleinen | der Ring gleitet nach rechts und füllt sich, innen glimmt der Rahmen blau |
| `LineToggle` | ein Strich so fein wie ein Knopfrahmen, links ein hohler Ring | der Ring läuft nach rechts, füllt sich und bekommt einen Schein; der Strich hinter ihm leuchtet mit |
| `HaloCheckBox` | ein leeres Kästchen | innen füllt sich ein Kern, und einmal läuft ein Strich aus dem Rahmen nach außen — die Bewegung des HaloButton |

Beim Abhaken läuft alles zurück; beim Kästchen blendet der Kern nur aus, nach
außen läuft dann nichts. Wird der Zustand gesetzt, bevor der Schalter zu sehen
ist — etwa beim Einlesen gespeicherter Einstellungen —, steht er sofort
richtig, ohne Animation. Die `HaloCheckBox` hält links Platz für ihren Strich
frei und mit Beschriftung rechts denselben, damit sie in einem mittigen Layout
auch wirklich mittig steht.

Gemeinsam einstellbar: `RADIUS` (Rahmen und Kästchen, 0 = eckig), `ACCENT`
bzw. `setAccentColor()` für die Farbe des Kerns, `OUTLINE_ALPHA`, `SLIDE_MS`,
`HOVER_MS` und `GAP`. Dazu je Form: `TRACK_W`, `TRACK_H`, `KNOB_PAD` und
`INNER_GLOW` beim Rahmen, `TRACK_W` und `BALL` bei der Linie, `BOX`, `ROOM`,
`FILL_PAD` und `BURST_MS` beim Kästchen. Wie bei den Knöpfen gehören eigene
Werte in eine Unterklasse:

```python
class OptionToggle(FrameToggle):
    RADIUS = 0
    ACCENT = "#5a8cff"
```

## HeartCheckBox

```python
from qt_controls_pyrs import HeartCheckBox

heart = HeartCheckBox("Gefällt mir")
heart.setToolTip("Like")
heart.toggled.connect(merken)
```

Nachbau des Musters [heart-container](https://uiverse.io) von Uiverse.io
(catraco). Im Ruhezustand steht nur der Umriss da. Angehakt fährt das volle Herz
in einem Sprung heraus — erst auf 1.2, dann zurück auf 1 — und leuchtet dabei
kurz auf, während sechs Striche nach außen stieben und verblassen. Abgehakt ist
das volle Herz sofort weg; die Vorlage blendet dort ebenfalls nicht aus, sondern
schaltet mit `display: none` hart um.

Nach außen bleibt es eine `QCheckBox`: `isChecked()`, `setChecked()` und das
`toggled`-Signal funktionieren unverändert. Die Beschriftung wird mitgezeichnet,
ein Klick darauf hakt ebenfalls an.

Die beiden Herzen sind die Originalpfade der Vorlage, gezeichnet über
`QSvgRenderer` — das Herz bleibt dadurch in jeder Größe scharf. Es füllt die
Höhe des Widgets: ein kleineres Kästchen bekommt ein kleineres Herz, samt
Funken. Die Funken der Vorlage fliegen weiter hinaus, als in Qt Platz ist (ein
Widget zeichnet nicht über seinen Rand hinaus), deshalb hält das Kästchen
`SPARK_ROOM` Pixel Rand frei und die Funken rücken so weit zusammen, dass sie
am Ende gerade noch hineinpassen.

Die Herzfarbe ist `--heart-color` der Vorlage und zur Laufzeit austauschbar:

```python
heart.setHeartColor("#44cc88")
```

Einstellbar über Klassenkonstanten: `HEART` (Kantenlänge), `SPARK_ROOM`,
`SPARK_END` (wie weit die Funken wachsen), `GAP`, `POP_MS`, `SPARK_MS`,
`COLOR` und `SPARKS` (die sechs Striche).

## StatusBar

Die Statuszeile hängt **nicht** im Layout — sonst würde eine lange Meldung die
Mindestbreite des Fensters hochtreiben und alles verschieben. Stattdessen steht
im Layout ein Platzhalter, über dem die Anzeige schwebt:

```python
from qt_controls_pyrs import StatusBar

slot = QWidget()                     # hält die Zeile im Layout frei
slot.setFixedHeight(20)
slot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
status_row.addWidget(slot)

self.status = StatusBar(slot, self)  # Elternteil ist das Fenster
self.status.setText("Bereit")

def resizeEvent(self, event):        # Ausrichtung mitführen
    super().resizeEvent(event)
    self.status.sync_geometry()
```

Kurze Meldungen belegen eine Zeile. Eine lange Meldung klappt nach **oben** über
den Inhalt darüber auf, bis sie lesbar ist (höchstens `MAX_LINES` Zeilen), bleibt
`HOLD_MS` stehen und klappt dann wieder zusammen. Passt der Text danach nicht in
die eine Zeile, erscheinen rechts zwei kleine Scroll-Pfeile; ein Klick auf die
Zeile klappt sie erneut auf. Der vollständige Text steht immer im Tooltip.

`setText()` und `text()` verhalten sich wie bei einem `QLabel`, ein Austausch
gegen ein vorhandenes Label ist also unauffällig.

Einstellbar: `LINE_HEIGHT`, `MAX_LINES`, `HOLD_MS`, `ANIM_MS`.

### Warnungen, Fehler und Einzelheiten

```python
self.status.show_message("Muster 7 ist nicht zusammenhängend.", "warning")
self.status.show_message("Export fehlgeschlagen.", "error", details=traceback_text)
self.status.details_requested.connect(self.zeige_details)   # (meldung, einzelheiten)
```

`show_message()` kennt drei Stufen: `"info"` sieht aus wie `setText()`,
`"warning"` und `"error"` färben die Schrift und setzen links einen schmalen
Balken in derselben Farbe, damit man sie auch aus dem Augenwinkel bemerkt.
Werden Einzelheiten mitgegeben, steht rechts ein Knopf „Details…“; ein Klick
meldet `details_requested` mit Meldung und Einzelheiten — was dann erscheint,
entscheidet die Anwendung. `setText()` ist dasselbe wie eine Info-Meldung und
nimmt Farbe, Balken und Knopf wieder weg; die Schrift folgt danach wieder der
Fensterpalette, auch nach einem späteren Wechsel von Hell auf Dunkel.

Einstellbar: `WARNING_COLOR`, `ERROR_COLOR`, `MARK_W`, `DETAILS_TEXT`.

## ReferenceThumb

```python
from qt_controls_pyrs import ReferenceThumb

thumb = ReferenceThumb(index=0, imgbb_api_key=key, start_dir=archiv_pfad)
thumb.uploaded.connect(lambda i, url: merken(i, url))
thumb.upload_failed.connect(lambda i, fehler: melden(fehler))
thumb.cleared.connect(vergessen)

thumb.setStartDir(anderer_pfad)        # auch zur Laufzeit
```

Ein Klick öffnet den Dateidialog — mit `start_dir` bzw. `setStartDir()` gleich
in einem bestimmten Ordner, sonst dort, wo Qt zuletzt war —, danach läuft der Upload im Hintergrund
(`UploadWorker`, eigener Thread) und ein schmaler Balken unter dem Bild
zeigt den Fortschritt: blau während des Hochladens, grün bei Erfolg, rot bei
einem Fehler. Der Balken folgt den tatsächlich gesendeten Bytes, nicht festen
Zwischenschritten. Fehlt dem aktiven Hoster der Key, bleibt es bei der reinen
Vorschau — es wird nichts hochgeladen.

Die Vorschau wird gleich in der Größe gelesen, die die Karte in echten Pixeln
braucht: scharf auch bei 150 % Bildschirmskalierung, und ein großes JPEG ist
schneller dekodiert. Die EXIF-Ausrichtung wird beachtet, ein Handyfoto steht
also nicht quer. Eine Datei, die sich nicht lesen lässt, zeigt „Bild nicht
lesbar“ und wird nicht hochgeladen.

Die Signale liefern immer den `index` mit, damit ein Feld aus mehreren
Miniaturen mit einem einzigen Handler auskommt: `image_selected(index, pfad)`,
`upload_started(index, host_id)`, `uploaded(index, url)`,
`upload_failed(index, fehler)` und `cleared(index)`. Den Pfad gibt
`image_path()`, den Hoster der URL `upload_host()`.

Wird ein Bild ausgetauscht oder entfernt, während es noch hochlädt, bricht der
Upload wirklich ab — mitten im Senden, beim nächsten Stück. Von ihm kommt
danach kein Signal mehr an. Der Thread hält sich selbst, bis er zu Ende ist;
ein QThread, den Python zerstört, während er noch läuft, risse sonst das
ganze Programm mit. Beim Beenden des Programms werden laufende Uploads
abgebrochen (`UploadWorker.QUIT_WAIT_MS`, 2 s Wartezeit).

### Rechtsklick

| Eintrag | Was er tut |
|---|---|
| Dieses Bild neu hochladen | lädt das Bild noch einmal zum aktiven Hoster |
| Alle Bilder neu hochladen | dasselbe für jede Miniatur nebeneinander, die ein Bild hat |
| Dieses Bild hochladen zu ▸ | einmalig zu einem bestimmten Hoster; der aktive bleibt |
| Alle Bilder hochladen zu ▸ | dasselbe für alle nebeneinander |
| Hoster: … ▸ | wählt den aktiven Hoster — für alle Miniaturen nebeneinander |
| URL kopieren | legt die Adresse des hochgeladenen Bildes in die Zwischenablage |

„Nebeneinander“ heißt wie beim Leuchten: im selben Elternwidget. Die beiden
„hochladen zu“-Untermenüs erscheinen erst, wenn es mehr als einen Hoster gibt.
Ein Hoster, dem der Key fehlt, steht mit „(kein API-Key)“ gesperrt im Menü.
Bis ein neuer Upload fertig ist, behält die Miniatur die alte URL; schlägt er
fehl, bleibt sie stehen.

Die Einträge sind auch Methoden: `reupload(host_id=None)`,
`reupload_all(host_id=None)`, `choose_host(host_id)`, `copy_url()`. Eigene
Einträge hängt eine Unterklasse in `extend_context_menu(menu)` an, das ganze
Menü gibt `context_menu()`.

### Wie sie aussieht

Leer ist sie eine dunkle Karte mit einem Pluszeichen, deren feiner Rahmen dort
aufleuchtet, wo der Mauszeiger steht — nachgebaut nach dem CSS-Muster, bei dem
ein `radial-gradient` dem Zeiger folgt und nur ein Streifen von einem Pixel
davon zu sehen ist. Innen liegt dann zusätzlich ein weicher Schein, und die
Karte schrumpft eine Spur (`HOVER_SCALE`, wie `transform: scale(0.98)`).

Wie im Vorbild leuchten **alle** Miniaturen nebeneinander mit, nicht nur die
unter dem Zeiger: jede bekommt dieselbe Stelle, rechnet sie in ihre eigenen
Koordinaten um und wird zum Zeiger hin heller. Dafür braucht es keinen globalen
Maus-Filter — die Miniatur gibt die Bewegung an ihre Geschwister im selben
Elternteil weiter.

Liegt ein Bild darin, bleibt das Leuchten auf dem Rahmen, und unter der Maus
legt sich eine halbdurchsichtige Decke darüber (`ThumbOverlay`) mit einem runden
X in der Mitte: es dreht sich beim Erscheinen zweimal schnell durch und kommt
weich zum Stillstand. Das X entfernt das Bild, ein Klick daneben tauscht es aus.
Unter der Maus färbt sich das X rot.

Ein Unterschied zum Vorbild: dort ist der Rahmen unsichtbar, bis die Maus das
erste Mal darüberfährt. Hier bleibt immer ein ruhiger Rahmen stehen
(`RIM_ALPHA`), sonst sähe eine leere Karte aus wie ein Loch.

Die Leuchtfarbe ist `#5a8cff` und wie beim `FiberHaloButton` austauschbar —
über `GLOW_COLOR` für alle, `setGlowColor()` für eine einzelne. Der Rest kommt
aus der Palette: die Kartenfläche aus `Base`, Pluszeichen und Rahmen aus
`WindowText`.

Wie weit der Schein reicht, sagt `GLOW_SPREAD`: ein Anteil der Kartenseite,
keine feste Pixelzahl. Eine doppelt so große Miniatur bekommt damit denselben
Schein, nur doppelt so groß. Bei der Voreinstellung 0.25 und der üblichen
Kartenseite von 100 Pixeln sind das 25 Pixel Grundradius, den `GLOW_REACH`
(Rahmen) und `INNER_REACH` (innen) noch strecken.

Der Wert entscheidet auch darüber, wie viel man vom gemeinsamen Leuchten sieht:
bei 0.25 bleibt der Schein in seiner eigenen Karte, ab etwa 0.75 fangen die
direkten Nachbarinnen an mitzugehen, bei 1.5 zieht ein breiter Schein über
mehrere Karten — das entspricht dem Vorbild im Netz.

```python
ReferenceThumb.GLOW_SPREAD = 0.75      # für alle, vor dem Erzeugen
thumb.GLOW_SPREAD = 0.75               # nur für diese eine

class ReferenceCard(ReferenceThumb):   # dauerhaft für ein Projekt
    GLOW_SPREAD = 0.75
    GLOW_COLOR = "#5a8cff"
```

`GLOW_COLOR` wird beim Erzeugen gelesen. Wer die Farbe später wechseln will,
nimmt `setGlowColor()` — eine Zuweisung an die Konstante wirkt dann nicht mehr.

Einstellbar: `THUMB_SIZE`, `WIDGET_HEIGHT`, `PROGRESS_HEIGHT`, `RADIUS`,
`HOVER_SCALE`, `HOVER_MS`, `GLOW_MS`, `GLOW_SPREAD`, `GLOW_REACH`, `INNER_REACH`,
`INNER_ALPHA`, `RIM_ALPHA`, die Farben `_COLOR_PROGRESS`,
`_COLOR_UPLOADING`, `_COLOR_ERROR` und die Texte `FAILED_TEXT`,
`UNREADABLE_TEXT`, `REUPLOAD_TEXT`, `REUPLOAD_ALL_TEXT`, `UPLOAD_TO_TEXT`,
`UPLOAD_ALL_TO_TEXT`, `HOST_TEXT`, `COPY_URL_TEXT`, `NO_KEY_TEXT`. An der Decke: `ThumbOverlay.DIM` und
`FADE_MS`, am X `CloseButton.SIZE`, `SPIN_MS`, `SPIN_TURNS` und `DANGER`.

### Hoster

Woher eine Miniatur hochlädt, sagt ihre `UploadHosts`: die Liste der Hoster und
welcher davon gerade aktiv ist. Ohne eigene Angabe hat jede Miniatur ImgBB mit
`imgbb_api_key` (aktiv) und imgdb.io; `upload_endpoint` gilt dann für ImgBB,
`upload_timeout_s` für beide.

Mehrere Miniaturen sollten sich eine Auswahl teilen. Dann stellt der
Rechtsklick auf eine alle um, und `active_changed` meldet es einmal — etwa zum
Speichern in der config.ini:

```python
from qt_controls_pyrs import ImgBBClient, ImgDBClient, UploadHosts

hosts = UploadHosts(
    [ImgBBClient(imgbb_key), ImgDBClient(ttl_s=3_600)],
    active=config.get("upload_host", "imgbb"),
)
hosts.active_changed.connect(lambda host_id: config.set("upload_host", host_id))

for i in range(6):
    thumbs.append(ReferenceThumb(index=i, upload_hosts=hosts))
# oder später: thumb.setUploadHosts(hosts)
```

Jeder Hoster hat eine feste Kennung (`HOST_ID`, z. B. `"imgbb"`) und einen
Namen fürs Menü (`HOST_NAME`). `UploadHosts` kennt `clients()`, `ids()`,
`client(host_id)`, `add(client)` (gleiche Kennung ersetzt), `remove(host_id)`,
`active_id()`, `active_client()` und `set_active(host_id)` (unbekannt:
`ValueError`). Ein Hoster ohne Key darf in der Liste stehen; `is_ready()` ist
dann falsch, und das Menü sperrt ihn.

Der ältere Weg geht weiter: `setUploadClient(client)` nimmt den Client in die
Auswahl der Miniatur auf und macht ihn aktiv, `None` heißt wieder ImgBB mit
`imgbb_api_key`; `upload_client()` gibt den aktiven. `thumb.imgbb_api_key =
key` setzt den Key des ImgBB-Clients der eigenen Voreinstellung. Ein schon
hochgeladenes Bild behält seine URL, auch wenn danach ein anderer Hoster
gewählt wird.

#### imgdb.io — der Hoster ohne Key

[imgdb.io](https://imgdb.io/docs) ist die Ausnahme: kein API-Key, dafür legt
man fest, wie lange das Bild bleibt:

```python
client = ImgDBClient(ttl_s=3_600)      # 1 h; 0 = läuft nie ab
```

Erlaubt sind nur die Lebensdauern in `ImgDBClient.TTL_CHOICES` (1 h bis
90 Tage oder nie) — imgdb.io würde andere still auf 72 h setzen, deshalb gibt
es gleich einen `ValueError`.

#### Eigener Hoster

Ein neuer Hoster ist eine Unterklasse von `UploadClient` in einer eigenen
Datei, wie `imgbb.py` und `imgdb.py`. Sie setzt Kennung, Namen, Ziel und ob ein
Key nötig ist, und schreibt `upload_image()`. Zum Senden gibt es `_post()`: es
misst die Zeit, meldet den Fortschritt und macht aus einem Netzwerkfehler eine
mehrzeilige Meldung.

```python
from qt_controls_pyrs import UploadClient, UploadError, UploadResult
from qt_controls_pyrs.upload import http_error_text, multipart_body, upload_details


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


hosts.add(FreeHostClient(config.get("freehost_key", "")))   # steht jetzt im Menü
```

Der Key gehört in den Rumpf, nie in die URL — die steht in jeder Fehlermeldung.
`multipart_body()` liest die Datei erst beim Senden; wer anders kodieren muss
(wie ImgBB mit Base64), baut die bytes selbst und gibt sie `ProgressBody`.
Wirft der Fortschritts-Callback, bricht das Senden ab — so wirkt
`UploadWorker.cancel()`.

Alle Hoster melden Fehler gleich: ihre Fehlerklassen erben von `UploadError`
(bei ImgBB `ImgBBError`, `ImgBBNetworkError`, `ImgBBApiError`,
`ImgBBFileNotFoundError`, bei imgdb.io `ImgDBError`, `ImgDBNetworkError`,
`ImgDBApiError`), und die Meldung ist mehrzeilig — Ursache, Datei, Ziel,
Zeitlimit, Dauer, bei imgdb.io zusätzlich die Lebensdauer und bei HTTP 429 die
Wartezeit. Der gemeinsame Teil liegt in `upload.py`; `UploadWorker`,
`UploadError` und `UploadResult` lassen sich weiter auch aus `imgbb.py`
importieren, `ImgBBUploadWorker` gilt als alter Name.

## ReferenceStrip

```python
from qt_controls_pyrs import ReferenceStrip, ReferenceThumb

strip = ReferenceStrip(visible_count=6)      # so viele Plätze sind zu sehen
for index in range(16):                      # so viele gibt es insgesamt
    thumb = ReferenceThumb(index, imgbb_api_key=key)
    thumb.uploaded.connect(merken)           # Signale wie gewohnt an der Miniatur
    strip.add_thumb(thumb)

strip.set_available(10)                      # z.B. Höchstzahl des Modells
```

Die Leiste ordnet die Miniaturen nur an und scrollt; erzeugt und verbunden
werden sie vom Programm. Die sichtbaren Plätze füllen die Breite: die erste
Miniatur bündig links, die letzte bündig rechts, dazwischen gleiche Lücken. Ist
die Leiste dafür zu schmal, sind weniger zu sehen; sie überlappen nie (`MIN_GAP`).

**Plätze:** Es gibt so viele, wie `set_available()` erlaubt (ohne Angabe alle).
Sind es mehr als `VISIBLE_COUNT`, ist die Leiste scrollbar. Leere Plätze über der
Höchstzahl verschwinden; belegte bleiben gesperrt mit ihrem Bild stehen und
rücken an die erlaubten heran. Nach dem Belegen oder Tauschen eines Bildes
läuft die Leiste mit, bis genau diese Miniatur neben den Rändern liegt.

**Bedienen:** Eine Miniatur anklicken und ziehen verschiebt die Leiste (ab ein
paar Pixeln zählt es als Ziehen, dann öffnet sich kein Dateidialog); beim
Loslassen rastet sie auf ganze Miniaturen ein. Das Mausrad scrollt um je eine.

**Rand mit Dreieck:** Über jedem Rand, in den es weitergeht (`ARROW_ZONE`
Miniaturen breit, Voreinstellung 1.5: bis zur Mitte der vorletzten), liegt ein
Dreieck mit der Spitze nach außen. Es hat denselben Rahmen wie die Miniaturen:
in Ruhe blass, in der Nähe der Maus vom Lichtkegel erhellt. Die Miniaturen
darunter bleiben ganz zu sehen; steht die Maus im Randbereich, leuchtet nur das
Dreieck. Ein Klick scrollt um `CLICK_STEP` Miniaturen (2) weiter.

Einstellbar: `VISIBLE_COUNT` (oder `visible_count=`), `CLICK_STEP`,
`ARROW_ZONE`, `SCROLL_MS`.

## PromptEditor

```python
from qt_controls_pyrs import PromptEditor

editor = PromptEditor(["Motiv", "Stil", "Kamera"])
editor.setSections(neue_abschnitte)   # auch zur Laufzeit, Inhalt bleibt stehen
```

Aus den Abschnittsnamen entstehen zwei Dinge: ein Platzhaltertext, der die
Abschnitte vorschlägt, und eine Hervorhebung, die jede Zeile fett und grün
färbt, die mit einem Abschnittsnamen beginnt. Namen mit Sonderzeichen sind
zulässig, sie werden maskiert.

## flash_taskbar

```python
from qt_controls_pyrs import flash_taskbar, stop_flashing

flash_taskbar(int(self.winId()))          # dreimal blinken
flash_taskbar(int(self.winId()), count=5)
stop_flashing(int(self.winId()))
```

Nützlich, wenn eine lange Aufgabe fertig ist und das Fenster im Hintergrund
liegt. Nur unter Windows wirksam; sonst passiert nichts und der Aufruf meldet
`False`, sodass man ihn nicht abfangen muss.

## Tests

```
pip install -e .[test]
pytest
```

Die Tests laufen ohne sichtbare Fenster (`QT_QPA_PLATFORM=offscreen`).

## Lizenz

Copyright (C) 2026 lCRAMl

qt-controls-pyrs ist freie Software: Sie darf unter den Bedingungen der GNU General
Public License, Version 3, wie von der Free Software Foundation veröffentlicht,
weitergegeben und verändert werden. Sie wird in der Hoffnung verbreitet, dass sie
nützlich ist, aber OHNE JEDE GEWÄHRLEISTUNG, auch ohne die stillschweigende Gewähr
der MARKTREIFE oder der EIGNUNG FÜR EINEN BESTIMMTEN ZWECK. Den vollständigen Text
enthält [LICENSE](LICENSE).

PyQt6, auf dem die Sammlung aufbaut, steht ebenfalls unter der GPL v3.
