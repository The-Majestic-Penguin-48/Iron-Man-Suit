"""Question answering. Read-only by design: the model gets a text snapshot of suit state and
can only return text. It has no tools and no way to send commands; actions are handled by
intents.py + SafetySupervisor.

Backends:
  ollama    - local model on the Jetson (default; works offline). HTTP API at :11434.
  anthropic - optional cloud model when online (pip install 'suit-jarvis[cloud]', and
              `ant auth login` or ANTHROPIC_API_KEY). Never required for any suit function.
  echo      - no model; answers a few things from the snapshot. Used in tests / sim.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

SYSTEM = (
    "You are {name}, the voice assistant inside a wearable costume suit built by its wearer. "
    "Answer in one or two short spoken sentences; address the wearer as '{title}'. "
    "You can only talk. You cannot move, switch, open or close anything; if asked to, say which "
    "voice command does it (for example 'open faceplate', 'lights to 50 percent'). "
    "The suit has no weapons; palm 'repulsors' are lights only. Never encourage unsafe actions. "
    "If the snapshot shows an alert, mention it first. Current suit snapshot:\n{snapshot}"
)


class EchoBackend:
    name = "echo"

    def ask(self, question: str, system: str) -> str:
        return "I can't reach a language model right now, but all suit systems still answer direct commands."


class OllamaBackend:
    name = "ollama"

    def __init__(self, url: str, model: str, timeout_s: float = 20):
        self.url, self.model, self.timeout = url.rstrip("/"), model, timeout_s

    def ask(self, question: str, system: str) -> str:
        body = json.dumps({"model": self.model, "stream": False, "keep_alive": "30m",
                           "options": {"num_predict": 120, "temperature": 0.4},
                           "messages": [{"role": "system", "content": system},
                                        {"role": "user", "content": question}]}).encode()
        req = urllib.request.Request(self.url + "/api/chat", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read())["message"]["content"].strip()


class AnthropicBackend:
    """Cloud fallback. Uses the official SDK; refusal fallbacks are enabled server-side."""
    name = "anthropic"

    def __init__(self, model: str = "claude-opus-5-5", timeout_s: float = 20):
        import anthropic  # type: ignore
        self.client = anthropic.Anthropic(timeout=timeout_s)
        self.model = model

    def ask(self, question: str, system: str) -> str:
        resp = self.client.beta.messages.create(
            model=self.model,
            max_tokens=300,
            system=system,
            messages=[{"role": "user", "content": question}],
            output_config={"effort": "low"},      # short spoken answers; latency matters
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        if resp.stop_reason == "refusal":
            return "I can't help with that one."
        return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()


class Brain:
    def __init__(self, cfg: dict):
        a, l = cfg["assistant"], cfg["llm"]
        self.name, self.title = a["name"], a["address_user_as"]
        self.backends = []
        if l["backend"] == "anthropic":
            try:
                self.backends.append(AnthropicBackend(l["anthropic_model"], l["timeout_s"]))
            except Exception:
                pass
        if l["backend"] in ("ollama", "anthropic"):
            self.backends.append(OllamaBackend(l["ollama_url"], l["ollama_model"], l["timeout_s"]))
        self.backends.append(EchoBackend())

    def ask(self, question: str, snapshot: str) -> str:
        system = SYSTEM.format(name=self.name, title=self.title, snapshot=snapshot)
        for b in self.backends:
            try:
                ans = b.ask(question, system)
                if ans:
                    return ans
            except (urllib.error.URLError, OSError, KeyError, ValueError, TimeoutError):
                continue
            except Exception:  # SDK errors etc. - fall through to the next backend
                continue
        return EchoBackend().ask(question, system)
