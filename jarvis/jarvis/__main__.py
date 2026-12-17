"""Entry point.

  python -m jarvis --sim --text     simulator + typed commands (works on any PC)
  python -m jarvis --sim            simulator + voice if available
  python -m jarvis                  real hub on the Jetson
  python -m jarvis --sim --script "status" "open faceplate" ...   scripted run, then exit
"""
from __future__ import annotations

import argparse
import sys
import time


def main(argv=None):
    from . import config
    from .assistant import Assistant
    from .hub import SerialHubLink, SimHub
    from .llm import Brain, EchoBackend
    from .vision import make_detector
    from .voice import ConsoleVoice, LocalVoice

    ap = argparse.ArgumentParser(prog="jarvis", description="Suit assistant")
    ap.add_argument("--sim", action="store_true", help="use the simulated hub and nodes")
    ap.add_argument("--text", action="store_true", help="typed input instead of microphone")
    ap.add_argument("--hud", action="store_true", help="open the pygame HUD window")
    ap.add_argument("--dashboard", action="store_true", help="serve the safety-buddy page (see dashboard.py)")
    ap.add_argument("--no-llm", action="store_true", help="never call a language model")
    ap.add_argument("--config", help="path to config.yaml")
    ap.add_argument("--script", nargs="*", help="run these commands then exit (with --sim)")
    a = ap.parse_args(argv)

    cfg = config.load(a.config)
    hub = SimHub() if a.sim else SerialHubLink(cfg["hub"]["port"], cfg["hub"]["baud"])
    voice = ConsoleVoice() if (a.text or a.script is not None) else LocalVoice(cfg)
    brain = EchoBackend() if a.no_llm else Brain(cfg)
    hud_model = hud = None
    if a.hud:
        from .hud import HudModel, PygameHud
        hud_model = HudModel(cfg["hud"]["width"], cfg["hud"]["height"], clear_centre_deg=cfg["hud"]["clear_centre_deg"])
        hud = PygameHud(cfg)
    asst = Assistant(cfg, hub, voice, brain, make_detector(cfg, a.sim), hud_model, hud)
    if a.dashboard or cfg["dashboard"]["enabled"]:
        from .dashboard import Dashboard
        d = cfg["dashboard"]
        asst.dashboard = Dashboard(d["host"], d["port"]).start()
        print(f"buddy dashboard: {asst.dashboard.url}  (open on the buddy's phone)", flush=True)

    if a.script is not None:
        end = time.monotonic() + 1.0
        while time.monotonic() < end:
            asst.tick()
            time.sleep(0.05)
        for line in a.script:
            print(f"you> {line}")
            asst.handle(line)
            for _ in range(10):
                asst.tick()
                time.sleep(0.05)
        return 0
    voice.start()
    try:
        asst.run()
    except KeyboardInterrupt:
        pass
    finally:
        hub.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
