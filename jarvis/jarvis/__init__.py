"""JARVIS-inspired assistant for the MK1 suit.

Layers (see docs/JARVIS_ARCHITECTURE.md):
  hub       - link to the CAN hub (real serial or simulated suit)
  state     - latest telemetry, node liveness
  safety    - SafetySupervisor: the only path to actuators; alarms and auto-actions
  intents   - deterministic command grammar (actions only come from here)
  llm       - conversational answers (read-only: the LLM can never actuate)
  voice     - wake word, speech-to-text, text-to-speech (optional deps)
  vision    - object detection (optional deps)
  hud       - what to draw on the glasses
  assistant - orchestrator
"""
__version__ = "0.1.0"
