"""Fork-only comparison. Each measurement starts a fresh process with local weights."""
import array
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import wave
from pathlib import Path

runtime = os.environ["RUNTIME"]
reference = "and so my fellow americans ask not what your country can do for you ask what you can do for your country".split()


def download(url, dest, size, digest):
    dest.parent.mkdir(exist_ok=True, parents=True)
    subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", dest, url], check=True)
    with dest.open("rb") as f:
        assert dest.stat().st_size == size and hashlib.file_digest(f, "sha256").hexdigest() == digest, dest


def edit_distance(expected, actual):
    row = list(range(len(actual) + 1))
    for i, word in enumerate(expected, 1):
        nxt = [i]
        for j, other in enumerate(actual, 1):
            nxt.append(min(nxt[-1] + 1, row[j] + 1, row[j - 1] + (word != other)))
        row = nxt
    return row[-1]


def transcribe(file, language="en"):
    out = Path("words.json")
    out.unlink(missing_ok=True)
    if runtime == "crispasr":
        cmd = ["./crispasr-macos-arm64/crispasr", "-m", next(Path("model").glob("*.gguf")),
               "-f", file, "-l", language, "--transcript-mode", "verbatim", "-t", "3",
               "--require-word-timestamps", "-ojf", "-of", "native"]
    elif runtime == "transformers-js":
        cmd = [shutil.which("node"), "transcribe.mjs", file]
    elif runtime == "mlx-audio":
        cmd = [sys.executable, "transcribe_mlx.py", file, language]
    else:
        cmd = ["./source/.build/release/fluidaudiocli", "cohere-transcribe", file, "--model", "2.0",
               "--model-dir", "model/f16", "--language", "en", "--transcript-mode", "verbatim", "--timestamps"]
    t0 = time.monotonic()
    p = subprocess.run(["/usr/bin/time", "-l", *cmd], capture_output=True, text=True, timeout=420)
    elapsed = time.monotonic() - t0
    print(p.stderr[-4500:], flush=True)
    if p.returncode:
        print(p.stdout[-2500:], flush=True)
        raise RuntimeError(f"{runtime} exited {p.returncode}")
    if runtime == "crispasr":
        result = json.loads(Path("native.json").read_text())
        words = [[w["text"], w["offsets"]["from"] / 1000, w["offsets"]["to"] / 1000]
                 for seg in result["transcription"] for w in seg["words"]]
    elif runtime == "fluidaudio":
        words = [[w, float(a), float(b)] for a, b, w in
                 re.findall(r"^\[\s*([\d.]+) -\s*([\d.]+)\]\s+(.+)$", p.stdout, re.M)]
    else:
        words = json.loads(out.read_text())
    return words, elapsed


def fixture(name, samples):
    with wave.open(name, "wb") as f:
        f.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        f.writeframes(samples.tobytes())
    Path(name + ".f32").write_bytes(array.array("f", (v/32768 for v in samples)).tobytes())


download("https://raw.githubusercontent.com/ggml-org/whisper.cpp/1cffd26ecde93c58913779ba22f66c90afc60ebd/samples/jfk.wav",
         Path("jfk.wav"), 352078, "59dfb9a4acb36fe2a2affc14bacbee2920ff435cb13cc314a08c13f66ba7860e")
data = json.loads(Path("weights.json").read_text())[runtime]
for path, size, digest in data["files"]:
    download(f"https://huggingface.co/{data['repo']}/resolve/{data['rev']}/{path}",
             Path("model", path), size, digest)
print(f"Verified {len(data['files'])} files, {sum(f[1] for f in data['files'])} bytes", flush=True)
with wave.open("jfk.wav", "rb") as wav:
    assert (wav.getnchannels(), wav.getframerate(), wav.getsampwidth()) == (1, 16000, 2)
    audio = array.array("h", wav.readframes(wav.getnframes()))
pause = array.array("h", [0]) * 32000
cases = [("speech", audio, 1), ("speech-repeat", audio, 1),
         ("quiet", array.array("h", (round(x * .016) for x in audio)), 1),
         ("long", (audio + pause) * 3 + audio, 4)]
def measure(label, samples, repetitions):
    file = label + ".wav"
    fixture(file, samples)
    words, elapsed = transcribe(file)
    duration = len(samples) / 16000
    print(json.dumps({"case": label, "seconds": round(elapsed, 3), "audio_seconds": duration,
                      "first": words[:3], "last": words[-3:], "words": len(words)}), flush=True)
    assert words and all(w.strip() and math.isfinite(a) and math.isfinite(b) and 0 <= a < b <= duration + .05 for w,a,b in words)
    assert all(a[1] <= b[1] for a,b in zip(words, words[1:]))
    expected = reference * repetitions
    actual = re.findall(r"[a-z]+", " ".join(w[0] for w in words).lower())
    wer = edit_distance(expected, actual) / len(expected)
    print(f"{label}: WER {wer:.2%}, real-time factor {elapsed/duration:.3f}", flush=True)
    assert wer < .2 and words[-1][2] > duration - 3


failures = []
for case in cases:
    try:
        measure(*case)
    except AssertionError:
        failures.append(case[0])


def letters(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


for sample in json.loads(Path("fixtures.json").read_text()):
    lang = sample["language"]
    path = Path(f"fleurs-{lang}.wav")
    download(sample["url"], path, sample["size"], sample["sha256"])
    with wave.open(str(path), "rb") as f:
        duration = f.getnframes() / f.getframerate()
    words, elapsed = transcribe(path, lang)
    expected = letters(sample["reference"])
    actual = letters("".join(w[0] for w in words))
    cer = edit_distance(expected, actual) / len(expected)
    times_ok = bool(words) and all(0 <= a < b <= duration + .05 for _, a, b in words)
    ordered = all(a[1] <= b[1] for a, b in zip(words, words[1:]))
    print(json.dumps({"language": lang, "reference_cer": round(cer, 3), "words": len(words),
                      "audio_seconds": duration, "wall_seconds": round(elapsed, 3),
                      "in_bounds": times_ok, "ordered": ordered}, ensure_ascii=False), flush=True)
    if not ordered or not times_ok or cer > .40:
        failures.append(lang)
if failures:
    raise ValueError(f"Reference or timing check failed for {failures}")
