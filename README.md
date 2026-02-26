# MTCaptcha Audio Solver

A proof-of-concept tool that solves [MTCaptcha](https://www.mtcaptcha.com/) audio challenges using OpenAI's [Whisper](https://github.com/openai/whisper) speech recognition model. This project reverse-engineers the MTCaptcha client protocol (challenge retrieval, fold computation, token submission) and transcribes the audio CAPTCHA with `faster-whisper`.

> **Disclaimer**: This project is for **educational and research purposes only**. It is intended to demonstrate vulnerabilities in CAPTCHA systems and highlight the importance of robust bot protection. The authors are not responsible for any misuse of this code.

---

## How It Works

1. **Challenge Request** — A new CAPTCHA challenge is fetched from `service.mtcaptcha.com` using a spoofed browser fingerprint (randomized across Chrome, Firefox, Safari, Edge and Opera profiles).
2. **Fold Challenge (C accelerator)** — MTCaptcha includes a "fold" proof-of-work step. The heavy fold computation was **re-implemented in C** (`_fold_accel.c`) and is loaded at runtime via `ctypes` for speed. If the shared library isn't found, it is compiled automatically (GCC / MSVC) or a pure-Python fallback is used.
3. **Audio Download** — The solver requests the audio version of the challenge and receives a base64-encoded WAV file.
4. **Whisper Transcription** — The audio is transcribed with `faster-whisper` (model `small`, `int8` quantization on CPU by default). A phonetic map converts Whisper output (e.g. *"eff"*, *"gee"*, *"why"*) into the expected single characters.
5. **Solution Submission** — The transcribed answer, along with a simulated keystroke timeline (`_Kee`), is sent back to verify the token.

```
[DEBUG] C fold accelerator loaded
============================================================
MTCaptcha Audio Solver
============================================================
Sitekey:  MTPublic-KzqLY1cKH
Hostname: 2captcha.com
Proxy:    (none – direct connection)

[DEBUG] Loading faster-whisper model 'small' (one-time, cpu/int8)...

[DEBUG] Attempt 1/10 (1.8s elapsed) [Firefox117/Linux]
[DEBUG] Challenge OK — expected length: 4
[DEBUG] Audio received (9959 bytes)
    Whisper raw: 'F, G, Y, B'
[DEBUG] Whisper took 3.48s
[DEBUG] Whisper: 'FGYB' (len=4, expected=4)

[DEBUG] SUCCESS in 6.49s (attempt 1)! Solution='FGYB' Token: v1(28171d57,...)

============================================================
[DEBUG] Token: v1(28171d57,1b9f56ea,MTPublic-I0V7iwug2,...)
```

---

## Project Structure

| File | Description |
|---|---|
| `main.py` | CLI entry point — accepts `sitekey`, `hostname`, and optional `proxy` as arguments |
| `solve_audio.py` | Core solver: challenge flow, Whisper transcription, fold computation, token verification |
| `_fold_accel.c` | C implementation of the fold proof-of-work for ~100× speed-up over pure Python |
| `spoofing.py` | Browser fingerprint pool (50+ profiles) with correct header ordering and `sec-ch-ua` hints |
| `config.py` | Whisper model settings, timeouts and version string |
| `requirements.txt` | Python dependencies |

---

## Fold Challenge: C vs Python

The fold challenge is a proof-of-work that MTCaptcha requires before accepting a solution. It involves repeated array folding and hashing — extremely loop-heavy work that benefits massively from native code.

| | **C (`_fold_accel.c`)** | **Python (fallback)** |
|---|---|---|
| **How it loads** | Compiled to `.dll`/`.so`, loaded via `ctypes` at startup | Pure Python, used automatically if the C library is missing |
| **Auto-compilation** | Yes — GCC or MSVC on first run | N/A |
| **Memory** | Stack + two `malloc(n)` buffers | Python lists, higher overhead |
| **Precision** | `uint8_t` / `int32_t` — matches JS semantics exactly | Python `int` with manual `& 0xFFFFFFFF` masking |
| **Portability** | Windows (`.dll`) and Linux/macOS (`.so`) | Any platform with Python |
| **Code size** | ~70 lines of C | ~30 lines of Python |
| **When to prefer** | Always, when a C compiler is available | Fallback for environments without GCC/MSVC |

### Benchmarks (real measurements, seed_len=64)

Tested on Python 3.13 / Windows — results will vary by machine but the relative speedup is consistent:

| Depth | XOR | Python | C | Speedup |
|------:|----:|-------:|--:|--------:|
| 3 | 5 | 1.73 ms | 0.038 ms | **46×** |
| 5 | 7 | 4.09 ms | 0.075 ms | **54×** |
| 10 | 7 | 6.65 ms | 0.074 ms | **90×** |
| 15 | 10 | 9.52 ms | 0.116 ms | **82×** |
| 20 | 10 | 11.08 ms | 0.145 ms | **76×** |
| 30 | 15 | 18.67 ms | 0.218 ms | **86×** |

> **Bottom line:** The C accelerator provides a consistent **~50–90× speedup**. While individual fold calls are already fast in Python (single-digit ms for typical depths), the C version keeps proof-of-work overhead negligible, ensuring total solve time is dominated by Whisper transcription rather than computation.

---

## Installation

```bash
# Clone the repository
git clone https://github.com/eduaguixd/MtCaptcha-Solver
cd mtcaptcha-audio-solver

# Install Python dependencies
pip install -r requirements.txt
```

### Requirements

- **Python 3.10+**
- **GCC** or **MSVC** (optional, to compile the C fold accelerator — falls back to Python if unavailable)
- Dependencies: `rnet`, `faster-whisper`

The C accelerator (`_fold_accel.c`) is compiled automatically on first run. On Windows it tries GCC first, then MSVC (`cl.exe`). On Linux/macOS it uses GCC with `-fPIC`.

---

## Usage

```bash
python main.py [sitekey] [hostname] [proxy]
```

| Argument | Default | Description |
|---|---|---|
| `sitekey` | `MTPublic-KzqLY1cKH` | The MTCaptcha public site key |
| `hostname` | `2captcha.com` | The hostname the CAPTCHA is served on |
| `proxy` | *(none)* | HTTP/SOCKS proxy URL (e.g. `http://user:pass@host:port`) |

### Examples

```bash
# Use defaults (no proxy)
python main.py

# Custom sitekey + hostname
python main.py MTPublic-XXXXXXX example.com

# With a proxy
python main.py MTPublic-XXXXXXX example.com http://127.0.0.1:1080
```

---

## Known Limitations & Notes

- **Whisper accuracy is high, but MTCaptcha may still reject the solve.** In most cases Whisper returns the correct transcription; however, the token submission frequently fails because MTCaptcha flags the originating IP address. **Using a residential/rotating proxy is strongly recommended** to avoid IP-based rejection.
- **Spoofing is best-effort.** The fingerprint rotation covers many browser/OS combos, but MTCaptcha's server-side heuristics evolve. If you fork this project, improving the spoofing layer (TLS fingerprint, header timing, mouse-flow telemetry, etc.) will yield better success rates.
- **This is an experimental approach** — it demonstrates that audio CAPTCHAs can be solved with off-the-shelf speech recognition, but it is **not a production-ready or fully reliable solver**.
- The `small` Whisper model balances speed and accuracy. You can switch to `base` (faster, less accurate) or `medium`/`large-v3` (slower, more accurate) in `config.py`.

### About `fa` (Fold Answer) & Frictionless Mode

MTCaptcha challenges include a `hasFoldChlg` flag and an optional `preRes` field. The `fa` parameter sent to the API represents the fold answer:

| `fa` value | Meaning |
|---|---|
| `$` | No fold challenge — the sitekey is configured in **frictionless mode** (`hasFoldChlg = false` or `preRes` is empty). The server skips proof-of-work verification. |
| Computed string | The fold proof-of-work result (from `_solve_fold`). Required when `hasFoldChlg = true` and `preRes` is present. |

**Not all sitekeys behave the same.** Some sitekeys are configured in frictionless/invisible mode and never send a fold challenge (`fa` stays `$`). Others always require the fold computation. This solver handles both cases automatically — if `hasFoldChlg` is `true` and `preRes` exists, it solves the fold; otherwise it sends `fa=$`.

---

## License

This project is provided as-is for educational purposes. No warranty is given. Use responsibly.
