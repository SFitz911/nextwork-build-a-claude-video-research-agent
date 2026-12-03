"""Build one evidence card per available source: cards/<platform>-<id>.md.

Inputs per source, all under creators/<name>/:
  evidence/<platform>-<id>/meta.json and transcript.txt  (from fetch.py)
  notes/<platform>-<id>.json                             (written by the agent
      after reviewing the evidence: what_happens, quotes, takeaway)
  sources.json                                           (copied by probe.py)

Every key quote must appear verbatim inside a transcript cue. The script finds
the cue, copies its exact text and its timestamp from transcript.txt, and
refuses to build the card if a quote is not found. Sources with no English
captions must have an empty quote list.

Writes creators/<name>/cards/<platform>-<id>.md.

Usage: python3 -I agent/cards.py CREATOR
  e.g. python3 -I agent/cards.py nasa
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (CreatorPaths, require_file,  # noqa: E402
                    TRANSCRIPT_NONE, TRANSCRIPT_PLATFORM, TRANSCRIPT_STT)

CARD_LINE = re.compile(r"^\[(\d{2}:\d{2}\.\d{2}) - (\d{2}:\d{2}\.\d{2})\] (.*)$")


def load_cues(transcript_path):
    """Return list of (start_str, end_str, text) for cue lines."""
    cues = []
    with open(transcript_path, encoding="utf-8") as fh:
        for line in fh:
            m = CARD_LINE.match(line.rstrip("\n"))
            if m:
                cues.append((m.group(1), m.group(2), m.group(3)))
    return cues


def find_quote(quote, cues):
    for start, end, text in cues:
        if quote in text:
            return start, end, text
    return None


def card_for(rec, src, notes, evidence_dir):
    platform, sid = rec["platform"], rec["id"]
    dirname = f"{platform}-{sid}"
    ev = os.path.join(evidence_dir, dirname)
    with open(os.path.join(ev, "meta.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    cues = load_cues(os.path.join(ev, "transcript.txt"))
    caps = meta["captions"]["status"]
    # Evidence written before the speech-to-text fallback has no "transcript" block.
    source = meta.get("transcript", {}).get(
        "source", TRANSCRIPT_PLATFORM if caps.startswith("en-") else TRANSCRIPT_NONE)
    has_words = source in (TRANSCRIPT_PLATFORM, TRANSCRIPT_STT)

    quotes = notes.get("quotes", [])
    if not has_words and quotes:
        raise ValueError("quotes given but the transcript has no words (no captions, no speech)")
    quote_lines = []
    for q in quotes:
        found = find_quote(q, cues)
        if found is None:
            raise ValueError(f"quote not found verbatim in transcript: {q!r}")
        start, end, text = found
        quote_lines.append(f"- [{start} - {end}] \"{q}\"")

    if source == TRANSCRIPT_PLATFORM:
        caption_note = f"English captions: {caps} (platform-provided, {meta['captions']['cues_in_clip']} cue(s) in clip)"
    elif source == TRANSCRIPT_STT:
        speech = "speech detected" if meta["transcript"].get("speech_detected") else "no speech detected"
        caption_note = (f"Transcript: MACHINE SPEECH-TO-TEXT (whisper tiny.en), NOT platform captions; "
                        f"{speech}. Platform captions: {caps}.")
    else:
        caption_note = "English captions: none, and no speech-to-text result. No transcript text exists, so no quotes are given."

    license_val = meta["license"] or "not reported by yt-dlp metadata"
    lines = [
        f"# Evidence card: {platform} / {meta['title']}",
        "",
        "## Source",
        f"- Platform: {platform}",
        f"- Creator: {src.get('creator', 'unknown')} (uploader on platform: {meta['uploader']})",
        f"- URL: {meta['url']}",
        f"- Title: {meta['title']}",
        f"- Upload date: {meta['upload_date'] or 'unknown'}",
        f"- Source duration: {meta['source_duration_s']} s",
        f"- License: {license_val}",
        f"- Why this source: {src.get('why', '')}",
        f"- {caption_note}",
        "",
        "## What happens",
        notes["what_happens"],
        "",
        "## Key quotes (verbatim from transcript.txt)",
    ]
    if quote_lines:
        lines += quote_lines
    elif has_words:
        lines.append("- None selected.")
    else:
        lines.append("- None. There is no transcript text to quote from.")
    lines += [
        "",
        "## Takeaway",
        notes["takeaway"],
        "",
        "## Evidence files",
        f"- Clip (first {meta['clip']['duration_s']} s, {meta['clip']['height_px']}p): [clip.mp4](../evidence/{dirname}/clip.mp4)",
        f"- Screenshot (middle of clip): [shot.jpg](../evidence/{dirname}/shot.jpg)",
        f"- Audio: [audio.m4a](../evidence/{dirname}/audio.m4a)",
        f"- Metadata: [meta.json](../evidence/{dirname}/meta.json)",
        f"- Transcript: [transcript.txt](../evidence/{dirname}/transcript.txt)",
        "",
    ]
    return dirname, "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("creator", help="creator name, e.g. nasa")
    args = ap.parse_args()

    paths = CreatorPaths(args.creator)
    require_file(paths.availability,
                 f"run probe.py and fetch.py for '{paths.creator}' first")
    require_file(paths.sources, "sources.json is copied in by probe.py")
    with open(paths.availability, encoding="utf-8") as fh:
        avail = json.load(fh)["sources"]
    with open(paths.sources, encoding="utf-8") as fh:
        sources = {(s["platform"], s["id"]): s for s in json.load(fh)}
    os.makedirs(paths.cards, exist_ok=True)

    failures = 0
    for rec in avail:
        if rec.get("status") != "available":
            continue
        dirname = f"{rec['platform']}-{rec['id']}"
        try:
            notes_path = os.path.join(paths.notes, f"{dirname}.json")
            if not os.path.isfile(notes_path):
                raise FileNotFoundError(
                    f"no notes file at {notes_path}; write it after reviewing "
                    "the evidence, then re-run cards.py")
            with open(notes_path, encoding="utf-8") as fh:
                notes = json.load(fh)
            src = sources.get((rec["platform"], rec["id"]), {})
            name, text = card_for(rec, src, notes, paths.evidence)
            with open(os.path.join(paths.cards, f"{name}.md"), "w", encoding="utf-8") as fh:
                fh.write(text)
            print(f"OK   {paths.creator}/cards/{name}.md")
        except Exception as exc:  # keep going across sources
            failures += 1
            print(f"FAIL {dirname}: {type(exc).__name__}: {exc}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
