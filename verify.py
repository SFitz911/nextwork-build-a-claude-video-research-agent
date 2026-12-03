"""Check the evidence trail without trusting the reports: every platform recorded, evidence files present and sized right, quotes verbatim, three ideas."""
import glob, json, os, re, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
def dur(p): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)
creators = sorted(d for d in os.listdir("creators") if os.path.isdir(f"creators/{d}")); assert creators == ["blender", "nasa"], creators
for c in creators:
    av = json.load(open(f"creators/{c}/availability.json"))["sources"]
    assert sorted(s["platform"] for s in av) == ["facebook", "instagram", "tiktok", "youtube"], f"{c}: need all four platforms"
    assert all(s["status"] in ("available", "unavailable") and s["reason"] for s in av)
    ok = [s for s in av if s["status"] == "available"]; assert ok, f"{c}: nothing available"
    for s in ok:
        d = f"creators/{c}/evidence/{s['platform']}-{s['id']}"
        for f in ("clip.mp4", "meta.json", "shot.jpg", "transcript.txt"): assert os.path.getsize(f"{d}/{f}") > 100 or f == "transcript.txt", f"{d}/{f}"
        assert glob.glob(f"{d}/audio.*") and dur(f"{d}/clip.mp4") <= 30.5 and os.path.getsize(f"{d}/clip.mp4") < 5e6
        meta = json.load(open(f"{d}/meta.json")); assert {"title", "uploader", "url"} <= set(meta)
        tr = open(f"{d}/transcript.txt").read(); body = "\n".join(l for l in tr.splitlines() if not l.startswith("#"))
        card = open(f"creators/{c}/cards/{s['platform']}-{s['id']}.md").read()
        for q in re.findall(r'^- \[[^\]]+\] "(.+)"$', card, re.M): assert q in body, f"{c}: quote not verbatim in transcript: {q}"
    unavailable = [s["platform"] for s in av if s["status"] == "unavailable"]
    print(c, "available:", [s["platform"] for s in ok], "unavailable:", unavailable)
rep = open("creators/nasa/REPORT.md").read(); ideas = rep.split("## Three video ideas")[1].split("\n## ")[0]
assert len(re.findall(r"^\d\. ", ideas, re.M)) == 3 and "COMBINED" not in rep[:10]
assert os.path.exists("creators/COMBINED.md") and os.path.exists(".claude/skills/video-research/SKILL.md")
print("VIDEO AGENT OK")
