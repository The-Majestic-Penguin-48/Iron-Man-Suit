from jarvis.energy import EnergyTracker
from jarvis.hud import HudModel
from jarvis.safety import CRIT, WARN, Alert
from jarvis.state import SuitState
from jarvis.vision import Detection


def test_text_stays_out_of_clear_centre():
    m = HudModel()
    st = SuitState()
    st.update({"t": "tel", "node": "HELMET", "co2": 700, "face": "OPEN"})
    m.update(st, EnergyTracker(), [Alert(WARN, "x", "warn")],
             [Detection("person", 0.9, (0.4, 0.3, 0.6, 0.9))], "caption")
    x0, y0, x1, y1 = m.clear_box()
    for it in m.items():
        if it[0] == "text" and it[5] != "alert":
            _, x, y = it[:3]
            assert not (x0 < x < x1 and y0 < y < y1), it


def test_critical_alert_shows_even_when_hidden():
    m = HudModel(visible=False)
    m.update(SuitState(), EnergyTracker(), [Alert(CRIT, "co2_high", "CO2 high")])
    assert [it for it in m.items() if it[0] == "text"]
    m.update(SuitState(), EnergyTracker(), [])
    assert not list(m.items())
