"""HUD for the XREAL One glasses (HUD-001), shown as a 1920x1080 second display.

Layout rule (docs/SAFETY.md): the central `clear_centre_deg` of the view stays empty except
for critical alerts. Everything else sits in the corners and along the edges. The glasses are
see-through, so black pixels are transparent: draw on black, never fill the screen.

`HudModel` is pure (testable); `PygameHud` draws it. Run `python -m jarvis.hud --demo` on a
desktop to preview, or `--png out.png` to save one frame (headless).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .safety import CRIT, WARN, Alert


@dataclass
class HudModel:
    width: int = 1920
    height: int = 1080
    fov_deg: float = 50.0          # XREAL One diagonal FOV as published; horizontal ~ 44 deg (estimate)
    clear_centre_deg: float = 30.0
    lines: dict = field(default_factory=dict)
    alerts: list = field(default_factory=list)
    detections: list = field(default_factory=list)
    caption: str = ""
    visible: bool = True

    def clear_box(self) -> tuple[int, int, int, int]:
        """Pixel rectangle that must stay empty (except critical alerts)."""
        hfov = self.fov_deg * 0.87
        frac = min(1.0, self.clear_centre_deg / hfov)
        w = int(self.width * frac)
        h = int(self.height * frac)
        x0 = (self.width - w) // 2
        y0 = (self.height - h) // 2
        return x0, y0, x0 + w, y0 + h

    def update(self, state, energy, alerts: list[Alert], detections=None, caption: str | None = None):
        b = energy.banks
        co2 = state.get("HELMET", "co2")
        t_int = state.get("CHEST", "t_int")
        hrs = [x.hours_left for x in b.values() if x.hours_left is not None]
        self.lines = {
            "tl": [f"PWR A {b['A'].pct:3.0f}%  B {b['B'].pct:3.0f}%",
                   f"RUN {_fmt_h(min(hrs) if hrs else None)}"],
            "tr": [time.strftime("%H:%M"), f"FACE {state.faceplate}"],
            "bl": [f"CO2 {co2:.0f} ppm" if co2 is not None else "CO2 --",
                   f"SUIT {t_int:.1f} C" if t_int is not None else "SUIT --"],
            "br": [f"EXT {state.get('CHEST', 't_ext', 0):.1f} C",
                   f"REAR {state.get('HUB', 'rear_mm', 0) / 1000:.1f} m" if state.get("HUB", "rear_mm") else "REAR --"],
        }
        self.alerts = sorted(alerts, key=lambda a: {CRIT: 0, WARN: 1}.get(a.level, 2))[:3]
        if detections is not None:
            self.detections = detections
        if caption is not None:
            self.caption = caption

    def items(self):
        """Yield draw primitives: ("text", x, y, str, size, role) / ("rect", x0, y0, x1, y1, role)."""
        if not self.visible and not any(a.level == CRIT for a in self.alerts):
            return
        m, lh = 40, 38
        corners = {"tl": (m, m, "left"), "tr": (self.width - m, m, "right"),
                   "bl": (m, self.height - m - 2 * lh, "left"), "br": (self.width - m, self.height - m - 2 * lh, "right")}
        if self.visible:
            for key, (x, y, align) in corners.items():
                for i, s in enumerate(self.lines.get(key, [])):
                    yield ("text", x, y + i * lh, s, 30, "normal", align)
            cx0, cy0, cx1, cy1 = self.clear_box()
            for d in self.detections[:5]:
                x0, y0, x1, y1 = (int(d.box[0] * self.width), int(d.box[1] * self.height),
                                  int(d.box[2] * self.width), int(d.box[3] * self.height))
                # thin corner brackets may cross the clear zone; text labels never do
                lx = min(max(x0, 0), self.width - 200)
                ly = y0 - 34 if y0 - 34 < cy0 else cy0 - 34
                yield ("corners", x0, y0, x1, y1, "detect")
                yield ("text", lx, ly, f"{d.label} {d.conf:.0%}", 24, "detect", "left")
            if self.caption:
                yield ("text", self.width // 2, self.height - m - lh, self.caption[:80], 26, "normal", "center")
        for i, a in enumerate(self.alerts):
            if a.level == CRIT:
                yield ("text", self.width // 2, self.height // 2 - 60 + i * 44, a.message[:70], 34, "alert", "center")
            else:
                yield ("text", self.width // 2, m + i * 40, a.message[:70], 28, "warn", "center")


def _fmt_h(h):
    if h is None:
        return "--"
    return f"{int(h)}h{int((h % 1) * 60):02d}"


class PygameHud:
    def __init__(self, cfg: dict, headless: bool = False):
        import os
        if headless:
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        import pygame  # type: ignore
        self.pg = pygame
        h = cfg["hud"]
        pygame.init()
        flags = pygame.FULLSCREEN if (h["fullscreen"] and not headless) else 0
        self.screen = pygame.display.set_mode((h["width"], h["height"]), flags)
        pygame.display.set_caption("suit HUD")
        self.colours = {"normal": tuple(h["colour"]), "detect": tuple(h["colour"]),
                        "warn": (255, 200, 60), "alert": tuple(h["alert_colour"])}
        self.fonts = {}

    def font(self, size):
        if size not in self.fonts:
            self.fonts[size] = self.pg.font.SysFont("dejavusansmono,monospace", size)
        return self.fonts[size]

    def draw(self, model: HudModel):
        pg = self.pg
        for e in pg.event.get():
            if e.type == pg.QUIT:
                raise SystemExit
        self.screen.fill((0, 0, 0))
        for it in model.items():
            kind = it[0]
            if kind == "text":
                _, x, y, s, size, role, align = it
                surf = self.font(size).render(s, True, self.colours[role])
                r = surf.get_rect()
                setattr(r, {"left": "topleft", "right": "topright", "center": "midtop"}[align], (x, y))
                self.screen.blit(surf, r)
            elif kind == "corners":
                _, x0, y0, x1, y1, role = it
                c, L = self.colours[role], max(12, (x1 - x0) // 6)
                for (px, py, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
                    pg.draw.line(self.screen, c, (px, py), (px + dx * L, py), 3)
                    pg.draw.line(self.screen, c, (px, py), (px, py + dy * L), 3)
        pg.display.flip()

    def save(self, path: str):
        self.pg.image.save(self.screen, path)


def _demo(argv=None):
    import argparse

    from . import config
    from .energy import EnergyTracker
    from .hub import SimHub
    from .safety import SafetySupervisor
    from .state import SuitState
    from .vision import SimDetector

    ap = argparse.ArgumentParser(description="HUD preview using the simulator")
    ap.add_argument("--png", help="render one frame to this PNG (headless) and exit")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args(argv)
    cfg = config.load()
    cfg["hud"]["fullscreen"] = False
    st, en, hub = SuitState(), EnergyTracker(), SimHub()
    sup = SafetySupervisor(dict(cfg["safety"]), st, en)
    hud = PygameHud(cfg, headless=bool(a.png))
    model = HudModel(cfg["hud"]["width"], cfg["hud"]["height"], clear_centre_deg=cfg["hud"]["clear_centre_deg"])
    det = SimDetector()
    while True:
        for m in hub.poll():
            st.update(m)
            if m.get("node") == "HUB" and "rails" in m:
                en.update(m["rails"], time.monotonic())
        alerts, _ = sup.evaluate()
        model.update(st, en, alerts, det.detect(), "Say 'hey jarvis' for commands")
        hud.draw(model)
        if a.png:
            time.sleep(0.3)
            for m in hub.poll():
                st.update(m)
            model.update(st, en, sup.evaluate()[0], det.detect())
            hud.draw(model)
            hud.save(a.png)
            return
        time.sleep(1 / 30)


if __name__ == "__main__":
    _demo()
