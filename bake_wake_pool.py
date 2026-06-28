import socket, os, shutil, time
HOME = os.path.expanduser("~")

def melo_synth(text, timeout=30):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    s.connect(('127.0.0.1', 9998))
    s.sendall(text.encode('utf-8'))
    resp = b""
    while True:
        chunk = s.recv(4096)
        if not chunk: break
        resp += chunk
    s.close()
    return resp.decode('utf-8').strip()

pool = {
    "wake_01": "네, 보스.",
    "wake_02": "부르셨습니까 보스.",
    "wake_03": "예, 듣고 있습니다.",
    "wake_04": "여기 있습니다 보스.",
    "wake_05": "말씀하세요.",
    "wake_06": "대기 중이었습니다 보스.",
    "wake_07": "기다리고 있었습니다.",
    "wake_08": "또 부르셨네요 보스.",
    "wake_10": "록스, 온라인입니다.",
    "wake_11": "무엇을 도와드릴까요 보스.",
    "wake_13": "역시 절 찾으실 줄 알았습니다.",
    "wake_14": "예, 보스. 분부만 내리시죠.",
    "wake_15": "호출 확인. 듣고 있습니다 보스.",
    # === 추가 장난기 5개 ===
    "wake_16": "이번엔 또 무슨 일입니까 보스.",
    "wake_17": "안 그래도 심심하던 참이었습니다.",
    "wake_18": "제가 보고 싶으셨군요 보스.",
    "wake_19": "네네, 듣고 있으니 말씀하세요.",
    "wake_20": "보스 없으면 제가 다 심심하죠.",
}

made = []
for name, text in pool.items():
    t0 = time.time()
    out = melo_synth(text)
    dt = time.time() - t0
    if out and out != "ERROR" and os.path.exists(out):
        dst = os.path.join(HOME, f"{name}.wav")
        shutil.copy(out, dst)
        made.append((name, text, dst))
        print(f"[{name}] '{text}'  ({dt:.2f}s)")
    else:
        print(f"[{name}] 실패: {out}")

print(f"\n=== 총 {len(made)}개 생성 ===")
print("\n=== 한방에 다 들어보기 ===")
cmds = " ; ".join([f"echo '[{n}] {t}' ; ffplay -nodisp -autoexit -loglevel quiet {d}" for n, t, d in made])
print(cmds)
