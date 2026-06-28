#!/bin/bash
# Ollama 최적화 환경변수
export OLLAMA_FLASH_ATTENTION=1
export OLLAMA_KV_CACHE_TYPE=q8_0

# Ollama 재시작
pkill -f "ollama serve" 2>/dev/null
sleep 1
ollama serve > /dev/null 2>&1 &
sleep 3

# MeloTTS 서버 (melo-env, 포트 9998) - 백그라운드
source ~/melo-env/bin/activate
python3 ~/melo_server.py &
MELO_PID=$!
deactivate 2>/dev/null

# melo 서버 준비 대기 (MELO_READY까지 최대 60초)
echo "MeloTTS 서버 로딩 대기 중..."
sleep 15

# 박수 서버 + 메인 (tts-env)
source ~/tts-env/bin/activate
python3 ~/clap_server.py &
sleep 2
python3 ~/rox_voice.py
