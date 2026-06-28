# ROX — Installation Guide

Tested on: Windows 11 + WSL2 (Ubuntu), NVIDIA RTX 8GB, Python 3.11, CUDA 12.x

ROX runs inside WSL2 on Windows. Setup takes about 30-60 minutes, mostly downloads.

## Two virtual environments

ROX uses two separate Python virtual environments:

- **tts-env** — main pipeline (`rox_voice.py`, `clap_server.py`): Kokoro, faster-whisper, Ollama, sounddevice
- **melo-env** — Korean TTS server (`melo_server.py`): MeloTTS, which needs older dependencies

They must stay separate because MeloTTS depends on older libraries that conflict with the main pipeline. They communicate over a local socket.

## Step 1 — System dependencies

    sudo apt update
    sudo apt install -y ffmpeg portaudio19-dev python3.11 python3.11-venv python3-pip pulseaudio

## Step 2 — Install Ollama and the model

    curl -fsSL https://ollama.com/install.sh | sh
    ollama pull qwen3:8b
    ollama list

## Step 3 — Copy ROX files

Place all ROX files in your WSL home folder (`~`), then make the scripts executable:

    chmod +x ~/start_rox.sh ~/stop_rox.sh

## Step 4 — Set up tts-env (main pipeline)

    python3.11 -m venv ~/tts-env
    source ~/tts-env/bin/activate
    pip install torch==2.11.0+cu128 torchaudio==2.11.0+cu128 --index-url https://download.pytorch.org/whl/cu128
    pip install faster-whisper==1.2.1 kokoro==0.9.4 ollama==0.6.2 PyAudio==0.2.14
    pip install sounddevice soundfile scipy numpy pydub yfinance requests ddgs==9.14.4
    deactivate

## Step 5 — Set up melo-env (Korean TTS server)

    python3.11 -m venv ~/melo-env
    source ~/melo-env/bin/activate
    pip install torch torchaudio
    pip install transformers==4.27.4
    pip install git+https://github.com/myshell-ai/MeloTTS.git
    pip install soundfile pydub fastapi uvicorn
    python -m unidic download
    python -c "import nltk; nltk.download('averaged_perceptron_tagger_eng')"
    deactivate

## Step 6 — Launch

    bash ~/start_rox.sh

Starts in order: clap_server (port 9999), melo_server (port 9998), rox_voice.

- **Wake:** clap twice, then say the wake word
- **Sleep (free VRAM):** say the sleep command
- **Wake from sleep:** clap twice
- **Shut down fully:** `bash ~/stop_rox.sh`

## Windows one-click launch (optional)

Create desktop `.bat` files (from inside a WSL/Ubuntu terminal, pointing at your Windows desktop) so you can start/stop by double-clicking. A start `.bat` runs `wsl bash ~/start_rox.sh`; a stop `.bat` runs `wsl bash ~/stop_rox.sh`.

## Troubleshooting

- **PyAudio fails:** `sudo apt install portaudio19-dev`, then `pip install PyAudio`
- **No sound / mic:** ensure `pulseaudio` is installed and your mic is shared with WSL2
- **CUDA not detected:** update the Windows NVIDIA driver; do NOT install CUDA inside WSL2
- **MeloTTS errors:** confirm you launched it from `melo-env`, not `tts-env`
- **Model not found:** `ollama pull qwen3:8b`
- **Web search errors:** confirm `ddgs` is installed in `tts-env` (`pip show ddgs`)

## Regenerating wake responses (optional)

With `melo_server` running:

    source ~/melo-env/bin/activate
    python ~/bake_wake_pool.py
