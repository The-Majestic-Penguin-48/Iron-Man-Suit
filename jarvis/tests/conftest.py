import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class FakeClock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t

    def advance(self, dt):
        self.t += dt


import pytest  # noqa: E402


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def cfg():
    from jarvis import config
    return config.load()


class RecVoice:
    def __init__(self):
        self.said = []

    def say(self, text, urgent=False):
        self.said.append((text, urgent))

    def listen(self, timeout=0):
        return None


@pytest.fixture
def make_asst(cfg, clock):
    from jarvis.assistant import Assistant
    from jarvis.hub import SimHub
    from jarvis.llm import EchoBackend
    from jarvis.vision import SimDetector

    def mk(**hubkw):
        hub = SimHub(clock=clock, **hubkw)
        a = Assistant(cfg, hub, RecVoice(), EchoBackend(), SimDetector(), clock=clock)
        return a, hub

    return mk


def run(a, clock, seconds, dt=0.1):
    for _ in range(int(seconds / dt)):
        clock.advance(dt)
        a.tick()
