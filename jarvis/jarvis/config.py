"""Configuration loading with safe defaults (works even without the YAML file)."""
from __future__ import annotations

import copy
import os
from typing import Any

DEFAULTS: dict[str, Any] = {
    "assistant": {"name": "Jarvis", "wake_word": "hey_jarvis", "address_user_as": "sir",
                  "max_in_helmet_volume": 0.6, "session_limit_min": 30},
    "llm": {"backend": "echo", "ollama_url": "http://127.0.0.1:11434", "ollama_model": "llama3.2:3b",
            "anthropic_model": "claude-opus-5-5", "timeout_s": 20},
    "speech": {"stt_model": "small.en", "stt_device": "cuda", "tts_voice": "~/piper-voices/en_GB-alan-medium.onnx", "tts_bin": "piper"},
    "hub": {"port": "/dev/suit-hub", "baud": 921600, "node_timeout_s": 1.0},
    "safety": {"co2_warn_ppm": 1500, "co2_open_ppm": 2500, "suit_temp_warn_c": 32, "suit_temp_alarm_c": 35,
               "heat_index_alarm_c": 38, "battery_warn_pct": 20, "battery_open_pct": 10, "fan_min_rpm": 500,
               "rear_proximity_warn_mm": 800, "faceplate_close_needs_button": True},
    "energy": {"bank_wh": 86.4, "usable_fraction": 0.85},
    "vision": {"model": "yolov8n.pt", "min_confidence": 0.45, "classes_of_interest": []},
    "dashboard": {"enabled": False, "host": "0.0.0.0", "port": 8080},
    "hud": {"width": 1920, "height": 1080, "fullscreen": True, "colour": [80, 220, 255],
            "alert_colour": [255, 70, 70], "clear_centre_deg": 30},
}


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load(path: str | None = None) -> dict:
    path = path or os.environ.get("JARVIS_CONFIG") or os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.yaml")
    data: dict = {}
    if os.path.exists(path):
        try:
            import yaml  # type: ignore
            with open(path, encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
        except ImportError:
            data = {}
    cfg = _merge(DEFAULTS, data)
    if cfg["safety"].get("faceplate_close_needs_button") is not True:
        raise ValueError("safety.faceplate_close_needs_button must stay true (docs/SAFETY.md)")
    return cfg
