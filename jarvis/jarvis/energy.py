"""Battery energy accounting.

USB-PD power banks do not report state of charge to the suit, so remaining energy is
estimated by integrating measured rail power (INA260 monitors, PWR-012):

    E_used(t) = sum(V_i * I_i * dt)            [Wh]
    SoC       = 1 - E_used / (E_bank * usable_fraction)
    t_left    = E_left / P_avg                 (P_avg = exponential moving average)

Bank A is measured on rail A15 (all compute load); bank B on rail B20 (everything else).
Start every session with fully charged banks, or call reset() with a known SoC.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Bank:
    name: str
    capacity_wh: float
    usable_fraction: float = 0.85
    used_wh: float = 0.0
    p_avg: float = 0.0
    _alpha: float = 0.02

    @property
    def usable_wh(self) -> float:
        return self.capacity_wh * self.usable_fraction

    def add(self, watts: float, dt_s: float) -> None:
        if watts < 0 or dt_s <= 0:
            return
        self.used_wh += watts * dt_s / 3600.0
        self.p_avg = watts if self.p_avg == 0 else self.p_avg + self._alpha * (watts - self.p_avg)

    @property
    def pct(self) -> float:
        return max(0.0, min(100.0, 100.0 * (1 - self.used_wh / self.usable_wh)))

    @property
    def hours_left(self) -> float | None:
        if self.p_avg <= 0.05:
            return None
        return max(0.0, (self.usable_wh - self.used_wh) / self.p_avg)

    def reset(self, pct: float = 100.0) -> None:
        self.used_wh = self.usable_wh * (1 - pct / 100.0)


@dataclass
class EnergyTracker:
    bank_wh: float = 86.4
    usable_fraction: float = 0.85
    banks: dict = field(default_factory=dict)
    _last: float | None = None

    def __post_init__(self):
        self.banks = {"A": Bank("A (compute)", self.bank_wh, self.usable_fraction),
                      "B": Bank("B (suit systems)", self.bank_wh, self.usable_fraction)}

    def update(self, rails: dict, now: float) -> None:
        if self._last is None:
            self._last = now
            return
        dt = min(now - self._last, 5.0)  # ignore gaps (e.g. hub reconnect) longer than 5 s
        self._last = now
        for bank, rail in (("A", "A15"), ("B", "B20")):
            r = rails.get(rail) or {}
            if "v" in r and "a" in r:
                self.banks[bank].add(float(r["v"]) * float(r["a"]), dt)

    @property
    def lowest_pct(self) -> float:
        return min(b.pct for b in self.banks.values())

    def summary(self) -> str:
        parts = []
        for b in self.banks.values():
            h = b.hours_left
            parts.append(f"bank {b.name} {b.pct:.0f} percent" + (f", about {h:.1f} hours left" if h is not None else ""))
        return "; ".join(parts)
