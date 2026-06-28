import pyaudio
import numpy as np
import time
import socket

SAMPLERATE = 16000
CHUNK = int(SAMPLERATE * 0.05)
RMS_THRESHOLD = 0.4
DEBOUNCE = 0.22
MIN_GAP = 0.25
MAX_GAP = 0.8

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(('127.0.0.1', 9999))
server.listen(5)
server.settimeout(0.001)
clients = []

def open_stream():
    p = pyaudio.PyAudio()
    s = p.open(format=pyaudio.paFloat32, channels=1, rate=SAMPLERATE, input=True, frames_per_buffer=CHUNK)
    return p, s

p, stream = open_stream()
print("CLAP_SERVER_READY", flush=True)

last_peak = 0
first_clap = 0

while True:
    try:
        conn, _ = server.accept()
        conn.setblocking(False)
        clients.append(conn)
        print("[클라이언트 연결됨]", flush=True)
    except (socket.timeout, BlockingIOError):
        pass
    except Exception:
        pass
    try:
        data = stream.read(CHUNK, exception_on_overflow=False)
        audio = np.frombuffer(data, dtype=np.float32)
        rms = float(np.sqrt(np.mean(audio**2)))
        now = time.time()
        if rms > RMS_THRESHOLD:
            if last_peak and now - last_peak < DEBOUNCE:
                last_peak = now
                continue
            last_peak = now
            if first_clap == 0:
                first_clap = now
                pass
            else:
                gap = now - first_clap
                pass
                if MIN_GAP < gap < MAX_GAP:
                    print("CLAP", flush=True)
                    for c in clients[:]:
                        try:
                            c.sendall(b"CLAP\n")
                        except Exception:
                            try: clients.remove(c)
                            except ValueError: pass
                    first_clap = 0
                    fu = time.time() + 0.6
                    while time.time() < fu:
                        try: stream.read(CHUNK, exception_on_overflow=False)
                        except Exception: break
                    last_peak = time.time()
                else:
                    first_clap = now
                    pass
        else:
            if first_clap and now - first_clap > MAX_GAP:
                first_clap = 0
                pass
    except Exception as e:
        print(f"STREAM_ERR:{e}", flush=True)
        try:
            stream.close(); p.terminate()
        except Exception: pass
        time.sleep(0.5)
        try:
            p, stream = open_stream()
            print("STREAM_RECOVERED", flush=True)
        except Exception as e2:
            print(f"RECOVERY_FAIL:{e2}", flush=True)
            time.sleep(1)
