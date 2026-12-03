#!/usr/bin/env python3
"""Local speech-to-text with faster-whisper (tiny.en, CPU). usage: transcribe.py <audio-or-video> <out.txt>
Decodes with ffmpeg so no extra audio library is needed. Output lines look like: [00:03.2 --> 00:06.8] words"""
import subprocess, sys, numpy as np
from faster_whisper import WhisperModel
def load(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)
def ts(x): return f"{int(x // 60):02d}:{x % 60:04.1f}"
if __name__ == "__main__":
    segs, info = WhisperModel("tiny.en", device="cpu", compute_type="int8").transcribe(load(sys.argv[1]), vad_filter=True)
    lines = [f"[{ts(s.start)} --> {ts(s.end)}] {s.text.strip()}" for s in segs]
    open(sys.argv[2], "w").write("\n".join(lines) + ("\n" if lines else "")); print(f"{len(lines)} segments")
