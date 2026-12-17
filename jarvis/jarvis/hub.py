"""Link to the ESP32-S3 hub (CMP-003): newline-delimited JSON over USB CDC.

Jetson -> hub commands:
  {"t":"cmd","id":17,"node":"HELMET","cmd":"face","arg":"open"}
  {"t":"cmd","id":18,"node":"CHEST","cmd":"led","arg":{"mode":"pulse","level":0.35}}
Hub -> Jetson: telemetry/heartbeats/events (see state.py) and acknowledgements:
  {"t":"ack","id":17,"ok":1}            {"t":"ack","id":18,"ok":0,"err":"estop"}

The hub also emits {"t":"hb","node":"HUB"} every 200 ms. If the Jetson sends nothing for
1 s the hub firmware dims all lights to idle and stops servos (docs/SAFETY.md).
`SimHub` implements the same interface with a physics-light simulation for development.
"""
from __future__ import annotations

import json
import math
import queue
import random
import threading
import time
from typing import Callable, Iterator


def encode(msg: dict) -> bytes:
    return (json.dumps(msg, separators=(",", ":")) + "\n").encode()


def decode(line: bytes | str) -> dict | None:
    try:
        if isinstance(line, bytes):
            line = line.decode("utf-8", "replace")
        line = line.strip()
        if not line.startswith("{"):
            return None
        m = json.loads(line)
        return m if isinstance(m, dict) and "t" in m else None
    except (ValueError, UnicodeError):
        return None


class HubLink:
    """Common interface."""

    def __init__(self):
        self._id = 0

    def next_id(self) -> int:
        self._id = (self._id + 1) % 1_000_000
        return self._id

    def send(self, cmd: dict) -> int:
        msg = dict(cmd, t="cmd", id=self.next_id())
        self._write(msg)
        return msg["id"]

    def ping(self) -> None:
        self._write({"t": "ping"})

    def _write(self, msg: dict) -> None:
        raise NotImplementedError

    def poll(self) -> list[dict]:
        raise NotImplementedError

    def close(self) -> None:
        pass


class SerialHubLink(HubLink):
    def __init__(self, port: str, baud: int = 921600):
        super().__init__()
        import serial  # type: ignore  (pyserial)
        self.ser = serial.Serial(port, baud, timeout=0)
        self._buf = b""

    def _write(self, msg: dict) -> None:
        self.ser.write(encode(msg))

    def poll(self) -> list[dict]:
        self._buf += self.ser.read(65536)
        out = []
        while b"\n" in self._buf:
            line, self._buf = self._buf.split(b"\n", 1)
            m = decode(line)
            if m:
                out.append(m)
        if len(self._buf) > 65536:
            self._buf = b""
        return out

    def close(self) -> None:
        self.ser.close()


FAN_FREE_AIR_M3H = 8.9   # Noctua NF-A4x10 5V PWM; must equal FAN_NOMINAL_M3H in tools/build.py (tested)


class SimHub(HubLink):
    """Simulated hub + four nodes.

    Models: faceplate servo motion (75 deg in ~1.2 s, closes only while the button is held),
    helmet CO2 as a well-mixed box (same model as docs/ENGINEERING_CALCS.md), fans, suit
    interior temperature drift, rail currents and a few events. Use `inject` to script faults.
    """

    FACE_SPEED_DPS = 62.0

    def __init__(self, clock: Callable[[], float] = time.monotonic, seed: int = 1, co2_lpm: float = 0.25):
        super().__init__()
        self.clock = clock
        self.rng = random.Random(seed)
        self.t0 = self.last = clock()
        self.out: list[dict] = []
        self.face_pos = 75.0          # degrees open; 0 = closed
        self.face_target = 75.0
        self.btn_close = False
        self.co2 = 600.0
        self.fans = [3000, 3000, 3000, 3000]
        self.fan_level = 0.6
        self.fan_failed: set[int] = set()
        self.t_int = 27.0
        self.rh_int = 50.0
        self.estop = False
        self.pods = "down"
        self.leds = {"CHEST": {"mode": "idle", "level": 0.35}, "HELMET": {"mode": "solid", "level": 0.4},
                     "ARM_L": {"mode": "idle", "level": 0.2}, "ARM_R": {"mode": "idle", "level": 0.2}}
        self.dead_nodes: set[str] = set()
        self.co2_lpm = co2_lpm         # wearer CO2 output: 0.25 rest, 0.5 standing, 1.0 walking (L/min)
        self.rear_mm = 2500
        self._next_hb = 0.0
        self._next_tel = 0.0

    # ---------- test hooks
    def inject(self, **kw) -> None:
        for k, v in kw.items():
            if k == "fan_fail":
                self.fan_failed.add(int(v))
            elif k == "kill_node":
                self.dead_nodes.add(v)
            elif k == "revive_node":
                self.dead_nodes.discard(v)
            else:
                setattr(self, k, v)

    # ---------- HubLink
    def _write(self, msg: dict) -> None:
        if msg.get("t") != "cmd":
            return
        ok, err = self._apply(msg)
        self.out.append({"t": "ack", "id": msg["id"], "ok": int(ok), **({"err": err} if err else {})})

    def _apply(self, m: dict) -> tuple[bool, str]:
        node, cmd, arg = m.get("node"), m.get("cmd"), m.get("arg")
        if node in self.dead_nodes:
            return False, "node_offline"
        if self.estop and not (cmd == "face" and arg in ("open", "stop")):
            return False, "estop"
        if cmd == "face":
            if arg == "open":
                self.face_target = 75.0
            elif arg == "close":
                if not self.btn_close:      # node firmware enforces hold-to-run too
                    return False, "button_not_held"
                if self.co2 >= 1500 or "HELMET" in self.dead_nodes:
                    return False, "unsafe"          # helmet node: CO2_CLOSE_BLOCK_PPM
                self.face_target = 0.0
            elif arg == "stop":
                self.face_target = self.face_pos
            return True, ""
        if cmd == "fan":
            self.fan_level = max(0.3, min(1.0, float(arg)))
            return True, ""
        if cmd == "pods":
            self.pods = {"up": "up", "down": "down"}.get(arg, self.pods)
            return True, ""
        if cmd in ("led", "eyes"):
            targets = ["CHEST", "HELMET", "ARM_L", "ARM_R"] if node == "ALL" else [node]
            for t in targets:
                self.leds[t] = dict(arg)
            return True, ""
        return False, "unknown_cmd"

    def poll(self) -> list[dict]:
        now = self.clock()
        dt = max(0.0, min(now - self.last, 1.0))
        self.last = now
        self._step(dt)
        if now >= self._next_hb:
            self._next_hb = now + 0.2
            for n in ("HUB", "HELMET", "CHEST", "ARM_L", "ARM_R"):
                if n not in self.dead_nodes:
                    self.out.append({"t": "hb", "node": n, "up": int((now - self.t0) * 1000)})
        if now >= self._next_tel:
            self._next_tel = now + 0.5
            self.out.extend(self._telemetry())
        out, self.out = self.out, []
        return out

    # ---------- simulation
    def _face_state(self) -> str:
        if abs(self.face_pos - self.face_target) < 0.5:
            return "CLOSED" if self.face_pos < 1 else "OPEN" if self.face_pos > 74 else "STOPPED"
        return "CLOSING" if self.face_target < self.face_pos else "OPENING"

    def _step(self, dt: float) -> None:
        # faceplate: closing continues only while the button is held
        if self.face_target < self.face_pos and not self.btn_close:
            self.face_target = self.face_pos
        if self.estop and self.face_pos < 75:
            # servo unpowered: the open detent holds it if it is open; part-closed it stays put
            self.face_target = self.face_pos
        step = self.FACE_SPEED_DPS * dt
        d = self.face_target - self.face_pos
        self.face_pos += max(-step, min(step, d))

        # fans
        for i in range(4):
            target = 0 if i in self.fan_failed else 5000 * self.fan_level
            self.fans[i] = int(target + self.rng.uniform(-40, 40)) if target else 0

        # helmet CO2 well-mixed box, same constants as docs/ENGINEERING_CALCS.md section 4:
        # V = 4 L, Q = FAN_FREE_AIR_M3H x 0.5 derate x 2 fan pairs at the default 60 % level
        vol_l = 4.0
        working = sum(1 for i in range(4) if i not in self.fan_failed) / 4
        q_lpm = FAN_FREE_AIR_M3H * 0.5 * 2 * 1000 / 60 * (self.fan_level / 0.6) * working
        q_lpm += (self.face_pos / 75.0) * 1000.0           # open faceplate ~ free air
        q_lpm = max(q_lpm, 2.0)                             # leakage round the neck seal
        c_ss = 420 + 1e6 * self.co2_lpm / q_lpm
        tau_s = vol_l / q_lpm * 60
        self.co2 += (c_ss - self.co2) * (1 - math.exp(-dt / tau_s))

        # interior temperature drifts toward a steady state set by activity and fan level
        t_ss = 27 + 6 * self.co2_lpm - 3 * self.fan_level
        self.t_int += (t_ss - self.t_int) * (1 - math.exp(-dt / 600))

    def _telemetry(self) -> list[dict]:
        r = self.rng.uniform
        led_w = sum(v.get("level", 0) for v in self.leds.values()) * 3.0
        msgs = []
        if "HELMET" not in self.dead_nodes:
            msgs.append({"t": "tel", "node": "HELMET", "co2": round(self.co2), "fan": list(self.fans),
                         "face": self._face_state(), "face_pos": round(self.face_pos, 1),
                         "face_load": 8 if self._face_state() in ("OPENING", "CLOSING") else 2,
                         "btn_close": int(self.btn_close)})
        if "CHEST" not in self.dead_nodes:
            msgs.append({"t": "tel", "node": "CHEST", "t_ext": round(21 + r(-0.2, 0.2), 1), "rh_ext": 40,
                         "p_hpa": 1013, "t_int": round(self.t_int, 1), "rh_int": round(self.rh_int), "pods": self.pods})
        for arm in ("ARM_L", "ARM_R"):
            if arm not in self.dead_nodes:
                msgs.append({"t": "tel", "node": arm, "fsr": 0})
        msgs.append({"t": "tel", "node": "HUB", "estop": int(self.estop), "rear_mm": self.rear_mm,
                     "rails": {"A15": {"v": 15.02, "a": round(1.25 + r(-0.1, 0.4), 2)},
                               "B20": {"v": 19.9, "a": round((6 + led_w + 2 * self.fan_level) / 19.9, 2)},
                               "S6": {"v": 0.0 if self.estop else 6.0,
                                      "a": 0.6 if self._face_state() in ("OPENING", "CLOSING") else 0.05}}})
        return msgs


def iter_lines(link: HubLink, period: float = 0.05) -> Iterator[dict]:
    while True:
        for m in link.poll():
            yield m
        time.sleep(period)


class ThreadedReader:
    """Optional helper that polls a link on a thread and queues messages."""

    def __init__(self, link: HubLink, period: float = 0.02):
        self.link, self.period, self.q = link, period, queue.Queue()
        self._stop = threading.Event()
        self.th = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self.th.start()
        return self

    def _run(self):
        while not self._stop.is_set():
            for m in self.link.poll():
                self.q.put(m)
            time.sleep(self.period)

    def stop(self):
        self._stop.set()
