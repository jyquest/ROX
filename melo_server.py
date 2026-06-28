# MeloTTS 한국어 TTS 서버 (melo-env에서 실행)
# rox_voice.py가 소켓으로 텍스트 보내면 wav 경로 반환
from melo.api import TTS
import socket, subprocess, tempfile, os, time

print("MeloTTS 로딩 중...", flush=True)
device = 'cuda'
model = TTS(language='KR', device=device)
SID = model.hps.data.spk2id['KR']

# 확정된 변조 설정 (melofin7_mix1)
SIL = "silenceremove=stop_periods=-1:stop_duration=0.4:stop_threshold=-40dB"
AF = f"asetrate=44100*0.92,aresample=44100,atempo=1.22,treble=g=3,highpass=f=90,lowpass=f=9000,{SIL},acompressor"

# 워밍업
model.tts_to_file("시스템 준비 완료", SID, '/tmp/melo_warmup.wav', speed=1.25)
print("MELO_READY", flush=True)

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(('127.0.0.1', 9998))
server.listen(5)

while True:
    conn, _ = server.accept()
    try:
        data = conn.recv(8192).decode('utf-8').strip()
        if not data:
            conn.close(); continue
        raw = tempfile.NamedTemporaryFile(delete=False, suffix='.wav').name
        out = raw + '_fx.wav'
        model.tts_to_file(data, SID, raw, speed=1.25)
        subprocess.run(['ffmpeg', '-i', raw, '-af', AF, out, '-y', '-loglevel', 'quiet'])
        if os.path.exists(raw): os.unlink(raw)
        conn.sendall(out.encode('utf-8'))
    except Exception as e:
        print("MELO_ERR:", e, flush=True)
        try: conn.sendall(b"ERROR")
        except: pass
    finally:
        conn.close()
