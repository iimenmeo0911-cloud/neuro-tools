import hashlib
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_MD = HERE / "英語フレーズ帳.md"
DEFAULT_OUT = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/英語音声"

EN_VOICE = "Samantha"
JA_VOICE = "Kyoko"
NORMAL_RATE = 180
SLOW_RATE = 135
JA_RATE = 200
SAMPLE_RATE = 22050
CATEGORY_ORDER = ["声かけ", "専門会話", "日常"]
KINDS = ["聞き流し", "シャドーイング"]
CACHE_NAME = ".作成記録.json"


def parse_phrases(md_text):
    rows = []
    for line in md_text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 3 or cells[0] in ("分類", "") or set(cells[0]) <= set("-: "):
            continue
        category, ja, en = cells[0], cells[1], cells[2]
        if not ja or not en:
            continue
        rows.append({"category": category, "ja": ja, "en": en})
    return rows


def _say(text, voice, rate, path):
    subprocess.run(["say", "-v", voice, "-r", str(rate), "-o", str(path), text], check=True)
    pcm = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-"],
        check=True,
        capture_output=True,
    ).stdout
    return pcm, len(pcm) / 2 / SAMPLE_RATE


def _silence(seconds):
    return b"\x00\x00" * int(SAMPLE_RATE * seconds)


def _write_mp3(frames, mp3_path, tmp):
    wav_path = Path(tmp) / "all.wav"
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(b"".join(frames))
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path), "-b:a", "96k", str(mp3_path)],
        check=True,
    )


def _repeat_gap(seconds):
    return seconds * 1.3 + 1.0


def category_signature(rows):
    settings = [EN_VOICE, JA_VOICE, NORMAL_RATE, SLOW_RATE, JA_RATE, SAMPLE_RATE]
    data = json.dumps([settings, [[r["ja"], r["en"]] for r in rows]], ensure_ascii=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def is_up_to_date(paths, signature, cache):
    return all(p.exists() and cache.get(p.name) == signature for p in paths)


def build(md_path=DEFAULT_MD, out_dir=DEFAULT_OUT, force=False):
    rows = parse_phrases(Path(md_path).read_text(encoding="utf-8"))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_path = out_dir / CACHE_NAME
    try:
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    categories = [c for c in CATEGORY_ORDER if any(r["category"] == c for r in rows)]
    categories += [c for c in dict.fromkeys(r["category"] for r in rows) if c not in categories]
    made = []
    with tempfile.TemporaryDirectory() as tmp:
        clip = Path(tmp) / "clip.aiff"
        for n, cat in enumerate(categories, 1):
            cat_rows = [r for r in rows if r["category"] == cat]
            sig = category_signature(cat_rows)
            paths = [out_dir / f"{n}_{cat}_{kind}.mp3" for kind in KINDS]
            if not force and is_up_to_date(paths, sig, cache):
                continue
            listen, shadow = [], []
            for r in cat_rows:
                ja, _ = _say(r["ja"], JA_VOICE, JA_RATE, clip)
                en, en_sec = _say(r["en"], EN_VOICE, NORMAL_RATE, clip)
                slow, _ = _say(r["en"], EN_VOICE, SLOW_RATE, clip)
                gap = _silence(_repeat_gap(en_sec))
                listen += [ja, _silence(1.0), en, gap, en, _silence(2.0)]
                for _ in range(2):
                    shadow += [slow, _silence(0.8), en, gap]
                shadow.append(_silence(1.5))
            for path, frames in zip(paths, (listen, shadow)):
                _write_mp3(frames, path, tmp)
                cache[path.name] = sig
                made.append(path)
            cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    return made


if __name__ == "__main__":
    force = "--all" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--all"]
    made = build(*args, force=force)
    for p in made:
        print(p)
    if not made:
        print("変更なし（作り直した音声はありません）")
