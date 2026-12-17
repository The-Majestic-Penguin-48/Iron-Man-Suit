from jarvis.energy import EnergyTracker
from jarvis.safety import CRIT, SafetySupervisor, heat_index_c
from jarvis.state import NODES, SuitState


def mk(cfg, clock, **helmet):
    st = SuitState(clock=clock)
    for n in NODES:
        st.update({"t": "hb", "node": n})
    st.update(dict({"t": "tel", "node": "HELMET", "co2": 700, "fan": [3000] * 4, "face": "OPEN", "btn_close": 0}, **helmet))
    st.update({"t": "tel", "node": "CHEST", "t_int": 28, "rh_int": 50})
    st.update({"t": "tel", "node": "HUB", "estop": 0})
    sc = dict(cfg["safety"], session_limit_min=30)
    return st, SafetySupervisor(sc, st, EnergyTracker(), clock=clock)


def test_close_needs_button(cfg, clock):
    st, s = mk(cfg, clock)
    assert not s.authorize({"node": "HELMET", "cmd": "face", "arg": "close"}).allowed
    st.update({"t": "tel", "node": "HELMET", "btn_close": 1})
    assert s.authorize({"node": "HELMET", "cmd": "face", "arg": "close"}).allowed


def test_close_refused_when_co2_high(cfg, clock):
    st, s = mk(cfg, clock, co2=1600, btn_close=1)
    assert not s.authorize({"node": "HELMET", "cmd": "face", "arg": "close"}).allowed


def test_open_always_allowed_even_estop(cfg, clock):
    st, s = mk(cfg, clock)
    st.update({"t": "tel", "node": "HUB", "estop": 1})
    for _ in range(3):
        assert s.authorize({"node": "HELMET", "cmd": "face", "arg": "open"}).allowed


def test_estop_blocks_lights_and_pods(cfg, clock):
    st, s = mk(cfg, clock)
    st.update({"t": "tel", "node": "HUB", "estop": 1})
    assert not s.authorize({"node": "CHEST", "cmd": "pods", "arg": "up"}).allowed
    assert not s.authorize({"node": "CHEST", "cmd": "led", "arg": {"mode": "idle", "level": 0.3}}).allowed


def test_unknown_commands_refused(cfg, clock):
    _, s = mk(cfg, clock)
    assert not s.authorize({"node": "ARM_L", "cmd": "fire", "arg": 1}).allowed
    assert not s.authorize({"node": "HELMET", "cmd": "face", "arg": "slam"}).allowed
    assert not s.authorize({"node": "CHEST", "cmd": "led", "arg": {"mode": "strobe", "level": 1}}).allowed


def test_led_level_clamped(cfg, clock):
    _, s = mk(cfg, clock)
    d = s.authorize({"node": "CHEST", "cmd": "led", "arg": {"mode": "idle", "level": 7}})
    assert d.allowed and d.command["arg"]["level"] == 1.0


def test_rate_limit_on_moves(cfg, clock):
    st, s = mk(cfg, clock)
    assert s.authorize({"node": "CHEST", "cmd": "pods", "arg": "up"}).allowed
    assert not s.authorize({"node": "CHEST", "cmd": "pods", "arg": "up"}).allowed
    assert s.authorize({"node": "CHEST", "cmd": "pods", "arg": "down"}).allowed   # stowing never limited
    clock.advance(2.1)
    for n in NODES:
        st.update({"t": "hb", "node": n})
    assert s.authorize({"node": "CHEST", "cmd": "pods", "arg": "up"}).allowed


def test_co2_auto_open(cfg, clock):
    _, s = mk(cfg, clock, co2=2600, face="CLOSED")
    alerts, actions = s.evaluate()
    assert any(a.code == "co2_high" and a.level == CRIT for a in alerts)
    assert {"node": "HELMET", "cmd": "face", "arg": "open", "why": "co2"} in actions


def test_fan_failure_with_faceplate_closed(cfg, clock):
    _, s = mk(cfg, clock, fan=[3000, 0, 3000, 3000], face="CLOSED")
    _, actions = s.evaluate()
    assert any(a["arg"] == "open" for a in actions)


def test_fan_failure_with_faceplate_open_no_action(cfg, clock):
    _, s = mk(cfg, clock, fan=[3000, 0, 3000, 3000], face="OPEN")
    _, actions = s.evaluate()
    assert not actions


def test_missing_helmet_is_critical(cfg, clock):
    st, s = mk(cfg, clock)
    clock.advance(2)
    for n in NODES:
        if n != "HELMET":
            st.update({"t": "hb", "node": n})
    alerts, _ = s.evaluate()
    assert any(a.code == "node_helmet" and a.level == CRIT for a in alerts)


def test_battery_thresholds(cfg, clock):
    _, s = mk(cfg, clock, face="CLOSED")
    s.energy.banks["B"].reset(15)
    assert any(a.code == "battery_warn" for a in s.evaluate()[0])
    s.energy.banks["B"].reset(8)
    alerts, actions = s.evaluate()
    assert any(a.code == "battery_low" for a in alerts) and actions


def test_heat(cfg, clock):
    st, s = mk(cfg, clock, face="CLOSED")
    st.update({"t": "tel", "node": "CHEST", "t_int": 36, "rh_int": 60})
    alerts, actions = s.evaluate()
    assert any(a.code == "heat" for a in alerts) and actions


def test_heat_index_reference():
    # NOAA table: 90 F / 60 % RH -> HI about 100 F (37.8 C)
    assert abs(heat_index_c(32.2, 60) - 37.8) < 1.0


def test_session_reminder(cfg, clock):
    _, s = mk(cfg, clock)
    clock.advance(31 * 60)
    for n in NODES:
        s.state.update({"t": "hb", "node": n})
    assert any(a.code == "session" for a in s.evaluate()[0])


def test_config_refuses_disabling_hold_to_run(tmp_path):
    import pytest

    from jarvis import config
    p = tmp_path / "c.yaml"
    p.write_text("safety:\n  faceplate_close_needs_button: false\n")
    with pytest.raises(ValueError):
        config.load(str(p))
