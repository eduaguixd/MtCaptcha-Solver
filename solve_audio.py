
import base64
import ctypes
import hashlib
import io
import math
import os
import random
import re
import subprocess
import time
import uuid
from urllib.parse import quote

import rnet
from faster_whisper import WhisperModel

from config import (
    DEFAULT_MAX_RETRIES,
    SOLVE_TIMEOUT,
    VERSION,
    WHISPER_COMPUTE,
    WHISPER_DEVICE,
    WHISPER_MODEL,
)
from spoofing import (
    ACCEPT_BY_BROWSER,
    ACCEPT_LANGS,
    CHROME_HINTS,
    DEFAULT_USER_AGENT,
    get_priority,
    pick_fingerprint,
)


URL_SAFE_BASE64_CHAR_CODE_2_INT = [-1] * 256
URL_SAFE_BASE64_INT_2_CHAR = [
    "0","1","2","3","4","5","6","7","8","9",
    "A","B","C","D","E","F","G","H","I","J",
    "K","L","M","N","O","P","Q","R","S","T",
    "U","V","W","X","Y","Z","a","b","c","d",
    "e","f","g","h","i","j","k","l","m","n",
    "o","p","q","r","s","t","u","v","w","x",
    "y","z","-","_",
]

for _i, _ch in enumerate(URL_SAFE_BASE64_INT_2_CHAR):
    URL_SAFE_BASE64_CHAR_CODE_2_INT[ord(_ch)] = _i


def _b64_char_to_int(c: str) -> int:
    v = URL_SAFE_BASE64_CHAR_CODE_2_INT[ord(c)]
    if v >= 0:
        return v
    raise ValueError(f"Invalid base64 char: '{c}'")


def _b64_int_to_char(i: int) -> str:
    return URL_SAFE_BASE64_INT_2_CHAR[i % 64]


def _b4096_int_to_char(i: int) -> str:
    return _b64_int_to_char(i >> 6) + _b64_int_to_char(i & 63)


def _to_int32(val: int) -> int:
    val = val & 0xFFFFFFFF
    return val - 0x100000000 if val >= 0x80000000 else val


def _hash_str(s: str) -> int:
    h = 0
    for c in s:
        h = (h << 5) - h + ord(c)
        h = _to_int32(h)
    return h


def _hash_int_ary(a: list[int]) -> int:
    h = 0
    for v in a:
        h = (h << 5) - h + v
        h = _to_int32(h)
    return abs(h)


_fold_accel = None

def _try_load_fold_accel():
    global _fold_accel
    _dir = os.path.dirname(os.path.abspath(__file__))
    _ext = ".dll" if os.name == "nt" else ".so"
    _lib = os.path.join(_dir, "_fold_accel" + _ext)
    _src = os.path.join(_dir, "_fold_accel.c")

    if os.path.exists(_lib):
        try:
            lib = ctypes.CDLL(_lib)
            lib.solve_fold.argtypes = [
                ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
                ctypes.c_int, ctypes.c_int,
                ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32),
            ]
            lib.solve_fold.restype = ctypes.c_int
            _fold_accel = lib
            return
        except OSError:
            pass

    if not os.path.exists(_src):
        return
    if os.name == "nt":
        for cmd in [
            ["gcc", "-shared", "-O2", "-o", _lib, _src],
            ["cl.exe", "/O2", "/LD", f"/Fe:{_lib}", _src],
        ]:
            try:
                subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=_dir)
                break
            except (FileNotFoundError, subprocess.CalledProcessError):
                continue
        else:
            import glob
            for vcvars in glob.glob(r"C:\Program Files*\Microsoft Visual Studio\*\*\VC\Auxiliary\Build\vcvarsall.bat"):
                try:
                    subprocess.check_call(
                        f'cmd /c "\"{vcvars}\" x64 && cl /O2 /LD /Fe:\"{_lib}\" \"{_src}\""',
                        shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=_dir,
                    )
                    break
                except subprocess.CalledProcessError:
                    continue
    else:
        try:
            subprocess.check_call(["gcc", "-shared", "-fPIC", "-O2", "-o", _lib, _src],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (FileNotFoundError, subprocess.CalledProcessError):
            pass

    if os.path.exists(_lib):
        try:
            lib = ctypes.CDLL(_lib)
            lib.solve_fold.argtypes = [
                ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
                ctypes.c_int, ctypes.c_int,
                ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32),
            ]
            lib.solve_fold.restype = ctypes.c_int
            _fold_accel = lib
        except OSError:
            pass


try:
    _try_load_fold_accel()
    if _fold_accel:
        print("[DEBUG] C fold accelerator loaded")
    else:
        print("[DEBUG] C fold accelerator not available — using Python fallback")
except Exception:
    pass


def _fold_array(a1: list[int], fold_count: int) -> list[int]:
    a2 = list(reversed(a1))
    a3 = list(a1)
    offset = y = z = 0
    for _ in range(fold_count):
        offset += 1
        for x in range(len(a1)):
            a3[x] = (math.floor((a3[x] + a2[(x + offset) % len(a2)]) * 73 / 8) + y + z) % 64
            z = y // 2
            y = a3[x] // 2
    return a3

def _solve_fold(seed: str, depth: int, xor: int) -> str:
    if not seed or depth < 1:
        return "0"

    if _fold_accel is not None:
        n = len(seed)
        seed_arr = (ctypes.c_int32 * n)(*(_b64_char_to_int(c) for c in seed))
        out_hi = (ctypes.c_int32 * depth)()
        out_lo = (ctypes.c_int32 * depth)()
        _fold_accel.solve_fold(seed_arr, n, depth, xor, out_hi, out_lo)
        return "".join(
            URL_SAFE_BASE64_INT_2_CHAR[out_hi[i]] + URL_SAFE_BASE64_INT_2_CHAR[out_lo[i]]
            for i in range(depth)
        )

    result = []
    arr = [_b64_char_to_int(c) for c in seed]
    for _ in range(depth):
        arr = _fold_array(arr, 31)
        hashed = _hash_int_ary(_fold_array(arr, xor)) % 4096
        result.append(_b4096_int_to_char(hashed))
    return "".join(result)

class _Kee:
    def __init__(self, inp: str):
        self.tail = 63
        self.last_ts = -1
        self.cider: list[int] | None = None
        self.hist: list[int] | None = None
        self.pos = 0
        self.prev = ""
        self.init_ts = int(time.time() * 1000)
        if inp and len(inp) >= 64:
            inp = inp[:64]
            arr = [0] * len(inp)
            last = URL_SAFE_BASE64_CHAR_CODE_2_INT[ord(inp[-1])]
            for i in range(len(inp)):
                code = URL_SAFE_BASE64_CHAR_CODE_2_INT[ord(inp[i])]
                arr[i] = code ^ last
                last = code
            self.cider = arr
            self.hist = list(arr)

    def _get_key(self, s: str) -> str:
        prev = self.prev
        if s and len(prev) <= len(s):
            diff = ""
            for i, ch in enumerate(s):
                if i >= len(prev) or ch != prev[i]:
                    diff += ch
            self.prev = s
            return diff[0] if diff else ""
        self.prev = s or ""
        return "Backspace"

    def play(self, value: str) -> bool:
        if self.cider is None:
            return False
        key = self._get_key(value)
        if self.pos == 0:
            elapsed = min(int((int(time.time() * 1000) - self.init_ts) / 500), 3900)
            self.hist[0] = self.cider[0] ^ (elapsed // 64)
            self.hist[1] = self.cider[1] ^ (elapsed % 64)
            self.hist[2] = self.cider[2] ^ self.tail
            self.pos += 2
        if key == "-" or key == chr(45):
            return False
        if key == "Backspace" or key == chr(8):
            key = "-"
        if len(key) > 1:
            return False
        code = ord(key)
        map_val = URL_SAFE_BASE64_CHAR_CODE_2_INT[code] if 0 <= code < 256 else -1
        now = int(time.time() * 1000)
        delay = min(int((now - self.last_ts) / 30), 63) if self.last_ts >= 0 else 0
        p = self.pos
        self.hist[p] = self.cider[p] ^ map_val
        self.hist[p + 1] = self.cider[p + 1] ^ delay
        self.hist[p + 2] = self.cider[p + 2] ^ self.tail
        self.pos = p + 2
        self.last_ts = now
        return True

    def get(self) -> str:
        return "".join(URL_SAFE_BASE64_INT_2_CHAR[v] for v in self.hist)


def _generate_kee(inp: str, solution: str) -> str:
    k = _Kee(inp)
    for i in range(1, len(solution) + 1):
        k.play(solution[:i])
    return k.get()


def _tx_sig(value: str) -> str:
    h = hashlib.md5(("mtcap@mtcaptcha.com" + value).encode()).hexdigest()
    return f"TH[{h}]"


def _pulse(ua: str, ref: str) -> str:
    offset = -time.timezone
    pulse = [0] * 13
    r = [int(random.random() * 4095.99), int(random.random() * 4095.99)]
    n = int(time.time())
    pulse[0], pulse[1] = 0, 1
    pulse[2], pulse[3] = r[0], r[1]
    pulse[4] = (n // 0x400000) % 0x1000
    pulse[5] = ((n % 0x400000) >> 0xB) % 0x1000
    pulse[6] = (n % 0x400000) % 0x800
    pulse[7] = abs(int(math.floor((-offset / 600) / 10.0)) % 0x1000)
    pulse[8] = abs(_hash_str(ua.lower())) % 0x1000
    m = re.match(r'^(?:https?://)?(?:[^@/\n]+@)?(?:www\.)?([^:/\n]+)', ref.lower())
    pulse[9] = abs(_hash_str(m.group(1) if m else "")) % 0x1000
    pulse[10] = abs(_hash_str("en-us")) % 0x1000
    pulse[11] = 10
    idx = 0
    for i in range(12):
        idx = idx * 0x1F + pulse[i]
        idx = _to_int32(idx)
        idx = idx & idx
    pulse[12] = abs(idx) % 0x1000
    for i in range(4, 13):
        pulse[i] ^= r[i % 2]
    return "".join(_b4096_int_to_char(v) for v in pulse)

PHONETIC_MAP: dict[str, str] = {}

_LETTER_SOUNDS: dict[str, list[str]] = {
    "A": ["ay", "eh", "a", "aye", "ae", "hey"],
    "B": ["bee", "be", "b", "bea", "bi"],
    "C": ["see", "sea", "cee", "ce", "c", "si"],
    "D": ["dee", "de", "d", "di"],
    "E": ["ee", "e", "ea"],
    "F": ["eff", "ef", "f", "eph"],
    "G": ["gee", "jee", "je", "g", "ji"],
    "H": ["aitch", "eich", "h", "ache", "age", "atch", "ach", "aich", "hch",
           "each", "etch", "edge", "ash", "ich", "aage"],
    "I": ["eye", "i", "ai", "aye"],
    "J": ["jay", "j", "ja", "jae"],
    "K": ["kay", "k", "ka", "kae", "cay"],
    "L": ["el", "ell", "l", "elle"],
    "M": ["em", "m", "mm", "am", "um", "hmm", "hm"],
    "N": ["en", "n", "nn"],
    "O": ["oh", "o", "oo"],
    "P": ["pee", "pe", "p", "pi"],
    "Q": ["cue", "queue", "q", "kew", "kyu", "cu"],
    "R": ["ar", "are", "r", "ah", "arr"],
    "S": ["ess", "es", "s", "ass"],
    "T": ["tee", "te", "t", "ti"],
    "U": ["you", "u", "yu", "yoo", "ew"],
    "V": ["vee", "ve", "v", "vi"],
    "W": ["double you", "doubleu", "doubleyou", "w", "double u", "dub"],
    "X": ["ex", "x", "ecks", "eks"],
    "Y": ["why", "y", "wye", "wie"],
    "Z": ["zee", "zed", "z", "zee", "ze"],
    "0": ["zero", "0"],
    "1": ["one", "won", "1"],
    "2": ["two", "to", "too", "2"],
    "3": ["three", "3"],
    "4": ["four", "for", "4"],
    "5": ["five", "5"],
    "6": ["six", "6"],
    "7": ["seven", "7"],
    "8": ["eight", "ate", "8"],
    "9": ["nine", "9"],
}

for _letter, _sounds in _LETTER_SOUNDS.items():
    for _s in _sounds:
        PHONETIC_MAP[_s.lower()] = _letter


def _phonetic_to_letters(raw: str) -> str:
    words = re.split(r"[\s,.\-;:!?]+", raw.strip().lower())
    words = [w for w in words if w]
    mapped = []
    for w in words:
        if w in PHONETIC_MAP:
            mapped.append(PHONETIC_MAP[w])
        elif len(w) == 1 and w.isalnum():
            mapped.append(w.upper())

    if mapped:
        return "".join(mapped)

    text = re.sub(r"[^a-z0-9]", "", raw.lower())
    result = []
    sorted_keys = sorted(PHONETIC_MAP.keys(), key=len, reverse=True)
    i = 0
    while i < len(text):
        matched = False
        for key in sorted_keys:
            if text[i:i+len(key)] == key:
                result.append(PHONETIC_MAP[key])
                i += len(key)
                matched = True
                break
        if not matched:
            if text[i].isalnum():
                result.append(text[i].upper())
            i += 1
    return "".join(result)


_WHISPER_PROMPT = (
    "The audio spells out individual letters and digits one at a time. "
    "A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z. "
    "Each sound is a single letter name."
)

_whisper_cache: dict[str, WhisperModel] = {}

def _get_model(name: str = WHISPER_MODEL) -> WhisperModel:
    if name not in _whisper_cache:
        print(f"[DEBUG] Loading faster-whisper model '{name}' (one-time, {WHISPER_DEVICE}/{WHISPER_COMPUTE})...")
        _whisper_cache[name] = WhisperModel(
            name, device=WHISPER_DEVICE, compute_type=WHISPER_COMPUTE
        )
    return _whisper_cache[name]


def transcribe_audio(audio_b64: str, model: WhisperModel,
                     expected_len: int = 0) -> str:
    raw = base64.b64decode(audio_b64)
    audio_stream = io.BytesIO(raw)
    try:
        segments, _info = model.transcribe(
            audio_stream,
            language="en",
            initial_prompt=_WHISPER_PROMPT,
            beam_size=5,
            temperature=0.0,
            condition_on_previous_text=False,
            repetition_penalty=1.5,
            no_repeat_ngram_size=3,
            word_timestamps=True,
            vad_filter=True,
        )

        words_data: list[tuple[str, float]] = []
        for seg in segments:
            if seg.words:
                for w in seg.words:
                    tok = w.word.strip().strip(".,;:!?")
                    if tok:
                        words_data.append((tok, w.probability))
            else:
                for tok in re.split(r"[\s,.\-;:!?]+", seg.text.strip()):
                    if tok:
                        words_data.append((tok, 0.5))

        raw_text = ", ".join(w for w, _ in words_data)
        print(f"    Whisper raw: '{raw_text}'")

        cleaned: list[tuple[str, float]] = []
        repeat_count = 0
        last_tok = ""
        for tok, conf in words_data:
            if tok.lower() == last_tok.lower():
                repeat_count += 1
                if repeat_count >= 3:
                    continue
            else:
                repeat_count = 1
            last_tok = tok
            cleaned.append((tok, conf))

        max_words = max(expected_len + 4, 15) if expected_len > 0 else 15
        if len(cleaned) > max_words:
            cleaned = cleaned[:max_words]

        letter_conf: list[tuple[str, float]] = []
        for tok, conf in cleaned:
            mapped = _phonetic_to_letters(tok)
            for ch in mapped:
                letter_conf.append((ch, conf))

        letters = "".join(ch for ch, _ in letter_conf)

        if expected_len > 0 and len(letter_conf) > expected_len:
            indexed = list(enumerate(letter_conf))
            indexed.sort(key=lambda x: x[1][1])
            to_drop = len(letter_conf) - expected_len
            drop_set = {indexed[i][0] for i in range(to_drop)}
            letters = "".join(ch for i, (ch, _) in enumerate(letter_conf) if i not in drop_set)

        return letters
    finally:
        audio_stream.close()


class MTCaptchaAudio:
    def __init__(self, site_key: str, hostname: str, proxy: str = "",
                 user_agent: str = "", fingerprint: dict | None = None):
        self.site_key = site_key
        self.hostname = hostname
        self.sid = "S1" + str(uuid.uuid4())
        self.reset_ts = str(int(time.time() * 1000))
        self.ct = ""

        fp = fingerprint or pick_fingerprint()
        self.fp = fp
        self._accept_lang = random.choice(ACCEPT_LANGS)

        imp_option = rnet.ImpersonateOption(
            impersonate=fp["impersonate"],
            impersonate_os=fp.get("impersonate_os"),
        )
        client_kwargs: dict = {
            "impersonate": imp_option,
            "timeout": 10,
            "tls_info": True,
            "cookie_store": True,
        }
        if fp.get("headers_order"):
            client_kwargs["headers_order"] = fp["headers_order"]

        if proxy:
            client_kwargs["proxy"] = proxy

        client_kwargs["user_agent"] = user_agent if user_agent else fp["ua"]
        self.sess = rnet.BlockingClient(**client_kwargs)
        self.ua = self.sess.user_agent
        self._ref = (
            f"https://service.mtcaptcha.com/mtcv1/client/iframe.html?"
            f"v={VERSION}&sitekey={site_key}"
            f"&iframeId=mtcaptcha-iframe-1&widgetSize=standard&custom=false"
            f"&widgetInstance=mtcaptcha&challengeType=standard&theme=basic&lang=en"
            f"&action=&autoFadeOuterText=false"
            f"&host={quote('https://' + hostname)}"
            f"&hostname={quote(hostname)}"
            f"&serviceDomain=service.mtcaptcha.com&textLength=0"
            f"&lowFrictionInvisible=&enableMouseFlow=false&resetTS={self.reset_ts}"
        )
        self.cookie = (
            f"mtv1ConfSum={{v:01|wdsz:std|thm:basic|lan:en|chlg:std|clan:1|cstyl:1|afv:0|afot:0|}}; "
            f"jsV={VERSION}; "
            f"mtv1Pulse={_pulse(self.ua, self._ref)}"
        )

    def _headers(self) -> dict:
        fp = self.fp
        browser = fp.get("browser", "chrome")
        ver = fp.get("ver", 0)
        h = {
            "accept": ACCEPT_BY_BROWSER.get(browser, "*/*"),
            "accept-encoding": fp.get("accept_encoding", "gzip, deflate, br, zstd"),
            "accept-language": self._accept_lang,
            "referer": self._ref,
            "cookie": self.cookie,
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "user-agent": self.ua,
        }
        if fp.get("sec_ch_ua"):
            h["sec-ch-ua"] = fp["sec_ch_ua"]
            h["sec-ch-ua-mobile"] = "?0"
            h["sec-ch-ua-platform"] = fp["platform"]
            h["priority"] = get_priority(ver)
            h["sec-fetch-storage-access"] = "active"
            hint = random.choice(CHROME_HINTS)
            h["sec-ch-ua-arch"] = hint["arch"]
            h["sec-ch-ua-bitness"] = hint["bitness"]
            h["device-memory"] = hint["memory"]
        if browser == "firefox":
            h["te"] = "trailers"
        return h

    @staticmethod
    def _enc(params: list[tuple[str, str]]) -> str:
        return "&".join(f"{quote(k, safe='')}={quote(v, safe='')}" for k, v in params)

    def get_challenge(self) -> dict:
        params = [
            ("sk", self.site_key), ("bd", self.hostname),
            ("rt", str(int(time.time() * 1000 + random.randint(-500, 500)))),
            ("tsh", _tx_sig(self.site_key)),
            ("act", "$"), ("ss", self.sid), ("lf", "1"),
            ("tl", "$"), ("lg", "en"), ("tp", "s"),
        ]
        url = f"https://service.mtcaptcha.com/mtcv1/api/getchallenge.json?{self._enc(params)}"
        data = self.sess.get(url, headers=self._headers()).json()
        self.ct = data["result"]["challenge"]["ct"]
        time.sleep(random.uniform(0.08, 0.35))
        return data

    def get_audio(self, fa: str = "$") -> str:
        params = [
            ("sk", self.site_key), ("ct", self.ct),
            ("fa", fa), ("ss", self.sid),
        ]
        url = f"https://service.mtcaptcha.com/mtcv1/api/getaudio.json?{self._enc(params)}"
        data = self.sess.get(url, headers=self._headers()).json()
        aud = data.get("result", {}).get("aud", {})
        time.sleep(random.uniform(0.05, 0.25))
        return aud.get("audio64", "") if isinstance(aud, dict) else ""

    def solve_challenge(self, challenge: dict, solution: str) -> dict:
        fold = challenge["result"]["challenge"]["foldChlg"]
        fa = "$"
        if challenge["result"]["challenge"]["hasFoldChlg"]:
            fa = _solve_fold(fold["fseed"], fold["fslots"], fold["fdepth"])
        params = [
            ("ct", self.ct), ("sk", self.site_key), ("st", solution),
            ("lf", "1"), ("bd", self.hostname),
            ("rt", str(int(time.time() * 1000 + random.randint(-500, 500)))),
            ("tsh", _tx_sig(self.site_key)),
            ("fa", fa), ("qh", "$"), ("act", "$"), ("ss", self.sid),
            ("tl", "$"), ("lg", "en"), ("tp", "s"),
            ("kt", _generate_kee(fold["fseed"], solution)),
            ("fs", fold["fseed"]),
        ]
        url = f"https://service.mtcaptcha.com/mtcv1/api/solvechallenge.json?{self._enc(params)}"
        return self.sess.get(url, headers=self._headers()).json()


def solve(site_key: str, hostname: str, user_agent: str = "",
          whisper_model: str = WHISPER_MODEL, max_retries: int = DEFAULT_MAX_RETRIES,
          proxy: str = "", timeout: int = SOLVE_TIMEOUT) -> str:
    t_start = time.time()
    model = _get_model(whisper_model)

    for attempt in range(1, max_retries + 1):
        elapsed = time.time() - t_start
        if elapsed >= timeout:
            raise RuntimeError(f"Timeout after {elapsed:.1f}s ({attempt - 1} attempts)")

        fp = pick_fingerprint()
        mt = MTCaptchaAudio(site_key, hostname, proxy, user_agent, fp)
        t_attempt = time.time()
        print(f"\n[DEBUG] Attempt {attempt}/{max_retries} ({elapsed:.1f}s elapsed) "
              f"[{fp['label']}]")

        try:
            challenge = mt.get_challenge()
        except Exception as e:
            print(f"[INFO] get_challenge failed: {e}")
            continue

        chlg = challenge.get("result", {}).get("challenge")
        if not chlg:
            print(f"[INFO] Bad challenge response: {str(challenge)[:300]}")
            continue

        expected_len = chlg.get("textChlg", {}).get("textlen", 0)
        print(f"[DEBUG] Challenge OK — expected length: {expected_len}")

        fold = chlg.get("foldChlg", {})
        fa = "$"
        if chlg.get("hasFoldChlg") and fold.get("preRes"):
            fa = _solve_fold(fold["fseed"], fold["fslots"], fold["fdepth"])

        try:
            audio_b64 = mt.get_audio(fa)
        except Exception as e:
            print(f"[INFO] get_audio failed: {e}")
            continue

        if not audio_b64:
            print("[INFO] Empty audio, retrying...")
            continue
        print(f"[DEBUG] Audio received ({len(base64.b64decode(audio_b64))} bytes)")

        t_whisper = time.time()
        try:
            solution = transcribe_audio(audio_b64, model, expected_len)
        except Exception as e:
            print(f"[INFO] Whisper transcribe failed: {e}")
            continue
        print(f"[DEBUG] Whisper took {time.time() - t_whisper:.2f}s")

        print(f"[DEBUG] Whisper: '{solution}' (len={len(solution)}, expected={expected_len})")

        if expected_len > 0 and len(solution) != expected_len:
            print("[INFO] Length mismatch, retrying...")
            continue

        candidates = [solution]
        if "V" in solution:
            alt = solution.replace("V", "B")
            candidates.append(alt)
            print(f"[DEBUG] V detected — will also try V→B variant: '{alt}'")

        for sol in candidates:
            if expected_len > 0 and len(sol) != expected_len:
                continue
            try:
                result = mt.solve_challenge(challenge, sol)
            except Exception as e:
                print(f"[INFO] solve_challenge failed for '{sol}': {e}")
                continue

            verify = result.get("result", {}).get("verifyResult", {})
            if verify.get("isVerified"):
                token = verify["verifiedToken"]["vt"]
                total = time.time() - t_start
                print(f"\n[DEBUG] SUCCESS in {total:.2f}s (attempt {attempt})! "
                      f"Solution='{sol}' Token: {token[:80]}...")
                return token

            print(f"[INFO] Not verified for '{sol}': {str(verify)[:200]}")

        print(f"[INFO] All candidates failed (attempt took {time.time() - t_attempt:.2f}s)")

    total = time.time() - t_start
    raise RuntimeError(f"Failed after {max_retries} attempts ({total:.1f}s)")
