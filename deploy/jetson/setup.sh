#!/usr/bin/env bash
# One-time Jetson setup for the suit (manual step S39). Run on the Jetson Orin Nano Super with
# JetPack 6.x, from the repository root:   bash deploy/jetson/setup.sh
# Idempotent: safe to run again after a `git pull`.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
VENV="$HOME/suit-venv"

echo "== system packages"
sudo apt-get update
sudo apt-get install -y python3-venv python3-dev portaudio19-dev libsdl2-dev libsdl2-ttf-dev \
  fonts-dejavu-core v4l-utils alsa-utils curl

echo "== serial access + stable hub name"
sudo usermod -aG dialout,audio,video "$USER"
sudo install -m 0644 "$REPO/deploy/jetson/99-suit-hub.rules" /etc/udev/rules.d/99-suit-hub.rules
sudo udevadm control --reload-rules && sudo udevadm trigger

echo "== python environment"
python3 -m venv --system-site-packages "$VENV"
"$VENV/bin/pip" install --upgrade pip
# PyTorch for Jetson must come from NVIDIA's JetPack wheels, not PyPI. Install it into the venv
# first following NVIDIA's "Installing PyTorch for Jetson Platform" guide for your JetPack version;
# ultralytics then uses it. Everything else installs from PyPI:
"$VENV/bin/pip" install -e "$REPO/jarvis[jetson,dev]"

echo "== local language model (Ollama)"
if ! command -v ollama >/dev/null; then curl -fsSL https://ollama.com/install.sh | sh; fi
ollama pull llama3.2:3b

echo "== text-to-speech voice (Piper)"
VOICES="$HOME/piper-voices"; mkdir -p "$VOICES"
BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium"
for f in en_GB-alan-medium.onnx en_GB-alan-medium.onnx.json; do
  [ -s "$VOICES/$f" ] || curl -fL -o "$VOICES/$f" "$BASE/$f"
done
echo "   set speech.tts_voice in jarvis/config.yaml to $VOICES/en_GB-alan-medium.onnx"

echo "== object detection model -> TensorRT (takes several minutes)"
cd "$REPO/jarvis"
if [ ! -f yolov8n.engine ]; then
  "$VENV/bin/yolo" export model=yolov8n.pt format=engine half=True || echo "   export failed: check PyTorch/TensorRT install; JARVIS runs without vision"
fi

echo "== max performance power mode (check thermals in S38 before keeping this)"
sudo nvpmodel -q || true

echo "== service"
sed -e "s#%SUIT_USER%#$USER#g" -e "s#%SUIT_HOME%#$HOME#g" "$REPO/deploy/jetson/jarvis.service" | sudo tee /etc/systemd/system/jarvis.service >/dev/null
sudo systemctl daemon-reload
echo
echo "Done. Next:"
echo "  1. reboot (group changes), plug in the hub, check: ls -l /dev/suit-hub"
echo "  2. python -m jarvis.selftest           (from $REPO/jarvis, with $VENV activated)"
echo "  3. sudo systemctl enable --now jarvis   (start at boot)"
