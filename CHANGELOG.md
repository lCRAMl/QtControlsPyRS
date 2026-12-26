# Changelog

## Unreleased

- `ReferenceStrip`: In einer schmalen Leiste überlappten die Miniaturen; jetzt
  sind weniger auf einmal zu sehen.
- `HaloPromptBox`: Ein Doppelklick ins eingefahrene Feld fährt es aus.
- `HaloPromptBox`: `set_expand_over(widget)` fährt das Feld über ein ganzes
  Fenster aus statt nur nach unten. Ein- und ausgefahren hat die Schrift je
  eine eigene Größe und wächst beim Ausfahren mit (`LARGE_FONT_PT`, 16); Alt
  oder Strg + Mausrad ändert sie, Strg+0 stellt den Standard her, dazu
  `set_font_size()`, `font_size()` und das Signal `font_size_changed`. Beim
  Ausfahren bekommt das Textfeld den Fokus, damit Escape sofort wirkt.
  Strg+F öffnet ausgefahren eine Suchleiste (`PromptSearch`) mit Trefferzahl;
  Enter/F3 weiter, mit Umschalt zurück, Escape schließt sie.

- Neu: `ReferenceStrip`, eine waagerecht scrollbare Leiste aus
  ReferenceThumbs. Hat so viele Plätze, wie `set_available()` erlaubt, und zeigt
  davon `visible_count` auf der vollen Breite. Scrollen per Ziehen (rastet auf
  ganze Miniaturen ein), Mausrad und Klick auf den Rand (`CLICK_STEP`, 2
  Miniaturen). Am Rand liegt ein Dreieck in Scrollrichtung mit dem Rahmen
  der Miniaturen, in Ruhe blass (`ARROW_ZONE`, 1.5 Miniaturen breit). Nach dem Belegen oder
  Tauschen läuft sie zu genau dieser Miniatur.

- `ReferenceThumb` mit mehreren Hostern und Rechtsklickmenü. Neu
  `UploadHosts`: die Liste der Hoster und welcher aktiv ist, geteilt von
  mehreren Miniaturen (`upload_hosts=` bzw. `setUploadHosts()`), Signal
  `active_changed(host_id)` zum Speichern. Ohne eigene Angabe hat jede
  Miniatur ImgBB mit `imgbb_api_key` (aktiv) und imgdb.io, den einzigen Hoster
  ohne Key. Rechtsklick: dieses Bild bzw. alle Bilder neu hochladen, gezielt zu
  einem Hoster hochladen, den aktiven Hoster wählen (für alle Miniaturen
  nebeneinander), URL kopieren; ein Hoster ohne Key steht gesperrt im Menü.
  Als Methoden: `reupload()`, `reupload_all()`, `choose_host()`, `copy_url()`,
  erweiterbar über `extend_context_menu()`. Dazu `image_path()`,
  `upload_host()`, `is_uploading()` und das Signal `upload_started(index,
  host_id)`. `setUploadClient()`, `upload_client()` und `imgbb_api_key`
  gelten weiter.
- Neuer Hoster = Unterklasse von `UploadClient` (`HOST_ID`, `HOST_NAME`,
  `NEEDS_API_KEY`, `is_ready()`, `_post()`); `ImgBBClient` und `ImgDBClient`
  sind jetzt solche. Der gemeinsame Teil zieht aus `imgbb.py` in das neue
  Modul `upload.py`; alle alten Importe aus `imgbb.py` gehen weiter.
- Echter Upload-Fortschritt: der Rumpf (`ProgressBody`, `multipart_body()`)
  meldet beim Senden die gesendeten Bytes, statt starr von 0.1 auf 0.9 zu
  springen. imgdb.io liest die Datei erst beim Senden. ImgBB sendet dasselbe
  Formular wie bisher, kodiert es aber ohne den langsamen Weg über
  `urlencode` (bei 30 MB Base64 0,06 statt 0,5 s).
- Abbruch repariert: Wurde ein Bild während des Uploads ausgetauscht oder
  entfernt, lief der Thread ohne Referenz weiter und konnte das Programm mit
  „QThread: Destroyed while thread is still running“ beenden; `cancel()` wurde
  nie gerufen. Jetzt bricht der Upload mitten im Senden ab
  (`UploadCancelled`), meldet nichts mehr, und der Worker hält sich selbst, bis
  sein Thread zu Ende ist. Beim Programmende werden laufende Uploads
  abgebrochen. Späte Signale eines alten Uploads kommen nicht mehr an.
- Vorschau scharf bei Bildschirmskalierung (in echten Pixeln gelesen, bei
  JPEG gleich verkleinert dekodiert), mit EXIF-Ausrichtung, kleine Bilder nicht
  mehr hochgerechnet. Unlesbare Datei: „Bild nicht lesbar“, kein Upload. Ein
  neues Bild vergisst die URL und den Balken des vorigen. „Upload failed“
  heißt jetzt „Upload fehlgeschlagen“ (`FAILED_TEXT`); alle Menütexte sind
  Klassenkonstanten. Das Stylesheet des Balkens wird nur noch bei einem
  Farbwechsel gesetzt.

- Neu: `HaloFolderList`, ein Ordnerbaum als feste Liste im Stil der
  aufgeklappten HaloDropdown-Liste: gleitende Markierung, weiches Rollen,
  HaloScrollBar. Unterordner rollen beim Aufklappen auf wie die Liste des
  Dropdowns, der Pfeil dreht sich von › nach ↓. Rechts eine blasse Angabe je
  Eintrag (etwa eine Anzahl), Geschwister deutsch sortiert. Signale
  `item_selected` (auch beim erneuten Klick), `item_activated`,
  `current_changed` und `context_menu_requested(data, pos)`; Aufklappzustand
  und Auswahl überstehen `clear()`. Kommt aus dem PicPromptEditor.
- `HaloTabWidget` schließbar wie im Browser: `setTabsClosable(True)` gibt jedem
  Reiter ein selbst gezeichnetes × (unter der Maus auf rotem Kreis), ein Klick
  darauf oder ein Mittelklick meldet `tabCloseRequested`. Einzelne Reiter
  bleiben mit `setTabClosable(index, False)` fest. Schließbare Reiter sind so
  breit wie ihr Text; wird es eng, werden sie gekürzt (ganzer Name im Tooltip),
  dann blättern Pfeile. Ohne `setTabsClosable` bleibt alles wie bisher.
- Version 0.5.0.

- Neu: `HaloTreeWidget` statt `QTreeWidget`, ein Baum zum Auswählen. Gruppen
  entstehen über ihren Pfad, Einträge haben Schlüssel und Daten; Häkchen im
  Stil der HaloCheckBox, eine Gruppe folgt ihren Einträgen („teilweise“) und
  hakt beim Klick alles darunter an oder ab. `checked_keys()`,
  `checked_data()`, `check_all()`, `check_where()`, das Signal
  `checked_changed(gewählt, insgesamt)` und `set_checkable()` zum Sperren.
  `highlight()`/`reveal()` scrollen einmal pro Takt statt bei jedem Aufruf.
  Einträge können einen Ordner haben (`folder=`, `set_folder(parents=True)`
  gibt den Gruppen die Elternordner); gibt es ihn schon, bietet ein
  Rechtsklick „Im Explorer öffnen“, erweiterbar über `extend_context_menu()`.
  Kommt aus dem Gallery Downloader.

- Neuer Hoster imgdb.io: `ImgDBClient` (Modul `imgdb.py`) lädt ohne API-Key
  hoch; statt des Keys legt `ttl_s` die Lebensdauer fest (nur die Werte aus
  `ImgDBClient.TTL_CHOICES`, sonst `ValueError`). Fehlermeldungen mehrzeilig
  wie bei ImgBB, dazu die Lebensdauer und bei HTTP 429 die Wartezeit.
- `ReferenceThumb.setUploadClient(client)`: Das Programm bestimmt, womit
  hochgeladen wird (ImgBBClient oder ImgDBClient). Ohne Client wie bisher
  ImgBB mit `imgbb_api_key`. Schon hochgeladene Bilder behalten ihre URL.
- Gemeinsam für alle Hoster (in `imgbb.py`): Basisklasse `UploadError`, die
  Bausteine der Fehlertexte (`upload_details`, `network_error_text`,
  `shorten`) und der Upload-Thread `UploadWorker`. `ImgBBUploadWorker` bleibt
  als alter Name erhalten. Der Text der ImgBB-Fehlermeldungen ist unverändert.

- Lizenz: GNU GPL v3 (`LICENSE`, in `pyproject.toml` als `GPL-3.0-only`;
  dafür braucht der Bau jetzt setuptools 77 oder neuer). Die README installiert
  von GitHub statt aus einem lokalen Ordner.

- Neu: `HaloDialog` und `HaloMessageBox` - Dialog und Rückfrage ohne
  Windows-Rahmen. Eigene Titelleiste zum Verschieben mit X, feiner Rahmen mit
  Schein, Escape bricht ab, Enter löst den Standardknopf aus. Die Rückfrage
  zeigt ein Symbol je Art (info, question, warning, error), Text und
  Zusatztext, Knöpfe mit eigener Beschriftung (`ask()` liefert den Schlüssel,
  `None` bei Abbruch) und auf Wunsch aufklappbare Einzelheiten. Gebraucht für
  LayerForge, wo die Rückfragen nicht im Windows-Stil erscheinen sollten.

- Neu: `HaloCommandBar`, eine Befehlsleiste wie ein Menüband. Gruppen mit
  Überschrift, große Knöpfe (Symbol über der Schrift) und kleine, die sich zu
  zweit stapeln; jeder Knopf (`HaloToolButton`) folgt einer `QAction` samt
  Kurzbefehl im Tooltip, Häkchen und Menü. Einfarbige Symbole nehmen die
  Schriftfarbe an. Wird das Fenster schmal, fallen in zwei Stufen die
  Beschriftungen weg, statt das Fenster breit zu halten; die Höhe bleibt.
  Die Knöpfe nehmen keinen Tastaturfokus. Gebraucht für das LayerPattern-Tool.
- `StatusBar.show_message(text, level, details)`: Warnungen und Fehler färben
  die Schrift und setzen links einen Balken; mit Einzelheiten erscheint ein
  Knopf „Details…“, der `details_requested` meldet. `setText()` bleibt wie
  bisher und setzt die Stufe zurück.
- Der Paketimport lädt `requests` nicht mehr: `ReferenceThumb` und der
  ImgBB-Client kommen erst beim ersten Zugriff (PEP 562). Der Import der
  Sammlung sinkt von rund 280 auf 100 ms. Für den Aufrufer ändert sich nichts.

- `ReferenceThumb`: neues Signal `image_selected(index, pfad)`, sobald ein Bild
  geladen ist. Damit kann das Programm den Startordner des Dialogs nachführen,
  etwa für alle Miniaturen gemeinsam auf den Ordner des zuletzt gewählten Bildes.

- Neu: `HaloChart`, ein Liniendiagramm ohne Qt-Vorbild. Kurven als
  glühende Linien über einem zurückhaltenden Gitter; dazu
  Markierungslinien (`add_rule`) und Bänder (`add_band`), beide waagerecht
  wie senkrecht — ein Sollwert ist eine waagerechte Linie, ein
  Sättigungsbereich ein waagerechtes Band. Die Achsen stellen sich selbst
  ein und beziehen die Marken mit ein, damit ein Sollwert über allen
  Messpunkten nicht aus dem Bild läuft. Unter der Maus steht ein Lineal mit
  den Werten aller Kurven an dieser Stelle; außerhalb einer Kurve steht
  nichts, statt sie zu verlängern. Es läuft kein Bildtakt mit.

- Neu: `HaloSlider` statt `QSlider`. Eine vertiefte Schiene, darin ein
  glühendes Band vom Anfang bis zum Griff, der Griff ein Ring, der unter der
  Maus und beim Ziehen heller wird. Senkrecht wie waagerecht, und senkrecht
  liegt das Minimum unten — wie bei Qt. Der Klick neben den Griff springt eine
  Seite weiter, auch das wie bei Qt; wer lieber an die Zeigerstelle springt,
  schaltet `set_jump_to_click(True)` ein.

  Der Bildtakt läuft nur, solange sich die Helligkeit ändert — nicht,
  solange die Maus darauf steht. Die erste Fassung machte den Unterschied
  nicht und rechnete mit 16 ms weiter, sobald der Zeiger irgendwo auf dem
  Regler liegenblieb, ohne dass sich ein Bildpunkt änderte.

- `ImgBBClient` und `ReferenceThumb`: Upload-URL und Zeitlimit kommen vom
  Programm (`upload_endpoint`, `timeout` bzw. `upload_timeout_s`). Ohne Angabe
  gelten wie bisher `https://api.imgbb.com/1/upload` und 30 s.
- Upload-Fehler sind ausführlich und mehrzeilig: oben die Ursache in Worten
  (keine Verbindung, keine Antwort im Zeitlimit, HTTP-Status, ImgBB-Fehler),
  darunter Datei und Größe, Ziel-URL, Zeitlimit, Dauer bis zum Fehler und die
  technische Ausnahme. Der API-Key steht nie darin. Eine Antwort ohne JSON führt nicht mehr zu „Unerwarteter Fehler“.

- Beschriftungen von `HaloCheckBox`, `FrameToggle`, `LineToggle` und
  `HaloRadioButton` brechen auf Wunsch um (`WRAP_WIDTH`). `QCheckBox` kann das
  nicht, weil es die Beschriftung dem Stil überlässt — hier wird sie selbst
  gezeichnet, also geht es. Gebraucht beim Einbau in eine Anwendung: eine Zeile
  wie „Teilweise aufliegende Sauger als tragend zählen" misst einzeilig über
  600 Pixel und zwang die ganze Bedienspalte auf diese Breite. Mit Umbruch sank
  deren Mindestbreite von 641 auf 386 Pixel.
- `NumberField.NOTE_WIDTH` hält die Meldung unter dem Feld so breit, dass sie
  nicht in eine Säule aus zwei Wörtern umbricht — aber bescheiden, und mit
  einer Größenrichtlinie, die den Inhalt ignoriert. Als volle Satzbreite
  forderte jedes Zahlenfeld 200 Pixel allein für eine Zeile, die meistens leer
  ist; in einem Formular mit zwei Feldern nebeneinander wuchs die Spalte
  dadurch von 386 auf 842 Pixel. Eine Meldung ist ein Ausnahmezustand und darf
  nicht bestimmen, wie breit das Feld im Normalfall sein muss.
- `HaloSpinBox` und `HaloDoubleSpinBox`: die Pfeile ließen sich nicht drücken.
  QAbstractSpinBox legt sein `QLineEdit` über die GANZE Fläche, sobald Qts
  eigene Pfeile abgeschaltet sind — die gezeichneten Pfeile lagen damit unter
  einem fremden Widget, sichtbar, aber unerreichbar. Das Textfeld bekommt
  jetzt eine Geometrie, die die Pfeilspalte frei lässt. Dazu Maustracking,
  damit der Pfeil unter dem Zeiger überhaupt aufleuchten kann.
  Der vorhandene Test fand das nicht: `qtbot.mouseClick` stellt das Ereignis
  direkt dem Spinfeld zu und springt über das Kindwidget hinweg. Daneben steht
  jetzt ein Test, der fragt, was unter dem Zeiger wirklich liegt.
- `HaloGroupBox` setzt seine Ränder am LAYOUT statt am Widget. Sobald ein
  Stylesheet irgendeine Kastenangabe für die Klasse enthält — `margin`,
  `padding`, auch mit Wert 0 —, übersteuert Qt damit `setContentsMargins()`,
  und der Inhalt klebt am Rahmen. Ein Layout-Rand ist davon unberührt.
- `ResultGrid` kennt `COLUMNS`: mehrere Wertpaare nebeneinander statt einer
  langen Liste. Halbiert die Höhe des Blocks, sobald die Spalte breit genug
  ist. Trennlinien gehen weiterhin über die volle Breite und beginnen eine
  neue Zeile.
- `NumberField.SPIN` und `IntField.SPIN` sagen, welches Spinfeld benutzt wird.
  Eine Unterklasse trägt dort ihr eigenes ein — etwa eine engere Fassung für
  ein dichtes Formular.
- `HaloDropdown` achtet jetzt auf `setMinimumContentsLength()` samt
  `AdjustToMinimumContentsLengthWithIcon`, wie `QComboBox` es tut. Vorher
  richtete es sich immer nach seinem längsten Eintrag und ließ die Bremse ins
  Leere laufen — aufgefallen beim Einbau in eine Anwendung, wo ein Eintrag wie
  „Rückschlagventil (schließt bei offenem Sauger)" die Bedienspalte
  auseinanderzog. Wer sich nach außen wie eine `QComboBox` verhält, muss sich
  auch an deren Breitenregeln halten.
- `NumberField`, `IntField`, `ResultGrid` und `StaleBanner` aufgenommen — die
  zusammengesetzten Teile eines Eingabeformulars, bisher in einer Anwendung
  zuhause. Sie bauen auf den neuen Halo-Elementen auf: die Zahlenfelder auf
  `HaloSpinBox` und `HaloDoubleSpinBox`, das Ergebnisraster auf
  `HaloGroupBox`. Farben kommen aus der Qt-Palette oder aus Klassenkonstanten
  statt aus einem Stylesheet; `StaleBanner` zeichnet sein Band selbst, weil ein
  Stylesheet am Rahmen auch die Beschriftung getroffen hätte.
- `HaloLineEdit` und die Zahlenfelder kennen jetzt `setAlert(color)`: der
  Rahmen bleibt eingefärbt, bis die Farbe zurückgenommen wird. Gebraucht für
  `NumberField.set_error()` — ein Stylesheet-Rand griffe dort nicht, weil die
  Leiste ihren Rahmen selbst zeichnet und nicht vom Stil bekommt.
- Vier Bedienelemente aufgenommen, die in der Sammlung fehlten, alle mit dem
  Halo-Rahmen der übrigen: feiner Strich in Ruhe, innerer Schein und weißer
  Rahmen unter der Maus.
  - `HaloLineEdit` statt `QLineEdit`. Den Text zeichnet weiterhin Qt —
    Schreibmarke, Auswahl und das Rollen bei langem Inhalt sind nichts, was
    man nachbaut. Gezeichnet wird nur der Rahmen darunter. Hell wird er auf
    zwei Wegen: durch die Maus und durch die Schreibmarke, damit ein Feld, in
    das gerade getippt wird, hell bleibt.
  - `HaloSpinBox` und `HaloDoubleSpinBox` statt `QSpinBox` und
    `QDoubleSpinBox`, mit zwei feinen Pfeilen rechts. Der Pfeil unter der Maus
    leuchtet auf, der benutzte blitzt in der Signalfarbe — auch wenn Tastatur
    oder Mausrad geschaltet haben. Halten schaltet weiter, mit derselben
    Staffelung wie bei Qts eigenen Pfeilen. Qts Pfeile sind abgeschaltet und
    nicht überzeichnet: ein abgeschalteter Knopf nimmt keine Klicks mehr an.
  - `HaloRadioButton` statt `QRadioButton`: ein Ring, der sich beim Wählen mit
    einem Kern in der Signalfarbe füllt, während einmal ein Ring nach außen
    läuft. Beim Abwählen läuft nichts hinaus, sonst blitzte bei jedem Wechsel
    die halbe Gruppe auf. Die Ausschließlichkeit kommt unverändert von Qt.
  - `HaloGroupBox` statt `QGroupBox`. Die Überschrift sitzt in einer Lücke im
    oberen Strich; die Lücke entsteht durch Freistellen und nicht durch
    Übermalen, denn eine Hintergrundfarbe hat dieses Widget nicht. Ist die
    Gruppe abschaltbar, steht links ein Kästchen im Stil der `HaloCheckBox`.
- Die Grundform der Schalter heißt jetzt `_HaloTick` und ist ein Mischstück
  statt einer `QCheckBox`-Unterklasse. Grund: der `HaloRadioButton` braucht
  dasselbe, ist nach außen aber ein `QRadioButton`. `_HaloToggle` gibt es
  weiterhin, als `_HaloTick` plus `QCheckBox` — an `FrameToggle`,
  `LineToggle` und `HaloCheckBox` ändert sich nichts.

- `HaloImageView` aufgenommen: eine Bildvorschau mit demselben Rahmen wie die
  `HaloPromptBox` — fein in Ruhe, unter der Maus hell mit innerem Schein. Ohne
  Bild steht ein Platzhaltertext in der Mitte, ein Bild wird mit gleichem
  Seitenverhältnis eingepasst, ein Klick meldet `clicked`. `start_busy()` und
  `stop_busy()` legen eine Warte-Animation darüber: das Bild weichgezeichnet,
  darauf drei pulsierende Kopien des Symbols aus `setBusyIcon()`. Sie wird
  unter dem Rahmen gezeichnet und deckt ihn deshalb nie zu. Vorher lag die
  Animation als eigenes Overlay im APIImageGenerator.
- `HaloPromptBox` und `StatusBar`: keine Qt-Warnung „QWidget::mapTo(): parent
  must be in parent hierarchy“ mehr, wenn sie entstehen, bevor ihr Platzhalter
  im Fenster hängt (etwa weil das Layout erst später ans Fenster kommt). Sie
  warten dann mit dem Ausrichten, bis das Layout steht.

- `HaloSpectrum` aufgenommen: ein Echtzeit-Spektrum im Halo-Stil mit feinem
  weißem Rahmen. In der Mitte liegen 0 Hz, links steht der linke Kanal, rechts
  der rechte; die Bänder sind logarithmisch geteilt, der Pegel ist in dB.
  Balken steigen schnell und fallen ruhig, Spitzenwerte halten kurz und sinken
  dann, am Boden stehen Markierungen bei 100 Hz, 1 kHz und 10 kHz, und die
  Grundlinie bleibt auch ohne Ton stehen.
- `HaloSpectrum`: ganz außen steht je Kanal ein schmaler Pegelbalken mit
  Lautstärke und Spitzenwert — daran sieht man Lautheit und Balance. Über
  `METER_W = 0` abschaltbar, die Werte gibt es auch über `meters()`.
- `HaloSpectrum`: mehrere Blöcke werden gemittelt (`AVERAGE`, Voreinstellung
  3), damit das Bild ruhiger steht. `AVERAGE = 1` rechnet wie zuvor jeden
  Block für sich.
- `qt_controls_pyrs.audiosource` dazu: listet Tonquellen (Ausgaben zum
  Mithören und Eingänge) und nimmt in einem eigenen Thread auf. Unter Windows
  über WASAPI-Loopback; „Stereomix" muss dafür nicht freigeschaltet sein.
- Beides braucht `numpy` und `soundcard`, zu haben über die neue Gruppe
  `pip install -e .[audio]`. Der Rest der Sammlung braucht sie nicht, deshalb
  wird `HaloSpectrum` eigens importiert und nicht über das Paket mitgeladen.
- Neues Beispiel `examples/spectrum.py`: Quelle wählen, zuhören, stoppen.

- `HaloScrollBar` aufgenommen: eine Bildlaufleiste als glühendes Band in einer
  vertieften Schiene, nach einem Vorbild von CodePen (designfenix). Beim
  Scrollen wellt sich das Band und wird heller; danach läuft die Bewegung aus
  und der Bildtakt bleibt stehen. Bleibt eine `QScrollBar`, ist 18 Pixel dick
  und funktioniert senkrecht wie waagerecht — einsetzbar überall, wo Qt eine
  Bildlaufleiste annimmt, nicht nur in der `HaloPromptBox`.
- `HaloPromptBox`: der Doppelpfeil oben rechts ist weg. Stattdessen liegt oben
  und unten im Feld je eine dünne Leiste mit einem Pfeil in der Mitte; die
  ganze Leiste ist die Klickfläche. Eingefahren zeigen die Pfeile nach außen,
  ausgefahren nach innen, und sie drehen sich beim Umschalten. `BOTTOM_BAR`
  lässt die untere Leiste weg. Gescrollt wird mit der `HaloScrollBar`.

- `HaloPromptBox` aufgenommen: ein mehrzeiliges Eingabefeld im Halo-Stil, das
  sich über den Inhalt darunter ausfahren lässt. Oben rechts sitzt ein
  Doppelpfeil; ein Klick fährt das Feld in 300 ms nach unten aus, ein zweiter
  Klick oder Escape wieder ein. `set_expand_stop()` legt fest, wo unten Schluss
  ist. Wie die `StatusBar` schwebt es über einem Platzhalter im Layout, damit
  das Ausfahren die Aufteilung darunter nicht verschiebt.
- Die Demo zeigt es oben im Fenster; ausgefahren reicht es bis an die
  Statuszeile. Damit alles ins Fenster passt, stehen die Abschnitte der Demo
  etwas enger (Abstand 18 → 12 px).

- `ReferenceThumb`: Ein Klick auf die Decke über einem geladenen Bild öffnete
  den Dateidialog zweimal — nach dem ersten Bild erschien sofort wieder ein
  Dialog. Die Decke nahm den Klick nicht an, und Qt reicht einen nicht
  angenommenen Mausklick an das Elternwidget weiter: erst meldete ihn die
  Decke, dann sah ihn die Karte darunter noch einmal. Sie nimmt Drücken und
  Loslassen jetzt an.
- `ReferenceThumb`: Wo der Dateidialog aufgeht, lässt sich festlegen —
  `ReferenceThumb(..., start_dir=pfad)` oder `setStartDir()`. Ohne Angabe
  bleibt es wie bisher bei dem Ordner, den Qt zuletzt gezeigt hat.

- `HaloTabWidget` aufgenommen, in einem neuen Unterpaket `tabs`: Reiter statt
  `QTabWidget`. Die Reiter teilen sich die ganze Breite; unter dem aktiven
  liegt ein dünner Strich in der Signalfarbe auf einer blassen Grundlinie.
  Beim Wechsel gleitet der Strich hinüber, der ganze Inhalt schiebt sich
  seitlich hinaus und wird unscharf, der nächste kommt scharf herein — auf
  Federn wie bei animate-ui, umlenkbar mitten in der Bewegung. Die Höhe
  bleibt fest. Einstellbar über `SLIDE_MS`, `LINE_MS`, `BLUR`, `ACCENT` und
  weitere Konstanten. `ROOM` rückt Leiste und Gleiten ein, damit sie bündig mit
  den Halo-Knöpfen darunter enden; der Inhalt verschwindet beim Gleiten dann
  genau an dieser Kante.
- Die Demo zeigt die Reiter wie später im APIImageGenerator: auf dem ersten
  die Halo-Schalter und das Dropdown, auf dem zweiten ein `PromptEditor`.

- Drei Schalter im Halo-Stil aufgenommen, passend zu den Halo-Knöpfen und
  zum `HaloDropdown`: `FrameToggle` (Rahmen mit gleitender Kugel),
  `LineToggle` (Strich mit laufender Kugel, der hinter ihr aufleuchtet) und
  `HaloCheckBox` (Kästchen, aus dem beim Anhaken einmal ein Strich nach außen
  läuft). Alle drei bleiben eine `QCheckBox`, folgen `RADIUS` und haben ihre
  Signalfarbe in `ACCENT`. Ein Zustand, der vor dem Anzeigen gesetzt wird
  (gespeicherte Einstellungen), steht sofort, ohne Animation. Der klassische
  `AnimatedToggle` bleibt erhalten.
- `HaloDropdown` aufgenommen, in einem neuen Unterpaket `dropdowns`: ein
  Auswahlfeld statt `QComboBox` im Stil der Halo-Knöpfe. Beim Aufklappen
  rollt das Feld von der Leiste aus auf, und die Einträge gleiten nach,
  sobald die Kante sie erreicht — rund 250 ms, unabhängig von der Länge der
  Liste. Bewegt werden nur Lage und Deckkraft, nichts wird skaliert, damit
  die Schrift ruhig bleibt. Nach einer Wahl leuchtet der Eintrag kurz auf, dann
  blendet die Liste als Ganzes aus. Der Pfeil rechts dreht beim Öffnen von ↓
  nach ←.
- `HaloDropdown`: Buchstaben springen zum passenden Eintrag, offen wie
  geschlossen, wiederholt durch alle mit diesem Buchstaben; `SORTED` sortiert
  deutsch und natürlich. `flash()` lässt den Rahmen rot blinken, auch wenn
  das Feld gesperrt ist. Die Markierung gleitet, lange Listen rollen weich,
  der Text in der Leiste blendet bei einem Wechsel über, und
  `setPlaceholderText()` wird gedimmt angezeigt.
- `HaloButton`, `PulseHaloButton` und `FiberHaloButton`: die Ecken lassen sich
  über `RADIUS` abrunden (Voreinstellung 0, also wie bisher). Rahmen,
  wandernde Striche, Schein und die Faser-Animation folgen der Rundung.
- `ReferenceThumb`: die Decke mit dem X blieb nach dem Dateidialog stehen, auch
  wenn der Zeiger längst woanders war. Qt schickt für den Weg über einen
  modalen Dialog kein Leave und meldet weiter `underMouse`; die Karte sieht nun
  zusätzlich nach, wo der Zeiger wirklich steht, und zieht Decke, Schein und
  Größe nach dem Dialog selbst nach — auch wenn er abgebrochen wurde.
- `ReferenceThumb`: wie weit der Schein reicht, hängt jetzt an der Kartenseite
  statt an festen Pixeln — `GLOW_SPREAD` (Voreinstellung 0.25) gibt den
  Grundradius als Anteil davon an. Eine größere Miniatur bekommt damit denselben
  Schein, nur größer. Der Wert entscheidet auch, wie stark die Nachbarinnen
  mitleuchten.
- Die Demo zeigt sechs Miniaturen nebeneinander, weil man daran erst sieht, wie
  der Schein über mehrere Karten wandert.
- `PulseHaloButton` aufgenommen: der `HaloButton` mit einer zurückhaltenden
  Arbeitsanzeige. Aus dem Rahmen lösen sich Striche und wandern nach außen, die
  Fläche bleibt leer. Für Stellen, an denen eine Anzeige nötig ist, aber nichts
  blinken soll.
- Die Arbeits-Beschriftung wird jetzt überblendet statt hart getauscht: die eine
  blendet aus, die andere an derselben Stelle ein (`SWAP_MS`). Gilt für beide
  arbeitenden Halo-Knöpfe.
- Zustand, Takt und Beschriftung der arbeitenden Halo-Knöpfe stehen jetzt in
  `BusyHaloButton`. `FiberHaloButton` erbt davon, sein Verhalten und seine API
  bleiben unverändert; eine eigene Anzeige braucht nur noch `_paint_busy()`.
- `ReferenceThumb` sieht neu aus: eine dunkle Karte, deren feiner Rahmen dort
  aufleuchtet, wo der Mauszeiger steht, nach dem bekannten CSS-Muster mit dem
  mitwandernden `radial-gradient`. Mehrere Miniaturen nebeneinander leuchten
  gemeinsam. Leer zeigt sie ein Pluszeichen und innen zusätzlich einen weichen
  Schein, mit Bild bleibt das Leuchten auf dem Rahmen. Leuchtfarbe `#5a8cff`,
  über `GLOW_COLOR` und `setGlowColor()` austauschbar.
- Der kleine X-Knopf oben rechts ist einer halbdurchsichtigen Decke gewichen
  (`ThumbOverlay`), die unter der Maus über dem Bild aufblendet und ein rundes
  X in der Mitte zeigt; das X dreht sich beim Erscheinen schnell durch und läuft
  weich aus. Ein Klick daneben tauscht das Bild aus.
- `ReferenceThumb` zeichnet sich jetzt selbst, statt ein Label mit Stylesheet zu
  benutzen: `thumb.image` und `thumb.close_btn` gibt es nicht mehr. Dafür gibt
  es `has_image()`, `pixmap()`, `message()` und `thumb.overlay`; `__init__`
  nimmt zusätzlich ein `parent`.
- `FiberHaloButton` aufgenommen: der `HaloButton` mit Arbeitsanzeige. Nach dem
  Klick füllt sich die ganze Fläche — ein tiefer Grund, darüber ziehende
  Farbflächen in Nuancen der Grundfarbe, aufblitzende Lichter und fünf
  schwingende Glasfasern mit wandernden Lichtpaketen; ein Durchlauf dauert
  9 Sekunden. Gesteuert wird er wie der `GlowButton` über `start_busy()` und
  `stop_busy()`, ein Klick startet die Anzeige von allein. Die Grundfarbe der
  Animation (`#5a8cff`) ist über `ACCENT` und `setAccentColor()` austauschbar
  und färbt alle Nuancen mit um; der Rest kommt aus der Palette.
- Fünf Knöpfe aus der CSS-Sammlung `.btn-1` … `.btn-5` aufgenommen:
  `DashBorderButton` (der Rahmen schnurrt zu einem Strich zusammen),
  `SpreadButton` (Sperrschrift mit wachsenden Strichen), `RaisedButton`
  (erhaben und flach), `ShineButton` (Lichtstreifen) und `HaloButton`
  (auswandernder Strich mit Schein). Sie teilen sich die Grundform
  `_HoverButton` und stehen in der Demo nebeneinander.
- `HeartCheckBox` aufgenommen: Herz zum Anhaken nach dem Muster
  "heart-container" von Uiverse.io. Das volle Herz springt beim Anhaken heraus
  und leuchtet kurz auf, sechs Funken stieben weg; abgehakt ist es sofort weg.
  Die Herzen sind die Originalpfade der Vorlage (`QSvgRenderer`), die Farbe ist
  über `setHeartColor()` austauschbar. Das Herz geht mit der Widget-Größe mit.
- Knöpfe und Kästchen liegen jetzt in den Unterpaketen `buttons` und
  `checkboxes`. Die Importe aus `qt_controls_pyrs` bleiben unverändert; wer
  bisher `qt_controls_pyrs.glowbutton` oder `.toggleswitch` direkt importiert
  hat, schreibt nun `qt_controls_pyrs.buttons.glowbutton` beziehungsweise
  `qt_controls_pyrs.checkboxes.toggleswitch`.
- `AnimatedToggle`: den Puls-Ring beim Umschalten gibt es nicht mehr, samt
  `PULSE_MS` und der Eigenschaft `pulse_radius`. Der Knopf gleitet nur noch.
- Die Demo zeigt jetzt auch `ReferenceThumb` und `HeartCheckBox`.
- `FrameButton` aufgenommen: Knopf nach dem CSS-Muster `.btn-three`. Unter der
  Maus schrumpft der Schleier über der Fläche zur Mitte und verblasst, während
  ein feiner Rahmen von außen hereinfährt; die Fläche hellt dabei langsamer auf.
  Die Farben kommen aus der Palette, damit der Knopf im Hell- wie im Dunkelmodus
  stimmt. Für den hereinfahrenden Rahmen hält der Knopf einen Rand frei
  (`RING_ROOM`), den `sizeHint()` mitrechnet.

## 0.2.0 – 2026-09-20

- Paket heißt jetzt `qt_controls_pyrs` (vorher `qt_controls`).
- `ReferenceThumb` samt ImgBB-Anbindung (`ImgBBClient`, `ImgBBUploadWorker`)
  aufgenommen. Neue Abhängigkeit: `requests`.
- `PromptEditor` mit `PromptHighlighter` aufgenommen, von PySide6 nach PyQt6
  portiert. Die Abschnitte werden jetzt direkt übergeben
  (`PromptEditor(["Motiv", "Stil"])`) statt über ein Config-Objekt;
  `reload_sections()` heißt `setSections()`.
- `flash_taskbar()` aufgenommen, mit Schutz für Nicht-Windows-Systeme,
  einstellbarer Blinkzahl und `stop_flashing()`.
- `StatusBar` richtet sich beim Erzeugen und beim Anzeigen selbst aus.

## 0.1.0 – 2026-09-20

Erste Fassung. Die drei Widgets stammen aus dem Projekt APIImageGenerator und
wurden für die Wiederverwendung herausgelöst.

- `GlowButton`: Ruhezustand mit abgerundeter Fläche und Rahmen in der
  Akzentfarbe. Während einer laufenden Aufgabe blenden Ruhe- und
  Arbeits-Beschriftung ineinander über (Zoom + Sichtbarkeit) und der Rahmen
  leuchtet in waagrecht wandernden Regenbogenfarben. Alias `GenerateButton`.
- `AnimatedToggle`: Schiebeschalter mit gleitendem Knopf und Puls, portiert
  nach PyQt6, mit mitgezeichneter Beschriftung und Farben aus der Palette.
- `StatusBar`: Statuszeile, die lange Meldungen über dem darüberliegenden
  Inhalt aufklappt, nach einer Haltezeit wieder zusammenklappt und dann
  Scroll-Pfeile anbietet. Richtet sich selbstständig neu aus, wenn ihr
  Platzhalter die Größe ändert.
