from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QApplication, QTreeWidget

import pytest

from qt_controls_pyrs import HaloScrollBar, HaloTreeWidget


def make(qtbot) -> HaloTreeWidget:
    baum = HaloTreeWidget()
    baum.resize(320, 240)
    qtbot.addWidget(baum)
    baum.show()
    qtbot.waitExposed(baum)
    return baum


def fuellen(baum: HaloTreeWidget) -> None:
    """Zwei Kategorien, eine davon mit Unterkategorie, und vier Alben."""
    baum.add_entry("a1", "Album 1", ["Events", "2024"], checked=True, data={"n": 1})
    baum.add_entry("a2", "Album 2", ["Events", "2024"], checked=False, data={"n": 2})
    baum.add_entry("a3", "Album 3", ["Events"], checked=True, data={"n": 3})
    baum.add_entry("b1", "Album 4", ["Fotos"], checked=False, data={"n": 4})


def nach_der_schleife():
    QApplication.processEvents()


# ----------------------------------------------------------------------
# QTreeWidget bleibt QTreeWidget
# ----------------------------------------------------------------------

def test_ist_ein_qtreewidget(qtbot, paint):
    baum = make(qtbot)
    fuellen(baum)

    assert isinstance(baum, QTreeWidget)
    assert isinstance(baum.verticalScrollBar(), HaloScrollBar)
    assert baum.topLevelItemCount() == 2
    paint(baum)


def test_gruppen_entstehen_ueber_ihren_pfad_und_werden_wiederverwendet(qtbot):
    baum = make(qtbot)
    unter = baum.group(["Events", "2024"])

    assert unter.text(0) == "2024"
    assert unter.parent() is baum.group(["Events"])
    assert baum.group(["Events", "2024"]) is unter
    assert unter.isExpanded() and unter.parent().isExpanded()
    assert baum.group(["Events"]).font(0).bold()          # oberste Ebene fett
    with pytest.raises(ValueError):
        baum.group([])


def test_schluessel_ist_eindeutig(qtbot):
    baum = make(qtbot)
    baum.add_entry("x", "eins")
    with pytest.raises(ValueError):
        baum.add_entry("x", "zwei")


def test_eintraege_finden_sich_ueber_schluessel(qtbot):
    baum = make(qtbot)
    fuellen(baum)

    assert baum.entry_count() == 4
    assert baum.keys() == ["a1", "a2", "a3", "b1"]
    assert baum.entry("a2").text(0) == "Album 2"
    assert baum.entry_key(baum.entry("a2")) == "a2"
    assert baum.entry_data("a3") == {"n": 3}
    assert baum.entry("fehlt") is None and baum.entry_data("fehlt") is None


# ----------------------------------------------------------------------
# Häkchen
# ----------------------------------------------------------------------

def test_gruppe_folgt_ihren_eintraegen(qtbot):
    baum = make(qtbot)
    fuellen(baum)

    assert baum.group(["Events", "2024"]).checkState(0) == Qt.CheckState.PartiallyChecked
    assert baum.group(["Events"]).checkState(0) == Qt.CheckState.PartiallyChecked
    assert baum.group(["Fotos"]).checkState(0) == Qt.CheckState.Unchecked

    baum.set_checked("a2", True)
    assert baum.group(["Events", "2024"]).checkState(0) == Qt.CheckState.Checked
    assert baum.group(["Events"]).checkState(0) == Qt.CheckState.Checked


def test_gruppe_hakt_alles_darunter_an_und_ab(qtbot):
    baum = make(qtbot)
    fuellen(baum)

    baum.group(["Events"]).setCheckState(0, Qt.CheckState.Checked)
    assert baum.checked_keys() == ["a1", "a2", "a3"]

    baum.group(["Events", "2024"]).setCheckState(0, Qt.CheckState.Unchecked)
    assert baum.checked_keys() == ["a3"]


def test_angehakte_daten_in_der_reihenfolge_des_hinzufuegens(qtbot):
    baum = make(qtbot)
    fuellen(baum)

    assert baum.checked_keys() == ["a1", "a3"]
    assert baum.checked_data() == [{"n": 1}, {"n": 3}]
    assert baum.is_checked("a1") and not baum.is_checked("a2")


def test_alle_keine_und_nach_bedingung(qtbot):
    baum = make(qtbot)
    fuellen(baum)

    baum.check_all()
    assert baum.checked_keys() == ["a1", "a2", "a3", "b1"]
    baum.check_all(False)
    assert baum.checked_keys() == []
    baum.check_where(lambda key, data: data["n"] % 2 == 0)
    assert baum.checked_keys() == ["a2", "b1"]


def test_meldet_die_auswahl_einmal_nach_vielen_aenderungen(qtbot):
    baum = make(qtbot)
    fuellen(baum)
    nach_der_schleife()
    meldungen = []
    baum.checked_changed.connect(lambda gewaehlt, alle: meldungen.append((gewaehlt, alle)))

    baum.check_all()
    baum.set_checked("a2", False)
    nach_der_schleife()

    assert meldungen == [(3, 4)]


def test_gesperrte_haekchen_bleiben_sichtbar(qtbot, paint):
    baum = make(qtbot)
    fuellen(baum)

    baum.set_checkable(False)
    assert not baum.is_checkable()
    assert not baum.entry("a1").flags() & Qt.ItemFlag.ItemIsUserCheckable
    assert not baum.group(["Events"]).flags() & Qt.ItemFlag.ItemIsUserCheckable
    assert baum.entry("a1").checkState(0) == Qt.CheckState.Checked
    # aus dem Programm heraus geht es weiter
    baum.set_checked("a1", False)
    assert not baum.is_checked("a1")
    # neue Einträge kommen gesperrt dazu
    neu = baum.add_entry("c1", "neu", ["Neu"])
    assert not neu.flags() & Qt.ItemFlag.ItemIsUserCheckable
    paint(baum)

    baum.set_checkable(True)
    assert neu.flags() & Qt.ItemFlag.ItemIsUserCheckable


def test_leeren_setzt_alles_zurueck(qtbot):
    baum = make(qtbot)
    fuellen(baum)
    baum.highlight(baum.entry("a1"))

    baum.clear()

    assert baum.entry_count() == 0 and baum.topLevelItemCount() == 0
    assert baum.highlighted() is None
    baum.add_entry("a1", "wieder da", ["Events"])        # Schlüssel wieder frei
    assert baum.group(["Events"]).childCount() == 1


# ----------------------------------------------------------------------
# Hervorheben und Mitscrollen
# ----------------------------------------------------------------------

def _sichtbar(baum, item) -> bool:
    nach_der_schleife()
    return baum.viewport().rect().intersects(baum.visualItemRect(item))


def test_hervorheben_scrollt_zum_eintrag(qtbot):
    baum = make(qtbot)
    for i in range(60):
        baum.add_entry(f"k{i}", f"Album {i}", [f"Kategorie {i // 10}"])
    nach_der_schleife()
    baum.verticalScrollBar().setValue(0)

    ziel = baum.entry("k55")
    baum.highlight(ziel)

    assert baum.highlighted() is ziel
    assert ziel.background(0).color().alpha() > 0
    assert _sichtbar(baum, ziel)

    baum.highlight(baum.entry("k1"))
    assert ziel.background(0).color().alpha() == 0       # alte Hervorhebung weg
    baum.highlight(None)
    assert baum.highlighted() is None


def test_mitscrollen_klappt_eltern_auf(qtbot):
    baum = make(qtbot)
    fuellen(baum)
    baum.group(["Events"]).setExpanded(False)

    baum.reveal(baum.entry("a1"))
    nach_der_schleife()

    assert baum.group(["Events"]).isExpanded()


def test_viele_mitscroll_wuensche_kosten_ein_scrollen(qtbot, monkeypatch):
    baum = make(qtbot)
    fuellen(baum)
    aufrufe = []
    monkeypatch.setattr(baum, "scrollToItem", lambda item, hint: aufrufe.append(item))

    for key in ("a1", "a2", "a3", "b1"):
        baum.reveal(baum.entry(key))
    nach_der_schleife()

    assert aufrufe == [baum.entry("b1")]


def test_signalfarbe_je_baum(qtbot):
    baum = make(qtbot)
    baum.setAccentColor("#ff8800")
    assert baum.accent_color() == QColor("#ff8800")
    assert "#ff8800" in baum.styleSheet()


# ----------------------------------------------------------------------
# Ordner und "Im Explorer öffnen"
# ----------------------------------------------------------------------

def test_gruppen_bekommen_die_elternordner(qtbot, tmp_path):
    baum = make(qtbot)
    ordner = tmp_path / "Events" / "2024" / "Album 1"
    eintrag = baum.add_entry("a1", "Album 1", ["Events", "2024"], folder=ordner)

    assert baum.folder(eintrag) == ordner
    assert baum.folder(baum.group(["Events", "2024"])) == tmp_path / "Events" / "2024"
    assert baum.folder(baum.group(["Events"])) == tmp_path / "Events"


def test_rechtsklick_nur_wenn_der_ordner_schon_da_ist(qtbot, tmp_path):
    baum = make(qtbot)
    ordner = tmp_path / "Events" / "Album 1"
    eintrag = baum.add_entry("a1", "Album 1", ["Events"], folder=ordner)
    ohne = baum.add_entry("a2", "Ohne Ordner", ["Events"])

    assert baum.context_menu(eintrag) is None            # noch nicht heruntergeladen
    assert baum.context_menu(baum.group(["Events"])) is None
    assert baum.context_menu(ohne) is None
    assert baum.context_menu(None) is None

    ordner.mkdir(parents=True)
    menu = baum.context_menu(eintrag)
    assert [a.text() for a in menu.actions()] == ["📂  Im Explorer öffnen"]
    assert baum.context_menu(baum.group(["Events"])) is not None


def test_im_explorer_oeffnen(qtbot, tmp_path, monkeypatch):
    baum = make(qtbot)
    ordner = tmp_path / "Events"
    ordner.mkdir()
    gruppe = baum.group(["Events"])
    baum.set_folder(gruppe, ordner)
    geoeffnet = []
    monkeypatch.setattr("qt_controls_pyrs.halotreewidget.QDesktopServices.openUrl",
                        lambda url: geoeffnet.append(url))

    baum.context_menu(gruppe).actions()[0].trigger()

    assert geoeffnet == [QUrl.fromLocalFile(str(ordner))]


def test_eigene_eintraege_im_menue(qtbot):
    class MeinBaum(HaloTreeWidget):
        def extend_context_menu(self, menu, item):
            menu.addAction("Umbenennen")

    baum = MeinBaum()
    qtbot.addWidget(baum)
    eintrag = baum.add_entry("a1", "Album 1")
    assert [a.text() for a in baum.context_menu(eintrag).actions()] == ["Umbenennen"]


def test_unterklasse_gestaltet_gruppen(qtbot):
    class Ordnerbaum(HaloTreeWidget):
        def decorate_group(self, item, path):
            item.setText(0, f"📁 {path[-1]}")

    baum = Ordnerbaum()
    qtbot.addWidget(baum)
    assert baum.group(["Fotos", "2024"]).text(0) == "📁 2024"
