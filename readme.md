<div align="center">

# 🎙️ Libra-TTS Multi-Emotion Studio

**A local Gradio web interface for [`Ekam/Libra-TTS`](https://huggingface.co/Ekam/Libra-TTS) with inline emotion switching, multi-speaker dialogue scripting, pause control, and custom drive storage.**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%20|%203.11%20|%203.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Gradio UI](https://img.shields.io/badge/UI-Gradio-F97316?logo=gradio&logoColor=white)](https://www.gradio.app/)
[![Model](https://img.shields.io/badge/%F0%9F%A4%97%20Model-Ekam%2FLibra--TTS-FFD21E)](https://huggingface.co/Ekam/Libra-TTS)
[![Backends](https://img.shields.io/badge/Backend-CUDA%20|%20MLX%20|%20ONNX-76B900)](https://github.com/ekambrar100/Libra-TTS)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

</div>

---

## ✨ Features

- 🎭 **Mid-Script Emotion & Style Switching:** Change delivery line-by-line using clean inline tags like `[excited]`, `[whispering pace=slow]`, `[dramatic]`, and `[normal]`.
- 🗣️ **Multi-Character Dialogue Scripting:** Assign different voices (`nina`, `sofia`, `aliya`, `maya`, `omar`, `jon`, `bob`, `sam`) to spoken character lines while keeping narration on your primary storyteller voice.
- ⏱️ **Precision Beats & Silence Trimming:** Insert exact pauses (`[pause=0.45]`) and automatically trim trailing clip silence with smooth cross-fades before stitching into a single **24 kHz WAV** track.
- 🌍 **16 Languages Supported:** Works out-of-the-box with English, Hindi, Punjabi, Bengali, Urdu, Japanese, Chinese, Korean, German, French, Spanish, Italian, Portuguese, Russian, Arabic, and Indonesian.
- 💾 **Custom Drive & Folder Control:** Choose any drive letter or directory for both **AI model weights** (`model_dir.txt` / `LIBRA_MODEL_DIR`) and **exported audio files**, or keep everything inside the local project folder.
- 📋 **Live Execution Preview:** Inspect how every line, speaker, style, pace, and pause will be parsed before running synthesis.

---

## 🖥️ Hardware & Backend Support

Powered by [`Ekam/Libra-TTS`](https://huggingface.co/Ekam/Libra-TTS) (0.3B parameters):

| Platform | Backend | Peak Memory | Typical Speed |
| :--- | :--- | :--- | :--- |
| **Windows / Linux (NVIDIA GPU)** | PyTorch CUDA | ~2.4 – 3.6 GB VRAM | 8.7x – 72x real-time |
| **macOS (Apple Silicon)** | MLX | ~2.0 – 4.0 GB Unified | 7.7x – 44x real-time |
| **Any CPU (Windows / Linux / Mac)** | ONNX Runtime | ~2 GB RAM | ~2.4x real-time |

---

## 🚀 Quick Start (Windows One-Click Install)

1. **Prerequisites:** Make sure **Python 3.10 – 3.12** is installed from [python.org](https://www.python.org/downloads/) with **"Add python.exe to PATH"** checked.
2. **Download or Clone this Repository:**
   ```bash
   git clone [https://github.com/Eldiablozzz/libra-tts-studio.git](https://github.com/Eldiablozzz/libra-tts-studio.git)
   cd libra-tts-studio
   ```
   *(Or click **Code $\rightarrow$ Download ZIP** on GitHub and extract the folder.)*
3. **Run the Installer:**
   Double-click **`install_windows.bat`**. It will automatically:
   - Create an isolated virtual environment (`.\venv`).
   - Ask you to choose **NVIDIA GPU (CUDA)** or **CPU Only (ONNX)**.
   - Install `libra-tts`, Gradio, and audio processing libraries.
   - Ask which drive or folder you want to store AI model weights in (or press **Enter** to use the default `.\models` folder).
4. **Launch Anytime:**
   Double-click **`run_windows.bat`**. Your browser will open automatically at `http://127.0.0.1:7860/`.

---

## 🛠️ Manual Installation (macOS / Linux / Custom Setup)

### 1. Clone & Create Virtual Environment
```bash
git clone [https://github.com/Eldiablozzz/libra-tts-studio.git](https://github.com/Eldiablozzz/libra-tts-studio.git)
cd libra-tts-studio

# macOS / Linux
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 2. Install `libra-tts` for Your Hardware
Pick **one** of the following commands based on your system:

* **NVIDIA GPU (Windows / Linux — Recommended):**
  ```bash
  pip install "libra-tts[cuda,ja] @ [https://github.com/ekambrar100/Libra-TTS/archive/refs/heads/main.zip](https://github.com/ekambrar100/Libra-TTS/archive/refs/heads/main.zip)"
  ```
* **Apple Silicon Mac (M1 / M2 / M3 / M4 / M5 — MLX):**
  ```bash
  pip install "libra-tts[ja] @ [https://github.com/ekambrar100/Libra-TTS/archive/refs/heads/main.zip](https://github.com/ekambrar100/Libra-TTS/archive/refs/heads/main.zip)"
  ```
* **CPU-Only (ONNX Runtime):**
  ```bash
  pip install "libra-tts[onnx,ja] @ [https://github.com/ekambrar100/Libra-TTS/archive/refs/heads/main.zip](https://github.com/ekambrar100/Libra-TTS/archive/refs/heads/main.zip)"
  ```
*(Note: Omit `,ja` if you do not need Japanese tokenization dependencies.)*

### 3. Install Web App Dependencies & Run
```bash
pip install -r requirements.txt
python app.py
```

---

## 💾 Changing Model or Audio Storage Paths

- **During Windows Install:** `install_windows.bat` saves your chosen drive or folder into `model_dir.txt`.
- **Inside the Web UI:** Change **Model Cache Directory** or **Audio Save Directory** directly under **Storage Paths** in the right-hand panel (e.g., `C:\LibraTTS_Models` or `D:\AI_Models\Libra-TTS`).
- **Via Environment Variable:** Set `LIBRA_MODEL_DIR` before running `python app.py`.

---

## 📝 Inline Tagging Reference

Write your script in the main text box and place tags on their own lines or before any sentence:

| Tag Syntax | Description | Example |
| :--- | :--- | :--- |
| `[style]` | Switch emotion (`warm`, `cheerful`, `excited`, `sad`, `frightened`, `calm`, `serious`, `wry`, `tender`, `whispering`, `dramatic`, `documentary`) | `[excited]` |
| `[normal]` | Reset style and pace back to neutral | `[normal]` |
| `[voice=name]` | Switch speaker (`nina`, `sofia`, `aliya`, `maya`, `omar`, `jon`, `bob`, `sam`) | `[voice=bob style=serious]` |
| `[pace=speed]` | Adjust speed (`normal`, `slow`, `fast`) — auto-pairs with `calm` if style is `normal` | `[whispering pace=slow]` |
| `[lang=code]` | Override language (`en`, `hi`, `pa`, `bn`, `ur`, `ja`, `zh`, `ko`, `de`, `fr`, `es`, `it`, `pt`, `ru`, `ar`, `id`, `auto`) | `[lang=hi style=warm]` |
| `[pause=sec]` | Insert exact silence in seconds between lines | `[pause=0.5]` |
| `[reset]` | Restore default voice, style, pace, and language from the UI dropdowns | `[reset]` |

### Example Dialogue Script
```text
[voice=nina style=warm]
High up in the branches of Whispering Oak lived a curious little squirrel named Pip.

[pause=0.35]
[voice=sofia style=excited]
"A pocket watch! And look—the hands are spinning backward!"

[pause=0.4]
[voice=bob style=serious pace=slow]
"Hold right there, young Pip! Why has the wind stopped blowing?"

[pause=0.45]
[voice=nina style=normal]
Pip trembled slightly and held out the silver watch.
```

---

## 🙏 Credits & License

- **Base Model & Inference Engine:** [`Ekam/Libra-TTS`](https://huggingface.co/Ekam/Libra-TTS) (`github.com/ekambrar100/Libra-TTS`), licensed under **Apache 2.0**.
- **Web Interface:** Built with [Gradio](https://www.gradio.app/).