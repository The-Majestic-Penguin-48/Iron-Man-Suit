import json
import urllib.error
import urllib.request

from conftest import run

from jarvis.dashboard import Dashboard


def get(url, method="GET"):
    req = urllib.request.Request(url, method=method, data=b"" if method == "POST" else None)
    with urllib.request.urlopen(req, timeout=3) as r:
        return r.status, r.read()


def test_buddy_dashboard(make_asst, clock):
    a, hub = make_asst()
    d = Dashboard("127.0.0.1", 0, token="t0k").start()
    a.dashboard = d
    try:
        run(a, clock, 2)
        base = f"http://127.0.0.1:{d.port}"
        st, body = get(base + "/")
        assert st == 200 and b"EMERGENCY" in body
        st, body = get(base + "/api/state?k=t0k")
        s = json.loads(body)
        assert s["face"] == "OPEN" and s["co2"] > 400 and s["battery"] == 100
        for bad in ("/api/state?k=nope", "/api/state"):
            try:
                get(base + bad)
                raise AssertionError("expected 403")
            except urllib.error.HTTPError as e:
                assert e.code == 403
        try:
            get(base + "/api/emergency?k=wrong", "POST")
            raise AssertionError("expected 403")
        except urllib.error.HTTPError as e:
            assert e.code == 403
        a.handle("deploy pods")
        run(a, clock, 3)
        assert hub.pods == "up"
        st, _ = get(base + "/api/emergency?k=t0k", "POST")
        assert st == 200
        run(a, clock, 2)
        assert hub.pods == "down" and hub.fan_level == 1.0
        assert ("buddy", "emergency") in a.log
    finally:
        d.stop()
