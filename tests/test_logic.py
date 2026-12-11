import importlib.util, pathlib
p = pathlib.Path(__file__).resolve().parents[1] / "custom_components/familien_ortung/logic.py"
spec = importlib.util.spec_from_file_location("logic", p); L = importlib.util.module_from_spec(spec); import sys; sys.modules["logic"] = L; spec.loader.exec_module(L)

HOME = (51.0, 13.0)

def pt(t, lat, lon):
    return L.Punkt(t, lat, lon, L.entfernung_km(lat, lon, *HOME))

def test_entfernung():
    assert abs(L.entfernung_km(51, 13, 52, 13) - 111.2) < 0.5

def test_steht_und_faehrt():
    v = L.Verlauf()
    for i in range(12):
        v.add(pt(i * 60, 51.1, 13.0))
    assert v.steht(11 * 60)
    v2 = L.Verlauf()
    for i in range(12):
        v2.add(pt(i * 60, 51.1 - i * 0.005, 13.0))
    assert not v2.steht(11 * 60)
    assert v2.richtung(11 * 60) == L.RICHTUNG_NAEHER
    kmh = v2.annaeherung_kmh(11 * 60)
    assert 30 < kmh < 60

def test_fahrtzeit():
    assert L.fahrtzeit_min(10, None, False) == 20
    assert L.fahrtzeit_min(10, 500, False) == round(13 / 110 * 60)
    assert L.fahrtzeit_min(5, None, True) == 0
    assert L.fahrtzeit_min(None, None, False) is None

def test_lokal():
    assert L.lokal_zuhause("Matzen", ["matzen ", "x"], []) == (True, ["WLAN"])
    assert L.lokal_zuhause("Not Connected", ["Matzen"], ["home"]) == (True, ["Bluetooth/Router"])
    assert L.lokal_zuhause(None, [], ["not_home", None]) == (False, [])

def test_status():
    assert L.bestimme_status("not_home", None, True, False) == "Zuhause"
    assert L.bestimme_status("Schülerhilfe", "Schülerhilfe", False, False) == "Schülerhilfe"
    assert L.bestimme_status("not_home", None, False, True) == "Steht"
    assert L.bestimme_status("unavailable", None, False, False) == "Unbekannt"

def test_ereignis():
    assert L.ereignis_text("Leonie", "Zuhause", "Schule") == "Leonie hat das Haus verlassen und ist bei Schule angekommen"
    assert L.ereignis_text("Leonie", "Zuhause", "Unterwegs") == "Leonie hat das Haus verlassen"
    assert L.ereignis_text("Leonie", "Unterwegs", "Schülerhilfe") == "Leonie ist bei Schülerhilfe angekommen"
    assert L.ereignis_text("Leonie", "Schülerhilfe", "Unterwegs") == "Leonie hat Schülerhilfe verlassen"
    assert L.ereignis_text("Leonie", "Unterwegs", "Steht") is None
    assert L.ereignis_text("Leonie", None, "Zuhause") is None

def test_nah_zuhause():
    assert L.nah_zuhause(0.12, 10, 19)          # 120 m, winzige Heimzone -> noch zuhause
    assert not L.nah_zuhause(0.4, 10, 19)
    assert L.nah_zuhause(0.25, 150, 100)        # schlechte Ortung erweitert den Radius
    assert not L.nah_zuhause(None, 10, 19)

def test_wlan_lernen():
    w = L.WlanLerner()
    for _ in range(3):
        w.lernen("Fam.Beier", True, False)
    w.lernen("Not Connected", True, False)
    assert w.heim_ssids() == ["Fam.Beier"]
    for _ in range(2):
        w.lernen("Hotspot", True, False)
    assert "Hotspot" not in w.heim_ssids()      # zu selten
    for _ in range(4):
        w.lernen("FRITZ!Box", True, False)
    for _ in range(2):
        w.lernen("FRITZ!Box", False, True)      # auch unterwegs gesehen -> kein Heim-WLAN
    assert "FRITZ!Box" not in w.heim_ssids()

def test_weg_bestaetigen():
    # kurzer Aussetzer: bleibt zuhause
    z, seit = L.weg_bestaetigt(True, False, 0.3, None, 1000)
    assert z and seit == 1000
    z, seit = L.weg_bestaetigt(True, False, 0.3, seit, 1100)
    assert z
    z, seit = L.weg_bestaetigt(True, False, 0.3, seit, 1000 + L.WEG_BESTAETIGEN_S)
    assert not z and seit is None
    # schon deutlich weg: sofort
    assert L.weg_bestaetigt(True, False, 2.0, None, 1000) == (False, None)
    # Signal wieder da: sofort zuhause
    assert L.weg_bestaetigt(True, True, 0.3, 900, 1000) == (True, None)

def test_waehle_ortung():
    app_alt = L.Ortung("app", "home", 51.0, 13.0, 10, 1000, 0.0)
    uhr = L.Ortung("uhr", "not_home", 51.3, 12.4, 10, 1000 + 3600, 40.0)
    assert L.waehle_ortung([app_alt, uhr]).quelle == "uhr"           # frischer gewinnt
    app_neu = L.Ortung("app", "home", 51.0, 13.0, 10, 1000 + 3500, 0.0)
    assert L.waehle_ortung([app_neu, uhr]).quelle == "uhr"           # gleich frisch: unterwegs gewinnt
    uhr_daheim = L.Ortung("uhr", "home", 51.0, 13.0, 10, 1000 + 3600, 0.0)
    assert L.waehle_ortung([app_neu, uhr_daheim]).quelle == "uhr"    # beide zuhause: neueste
    schule = L.Ortung("fm", "Schule", 51.0, 13.0, 5, 1000 + 3600, 0.2)
    assert L.waehle_ortung([app_alt, schule]).quelle == "fm"
    assert L.waehle_ortung([L.Ortung("x", "unavailable", None, None, None, 5), app_alt]).quelle == "app"
