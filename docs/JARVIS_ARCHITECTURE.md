# JARVIS — suit assistant architecture — rev 0.1.0

JARVIS is the suit's assistant: voice commands, spoken answers, HUD, sensor and battery monitoring,
object recognition and control of a small set of approved functions. It runs **entirely on the suit**
(Jetson Orin Nano Super, CMP-001) with no cloud dependency. An optional cloud model can answer
open questions when Wi-Fi is available; nothing about suit control ever depends on it.

Code: [`jarvis/`](../jarvis/) (Python, runs in simulation on any PC). Firmware: [`firmware/`](../firmware/).

## 1. Layers

```
 Microphones (AUD-001 XVF3800, AEC)          Cameras (HLM-001, SEN-005)
        │                                            │
 wake word → speech-to-text                    object detection
        │                                            │
        ▼                                            ▼
 ┌───────────── Jetson: jarvis/ ───────────────────────────────────┐
 │ intents.py  fixed grammar ──► action intents ──┐                │
 │      │ (no match)                              ▼                │
 │      ▼                                   safety.py              │
 │ llm.py  read-only answers           (allow-list, interlocks,    │
 │  (Ollama local │ optional cloud)      thresholds, rate limits)   │
 │      │                                        │                 │
 │ voice.py (Piper TTS)  hud.py (glasses)   hub.py (JSON lines)    │
 └────────────────────────────────────────────────┼────────────────┘
                                                  │ USB CDC
                               hub firmware (CMP-003): watchdog, E-stop mirror
                                                  │ CAN 500 kbit/s
                 helmet / chest / arm nodes: re-check every command, act alone on hazards
                                                  │
                            hardware: E-stop, fuses, manual release, open detent
```

The language model is deliberately **outside** the control path. It receives a text snapshot of suit
state and returns text. It has no tools, no command channel and cannot change anything. Physical
actions come only from the deterministic grammar in `intents.py`, are checked by `safety.py`, then
by the hub, then by the node firmware. This keeps a mis-heard or hallucinated answer from moving a
servo, and keeps every action testable (59 unit/simulation tests).

## 2. Modules

| Module | Job | Notes |
|---|---|---|
| `config.py` | loads `config.yaml` over safe defaults | refuses to start if hold-to-close is disabled |
| `state.py` | latest telemetry per node, liveness, events | fed by hub JSON lines |
| `energy.py` | coulomb counting from INA260 rail power, runtime estimate | power banks don't report charge; start sessions full |
| `safety.py` | `evaluate()` → alerts + automatic actions; `authorize()` gate for every command | section 4 |
| `intents.py` | regex grammar → intents → hub commands | section 3 |
| `hub.py` | `SerialHubLink` (pyserial) and `SimHub` (simulated suit for development/tests) | SimHub uses the same CO2 model as ENGINEERING_CALCS §4 |
| `llm.py` | `Brain`: Ollama local → optional Anthropic cloud → canned fallback | read-only |
| `voice.py` | openWakeWord + faster-whisper + Piper; console fallback | volume cap |
| `vision.py` | YOLO (TensorRT on Jetson) → detections + spoken description | never drives an actuator |
| `hud.py` | `HudModel` (pure, tested) + pygame renderer for the XREAL One | clear centre rule |
| `assistant.py` | main loop: telemetry → safety → HUD; speech → intents/LLM | pings hub every 250 ms |
| `selftest.py` | pre-wear checks (S44, S48) | `python -m jarvis.selftest` |
| `checklist.py` | guided pre-wear checklist: manual items answered "check"/"fail", live E-stop press/release, self test; restarts the session timer only on PASS | "preflight" |
| `dashboard.py` | safety-buddy phone page over the Jetson's Wi-Fi: CO2, temperature, battery, faceplate, alerts, and one EMERGENCY button | token in the URL; no other remote control; `--dashboard` |
| `tools/buscheck.py` | per-node heartbeat/telemetry rates (S25, S26) | |

## 3. Voice commands

Wake word "hey jarvis" (openWakeWord pre-trained model), then:

| Say | Does | Gate |
|---|---|---|
| "status report" | spoken summary of power, CO2, temperatures, nodes, alerts | — |
| "battery" / "how long can I run" | bank percentages and hours left | — |
| "open faceplate" / "mask up" | faceplate opens | never refused |
| "close faceplate" (while holding the jaw button) | faceplate closes while the button is held | button, CO2 < 1500, no critical alert, E-stop released |
| "stop" | stops faceplate and pods where they are | — |
| "deploy pods" / "retract pods" | decorative shoulder covers up/down | E-stop, rate limit, no critical alert (up only) |
| "lights to 50 percent", "reactor to 20 percent", "lights off/on" | LED zones | E-stop, brightness clamp |
| "repulsor left/right" | palm ring light flash (light only) | E-stop |
| "fans to max", "fans to 60 percent" | helmet fans (never below 30 %) | — |
| "what am I looking at" | describes the largest detected objects and where they are | — |
| "what's the CO2", "temperature", "what time is it" | readings | — |
| "HUD off/on" | hides the HUD (critical alerts still show) | — |
| "self test" / "run diagnostics" | runs the pre-wear checks | — |
| "preflight" / "checklist" | guided pre-wear checklist (SAFETY §14); "cancel checklist" stops it; emergency/stop/open are never captured by it | — |
| "emergency" / "get me out" | faceplate open, pods down, alert lights, fans full | never refused |
| anything else | answered by the language model from the state snapshot | read-only |

## 4. Safety supervisor

`evaluate()` runs every loop (≈ 20 Hz) and returns alerts plus automatic actions:

| Condition | Level | Automatic action |
|---|---|---|
| E-stop engaged | critical | — (hardware has cut power) |
| helmet node silent > 1 s | critical | (helmet firmware already opened the faceplate) |
| other node silent | warning | — |
| CO2 ≥ 2500 ppm | critical | open faceplate, fans 100 % |
| CO2 ≥ 1500 ppm | warning | — |
| fan < 500 rpm with faceplate closed/closing | critical | open faceplate |
| suit ≥ 35 °C or heat index ≥ 38 °C | critical | open faceplate |
| suit ≥ 32 °C | warning | — |
| battery ≤ 10 % | critical | open faceplate |
| battery ≤ 20 % | warning | — |
| rear object < 0.8 m | info | — |
| session ≥ 30 min | warning | reminder |

`authorize(cmd)` allows only commands in the allow-list (`ALLOWED` in `safety.py`), clamps LED and
fan levels, rate-limits movements (2 s), never limits opening or stowing, and enforces the
close-faceplate interlocks. The same rules are repeated in firmware so a JARVIS bug cannot bypass them.

## 5. Models and performance budget (8 GB Jetson Orin Nano Super)

Figures are **estimates** to be measured in S39–S41; the Jetson shares its 8 GB between CPU and GPU.

| Component | Choice | Memory (est.) | Latency (est.) |
|---|---|---:|---|
| OS (JetPack, headless + HUD X session) | — | 1.2–1.8 GB | — |
| Wake word | openWakeWord "hey jarvis" | < 0.1 GB | continuous, CPU |
| Speech-to-text | faster-whisper `small.en`, float16 CUDA | 0.6–1.0 GB | ~0.5–1.5 s per short command |
| LLM | Llama 3.2 3B instruct, 4-bit (Ollama) | 2.0–2.5 GB incl. context | first token ~0.5–1 s, ~15–25 tokens/s |
| TTS | Piper `en_GB` medium voice | ~0.1 GB | ~0.2–0.5 s for a sentence |
| Detection | YOLOv8n → TensorRT FP16 | 0.2–0.4 GB | > 15 FPS at 640 px |
| JARVIS + HUD (Python, pygame) | — | 0.3 GB | 30 FPS HUD |
| **Total** | | **≈ 4.5–6.2 GB** | |

Commands that match the grammar skip the LLM entirely, so "open faceplate" costs only wake word +
STT + regex (≈ 1–2 s total, estimate). If memory is tight: switch STT to `base.en`, use a 1B LLM,
or unload the LLM (`keep_alive`) when idle.

Run the Jetson in the 15 W or 25 W power mode depending on S21/S38 thermal results; the power
budget (ENGINEERING_CALCS §1) assumes 12 W average.

## 6. Local vs cloud

| | Local (default) | Cloud (optional) |
|---|---|---|
| Works offline | yes | no |
| Suit control | yes (grammar, not LLM) | never |
| Open questions | 3B model: short factual answers | larger model, better answers |
| Privacy | audio and video never leave the suit | the question text and a state snapshot are sent |
| Setup | `ollama pull llama3.2:3b` | `pip install 'suit-jarvis[cloud]'`, sign in with `ant auth login` or set `ANTHROPIC_API_KEY`, set `llm.backend: anthropic` |

The cloud backend uses the official Anthropic SDK with model `claude-opus-5-5`, low effort for short
spoken answers, and server-side refusal fallbacks enabled. If it fails or there is no network, the
local model answers; if that fails too, a canned reply says that suit commands still work.

## 7. HUD

The XREAL One glasses show the Jetson's second display (1920×1080). Black is transparent. Layout:
power and runtime top-left, time and faceplate state top-right, CO2 and suit temperature bottom-left,
outside temperature and rear distance bottom-right, warnings top-centre, critical alerts in the
centre. Object detections get thin corner brackets with labels placed outside the clear centre.
Preview: `python -m jarvis.hud --png out.png` ([example](img/hud_sim.png)).

## 8. Running it

```bash
cd jarvis && pip install -e '.[dev]'
```

```bash
python -m jarvis --sim --text
```

```bash
python -m jarvis --sim --no-llm --script "status report" "lights to 40 percent" "what am I looking at"
```

```bash
python -m pytest -q
```

On the Jetson (S39): `pip install -e '.[jetson]'`, install Ollama and pull the model, download a Piper
voice, export YOLO to TensorRT, then `python -m jarvis --hud`. A systemd unit should start it at boot
after the hub enumerates (`/dev/ttyACM0`).

## 9. Safety-buddy dashboard

`python -m jarvis --dashboard` (or `dashboard.enabled: true`) serves a phone page on port 8080 and
prints its URL with a session token. The buddy sees the same readings as the HUD and gets a
"no data" warning if updates stop for more than 3 s. The only command is EMERGENCY, which runs the
same path as the spoken word "emergency". Run the Jetson as a Wi-Fi hotspot (NetworkManager) so the
page works without other infrastructure, and bind `dashboard.host` to the hotspot address.

## 10. Known limitations

- Speech recognition in a helmet with fans is unproven; the XVF3800's processing should help but S28/S40 must measure word error rate with fans at 60 %.
- Energy estimation drifts (no battery telemetry): start full, or set the state of charge manually.
- The 3B model will sometimes be wrong; that is why it cannot act.
- Fall detection is a crude free-fall heuristic that only prompts a check-in.
- Nothing has run on the real hardware yet; all results so far are from the simulator.
