from conftest import run

from jarvis.hub import decode, encode


def test_codec_roundtrip():
    m = {"t": "cmd", "id": 3, "node": "HELMET", "cmd": "face", "arg": "open"}
    assert decode(encode(m)) == m
    assert decode(b"garbage") is None
    assert decode(b'{"no_t":1}') is None


def test_nominal_session(make_asst, clock):
    a, hub = make_asst()
    run(a, clock, 3)
    assert not a.state.missing_nodes(1.0)
    assert a.state.faceplate == "OPEN"
    r = a.handle("status report")
    assert "nominal" in r


def test_close_requires_button_then_closes(make_asst, clock):
    a, hub = make_asst()
    run(a, clock, 2)
    a.handle("close faceplate")
    run(a, clock, 2)
    assert a.state.faceplate == "OPEN"            # refused: button not held
    hub.inject(btn_close=True)
    run(a, clock, 0.6)
    a.handle("close faceplate")
    run(a, clock, 2)
    assert a.state.faceplate == "CLOSED"
    a.handle("open faceplate")
    run(a, clock, 2)
    assert a.state.faceplate == "OPEN"


def test_releasing_button_stops_closing(make_asst, clock):
    a, hub = make_asst()
    run(a, clock, 1)
    hub.inject(btn_close=True)
    run(a, clock, 0.6)
    a.handle("close faceplate")
    run(a, clock, 0.4)
    hub.inject(btn_close=False)
    run(a, clock, 2)
    assert 0 < hub.face_pos < 75 and a.state.faceplate == "STOPPED"


def test_walking_with_closed_faceplate_triggers_co2_open(make_asst, clock):
    a, hub = make_asst(co2_lpm=1.0)                 # walking (ENGINEERING_CALCS section 4)
    run(a, clock, 1)
    hub.inject(btn_close=True)
    run(a, clock, 0.6)
    a.handle("close faceplate")
    run(a, clock, 2)
    hub.inject(btn_close=False)
    assert a.state.faceplate == "CLOSED"
    run(a, clock, 60)
    assert hub.face_target == 75.0                  # auto-open commanded
    assert any(e[0] == "auto" and e[1]["why"] == "co2" for e in a.log)


def test_fan_failure_opens(make_asst, clock):
    a, hub = make_asst()
    run(a, clock, 1)
    hub.inject(btn_close=True)
    run(a, clock, 0.6)
    a.handle("close faceplate")
    run(a, clock, 2)
    hub.inject(btn_close=False, fan_fail=2)
    run(a, clock, 2)
    assert hub.face_target == 75.0


def test_emergency(make_asst, clock):
    a, hub = make_asst()
    run(a, clock, 1)
    a.handle("deploy pods")
    run(a, clock, 3)
    a.handle("emergency")
    run(a, clock, 2)
    assert hub.pods == "down" and hub.fan_level == 1.0 and a.state.faceplate == "OPEN"


def test_lights_and_repulsor(make_asst, clock):
    a, hub = make_asst()
    run(a, clock, 1)
    a.handle("reactor to 50 percent")
    assert hub.leds["CHEST"]["level"] == 0.5
    a.handle("repulsor right")
    assert hub.leds["ARM_R"]["mode"] == "repulsor"


def test_look_and_question(make_asst, clock):
    a, _ = make_asst()
    run(a, clock, 1)
    assert "person" in a.handle("what am I looking at")
    assert a.handle("tell me a joke")             # echo backend answers something


def test_node_loss_alert(make_asst, clock):
    a, hub = make_asst()
    run(a, clock, 1)
    hub.inject(kill_node="ARM_L")
    run(a, clock, 2)
    assert any("arm l" in t.lower() for t, _ in a.voice.said)
