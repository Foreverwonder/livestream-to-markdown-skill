# -*- coding: utf-8 -*-
"""
gapcheck.py -- Recover silently dropped sliding-window audio segments from Whisper SRTs.

Background
----------
Sliding-window transcription scripts can drop entire windows silently due to:
  1. Energy/VAD gating (low voice ratio skips the window)
  2. Whisper returning empty text or tripping a hallucination/dedup filter

Both leave no trace in the transcript text—only a time gap inside the SRT.
For default win=30s / stride=27s: a ~24s gap = 1 missed window, ~51s = 2, ~78s = 3.

Usage
-----
  python tools/gapcheck.py <full_16k_mono.wav> <merged.srt> --model <openvino_model_dir> [options]

Options
  --out DIR        Output directory (default: <srt_dir>/gapcheck/)
  --model PATH     Whisper OpenVINO model directory (or set WHISPER_MODEL_DIR)
  --lang zh        Transcription language (default: zh)
  --keywords a,b   Optional comma-separated keywords to highlight in summary
  --win / --stride Must match your transcription script (default: 30 / 27)
"""
from __future__ import annotations

import argparse
import os
import re
import time
import wave
import numpy as np

DEFAULT_MODEL = os.environ.get("WHISPER_MODEL_DIR", "")
DEFAULT_KEYWORDS = ""


def sec(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def fmt(t: float) -> str:
    h, r = divmod(int(t), 3600)
    m, s = divmod(r, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def find_skipped_windows(cues: list[tuple[float, float]], win: int, stride: int) -> list[tuple[float, float]]:
    skipped: list[tuple[float, float]] = []
    for i in range(1, len(cues)):
        s0, nxt = cues[i - 1][0], cues[i][0]
        p = s0 + stride
        while p < nxt - 1:
            skipped.append((round(p, 1), round(p + win, 1)))
            p += stride
    return skipped


def main() -> None:
    ap = argparse.ArgumentParser(description="Detect and force-retranscribe dropped Whisper sliding-window gaps.")
    ap.add_argument("wav", help="Path to 16kHz mono 16-bit PCM WAV file")
    ap.add_argument("srt", help="Path to merged SRT subtitle file")
    ap.add_argument("--out", default=None, help="Output directory (default: <srt_dir>/gapcheck)")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="OpenVINO Whisper model path (or set WHISPER_MODEL_DIR)")
    ap.add_argument("--lang", default="zh", help="Language code (default: zh)")
    ap.add_argument("--keywords", default=DEFAULT_KEYWORDS, help="Optional comma-separated keywords to flag")
    ap.add_argument("--win", type=int, default=30, help="Window length in seconds (default: 30)")
    ap.add_argument("--stride", type=int, default=27, help="Stride length in seconds (default: 27)")
    ap.add_argument("--detect-only", action="store_true", help="Only report gap timestamps without loading Whisper")
    a = ap.parse_args()

    SR = 16000
    WIN, STRIDE = a.win, a.stride
    OUT = a.out or os.path.join(os.path.dirname(os.path.abspath(a.srt)), "gapcheck")
    os.makedirs(OUT, exist_ok=True)
    KW = [k.strip() for k in a.keywords.split(",") if k.strip()]

    txt = open(a.srt, encoding="utf-8").read()
    pairs = re.findall(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3}) --> (\d{2}):(\d{2}):(\d{2})[,.](\d{3})", txt)
    cues = [(sec(*p[:4]), sec(*p[4:])) for p in pairs]

    skipped = find_skipped_windows(cues, WIN, STRIDE)
    print(f"Subtitle cues: {len(cues)} -> missed windows: {len(skipped)} ({len(skipped) * WIN / 60:.1f} min)")
    if not skipped:
        print("Timeline is continuous; no missed windows found.")
        return

    if a.detect_only:
        for idx, (s, e) in enumerate(skipped):
            print(f"  gap#{idx:02d}: {fmt(s)} -> {fmt(e)}")
        return

    if not a.model:
        raise SystemExit("Error: provide --model <openvino_model_dir> or set WHISPER_MODEL_DIR (or use --detect-only).")

    w = wave.open(a.wav, "rb")
    assert w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2, "Expected 16kHz / mono / 16-bit WAV"
    audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    w.close()

    slices = []
    for idx, (s, e) in enumerate(skipped):
        i0, i1 = int(s * SR), min(int(e * SR), len(audio))
        fn = os.path.join(OUT, f"gap{idx:02d}_{int(s)}s.wav")
        with wave.open(fn, "wb") as ww:
            ww.setnchannels(1)
            ww.setsampwidth(2)
            ww.setframerate(SR)
            ww.writeframes((audio[i0:i1] * 32767).astype(np.int16).tobytes())
        slices.append((fn, s, e))

    import librosa
    import torch
    from optimum.intel import OVModelForSpeechSeq2Seq
    from transformers import AutoProcessor

    print("Loading OpenVINO Whisper model...")
    t0 = time.time()
    model = OVModelForSpeechSeq2Seq.from_pretrained(a.model, device="GPU")
    processor = AutoProcessor.from_pretrained(a.model)
    forced = processor.get_decoder_prompt_ids(language=a.lang, task="transcribe")
    print(f"Model ready ({time.time() - t0:.1f}s)\n")

    report = []
    for fn, s, e in slices:
        au, _ = librosa.load(fn, sr=SR)
        out = []
        for pos in range(0, max(1, len(au) - SR * WIN + 1), SR * STRIDE):
            chunk = au[pos:pos + SR * WIN]
            if len(chunk) < SR * WIN:
                chunk = np.pad(chunk, (0, SR * WIN - len(chunk)))
            inp = processor(chunk, sampling_rate=SR, return_tensors="pt")
            with torch.no_grad():
                ids = model.generate(inp.input_features, forced_decoder_ids=forced, max_new_tokens=444)
            t = processor.batch_decode(ids, skip_special_tokens=True)[0].strip()
            if t and not (len(t) > 40 and t.count("哈") > len(t) * 0.6):
                out.append(t)
        joined = "".join(out)
        report.append((s, e, joined))
        print(f"[{fmt(s)}] {len(joined)} chars\n   {joined[:400]}\n")

    report_path = os.path.join(OUT, "gapcheck_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("Dropped Windows - Force-Retranscribed Output\n" + "=" * 50 + "\n\n")
        for s, e, t in report:
            f.write(f"[{fmt(s)} -> {fmt(e)}]\n{t}\n\n")

    if KW:
        hits = [(s, t) for s, e, t in report if any(k in t for k in KW)]
        print("=" * 50)
        print(f"Windows matching keywords {KW}: {len(hits)}")
        for s, t in hits:
            print(f"  [{fmt(s)}] {t[:200]}")
    print(f"\nReport saved to: {report_path}")


if __name__ == "__main__":
    main()
