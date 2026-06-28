# ROX — Local AI Voice Assistant

A privacy-first AI voice assistant that runs on a single consumer GPU. The full voice pipeline — speech-to-text, LLM, and text-to-speech — runs locally on your own hardware. No cloud LLM, no API keys, no subscriptions, no per-use fees.

## What is ROX?

Clap twice to wake it, speak naturally, and get intelligent spoken replies — all generated locally on your own hardware. Your speech is transcribed and your replies are generated on your machine, so your audio never leaves your computer and there are no usage fees.

Built and tuned for an 8GB VRAM GPU, with the whole speech-to-LLM-to-speech pipeline optimized to fit tight memory limits.

> **Note on the optional lookups:** the built-in stock-price and web-search features query public internet services (Yahoo Finance and DuckDuckGo) using only your text query. They need no account or API key, but they do make outbound requests. If you want a 100% air-gapped setup, you can remove these two helpers — the core voice assistant works fully offline without them.

## Features

- Clap-to-wake (two claps + wake word, no cloud hotword service)
- Speech-to-Text via faster-whisper (CPU model for wake, GPU model for conversation)
- Local LLM: qwen3:8b through Ollama, with auto casual/focused mode switching
- Korean TTS via MeloTTS (dedicated socket server) with pre-rendered wake responses
- Multilingual TTS via Kokoro (lazy-loaded)
- Sleep mode: a voice command unloads the LLM from VRAM (~5.6GB freed); wake with two claps
- Text mode / Language mode switching by voice
- Built-in web search and stock price lookup (optional, internet-based — see note above)
- Configurable persona — change name, personality, and language in one config file
- Clean voice output: number/unit normalization and emoji/symbol filtering
- One-click desktop launch on Windows

## Requirements

- NVIDIA RTX GPU, 8GB VRAM or more
- Windows 11 + WSL2 (Ubuntu)
- Python 3.11
- Ollama (latest)
- CUDA 12.x (via Windows driver)

See INSTALL.md for full setup, USAGE.md for how to use it.

## License

MIT — free to use, modify, and redistribute. See LICENSE.txt.

Core dependencies (Ollama/qwen3, faster-whisper, MeloTTS, Kokoro) each carry their own licenses; you're responsible for complying with those when redistributing.

## Contributing

Issues and pull requests are welcome. If ROX helped you, a ⭐ star is appreciated — it helps others find the project.
