"""Shared paths and argument checks for the video-research pipeline.

Every stage takes a creator name and writes only inside that creator's folder:

  creators/<name>/
    sources.json        copy of the sources file given to probe.py
    availability.json   probe.py output
    evidence/           fetch.py output (clip, shot, audio, meta, transcript)
    notes/              written by the agent after reviewing evidence (input to cards.py)
    cards/              cards.py output
    tmp/                fetch.py scratch space, removed after each run
"""
import os
import re

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(AGENT_DIR)  # the work/ folder
CREATORS_ROOT = os.path.join(ROOT, "creators")

# Where a transcript.txt's words came from (stored as meta.json "transcript.source").
TRANSCRIPT_PLATFORM = "platform-captions"       # the platform's own English captions
TRANSCRIPT_STT = "machine-stt-whisper-tiny.en"  # local faster-whisper output, not captions
TRANSCRIPT_NONE = "none"                        # no words: no captions and no speech text

_NAME_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")


def normalise_creator(name: str) -> str:
    """Lower-case the name and refuse anything that is not a plain folder name."""
    cleaned = (name or "").strip().lower()
    if not _NAME_RE.fullmatch(cleaned):
        raise SystemExit(
            f"invalid creator name {name!r}: use 1-64 letters, digits, '-' or '_' "
            "(no spaces or slashes)"
        )
    return cleaned


class CreatorPaths:
    """All file and folder locations for one creator."""

    def __init__(self, creator: str):
        self.creator = normalise_creator(creator)
        self.dir = os.path.join(CREATORS_ROOT, self.creator)
        self.sources = os.path.join(self.dir, "sources.json")
        self.availability = os.path.join(self.dir, "availability.json")
        self.evidence = os.path.join(self.dir, "evidence")
        self.notes = os.path.join(self.dir, "notes")
        self.cards = os.path.join(self.dir, "cards")
        self.tmp = os.path.join(self.dir, "tmp")


def require_file(path: str, hint: str) -> None:
    if not os.path.isfile(path):
        raise SystemExit(f"missing {path}\n{hint}")
