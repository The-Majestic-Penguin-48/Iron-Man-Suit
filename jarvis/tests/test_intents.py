import pytest

from jarvis.intents import ACTION_INTENTS, parse, to_commands


@pytest.mark.parametrize("text,name", [
    ("Jarvis, open faceplate", "face_open"),
    ("hey jarvis close the faceplate", "face_close"),
    ("mask up", "face_open"),
    ("status report", "status"),
    ("how much battery do I have", "battery"),
    ("lights to 50 percent", "lights_level"),
    ("set the reactor to 20%", "lights_level"),
    ("lights off", "lights_off"),
    ("repulsor left", "repulsor"),
    ("deploy shoulder pods", "pods_up"),
    ("retract the pods", "pods_down"),
    ("what am I looking at", "look"),
    ("emergency", "emergency"),
    ("get me out", "emergency"),
    ("stop", "stop"),
    ("fans to max", "fan_max"),
    ("what's the CO2", "co2"),
    ("what's the capital of France", "question"),
])
def test_parse(text, name):
    assert parse(text).name == name


def test_level_words():
    assert parse("lights to fifty percent").slots["level"] == 50
    assert parse("brightness to 250").slots["level"] == 100


def test_repulsor_is_light_only():
    cmds = to_commands(parse("repulsor"))
    assert cmds and all(c["cmd"] == "led" for c in cmds)


def test_emergency_opens_faceplate_first():
    cmds = to_commands(parse("emergency"))
    assert cmds[0] == {"node": "HELMET", "cmd": "face", "arg": "open"}


def test_fan_never_below_30():
    c = to_commands(parse("fans to 5 percent"))[0]
    assert c["arg"] >= 0.3


def test_every_action_maps_to_commands():
    samples = {"face_open": "open faceplate", "face_close": "close faceplate", "stop": "stop",
               "pods_up": "deploy pods", "pods_down": "retract pods", "lights_level": "lights to 40",
               "lights_off": "lights off", "lights_on": "lights on", "repulsor": "repulsor",
               "fan_max": "fans to max", "fan_level": "fans to 60 percent", "emergency": "emergency"}
    assert set(samples) == ACTION_INTENTS
    for name, text in samples.items():
        it = parse(text)
        assert it.name == name, text
        assert to_commands(it), name
