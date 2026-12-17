"""Speech in/out. Every heavy dependency is optional; without them a text console is used.

Pipeline on the Jetson (all local):
  ReSpeaker XVF3800 (AUD-001, USB, hardware AEC/beamforming, 16 kHz)
    -> openWakeWord ("hey jarvis" pre-trained model)          ~ CPU, few % of one core
    -> faster-whisper small.en, int8/float16 on CUDA          ~ 0.5-1.5 s per utterance (estimate; measure in S40)
    -> intents.parse / Brain.ask
    -> Piper TTS (en_GB voice) -> ALSA -> MAX98357A (AUD-002) -> helmet speakers (AUD-003)
"""
from __future__ import annotations

import os
import queue
import shutil
import subprocess
import sys
import threading


class ConsoleVoice:
    """Typed input / printed output. Used by --text and when audio libraries are missing."""

    def __init__(self, prompt: str = "you> "):
        self.prompt = prompt
        self.q: queue.Queue[str] = queue.Queue()
        self._th = None

    def start(self):
        def run():
            for line in sys.stdin:
                self.q.put(line.rstrip("\n"))
            self.q.put("__eof__")
        self._th = threading.Thread(target=run, daemon=True)
        self._th.start()
        return self

    def listen(self, timeout: float = 0.05) -> str | None:
        try:
            return self.q.get(timeout=timeout)
        except queue.Empty:
            return None

    def say(self, text: str, urgent: bool = False) -> None:
        print(("!! " if urgent else "jarvis> ") + text, flush=True)


class LocalVoice(ConsoleVoice):
    """Wake word + Whisper STT + Piper TTS. Falls back to console pieces it cannot load."""

    def __init__(self, cfg: dict):
        super().__init__()
        s, a = cfg["speech"], cfg["assistant"]
        self.volume = float(a.get("max_in_helmet_volume", 0.6))
        self.piper = shutil.which(s["tts_bin"])
        self.voice = os.path.expanduser(s["tts_voice"])
        self._stt = None
        try:
            import numpy as np  # noqa: F401
            import sounddevice  # type: ignore  # noqa: F401
            from faster_whisper import WhisperModel  # type: ignore
            from openwakeword.model import Model  # type: ignore
            self._stt = WhisperModel(s["stt_model"], device=s["stt_device"],
                                     compute_type="float16" if s["stt_device"] == "cuda" else "int8")
            self._ww = Model(wakeword_models=[a["wake_word"]])
            self.wake_word = a["wake_word"]
        except Exception as e:  # missing libs/models: keep the console
            print(f"[voice] speech input unavailable ({e.__class__.__name__}); using typed input", file=sys.stderr)

    def start(self):
        if self._stt is None:
            return super().start()
        threading.Thread(target=self._mic_loop, daemon=True).start()
        return self

    def _mic_loop(self):
        import numpy as np
        import sounddevice as sd  # type: ignore
        sr, block = 16000, 1280                     # 80 ms frames, as openWakeWord expects
        with sd.InputStream(samplerate=sr, channels=1, dtype="int16", blocksize=block) as stream:
            while True:
                frame, _ = stream.read(block)
                score = self._ww.predict(frame[:, 0]).get(self.wake_word, 0)
                if score < 0.5:
                    continue
                self._ww.reset()
                self.say_chime()
                audio, silent = [], 0
                for _ in range(int(8 * sr / block)):        # max 8 s utterance
                    f, _ = stream.read(block)
                    audio.append(f[:, 0])
                    silent = silent + 1 if np.abs(f).mean() < 300 else 0
                    if silent > 10 and len(audio) > 10:       # ~0.8 s of silence ends it
                        break
                pcm = np.concatenate(audio).astype(np.float32) / 32768
                segs, _ = self._stt.transcribe(pcm, language="en", beam_size=1, vad_filter=True)
                text = " ".join(s.text for s in segs).strip()
                if text:
                    self.q.put(text)

    def say_chime(self):
        pass  # short tone through the same output; optional

    def say(self, text: str, urgent: bool = False) -> None:
        super().say(text, urgent)
        if not self.piper:
            return
        try:
            p = subprocess.run([self.piper, "--model", self.voice, "--output_raw"], input=text.encode(),
                               capture_output=True, timeout=20)
            if p.returncode == 0:
                import numpy as np
                import sounddevice as sd  # type: ignore
                pcm = np.frombuffer(p.stdout, dtype=np.int16).astype(np.float32) / 32768 * self.volume
                sd.play(pcm, 22050, blocking=False)
        except Exception:
            pass
