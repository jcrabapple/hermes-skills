# Python Package Wheel Availability on Fedora (Python 3.14+)

Fedora ships the latest Python version — e.g., Fedora 42 ships Python 3.14.x. Many packages don't have pre-built wheels for the brand-new Python at Fedora's release date, forcing compilation from source. This often fails due to missing build dependencies or incompatible C extension code.

This reference captures known wheel status for packages commonly used in AI/audio/GUI projects on Fedora.

## Wheel Availability Matrix

Updated based on testing against **Python 3.14.4** on Fedora 42 / Aurora.

### ✅ Available (pre-built wheels exist)

| Package | Notes |
|---------|-------|
| `faster-whisper` | Via `ctranslate2` which publishes 3.14 wheels. Safest STT choice for new Python. |
| `piper-tts` | Via `onnxruntime` which publishes 3.14 wheels. Safest TTS choice. |
| `sounddevice` | CFFI wrapper; C library `portaudio` needed at runtime. |
| `soundfile` | Pure Python fallback available if libsndfile is missing. |
| `silero-vad` | Pulls in `torch` which has 3.14 wheels. |
| `customtkinter` | Pure Python. Needs system `tkinter` (not pip-installable). |
| `pystray` | Pure Python. Needs host display (X11/Wayland). |
| `httpx` | Pure Python. Zero issues. |
| `tomli-w` | Pure Python. Zero issues. |
| `numpy` | Pre-built wheels for all platforms. |
| `onnxruntime` | Published 3.14 wheels at release. |
| `ctranslate2` | Published 3.14 wheels. |
| `PyTorch` (`torch`) | Published 3.14 wheels. |

### ❌ Not Available (no wheel, compilation fails or package broken)

| Package | Why it fails | Workaround |
|---------|-------------|------------|
| `playsound` | Pure Python package but its GObject/GSound backend is broken on 3.14. | Use `sounddevice` directly for audio playback. |
| `whisper-cpp-python` | C++ compilation; no pre-built wheel for 3.14; compilation usually fails with GCC errors. | Use `faster-whisper` instead. |
| `kokoro` | Pulls in `spacy` → `thinc` → `blis`. `blis` C compilation fails with `-march=knl` flags on modern GCC. | Use `piper-tts` instead, or install `kokoro` in an older Python via Conda. |
| `evdev` (system) | Needs compilation via setuptools. Requires: `kernel-headers` + `gcc` + `python3-devel`. | Install system deps first. After building once, the wheel is cached locally. |

### ⚠️ Compiles-from-Source (needs system build deps)

These packages work but require compilation. They will fail with cryptic errors if build deps are missing.

| Package | Build deps needed | Error if missing |
|---------|------------------|-----------------|
| `evdev` (via `pynput`) | `gcc`, `kernel-headers`, `python3-devel` | "linux/input.h" → missing `kernel-headers`; "gcc: command not found" → missing `gcc`; "Python.h: No such file" → missing `python3-devel` |
| `pynput` | Pulls in `evdev` on Linux, so same deps | Same as evdev |
| `cryptography` | `gcc`, `python3-devel`, `openssl-devel` | Various C compilation errors |

## Rule of Thumb

**Prefer packages that use these runtimes** — they publish the widest wheel coverage:

- **ONNX Runtime** (`onnxruntime`) — wheels for every Python version within weeks
- **CTranslate2** (`ctranslate2`) — wheels for every Python version
- **PyTorch** (`torch`) — wheels for every Python version

**Avoid packages that compile native code via setuptools** unless you verify wheels exist first:

- `blis`, `whisper-cpp-python`, `pycld2`, `pyicu`

## Full Fedora Toolbox Dep Install

When building Python projects with audio + GUI + input on Fedora:

```bash
sudo dnf install python3-tkinter kernel-headers gcc python3-devel portaudio openssl-devel
```

This covers 95% of compilation failures.
