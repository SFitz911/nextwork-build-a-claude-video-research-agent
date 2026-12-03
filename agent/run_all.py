"""Run the collection stages for one creator: probe -> fetch.

cards.py is NOT run here. It needs notes/<platform>-<id>.json files that the
agent writes by reading the evidence after fetch.py finishes, so it is run
as a separate step afterwards.

Each stage runs as its own process, so a failing source is reported by the
stage that handled it and the later stage still runs on whatever is available.

Usage: python3 -I agent/run_all.py CREATOR SOURCES_FILE
  e.g. python3 -I agent/run_all.py nasa /path/to/nasa-sources.json
"""
import argparse
import os
import subprocess
import sys

AGENT = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("creator", help="creator name, e.g. nasa")
    ap.add_argument("sources", help="JSON list of sources for this creator")
    args = ap.parse_args()

    stages = [
        ["probe.py", args.creator, args.sources],
        ["fetch.py", args.creator],
    ]
    exit_codes = {}
    for stage, *stage_args in stages:
        print(f"\n=== {stage} ===", flush=True)
        proc = subprocess.run([sys.executable, "-I", os.path.join(AGENT, stage), *stage_args])
        exit_codes[stage] = proc.returncode

    print("\n=== summary ===")
    for stage, code in exit_codes.items():
        print(f"{stage}: exit {code}")
    print(f"\nNext: write creators/{args.creator}/notes/<platform>-<id>.json for each "
          f"available source, then run: python3 -I agent/cards.py {args.creator}")
    return 0 if all(c == 0 for c in exit_codes.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
