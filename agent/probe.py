"""Check every source in sources.json and record availability.

For each source, runs `yt-dlp --skip-download --dump-json` (metadata only, no
media download, no cookies, no logins). A failure in one source is recorded
and never stops the batch. Writes creators/<name>/availability.json, copies the
sources file to creators/<name>/sources.json (later stages read it), and prints
a table.

Usage: python3 -I agent/probe.py CREATOR SOURCES_FILE
  e.g. python3 -I agent/probe.py nasa /path/to/nasa-sources.json
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CreatorPaths, require_file  # noqa: E402

YTDLP_TIMEOUT = 240


def last_error_line(stderr: str) -> str:
    lines = [ln.strip() for ln in stderr.splitlines() if ln.strip()]
    errs = [ln for ln in lines if ln.startswith("ERROR:")]
    text = (errs or lines or ["unknown error (no output from yt-dlp)"])[-1]
    text = text.replace("ERROR: ", "", 1)
    return text[:300]


def check_source(src: dict) -> dict:
    record = {
        "platform": src["platform"],
        "id": src["id"],
        "url": src["url"],
        "status": "unavailable",
        "reason": "",
        "title": None,
        "uploader": None,
        "duration": None,
        "upload_date": None,
        "license": None,
        "has_en_captions": False,
        "has_en_manual_captions": False,
    }
    cmd = ["yt-dlp", "--skip-download", "--dump-json", "--no-warnings",
           "--no-playlist", src["url"]]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=YTDLP_TIMEOUT)
    except subprocess.TimeoutExpired:
        record["reason"] = f"yt-dlp timed out after {YTDLP_TIMEOUT}s"
        return record
    except Exception as exc:  # e.g. yt-dlp not installed
        record["reason"] = f"could not run yt-dlp: {type(exc).__name__}: {exc}"
        return record

    if proc.returncode != 0:
        record["reason"] = "yt-dlp: " + last_error_line(proc.stderr)
        return record

    try:
        meta = json.loads(proc.stdout.strip().splitlines()[0])
    except (ValueError, IndexError) as exc:
        record["reason"] = f"could not parse yt-dlp output: {exc}"
        return record

    formats = meta.get("formats") or []
    has_video = any(f.get("vcodec") not in (None, "none") for f in formats)
    if not has_video:
        record["reason"] = "no downloadable video formats were returned"
        return record

    manual = meta.get("subtitles") or {}
    auto = meta.get("automatic_captions") or {}
    en_manual = any(k == "en" or k.startswith("en-") for k in manual)
    en_auto = any(k == "en" or k.startswith("en-") for k in auto)

    record.update({
        "status": "available",
        "reason": "ok",
        "title": meta.get("title"),
        "uploader": meta.get("uploader") or meta.get("channel"),
        "duration": meta.get("duration"),
        "upload_date": meta.get("upload_date"),
        "license": meta.get("license"),
        "has_en_captions": en_manual or en_auto,
        "has_en_manual_captions": en_manual,
    })
    return record


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("creator", help="creator name, e.g. nasa; output goes to creators/<name>/")
    ap.add_argument("sources", help="JSON list of sources: platform, id, url, creator, why")
    args = ap.parse_args()

    paths = CreatorPaths(args.creator)
    require_file(args.sources, "pass the path to a sources JSON file as the second argument")
    os.makedirs(paths.dir, exist_ok=True)
    same = os.path.exists(paths.sources) and os.path.samefile(args.sources, paths.sources)
    if not same:
        shutil.copyfile(args.sources, paths.sources)

    with open(paths.sources, encoding="utf-8") as fh:
        sources = json.load(fh)

    results = []
    for src in sources:
        try:
            rec = check_source(src)
        except Exception as exc:  # belt and braces: never stop the batch
            rec = {"platform": src.get("platform"), "id": src.get("id"),
                   "url": src.get("url"), "status": "unavailable",
                   "reason": f"probe crashed: {type(exc).__name__}: {exc}"}
        results.append(rec)

    payload = {
        "checked_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "sources": results,
    }
    with open(paths.availability, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    print(f"{'PLATFORM':<11}| {'STATUS':<12}| {'DETAIL'}")
    print("-" * 100)
    for rec in results:
        if rec["status"] == "available":
            caps = "EN captions" if rec["has_en_captions"] else "no EN captions"
            detail = f"{rec['title']} ({rec['duration']}s, {caps})"
        else:
            detail = rec["reason"]
        print(f"{str(rec['platform']):<11}| {rec['status']:<12}| {detail}")
    print(f"\nWrote {paths.availability}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
