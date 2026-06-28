# ROX — Features & Usage Guide

A closer look at what ROX does and how to drive it by voice.

---

## Waking ROX

ROX stays idle until you call it. To get its attention:

1. **Clap twice.**
2. **Say the wake word.**

When it hears you, it plays a short spoken acknowledgement (randomly chosen from a pool of pre-rendered clips, so it feels less robotic) and starts listening for your request.

---

## Talking to ROX

Just speak naturally after waking it. ROX will:

1. Transcribe your speech locally (faster-whisper).
2. Generate a reply with a local LLM (qwen3:8b via Ollama).
3. Speak the reply back to you (MeloTTS for Korean, Kokoro for other languages).

Replies are kept short and conversational by default. The assistant automatically uses a more careful reasoning mode for questions that need it, and a quicker mode for casual chat.

---

## Voice Commands

ROX recognizes a defined set of built-in capabilities:

| Command type | What it does |
|--------------|--------------|
| **Sleep** | Unloads the LLM from the GPU, freeing ~5.6GB VRAM. ROX goes quiet until you clap to wake it. |
| **Text mode** | Switches interaction style (useful when you'd rather not have spoken output). |
| **Language mode** | Switches the conversation/voice language. |
| **Web search** | Looks something up online and answers from the result. |
| **Stock price** | Fetches a current stock quote. |

If you ask for something outside this set (e.g. "movie mode"), ROX will tell you it doesn't have that capability rather than pretending it does.

---

## Sleep & Wake (VRAM management)

Because ROX is built for 8GB GPUs, memory matters.

- Saying the **sleep** command unloads the language model and returns about **5.6GB** of VRAM to your system — handy when you want to game or run other GPU work without shutting ROX down completely.
- ROX then waits behind a "clap gate": it won't respond to ambient noise. **Two claps** bring it back.

To shut ROX down entirely (and stop all background servers), run the stop script or double-click the desktop stop file.

---

## Clean Speech Output

ROX post-processes the LLM's text before speaking so it sounds natural:

- Markdown, emoji, and stray non-language characters are stripped out.
- Numbers and units are normalized (so figures and amounts are read correctly).
- Symbols like ×, ÷, =, +, % are spoken as words.

The text printed in your terminal is the **raw** model output (so you may see emoji there), but the audio you hear is the cleaned version.

---

## Customizing the Persona

Open `rox_config.py` to reshape the assistant. Without touching the main pipeline you can change:

- **Name & identity** — who the assistant is and what it calls you
- **Tone** — the default `SYSTEM_PROMPT` and a more serious `SYSTEM_PROMPT_FOCUS`
- **Output rules** — formatting, number formatting, language handling
- **Other languages** — the per-language persona settings

This is the file to edit if you want to turn ROX from a personal assistant into, say, a shop kiosk or a study partner.

---

## Tips

- **Sleep command beats "off" commands** for reliability — it's the most robustly recognized way to pause ROX.
- Run ROX in a reasonably quiet room for best transcription accuracy; voice-activity detection is tuned to ignore low-level noise but works best without loud background audio.
- The first reply after launch may be slightly slower while models warm up; subsequent replies are faster.
