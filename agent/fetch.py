"""Fetch evidence for every available source in availability.json.

For each available source this writes evidence/<platform>-<id>/ containing:
  clip.mp4     first 30 s of the source, scaled to 240p, H.264 + AAC
  shot.jpg     one frame from the middle of clip.mp4
  audio.m4a    audio track of clip.mp4
  meta.json    title, uploader, URL, duration, license, upload date, clip span
  transcript.txt
               English platform captions for exactly the clipped span
               (only cues that lie fully inside the span), when those captions
               contain real words. Otherwise, when the clip has no English
               captions, or its captions are only sound tags such as [music],
               the clip's audio is run through agent/transcribe.py (local
               faster-whisper tiny.en) and the header says the text is MACHINE
               SPEECH-TO-TEXT, not platform captions. If no speech is found the
               file says "no speech detected". Text is never invented.

Reads creators/<name>/availability.json and writes into creators/<name>/evidence/.
Downloads go to a fresh temp directory under creators/<name>/tmp/ that is deleted
afterwards. Every evidence file must be under 5 MB; otherwise the source fails.
No cookies, no logins, no bypasses: plain yt-dlp calls on public URLs.

The speech-to-text step runs WHISPER_PYTHON (environment variable) with
agent/transcribe.py. If the variable is unset, the default interpreter below is used.
If speech-to-text fails, the source is still written, with a transcript that says so.

Usage: python3 -I agent/fetch.py CREATOR
  e.g. python3 -I agent/fetch.py nasa
"""
import argparse
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AGENT_DIR)
from common import (CreatorPaths, require_file,  # noqa: E402
                    TRANSCRIPT_NONE, TRANSCRIPT_PLATFORM, TRANSCRIPT_STT)

CLIP_SECONDS = 29.9  # AAC padding adds ~0.03 s, so target under the 30 s cap
MAX_CLIP_SECONDS = 30.0
MAX_FILE_BYTES = 5 * 1024 * 1024
CLIP_START = 0.0
TIMEOUT = 600
TRANSCRIBE_PY = os.path.join(AGENT_DIR, "transcribe.py")
WHISPER_PYTHON = os.environ.get(
    "WHISPER_PYTHON", "python3")
WHISPER_TIMEOUT = 300
# A cue such as "[music]" or "(upbeat music)": nothing in it but a sound tag.
SOUND_TAG = re.compile(r"^\s*(\[[^\]]*\]|\([^)]*\))\s*$")
# transcribe.py output: "[00:03.2 --> 00:06.8] words"
STT_LINE = re.compile(
    r"^\[(\d+):(\d+(?:\.\d+)?)\s*-->\s*(\d+):(\d+(?:\.\d+)?)\]\s?(.*)$")
STT_MODEL_NAME = "whisper tiny.en (faster-whisper, local CPU)"


def run(cmd, timeout=TIMEOUT):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def fmt_ts(seconds: float) -> str:
    minutes, secs = divmod(seconds, 60)
    return f"{int(minutes):02d}:{secs:05.2f}"


def probe_duration(path: str) -> float:
    proc = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", path])
    return float(proc.stdout.strip())


def download_video(url: str, tmpdir: str) -> str:
    template = os.path.join(tmpdir, "source.%(ext)s")
    proc = run(["yt-dlp", "--no-playlist", "--no-warnings",
                "-f", "b[height<=360]/bv*[height<=360]+ba/b",
                "--merge-output-format", "mp4", "-o", template, url])
    if proc.returncode != 0:
        last = [ln for ln in proc.stderr.splitlines() if ln.strip()][-1:]
        raise RuntimeError("video download failed: " + (last[0] if last else "unknown"))
    files = [p for p in glob.glob(os.path.join(tmpdir, "source.*"))
             if not p.endswith((".vtt", ".json3", ".srv3", ".ttml"))]
    if not files:
        raise RuntimeError("video download produced no file")
    return sorted(files)[0]


def download_captions(url: str, tmpdir: str, auto: bool):
    """Return (path_to_json3, kind) for the English track, or (None, None)."""
    flag = "--write-auto-subs" if auto else "--write-subs"
    run(["yt-dlp", "--no-playlist", "--no-warnings", "--skip-download",
         flag, "--sub-langs", "en", "--sub-format", "json3",
         "-o", os.path.join(tmpdir, "source.%(ext)s"), url])
    matches = sorted(glob.glob(os.path.join(tmpdir, "source*.en*.json3")))
    if matches:
        return matches[0], ("en-auto-generated" if auto else "en-manual")
    return None, None


def parse_json3_cues(path: str):
    """Return list of (start_s, end_s, text) from a YouTube-style json3 file."""
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    cues, prev_text = [], None
    for ev in data.get("events", []):
        if "segs" not in ev or "tStartMs" not in ev:
            continue
        text = "".join(seg.get("utf8", "") for seg in ev["segs"])
        text = " ".join(text.split())  # collapse newlines/whitespace
        if not text or text == prev_text:  # skip rolling-caption repeats
            continue
        start = ev["tStartMs"] / 1000.0
        end = (ev["tStartMs"] + ev.get("dDurationMs", 0)) / 1000.0
        cues.append((start, end, text))
        prev_text = text
    return cues


def cues_inside(cues, span_start, span_end):
    """Cues lying fully inside the span, times rebased to the clip, and the count of straddlers."""
    inside, partial = [], 0
    for start, end, text in cues:
        if start >= span_start - 1e-6 and end <= span_end + 1e-6:
            inside.append((start - span_start, end - span_start, text))
        elif end > span_start and start < span_end:
            partial += 1
    return inside, partial


def has_real_words(cues) -> bool:
    """True if at least one cue is more than a sound tag such as [music]."""
    return any(not SOUND_TAG.match(text) for _, _, text in cues)


def build_transcript(cues, span_start, span_end, kind, source_url):
    inside, partial = cues_inside(cues, span_start, span_end)
    lines = [
        f"# Source: {source_url}",
        f"# Captions: English, {kind} (platform-provided captions)",
        f"# Clip span: {fmt_ts(0)} to {fmt_ts(span_end - span_start)} of clip.mp4 "
        f"(source {fmt_ts(span_start)} to {fmt_ts(span_end)})",
        "# Timestamps are relative to the start of clip.mp4.",
        f"# Only cues lying fully inside the clip are listed; {partial} cue(s) that "
        "straddle the clip boundary were left out.",
        "",
    ]
    if not inside:
        lines.append("(no English caption cues fall fully inside the clipped span)")
    for s, e, text in inside:
        lines.append(f"[{fmt_ts(s)} - {fmt_ts(e)}] {text}")
    return "\n".join(lines) + "\n", len(inside)


def run_speech_to_text(audio_path, tmpdir):
    """Run agent/transcribe.py on the clip audio. Returns [(start_s, end_s, text)] of speech
    segments (sound-tag-only segments are dropped). Raises RuntimeError on failure."""
    out_path = os.path.join(tmpdir, "stt.txt")
    proc = subprocess.run(
        [WHISPER_PYTHON, "-I", TRANSCRIBE_PY, audio_path, out_path],
        capture_output=True, text=True, timeout=WHISPER_TIMEOUT)
    if proc.returncode != 0:
        last = [ln for ln in proc.stderr.splitlines() if ln.strip()][-1:]
        raise RuntimeError("transcribe.py exited with an error: "
                           + (last[0] if last else f"exit code {proc.returncode}"))
    if not os.path.isfile(out_path):
        raise RuntimeError("transcribe.py wrote no output file")
    segments = []
    with open(out_path, encoding="utf-8") as fh:
        for line in fh:
            m = STT_LINE.match(line.strip())
            if not m:
                continue
            text = " ".join(m.group(5).split())
            if not text or SOUND_TAG.match(text):
                continue
            start = int(m.group(1)) * 60 + float(m.group(2))
            end = int(m.group(3)) * 60 + float(m.group(4))
            segments.append((start, end, text))
    return segments


def speech_transcript(segments, source_url, span_end, platform_note):
    """transcript.txt for machine speech-to-text. Same cue lines as platform captions, so
    cards.py can still check quotes verbatim, but the header says where the words came from."""
    lines = [
        f"# Source: {source_url}",
        "# Text source: MACHINE SPEECH-TO-TEXT, " + STT_MODEL_NAME + ". NOT platform captions.",
        "# The words were generated from the clip's audio.m4a by a local model. They may",
        "# contain errors and were not checked against the platform's own captions.",
        f"# Platform captions: {platform_note}",
        f"# Clip span: {fmt_ts(0)} to {fmt_ts(span_end)} of clip.mp4",
        "# Timestamps are relative to the start of clip.mp4.",
        "",
    ]
    if not segments:
        lines.append("no speech detected")
    for start, end, text in segments:
        lines.append(f"[{fmt_ts(start)} - {fmt_ts(end)}] {text}")
    return "\n".join(lines) + "\n"


def no_transcript(source_url, span_end, platform_note, stt_note):
    """transcript.txt when there are no platform words and speech-to-text could not run."""
    return (
        f"# Source: {source_url}\n"
        f"# Captions: {platform_note}\n"
        f"# Clip span: {fmt_ts(0)} to {fmt_ts(span_end)} of clip.mp4\n"
        f"#\n"
        f"# NO TRANSCRIPT AVAILABLE. No text was generated or inferred.\n"
        f"# Machine speech-to-text was not run successfully: {stt_note}\n"
    )


def make_clip(src_video, clip_path, duration):
    proc = run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(CLIP_START),
                "-i", src_video, "-t", str(CLIP_SECONDS),
                "-map", "0:v:0", "-map", "0:a:0?",
                "-vf", "scale=-2:240", "-c:v", "libx264", "-preset", "veryfast",
                "-crf", "32", "-c:a", "aac", "-b:a", "96k",
                "-movflags", "+faststart", clip_path])
    if proc.returncode != 0 or not os.path.exists(clip_path):
        raise RuntimeError("ffmpeg clip failed: " + proc.stderr.strip()[-300:])


def make_shot(clip_path, shot_path, clip_len):
    mid = clip_len / 2.0
    proc = run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{mid:.3f}",
                "-i", clip_path, "-frames:v", "1", "-q:v", "4", shot_path])
    if proc.returncode != 0 or not os.path.exists(shot_path):
        raise RuntimeError("ffmpeg screenshot failed: " + proc.stderr.strip()[-300:])


def make_audio(clip_path, audio_path):
    proc = run(["ffmpeg", "-y", "-loglevel", "error", "-i", clip_path, "-vn",
                "-c:a", "aac", "-b:a", "96k", audio_path])
    if proc.returncode != 0 or not os.path.exists(audio_path):
        raise RuntimeError("ffmpeg audio failed: " + proc.stderr.strip()[-300:])


def iso_date(yyyymmdd):
    if not yyyymmdd or len(yyyymmdd) != 8:
        return None
    return f"{yyyymmdd[:4]}-{yyyymmdd[4:6]}-{yyyymmdd[6:]}"


def fetch_one(rec: dict, evidence_root: str, tmp_root: str) -> dict:
    platform, sid, url = rec["platform"], rec["id"], rec["url"]
    out_dir = os.path.join(evidence_root, f"{platform}-{sid}")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(tmp_root, exist_ok=True)
    tmpdir = tempfile.mkdtemp(prefix=f"{platform}-{sid}-", dir=tmp_root)
    try:
        src_video = download_video(url, tmpdir)
        clip_path = os.path.join(out_dir, "clip.mp4")
        make_clip(src_video, clip_path, rec.get("duration"))
        clip_len = probe_duration(clip_path)
        if clip_len > MAX_CLIP_SECONDS:
            raise RuntimeError(f"clip is {clip_len:.2f}s, over the 30 s limit")
        span_end = CLIP_START + clip_len

        make_shot(clip_path, os.path.join(out_dir, "shot.jpg"), clip_len)
        make_audio(clip_path, os.path.join(out_dir, "audio.m4a"))

        # Captions: prefer manual English; fall back to auto-generated English.
        cap_path, kind = download_captions(url, tmpdir, auto=False)
        if cap_path is None:
            cap_path, kind = download_captions(url, tmpdir, auto=True)
        cues = parse_json3_cues(cap_path) if cap_path is not None else []
        inside, _ = cues_inside(cues, CLIP_START, span_end)
        kept = len(inside)
        caption_status = kind if cap_path is not None else "none-en"

        if cap_path is not None and has_real_words(inside):
            # Platform captions with real words are the preferred source.
            transcript, kept = build_transcript(cues, CLIP_START, span_end, kind, url)
            transcript_source = TRANSCRIPT_PLATFORM
            speech_detected = True  # the captions carry real words
        else:
            # No English captions, or only sound tags: fall back to local speech-to-text.
            if cap_path is None:
                platform_note = "none. yt-dlp found no English subtitle or caption track."
            else:
                platform_note = (f"{kind}, but the captions inside the clip hold only sound "
                                 "tags such as [music], with no words.")
            try:
                segments = run_speech_to_text(
                    os.path.join(out_dir, "audio.m4a"), tmpdir)
                transcript = speech_transcript(segments, url, span_end, platform_note)
                transcript_source = TRANSCRIPT_STT
                speech_detected = bool(segments)
            except Exception as exc:  # the source is still written, with an explicit note
                transcript = no_transcript(url, span_end, platform_note,
                                           f"{type(exc).__name__}: {exc}")
                transcript_source = TRANSCRIPT_NONE
                speech_detected = False
        with open(os.path.join(out_dir, "transcript.txt"), "w", encoding="utf-8") as fh:
            fh.write(transcript)

        meta = {
            "platform": platform,
            "id": sid,
            "title": rec.get("title"),
            "uploader": rec.get("uploader"),
            "url": url,
            "source_duration_s": rec.get("duration"),
            "license": rec.get("license") or None,
            "license_note": ("not reported by yt-dlp metadata for this video"
                             if not rec.get("license") else None),
            "upload_date": iso_date(rec.get("upload_date")),
            "clip": {
                "file": "clip.mp4",
                "start_s": CLIP_START,
                "duration_s": round(clip_len, 3),
                "height_px": 240,
            },
            "captions": {
                "status": caption_status,
                "transcript_file": "transcript.txt",
                "cues_in_clip": kept,
            },
            "transcript": {
                # platform-captions | machine-stt-whisper-tiny.en | none
                "source": transcript_source,
                "speech_detected": speech_detected,
                "note": ("platform English captions" if transcript_source == TRANSCRIPT_PLATFORM
                         else "machine speech-to-text (whisper tiny.en), not platform captions"
                         if transcript_source == TRANSCRIPT_STT
                         else "no words: no usable captions and no speech-to-text result"),
            },
            "files": ["clip.mp4", "shot.jpg", "audio.m4a", "meta.json", "transcript.txt"],
            "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        }
        with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as fh:
            json.dump(meta, fh, indent=2, ensure_ascii=False)
            fh.write("\n")

        # Size guard: every downloaded/derived file must be under 5 MB.
        for name in meta["files"]:
            size = os.path.getsize(os.path.join(out_dir, name))
            if size >= MAX_FILE_BYTES:
                raise RuntimeError(f"{name} is {size} bytes, over the 5 MB limit")
        return {"id": f"{platform}-{sid}", "ok": True,
                "detail": (f"clip {clip_len:.1f}s, captions: {caption_status}, "
                           f"transcript: {transcript_source}"
                           + (" (no speech detected)"
                              if transcript_source == TRANSCRIPT_STT and not speech_detected
                              else ""))}
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("creator", help="creator name, e.g. nasa (run probe.py first)")
    args = ap.parse_args()

    paths = CreatorPaths(args.creator)
    require_file(paths.availability,
                 f"run probe.py for '{paths.creator}' first: "
                 f"python3 -I agent/probe.py {paths.creator} SOURCES_FILE")
    with open(paths.availability, encoding="utf-8") as fh:
        avail = json.load(fh)["sources"]
    os.makedirs(paths.evidence, exist_ok=True)

    failures = 0
    for rec in avail:
        label = f"{rec['platform']}-{rec['id']}"
        if rec.get("status") != "available":
            print(f"SKIP {label}: unavailable ({rec.get('reason')})")
            continue
        try:
            res = fetch_one(rec, paths.evidence, paths.tmp)
            print(f"OK   {label}: {res['detail']}")
        except Exception as exc:  # one failing source never stops the batch
            failures += 1
            print(f"FAIL {label}: {type(exc).__name__}: {exc}")
    shutil.rmtree(paths.tmp, ignore_errors=True)
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
