from conftest import run


def said(a):
    return " | ".join(t for t, _ in a.voice.said)


def walk_to_estop(a, clock):
    run(a, clock, 3)
    assert a.handle("jarvis preflight") == "batteries"
    a.handle("check")                       # batteries -> selftest (auto) -> estop press prompt
    assert a.preflight.item[0] == "estop_press"


def test_full_pass_restarts_session_timer(make_asst, clock):
    a, hub = make_asst()
    walk_to_estop(a, clock)
    run(a, clock, 2)
    old_start = a.safety.session_start
    hub.inject(estop=True)
    run(a, clock, 1)
    assert a.preflight.item[0] == "estop_release"
    hub.inject(estop=False)
    run(a, clock, 1)
    assert a.preflight.item[0] == "release"
    for _ in range(3):
        a.handle("check")
    assert a.preflight.result == "PASS" and not a.preflight.active
    assert a.safety.session_start > old_start
    assert "Session timer started" in said(a)


def test_estop_not_seen_fails(make_asst, clock):
    a, hub = make_asst()
    walk_to_estop(a, clock)
    run(a, clock, 31)
    assert a.preflight.result.startswith("FAIL") and "estop_press" in a.preflight.result
    assert "Not cleared" in said(a)


def test_crew_fail_aborts_without_skipping(make_asst, clock):
    a, hub = make_asst()
    run(a, clock, 3)
    a.handle("preflight")
    a.handle("fail")
    assert a.preflight.result == "FAIL: batteries"
    assert not a.preflight.active


def test_unclear_answer_repeats_item(make_asst, clock):
    a, hub = make_asst()
    run(a, clock, 3)
    a.handle("preflight")
    assert a.handle("what is the weather") == "repeat"
    assert a.preflight.item[0] == "batteries"


def test_selftest_failure_aborts(make_asst, clock):
    a, hub = make_asst()
    run(a, clock, 3)
    hub.inject(fan_fail=2)
    run(a, clock, 3)
    a.handle("preflight")
    a.handle("check")
    assert a.preflight.result == "FAIL: selftest"
    assert "helmet fans" in said(a)


def test_safety_commands_bypass_checklist(make_asst, clock):
    a, hub = make_asst()
    run(a, clock, 3)
    a.handle("preflight")
    assert a.handle("emergency") == "emergency"
    assert a.preflight.active                 # still waiting on its item; emergency was handled by the assistant
    assert a.handle("stop") == "Stopped."


def test_cancel_and_status(make_asst, clock):
    a, hub = make_asst()
    run(a, clock, 3)
    a.handle("preflight")
    assert a.preflight.status().startswith("running: 1/")
    a.handle("cancel checklist")
    assert a.preflight.status() == "cancelled"


def test_cannot_start_with_estop_pressed(make_asst, clock):
    a, hub = make_asst()
    hub.inject(estop=True)
    run(a, clock, 3)
    assert a.handle("preflight") == "FAIL"
