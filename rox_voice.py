import rox_config
import random
import subprocess as _sp, time as _t
_sp.run(["pulseaudio", "--kill"], capture_output=True)
_t.sleep(2)
_sp.run(["pulseaudio", "--start"], capture_output=True)
_t.sleep(3)
print("PulseAudio 재시작 완료")
import ollama
import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel
from datetime import datetime
import tempfile
import os
HOME = os.path.expanduser("~")
import socket
import subprocess
import threading
import queue
import soundfile as sf
from get_stock import get_stock_price, STOCK_MAP
import time
import re
from ddgs import DDGS

SEARCH_TRIGGERS = ["검색", "찾아", "알아봐", "알아보"]
_STRIP_PHRASES = [
    "검색해줘", "검색해", "검색",
    "찾아봐줘", "찾아봐", "찾아줘", "찾아보", "찾아",
    "알아봐줘", "알아봐", "알아보",
    "알려주세요", "알려줘", "알려주",
    "어떤지", "어떻게", "어때",
    "한번", "록스", "해줘", "해봐", "줘봐",
]
_STRIP_TOKENS = {"좀", "그", "저기", "저", "어", "그거", "그게", "뭐", "줘", "봐", "야"}

def refine_search_query(text):
    q = text
    for w in _STRIP_PHRASES:
        q = q.replace(w, " ")
    toks = [t for t in q.split() if t not in _STRIP_TOKENS]
    return re.sub(r"\s+", " ", " ".join(toks)).strip()

def web_search(query, n=3):
    if not query:
        return "[검색결과: 검색어를 알아듣지 못했습니다]"
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, region="kr-kr", max_results=n))
        if not results:
            return "[검색결과: 관련 정보를 찾지 못했습니다]"
        parts = []
        for i, r in enumerate(results, 1):
            title = r.get("title", "").strip()
            body = r.get("body", "").strip()[:90]
            parts.append(f"{i}) {title} - {body}")
        return "[검색결과: " + " / ".join(parts) + "]"
    except Exception as e:
        return "[검색결과: 검색 중 오류가 발생했습니다]"


PROPER_NOUNS = {
    "Google": "구글", "Microsoft": "마이크로소프트", "Apple": "애플",
    "Amazon": "아마존", "Meta": "메타", "Tesla": "테슬라",
    "OpenAI": "오픈에이아이", "Anthropic": "앤트로픽",
    "NVIDIA": "엔비디아", "Intel": "인텔", "AMD": "에이엠디",
    "YouTube": "유튜브", "Instagram": "인스타그램", "Twitter": "트위터",
    "Roblox": "로블록스", "Discord": "디스코드", "Slack": "슬랙",
    "ChatGPT": "챗지피티", "Claude": "클로드", "Gemini": "제미나이",
    "Python": "파이썬", "GitHub": "깃허브", "Linux": "리눅스",
    "Windows": "윈도우", "Ubuntu": "우분투", "Docker": "도커",
    "Russia": "러시아", "China": "중국", "Japan": "일본",
    "America": "미국", "Europe": "유럽", "Korea": "한국",
    "Ukraine": "우크라이나", "Taiwan": "대만", "India": "인도",
    "iPhone": "아이폰", "Android": "안드로이드", "Samsung": "삼성",
    "Netflix": "넷플릭스", "Spotify": "스포티파이", "TikTok": "틱톡",
}

print("록스 로딩 중...")
whisper_wake = WhisperModel("tiny", device="cpu", compute_type="int8")
whisper = WhisperModel("medium", device="cuda", compute_type="float16")
# XTTS 제거됨 (한국어는 MeloTTS, 그 외는 Kokoro) — VRAM/시작속도 확보

# ===== 다국어 TTS (Kokoro) =====
current_lang = "ko"  # 현재 대화 언어 상태
kokoro_pipes = {}    # 언어별 파이프라인 캐시 (지연 로딩)
KOKORO_VOICE = {     # 언어코드: (lang_code, voice)
    "en": ("a", "am_adam"),
    "ja": ("j", "jf_alpha"),
    "zh": ("z", "zf_xiaobei"),
    "es": ("e", "ef_dora"),
    "fr": ("f", "ff_siwis"),
    "it": ("i", "if_sara"),
}
LANG_NAME = {"ko":"한국어","en":"영어","ja":"일본어","zh":"중국어","es":"스페인어","fr":"프랑스어","it":"이탈리아어"}

def get_kokoro_pipe(lang):
    if lang not in kokoro_pipes:
        from kokoro import KPipeline
        lc, _ = KOKORO_VOICE[lang]
        kokoro_pipes[lang] = KPipeline(lang_code=lc)
    return kokoro_pipes[lang]



voice_mode = False
tts_playing = False
messages = []
clap_queue = queue.Queue()
audio_queue = queue.Queue()
tts_queue = queue.Queue()

system_prompt = rox_config.SYSTEM_PROMPT
# 진지 모드: 코드/계산/분석 등 /think 발동 시엔 농담 빼고 집중
system_prompt_focus = rox_config.SYSTEM_PROMPT_FOCUS

WAKE_RESPONSES = [
    os.path.join(HOME, "wake_01.wav"), os.path.join(HOME, "wake_02.wav"),
    os.path.join(HOME, "wake_03.wav"), os.path.join(HOME, "wake_04.wav"),
    os.path.join(HOME, "wake_05.wav"), os.path.join(HOME, "wake_06.wav"),
    os.path.join(HOME, "wake_07.wav"), os.path.join(HOME, "wake_08.wav"),
    os.path.join(HOME, "wake_10.wav"), os.path.join(HOME, "wake_11.wav"),
    os.path.join(HOME, "wake_13.wav"), os.path.join(HOME, "wake_14.wav"),
    os.path.join(HOME, "wake_15.wav"), os.path.join(HOME, "wake_16.wav"),
    os.path.join(HOME, "wake_17.wav"), os.path.join(HOME, "wake_18.wav"),
    os.path.join(HOME, "wake_19.wav"), os.path.join(HOME, "wake_20.wav"),
]
_last_wake = [None]  # 직전 재생 기억 (연속 중복 방지)

def pick_wake_response():
    choices = [w for w in WAKE_RESPONSES if w != _last_wake[0]]
    if not choices:
        choices = WAKE_RESPONSES
    pick = random.choice(choices)
    _last_wake[0] = pick
    return pick

HALLUCINATION_PHRASES = [
    "감사합니다", "구독", "좋아요", "시청해주셔서", "자막",
    "thank you", "배달의민족", "[음악]", "[박수]", "다음 영상"
]

# thinking 모드 자동 판단
THINK_KEYWORDS = ["계산", "코드", "코딩", "풀어", "증명", "분석해", "답 알려",
                  "정답", "왜", "어떻게 해야", "방정식", "수학", "로직", "알고리즘",
                  "디버그", "오류", "에러", "깊게", "자세히 분석"]
FORCE_THINK = ["깊게 생각", "자세히 생각", "신중하게"]
FORCE_NO_THINK = ["빨리", "간단히", "짧게"]

def decide_think_mode(text):
    # 수동 명령 최우선
    if any(k in text for k in FORCE_THINK):
        return "/think"
    if any(k in text for k in FORCE_NO_THINK):
        return ""   # qwen3는 /no_think 토큰이 빈응답 유발 → 토큰 안붙임
    # 키워드 자동 판단
    if any(k in text for k in THINK_KEYWORDS):
        return "/think"
    return ""   # 기본: 토큰 없음 (qwen3 기본 경량응답)

def get_system_with_time(focus=False):
    now = datetime.now()
    base = system_prompt_focus if focus else system_prompt
    return base + f" (내부참고-절대언급금지) 현재:{now.strftime('%H시 %M분')} {now.strftime('%Y년 %m월 %d일')}"

def num_to_korean(n):
    n = int(n)
    if n == 0: return '영'
    units = ['','일','이','삼','사','오','육','칠','팔','구']
    levels = ['','십','백','천']
    big = ['','만','억','조']
    result, big_idx = '', 0
    while n > 0:
        chunk = n % 10000
        if chunk != 0:
            chunk_str = ''
            for i, d in enumerate(str(chunk).zfill(4)):
                d = int(d)
                if d != 0:
                    # 십·백·천 자리(i<3)의 1은 생략, 일의자리(i=3)는 살림
                    chunk_str += ('' if d==1 and i<3 else units[d]) + levels[3-i]
            # 만/억/조 단위가 딱 1이면 '일만'->'만'
            if big_idx > 0 and chunk == 1:
                chunk_str = ''
            result = chunk_str + big[big_idx] + result
        n //= 10000
        big_idx += 1
    return result

def num_to_counter(n, unit):
    counter_map = {
        '개':['','한','두','세','네','다섯','여섯','일곱','여덟','아홉','열'],
        '명':['','한','두','세','네','다섯','여섯','일곱','여덟','아홉','열'],
        '번':['','한','두','세','네','다섯','여섯','일곱','여덟','아홉','열'],
        '회':['','한','두','세','네','다섯','여섯','일곱','여덟','아홉','열'],
        '시':['','한','두','세','네','다섯','여섯','일곱','여덟','아홉','열','열한','열두'],
    }
    n = int(n)
    if unit in counter_map and 0 < n < len(counter_map[unit]):
        return counter_map[unit][n] + unit
    return num_to_korean(n) + unit

def normalize_for_tts(text):
    for eng, kor in PROPER_NOUNS.items():
        text = re.sub(rf"\b{re.escape(eng)}\b", kor, text, flags=re.IGNORECASE)
    # 마크다운 제거
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'__(.+?)__', r'\1', text)
    text = re.sub(r'[#\[\](){}<>]', '', text)
    # 이모지/비한글·비영문 잡문자 제거 (TTS 깨짐 방지: ка 같은 키릴, 🍱😊 등)
    text = re.sub(r'[^\uac00-\ud7a3\u0041-\u005a\u0061-\u007a0-9\s.,?!~%×÷=+\-:\'\"]+', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    # 번호 목록 변환 (반드시 먼저) - 줄 시작 + 줄 중간 모두 처리
    num_word = {'1':'첫째','2':'둘째','3':'셋째','4':'넷째','5':'다섯째',
                '6':'여섯째','7':'일곱째','8':'여덟째','9':'아홉째','10':'열번째'}
    # "1." "2." 처럼 숫자+점+공백 패턴을 번호로 변환 (줄 어디서든)
    text = re.sub(r'(?:^|\s)(\d{1,2})\.\s+', lambda m: ' ' + num_word.get(m.group(1), m.group(1)) + ', ', text)
    # 예외 단어
    for eng, kor in {'ROX':'록스','WiFi':'와이파이','IoT':'아이오티'}.items():
        text = re.sub(rf'\b{eng}\b', kor, text, flags=re.IGNORECASE)
    # 영어 약어
    alpha_map = {'A':'에이','B':'비','C':'씨','D':'디','E':'이','F':'에프','G':'지','H':'에이치',
                 'I':'아이','J':'제이','K':'케이','L':'엘','M':'엠','N':'엔','O':'오','P':'피',
                 'Q':'큐','R':'알','S':'에스','T':'티','U':'유','V':'브이','W':'더블유','X':'엑스','Y':'와이','Z':'지'}
    text = re.sub(r'\b[A-Z]{2,5}\b', lambda m: ''.join(alpha_map.get(c,c) for c in m.group()), text)
    # 소수점 숫자
    # 수식 기호 한글화 (계산 답변 TTS 깨짐 방지) - 숫자 처리보다 먼저
    text = re.sub(r'(\d),(\d)', r'\1\2', text)  # 1,026 -> 1026
    # "45천" "30천원" 같은 비표준 표기 정규화 (45천->45000, 3만->30000)
    text = re.sub(r'(\d+)\s*만\s*(\d+)\s*천', lambda m: str(int(m.group(1))*10000 + int(m.group(2))*1000), text)
    text = re.sub(r'(\d+)\s*천', lambda m: str(int(m.group(1))*1000), text)
    text = re.sub(r'(\d+)\s*만(?![\uac00-\ud7a3])', lambda m: str(int(m.group(1))*10000), text)
    for _sym, _kor in [('×',' 곱하기 '),('÷',' 나누기 '),('=',' 은 '),('+',' 더하기 '),('%',' 퍼센트')]:
        text = text.replace(_sym, _kor)
    dec_map = {'0':'영','1':'일','2':'이','3':'삼','4':'사','5':'오','6':'육','7':'칠','8':'팔','9':'구'}
    def convert_decimal(m):
        return num_to_korean(m.group(1)) + '점' + ''.join(dec_map.get(d,d) for d in m.group(2)) + m.group(3)
    text = re.sub(r'(\d+)\.(\d+)(도|퍼센트|킬로|미터)', convert_decimal, text)
    # 단위 변환
    text = re.sub(r'(\d+)(개|명|번|회|시)', lambda m: num_to_counter(m.group(1),m.group(2)), text)
    text = re.sub(r'(\d+)(퍼센트|도|킬로|미터|원|달러|분|초)', lambda m: num_to_korean(m.group(1))+m.group(2), text)
    text = re.sub(r'\d+', lambda m: num_to_korean(m.group()), text)
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) < 6:
        text = text + ' 입니다.'
    return text

def split_sentences(text):
    # 문장부호에서 우선 분리. 60자 강제컷 제거(스트리밍 버퍼 중간을 부수던 버그).
    parts = re.split(r'(?<=[가-힣a-zA-Z\)\]][.!?。！？])\s+', text)
    result = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        # 한 조각이 너무 길면(40자+) 콤마에서 보조 분리 (양쪽 다 충분할때만)
        if len(p) >= 40 and (',' in p or '，' in p):
            sub = re.split(r'(?<=[가-힣a-zA-Z])[,，]\s*', p)
            cur = ""
            for piece in sub:
                piece = piece.strip()
                if not piece:
                    continue
                cand = (cur + ", " + piece) if cur else piece
                if cur and len(cur) >= 18 and len(piece) >= 12:
                    result.append(cur)
                    cur = piece
                else:
                    cur = cand
            if cur:
                result.append(cur)
        else:
            result.append(p)
    # 짧은 조각(6자 미만)은 앞 문장에 합치기 - 방언 방지
    merged = []
    for r in result:
        r = r.strip()
        if not r:
            continue
        if len(r) < 6 and merged:
            merged[-1] = merged[-1] + ' ' + r
        else:
            merged.append(r)
    return [m for m in merged if m and len(m) > 3]

def tts_worker():
    while True:
        sentence = tts_queue.get()
        if sentence is None:
            break
        if sentence == "__WAKE__":
            audio_queue.put(pick_wake_response())
            continue
        try:
            if current_lang == "ko":
                # ===== 한국어: MeloTTS (소켓 서버, 포트 9998) =====
                normalized = normalize_for_tts(sentence)
                if not normalized.strip() or len(normalized) < 2:
                    continue
                try:
                    msock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    msock.settimeout(30)
                    msock.connect(('127.0.0.1', 9998))
                    msock.sendall(normalized.encode('utf-8'))
                    resp = b""
                    while True:
                        chunk = msock.recv(4096)
                        if not chunk: break
                        resp += chunk
                    msock.close()
                    out = resp.decode('utf-8').strip()
                    if out and out != "ERROR" and os.path.exists(out):
                        audio_queue.put(out)
                    else:
                        print("MeloTTS 응답 오류:", out)
                except Exception as me:
                    print("MeloTTS 통신 오류:", me)
            else:
                # ===== 그 외 언어: Kokoro =====
                text = sentence.strip()
                if not text or len(text) < 2:
                    continue
                pipe = get_kokoro_pipe(current_lang)
                _, voice = KOKORO_VOICE[current_lang]
                chunks = []
                for _, _, audio in pipe(text, voice=voice):
                    chunks.append(audio)
                if not chunks:
                    continue
                full = np.concatenate(chunks)
                with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as f:
                    out = f.name
                sf.write(out, full, 24000)
                audio_queue.put(out)
        except Exception as e:
            print("TTS 오류:", e)

def audio_player():
    global tts_playing
    while True:
        path = audio_queue.get()
        if path is None:
            break
        tts_playing = True
        try:
            subprocess.run(['ffplay', '-nodisp', '-autoexit', '-loglevel', 'quiet', path])
            # wake_*.wav (자동응답 멘트)는 영구 보존, TTS 임시파일만 삭제
            _is_wake = '/wake_' in path
            if not _is_wake and path != os.path.join(HOME, 'wake_response_fx.wav') and os.path.exists(path):
                os.unlink(path)
        except Exception as e:
            print("재생 오류:", e)
        if audio_queue.empty() and tts_queue.empty():
            time.sleep(0.2)
            tts_playing = False

threading.Thread(target=tts_worker, daemon=True).start()
threading.Thread(target=audio_player, daemon=True).start()

def speak(sentence):
    global tts_playing
    tts_playing = True
    tts_queue.put(sentence)

def is_valid_audio(audio):
    if len(audio) < 16000 * 0.5: return False
    return np.sqrt(np.mean(audio.astype(np.float32)**2)) >= 0.02

def safe_transcribe(model, audio, prompt=None):
    segments, _ = model.transcribe(audio, language="ko",
        condition_on_previous_text=False, no_speech_threshold=0.6,
        log_prob_threshold=-0.5, temperature=0, beam_size=1, initial_prompt=prompt)
    text = " ".join([s.text.strip() for s in segments]).strip()
    for phrase in HALLUCINATION_PHRASES:
        if phrase in text: return None
    return text if len(text) > 1 else None

def record_until_silence(samplerate=16000):
    print("듣는 중...")
    buffer, silent_chunks, speaking_started = [], 0, False
    voiced_chunks = 0
    START_TH = 0.075     # 시작 문턱 (노래 잡음 거름, 볼륨 적당히 낮춘 전제)
    MIN_VOICED = 3       # 최소 발화 청크(0.3초) 미달이면 잡음으로 간주
    chunk_size = int(samplerate * 0.1)
    with sd.InputStream(samplerate=samplerate, channels=1, dtype="float32", device=0) as stream:
        for _ in range(300):
            chunk, _ = stream.read(chunk_size)
            buffer.append(chunk.copy())
            rms = float(np.sqrt(np.mean(chunk**2)))
            if rms > START_TH:
                speaking_started = True
                voiced_chunks += 1
                silent_chunks = 0
            elif speaking_started:
                silent_chunks += 1
                if silent_chunks >= 8:
                    break
    if voiced_chunks < MIN_VOICED:
        return np.zeros(chunk_size, dtype="float32")  # 잡음 → 빈 입력 취급
    return np.concatenate(buffer).flatten()

def clap_detector():
    import socket as _sock
    import time as _t
    print("박수 감지 대기 중...", flush=True)
    while True:
        try:
            s = _sock.socket(_sock.AF_INET, _sock.SOCK_STREAM)
            s.connect(("127.0.0.1", 9999))
            s.settimeout(1.0)
            while True:
                try:
                    data = s.recv(1024).decode().strip()
                    if "CLAP" in data:
                        if not voice_mode and not tts_playing:
                            clap_queue.put("CLAP")
                            print("[박수 감지!]", flush=True)
                except _sock.timeout:
                    pass
        except Exception as e:
            print("clap 연결 재시도...", e, flush=True)
            _t.sleep(2)

input_queue = queue.Queue()

def text_input_thread():
    while True:
        try:
            text = input("보스 (텍스트): ")
            input_queue.put(text)
        except:
            break

import time as _t3; _t3.sleep(2)
threading.Thread(target=clap_detector, daemon=True).start()
threading.Thread(target=text_input_thread, daemon=True).start()

print("록스 온라인. 박수 두 번 치고 록스 라고 부르면 음성 모드 시작.")
print("-" * 30)

while True:
    try:
        if voice_mode:
            # TTS 완전히 끝나고 잔향 대기 후 녹음
            while tts_playing or not audio_queue.empty() or not tts_queue.empty():
                time.sleep(0.1)
            time.sleep(0.2)
            audio = record_until_silence()
            if not is_valid_audio(audio):
                continue
            text = safe_transcribe(whisper, audio, prompt="록스, 보스, 날씨, 시스템")
            if not text:
                continue
            # Whisper 환각 필터: 힌트 단어를 통째로 토하면 무시 (웅얼/잡음 시 발생)
            _t_chk = text.replace(" ", "").replace(",", "")
            if _t_chk in ["록스보스날씨시스템", "록스보스날씨", "보스날씨시스템", "록스날씨시스템"]:
                print(f"[환각필터] prompt 누출 무시: {text}")
                continue
            user_input = text.encode("utf-8","ignore").decode("utf-8")
            print("보스:", user_input)
            if any(w in user_input for w in ["텍스트", "음성 꺼", "텍스트 모드"]):
                voice_mode = False
                speak("텍스트 모드로 전환합니다.")
                continue
        else:
            got_input = False
            user_input = ""
            while not got_input:
                try:
                    clap_queue.get_nowait()  # 박수 필요
                    time.sleep(0.3)
                    listen_audio = sd.rec(int(16000*2.5), samplerate=16000, channels=1, dtype="float32", device=0)
                    sd.wait()
                    text = safe_transcribe(whisper_wake, listen_audio.flatten(), prompt="록스, ROX, 일어나")
                    if text:
                        print("감지:", text, flush=True)
                    if text and any(w in text for w in ["록스","록세","록시","ROX","일어나","켜","온라인","시작"]):
                        print("[웨이크워드 감지]")
                        voice_mode = True
                        speak("__WAKE__")
                        time.sleep(0.4)  # audio_player가 큐 집고 재생 시작할 틈 확보 (race 방지)
                        # wake 음성 완전히 끝날 때까지 대기
                        while tts_playing or not audio_queue.empty():
                            time.sleep(0.1)
                        time.sleep(0.3)
                        got_input = True
                except queue.Empty:
                    pass
                if not got_input:
                    try:
                        user_input = input_queue.get_nowait()
                        got_input = True
                    except queue.Empty:
                        time.sleep(0.05)
            if voice_mode:
                continue

        # ===== 언어 전환 명령 감지 =====
        _lang_kw = {
            "en": ["영어","잉글리시","english"],
            "ja": ["일본어","일어","japanese"],
            "zh": ["중국어","중국말","chinese"],
            "es": ["스페인어","스페니쉬","spanish"],
            "fr": ["프랑스어","불어","french"],
            "it": ["이탈리아어","이태리어","italian"],
        }
        _switch_trigger = "모드" in user_input
        _u_nospace = user_input.replace(" ", "")
        for _ch in [",", ".", "?", "!", "~", "·"]:
            _u_nospace = _u_nospace.replace(_ch, "")

        # ===== 절전 명령 감지 (STT 오인식 변형 포함) =====
        _sleep_kw = ["록스자", "록스잘자", "록스절전", "록스꺼", "록스잘게",
                     "록스전전", "록스결전", "록스발전", "록스철전", "록스쩔전",
                     "록스자자", "록스꿔", "록스끄", "록스끝"]
        # "록스" 직후 '~전'으로 끝나는 1~2글자(절전 오인식)도 절전으로 간주
        _sleep_pat = re.search(r"록스(자|잘|절|전|꺼|끄|끝|쉬)", _u_nospace)
        if any(w in _u_nospace for w in _sleep_kw) or (_sleep_pat and "전" in _u_nospace[:8]):
            speak("푹 쉬겠습니다 보스. 필요하시면 박수 두 번 치세요.")
            while tts_playing or not audio_queue.empty() or not tts_queue.empty():
                time.sleep(0.1)
            try:
                import requests as _req
                _req.post("http://localhost:11434/api/generate",
                    json={"model":"qwen3:8b","prompt":"","keep_alive":0},
                    timeout=10)
            except Exception as _e:
                print(f"[절전] qwen3 언로드 실패: {_e}")
            else:
                print("[절전] qwen3 언로드 완료 (~5GB 반환)")
            voice_mode = False
            continue

        _back_trigger = ("한국어모드" in _u_nospace) or ("한국말모드" in _u_nospace) or ("한글모드" in _u_nospace)
        if _back_trigger and current_lang != "ko":
            current_lang = "ko"
            messages.clear()
            speak("알겠습니다 보스. 한국어로 돌아왔습니다.")
            while tts_playing or not audio_queue.empty() or not tts_queue.empty():
                time.sleep(0.1)
            continue
        if _switch_trigger:
            _matched = None
            for _lc, _kws in _lang_kw.items():
                if any(_k in user_input for _k in _kws):
                    _matched = _lc
                    break
            if _matched and _matched != current_lang:
                current_lang = _matched
                messages.clear()
                _greet = {
                    "en": "Understood, boss. Switching to English from now on.",
                    "ja": "了解しました、ボス。これから日本語で話します。",
                    "zh": "明白了，老板。现在开始用中文交流。",
                    "es": "Entendido, jefe. Cambiando al español.",
                    "fr": "Compris, patron. Je passe au français.",
                    "it": "Capito, capo. Passo all'italiano.",
                }
                speak(_greet[_matched])
                while tts_playing or not audio_queue.empty() or not tts_queue.empty():
                    time.sleep(0.1)
                continue
        _searched = False
        if any(t in user_input for t in SEARCH_TRIGGERS):
            _q = refine_search_query(user_input)
            print(f"[검색] '{_q}'")
            user_input += " " + web_search(_q)
            _searched = True
        _stock_hit = [k for k in STOCK_MAP.keys() if k in user_input]
        _analysis_kw = ["어때", "어떨", "전망", "분석", "될까", "예상", "오를", "내릴", "사야", "팔아", "투자"]
        _price_kw = ["주가", "시세", "가격", "얼마", "주식", "달러"]
        _is_analysis = any(w in user_input for w in _analysis_kw)
        _has_price_intent = any(w in user_input for w in _price_kw)
        # 종목명이 있어도 '가격/분석 의도'가 있을 때만 주가 처리 (오인식 오작동 방지)
        # 사용자가 '검색'을 요청했으면(_searched) 주가가 가로채지 않고 웹검색에 양보
        if _stock_hit and (_has_price_intent or _is_analysis) and not _searched:
            stock_results = []
            for k in _stock_hit:
                r = get_stock_price(k)
                if r:
                    stock_results.append(r)
            if stock_results and not _is_analysis:
                # 단순 시세 조회 → LLM 거치지 않고 정확한 숫자 그대로 읽기
                _line = ". ".join(stock_results) + " 입니다."
                print(f"[주가 직접출력] {_line}")
                speak(_line)
                while tts_playing or not audio_queue.empty() or not tts_queue.empty():
                    time.sleep(0.1)
                continue
            elif stock_results:
                # 분석/전망 요청 → 숫자를 재료로 LLM에 넘김
                user_input += f" [주가정보: {chr(44).join(stock_results)}]"

        _persona = {
            "en": "You are ROX, a witty and loyal AI assistant. Call the user 'boss'. Keep answers short and to the point, 2-3 sentences. CRITICAL: Respond ONLY in English. Never use any Korean characters or words.",
            "ja": "あなたはROX、機知に富んだ忠実なAIアシスタントです。ユーザーを「ボス」と呼びます。answersは短く要点だけ、2〜3文で。重要：必ず日本語のみで答えること。韓国語は一切使わないこと。",
            "zh": "你是ROX，一个机智忠诚的AI助手。称呼用户为「老板」。回答简短扼要，2-3句话。重要：必须只用中文回答。绝对不能使用任何韩文字符或词语。",
            "es": "Eres ROX, un asistente de IA ingenioso y leal. Llama al usuario 'jefe'. Respuestas cortas y concisas, 2-3 frases. CRÍTICO: Responde SOLO en español. Nunca uses caracteres ni palabras coreanas.",
            "fr": "Tu es ROX, un assistant IA spirituel et loyal. Appelle l'utilisateur 'patron'. Réponses courtes et précises, 2-3 phrases. CRITIQUE: Réponds UNIQUEMENT en français. N'utilise jamais de caractères ou de mots coréens.",
            "it": "Sei ROX, un assistente IA arguto e leale. Chiama l'utente 'capo'. Risposte brevi e concise, 2-3 frasi. CRITICO: Rispondi SOLO in italiano. Non usare mai caratteri o parole coreane.",
        }
        _think = decide_think_mode(user_input)
        if current_lang in _persona:
            _sys = _persona[current_lang]
        else:
            _sys = get_system_with_time(focus=(_think == "/think"))
        msgs = [{"role":"system","content":_sys}] + messages
        _lang_instruct = {
            "en": " Respond ONLY in English.",
            "ja": " 日本語のみで答えてください。",
            "zh": " 只用中文回答。",
            "es": " Responde SOLO en español.",
            "fr": " Réponds UNIQUEMENT en français.",
            "it": " Rispondi SOLO in italiano.",
        }
        _li = _lang_instruct.get(current_lang, "")
        _think_suffix = (" " + _think) if _think else ""
        msgs.append({"role":"user","content":user_input + _think_suffix + _li})
        _np = 800 if _think == "/think" else 400

        print("록스: ", end="", flush=True)
        full_reply, sentence_buf = "", ""
        spoke_count = 0
        in_think = False
        _think_on = (_think == "/think")
        for chunk in ollama.chat(model="qwen3:8b", messages=msgs, stream=True, think=_think_on, options={"num_ctx": 4096, "num_predict": _np, "temperature": 0.7, "top_p": 0.9, "repeat_penalty": 1.3}):
            token = chunk["message"]["content"]
            print(token, end="", flush=True)
            full_reply += token
            if "<think>" in token:
                in_think = True
                continue
            if "</think>" in token:
                in_think = False
                sentence_buf = ""
                continue
            if in_think:
                continue
            sentence_buf += token
            sentences = split_sentences(sentence_buf)
            if len(sentences) > 1:
                for s in sentences[:-1]:
                    speak(s)
                    spoke_count += 1
                sentence_buf = sentences[-1]
        if sentence_buf.strip():
            speak(sentence_buf.strip())
            spoke_count += 1
        # 빈응답 재시도: 본문이 완전히 비었으면 /think 붙여 1회 더 시도
        _clean_check = re.sub(r"<think>.*?</think>", "", full_reply, flags=re.DOTALL)
        _clean_check = re.sub(r"<think>.*", "", _clean_check, flags=re.DOTALL).strip()
        if spoke_count == 0 and not _clean_check:
            try:
                _retry = ollama.chat(model="qwen3:8b",
                    messages=msgs[:-1] + [{"role":"user","content":user_input + _li}],
                    options={"num_ctx":4096,"num_predict":500,"temperature":0.85,"top_p":0.9,"repeat_penalty":1.3})
                _rc = _retry["message"]["content"]
                _rclean = re.sub(r"<think>.*?</think>", "", _rc, flags=re.DOTALL)
                _rclean = re.sub(r"<think>.*", "", _rclean, flags=re.DOTALL).strip()
                if _rclean:
                    full_reply = _rc
                    for _s in split_sentences(_rclean):
                        speak(_s)
                        spoke_count += 1
                    print("[재시도 성공]", flush=True)
            except Exception as _re_err:
                print("[재시도 오류]", _re_err, flush=True)
        if spoke_count == 0:
            _stuck = ("<think>" in full_reply) and ("</think>" not in full_reply)
            print(f"\n[침묵방어] reply len={len(full_reply)} think막힘={_stuck}", flush=True)
            print("===== [진단] 모델에 들어간 msgs =====", flush=True)
            import json as _json
            for _m in msgs:
                print(f"  [{_m['role']}] {repr(_m['content'][:200])}", flush=True)
            print(f"  think모드={_think} np={_np}", flush=True)
            print("===== [진단끝] =====", flush=True)
            _clean = re.sub(r"<think>.*?</think>", "", full_reply, flags=re.DOTALL)
            _clean = re.sub(r"<think>.*", "", _clean, flags=re.DOTALL).strip()
            if _clean:
                for _s in split_sentences(_clean):
                    speak(_s)
            else:
                speak("죄송합니다 보스, 다시 한 번 말씀해 주시겠습니까?")
        print()

        messages.append({"role":"user","content":user_input})
        messages.append({"role":"assistant","content":full_reply})
        if len(messages) > 20:
            messages[:] = messages[-20:]

        while tts_playing or not audio_queue.empty() or not tts_queue.empty():
            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\n록스 오프라인.")
        break
