from jarvis.energy import EnergyTracker


def test_integration_and_runtime():
    e = EnergyTracker(86.4, 0.85)
    t = 0.0
    e.update({"A15": {"v": 15, "a": 1.2}, "B20": {"v": 20, "a": 0.7}}, t)
    for _ in range(3600):
        t += 1
        e.update({"A15": {"v": 15, "a": 1.2}, "B20": {"v": 20, "a": 0.7}}, t)
    a = e.banks["A"]
    assert abs(a.used_wh - 18.0) < 0.01          # 18 W for 1 h
    assert abs(a.pct - 100 * (1 - 18 / 73.44)) < 0.1
    assert abs(a.hours_left - (73.44 - 18) / 18) < 0.05
    assert e.lowest_pct == a.pct


def test_gaps_are_clamped():
    e = EnergyTracker()
    e.update({"A15": {"v": 15, "a": 1}}, 0)
    e.update({"A15": {"v": 15, "a": 1}}, 3600)    # one hour gap counts as 5 s only
    assert e.banks["A"].used_wh < 0.03
