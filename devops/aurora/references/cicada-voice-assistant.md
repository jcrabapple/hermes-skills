# Cicada — AI Voice Assistant on Aurora/Fedora

**Project**: `~/src/cicada/`
**Python version tested**: 3.14.4 (Fedora 42 / Aurora)
**Install**: `pip install --user -e ~/src/cicada`

## Architecture

```
cicada (CLI)
  └─ CicadaOrchestrator  ← state machine (IDLE → LISTENING → PROCESSING → SPEAKING)
       ├─ AudioCapture       ← sounddevice + Silero VAD (16kHz, 512-block VAD frames)
       ├─ FasterWhisperSTT   ← faster-whisper (CTranslate2, local, base.en model)
       ├─ LLMClient          ← httpx → Wafer.ai / any OpenAI-compatible API
       ├─ PiperTTS           ← Piper ONNX (local, en_US-lessac-medium voice)
       ├─ AudioPlayback      ← sounddevice output
       ├─ HotkeyListener     ← pynput (toggle + hold modes, Ctrl+Space default)
       ├─ ConfigWindow       ← CustomTkinter settings GUI
       ├─ StatusWindow       ← floating always-on-top popup (🎤→🤔→🔊)
       └─ TrayIcon           ← pystray system tray
```

## Full Install Sequence on Aurora

```bash
# 1. Host: layer tkinter for GUI support
rpm-ostree install python3-tkinter
systemctl reboot

# 2. After reboot, install Python deps
pip install --user -e ~/src/cicada

# 3. Set API key
export WAFER_API_KEY="wf-..."

# 4. Launch
cicada
```

### If using Toolbox for development instead

```bash
toolbox enter
sudo dnf install python3-tkinter kernel-headers gcc python3-devel portaudio
pip install -e ~/src/cicada
cicada
```

**Caveat**: Toolbox can't show tray icons or capture global hotkeys on the host desktop. For full use, run on host with `rpm-ostree install python3-tkinter`.

## Known Bugs & Fixes

### `_on_hotkey_event` missing attribute

The orchestrator `__init__` referenced `self._on_hotkey_event` but the method was never defined. Fix:

```python
# In CicadaOrchestrator.__init__:
self._hotkey.on_activate = lambda evt: self._post_event(evt)
```

This queues hotkey events through the internal `_event_queue` instead of calling a non-existent method.

### Piper TTS config file naming

Piper voice configs on Hugging Face are named `{model_name}.onnx.json` (note the double extension), NOT `{model_name}.json`. The correct download URL:

```
https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json
```

The registry entries in `piper_tts.py` should store the **base URL without any extension**, then the download code appends `.onnx` for the model and `.onnx.json` for the config:

```python
# Registry (no extension):
"en_US-lessac-medium": "https://.../en_US-lessac-medium"

# Download:
model_url = f"{base_url}.onnx"          # → en_US-lessac-medium.onnx
config_url = f"{base_url}.onnx.json"    # → en_US-lessac-medium.onnx.json
```

If the config download fails, Piper requires a proper JSON config with model-specific fields — **don't try to generate a default config**. PiperConfig requires:
- `num_symbols` (int) — model-specific, controls phoneme vocabulary size
- `num_speakers` (int) — usually 1 for single-speaker voices
- `sample_rate` (int) — typically 22050
- `espeak_voice` (str) — e.g. "en-us"
- `phoneme_id_map` (Mapping[str, Sequence[int]]) — large mapping, unique per model
- `phoneme_type` (PhonemeType enum) — typically `PhonemeType.ESPEAK`
- `speaker_id_map` (Mapping[str, int]) — speaker name → ID mapping

You cannot construct a valid PiperConfig without the actual model JSON. Always download the real `.onnx.json` file from Hugging Face.

### Silero VAD v6.x API change

Silero VAD version 6.x (pulled in by `pip install silero-vad>=5.1`) changed its API significantly from v5.x:

| Aspect | v5.x (old) | v6.x (current) |
|--------|-----------|----------------|
| Class name | `VadIterator` | `VADIterator` (all caps) |
| Model loading | Auto-loaded by VadIterator constructor | Separate `load_silero_vad()` call |
| Per-frame call | `.process_chunk(audio_bytes, sample_rate)` → float probability | `.__call__(audio_chunk)` → dict or None |
| Return value | Float 0.0-1.0 (speech probability) | `{'start': timestamp}` on speech onset, `{'end': timestamp}` on speech end, `None` on no transition |
| Tracking | User tracks threshold | Iterator tracks state internally |

**Migration pattern:**

```python
# v5.x (old)
from silero_vad import VadIterator
vad = VadIterator(threshold=0.5)
prob = vad.process_chunk(audio_bytes, 16000)
is_speech = prob > 0.5

# v6.x (new)
from silero_vad import load_silero_vad, VADIterator
model = load_silero_vad()
vad = VADIterator(model, threshold=0.5, sampling_rate=16000)
result = vad(audio_chunk)  # numpy float32 array, not bytes
# result is {'start': ts} / {'end': ts} / None
```

**Key gotcha:** `VADIterator.__call__()` returns a dict **only on state transitions** (silence→speech or speech→silence), not every frame. You must track the current speech state yourself:

```python
speech_active = False

def check_speech(chunk):
    global speech_active
    result = vad(chunk)
    if result is not None:
        if 'start' in result:
            speech_active = True
        elif 'end' in result:
            speech_active = False
    return speech_active
```

Also, the input to `__call__()` must be a numpy float32 array, not bytes. No need to flatten or convert to bytes as in v5.x.

### KDE override-redirect popup at (0,0)

On KDE Plasma, `CTkToplevel` windows with `overrideredirect(True)` ignore pre-map `geometry()` calls and appear at (0,0) instead of the configured position. The fix is to apply geometry AFTER the window is mapped:

```python
def show(self, state):
    ...
    self._reposition()           # attempt pre-map
    self._window.deiconify()
    self._window.update_idletasks()
    self._reposition()           # apply again post-map — this sticks
    self._window.lift()
```

Without this, the status popup appears at the top-left of the screen instead of the configured top-right corner.

### Hidden CTk root window (orphan "tk" popup)

Creating a `CTkToplevel` without first creating a parent `CTk` causes customtkinter to auto-create a hidden root window that is sometimes visible as an empty "tk" window. Fix: initialize the root `CTk` with `withdraw()` before any Toplevel:

```python
# In CicadaOrchestrator.__init__, before StatusWindow():
self._root = ctk.CTk()
self._root.withdraw()
self._root.title("")    # ensures title bar doesn't show "tk"
self._status = StatusWindow()
```

### Tkinter threading (GUI calls from background threads)

All tkinter/customtkinter calls must happen on the main thread. Background threads (STT→LLM→TTS pipeline) calling `label.configure()` or any `_status.show()` crash with:

```
RuntimeError: main thread is not in main loop
```

**Fix:** Route all GUI updates through the event queue and handle them in the main thread's event loop handler:

```python
# In pipeline thread — post status update to queue:
self._post_event(("__status__", "speaking"))

# In main thread event handler:
elif isinstance(event, tuple) and event[0] == "__status__":
    state = event[1]
    msg = event[2] if len(event) > 2 else None
    self._status.show(state, msg)
```

### setuptools build backend

Using `setuptools.backends._legacy:_Backend` as the build backend in `pyproject.toml` fails with:

```
pip._vendor.pyproject_hooks._impl.BackendUnavailable: Cannot import 'setuptools.backends._legacy'
```

The correct backend is `setuptools.build_meta`:

```toml
[build-system]
requires = ["setuptools>=64", "wheel"]
build-backend = "setuptools.build_meta"
```

## Component Dependency Chain

```
cicada
├── faster-whisper → ctranslate2 → (has 3.14 wheels)
├── piper-tts      → onnxruntime → (has 3.14 wheels)
├── silero-vad     → torch       → (has 3.14 wheels)
├── sounddevice    → [portaudio] → system dep (sudo dnf install portaudio)
├── soundfile      → libsndfile  → (pure Python fallback)
├── customtkinter  → [tkinter]   → system dep (rpm-ostree install python3-tkinter)
├── pynput         → evdev       → needs compilation (kernel-headers + gcc + python3-devel)
└── pystray        → [X11]       → needs host display access
```

First-run downloads: Piper voice model (~15 MB) + faster-whisper model (~145 MB) from Hugging Face. Chime WAVs generated locally via numpy.

## Pynput Hotkey Activation Modes

The `HotkeyListener` supports two modes via config:

| Mode | Behavior | Implementation |
|------|----------|----------------|
| `toggle` | Press hotkey to start listening, press again to stop | `GlobalHotKeys` callback; silence timeout auto-stops if speech ends |
| `hold` | Press and hold while speaking, release to stop | Uses `GlobalHotKeys` for press + separate `Listener(on_release=...)` for release detection |

Hold mode release detection: pynput's `GlobalHotKeys` doesn't natively support release callbacks, so a secondary low-level `keyboard.Listener(on_release=...)` is layered on. It matches the hotkey's final key (e.g., `<space>`) by comparing `key.char` or `key.name`.
