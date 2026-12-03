---
name: video-research
description: Research a creator's public videos or posts across YouTube, Instagram, TikTok and Facebook. Use when the user asks to research, analyse, or collect evidence on a creator's videos (for example "research NASA's videos", "video research on <creator>", "make evidence cards for <creator>"). Probes which sources are reachable, saves a 30-second clip, screenshot, audio and a transcript for each (platform English captions, or a local machine speech-to-text transcript when the captions have no words), and builds evidence cards whose quotes are checked verbatim against the transcript. Output goes to creators/<name>/.
---

# Video research

Collects public evidence about one creator: which sources are reachable, a short
clip and frame from each, the platform's own English captions, and an evidence
card per source. Works for any creator. Each creator gets one folder,
`creators/<name>/`, under the work folder (the folder that contains `agent/`).

Run every command from the work folder. Use `python3 -I` for every script.

## Inputs

1. **Creator name.** A plain slug: letters, digits, `-` or `_`, for example `nasa`.
   It is lower-cased, and anything with spaces or slashes is rejected.
2. **Sources file.** A JSON list in which each item has these keys:
   ```json
   [
     {
       "platform": "youtube",
       "id": "WeA7edXsU40",
       "url": "https://www.youtube.com/watch?v=WeA7edXsU40",
       "creator": "NASA",
       "why": "Why this source is relevant, in one or two sentences."
     }
   ]
   ```
   `platform` is one of `youtube`, `instagram`, `tiktok` or `facebook`. `id` is
   used in folder names, so keep it filename-safe. Only public URLs are used.
   If the user has not given a sources file, make one from the URLs they provided,
   or ask for them. Do not guess post URLs.

## Steps, in order

1. **Probe.** Checks each source with yt-dlp, metadata only, and writes
   `creators/<name>/availability.json`. It also copies the sources file to
   `creators/<name>/sources.json`:
   ```
   python3 -I agent/probe.py <name> <sources-file>
   ```

2. **Fetch.** For each available source, writes `creators/<name>/evidence/<platform>-<id>/`
   with `clip.mp4` (first 29.9 s, 240p), `shot.jpg` (middle frame), `audio.m4a`,
   `meta.json` and `transcript.txt`:
   ```
   python3 -I agent/fetch.py <name>
   ```
   Steps 1 and 2 can also be run together with
   `python3 -I agent/run_all.py <name> <sources-file>`. It does not run cards.

   **Transcript source, in order of preference:**
   - **Platform English captions** (manual first, then auto-generated), kept only
     when the cues inside the clip contain real words. The header says
     `Captions: English, <kind> (platform-provided captions)`.
   - **Machine speech-to-text fallback.** Used when the clip has no English captions,
     or when its captions hold only sound tags such as `[music]`. fetch.py runs
     `agent/transcribe.py` (faster-whisper `tiny.en`, local CPU) on the clip's
     `audio.m4a`. The header says `Text source: MACHINE SPEECH-TO-TEXT ... NOT platform
     captions`. If the model finds no speech, the body reads `no speech detected`.
     The words are never invented.
   - **No transcript.** If there are no usable captions and speech-to-text fails,
     `transcript.txt` says so. The source is still written.

   The speech-to-text step runs the interpreter named by the `WHISPER_PYTHON`
   environment variable. It defaults to `python3`.
   To use another interpreter, set the variable for the fetch run, for example
   `WHISPER_PYTHON=/path/to/python python3 -I agent/fetch.py <name>`. That interpreter needs
   faster-whisper and numpy, and ffmpeg must be on the PATH. Speech-to-text runs only when
   a clip has no usable captions, so re-running fetch with a new interpreter is needed to
   replace an existing machine transcript.
   `meta.json` records the result under `transcript.source`
   (`platform-captions`, `machine-stt-whisper-tiny.en` or `none`) and
   `transcript.speech_detected`.

3. **Write notes (by the agent, not a script).** For each available source, read
   `transcript.txt`, `meta.json` and `shot.jpg`. Then write
   `creators/<name>/notes/<platform>-<id>.json` (create the `notes/` folder first):
   ```json
   {
     "what_happens": "What the clip shows, in plain sentences. Say which parts come from captions and which from the frames.",
     "quotes": ["An exact line copied from transcript.txt"],
     "takeaway": "What this clip supports, and what it does not."
   }
   ```
   Rules for notes:
   - Every quote must be copied exactly from one caption cue in `transcript.txt`.
     `cards.py` rejects any quote that is not found verbatim.
   - Check `transcript.source` in `meta.json` before choosing quotes:
     - `platform-captions`: quote platform caption cues as usual.
     - `machine-stt-whisper-tiny.en`: quotes may be copied from the speech-to-text
       cues, but say in `what_happens` that the words are machine speech-to-text,
       not captions, and may contain errors. If the transcript says
       `no speech detected`, `quotes` must be `[]`.
     - `none`: `quotes` must be `[]`. Say that no transcript text is available.
   - Never invent spoken words. Say when speech is unknown.
   - Do not claim anything the clip, captions or metadata do not show.

4. **Cards.** Builds `creators/<name>/cards/<platform>-<id>.md` from the notes,
   evidence and sources file:
   ```
   python3 -I agent/cards.py <name>
   ```
   Run this only after every available source has a notes file. A missing notes
   file is reported as a FAIL for that source.

5. **Report (optional, when the user wants a summary).** Write
   `creators/<name>/REPORT.md` with the source status table (available or not,
   with reasons), cross-platform findings, and limits. The limits should include
   sample size, the 29.9 s clip span, and the licence. yt-dlp often reports no
   licence, and the card says so.

## Rules

- **Never** bypass access controls. No cookies, logins, or proxies. If a source
  fails with "Unable to extract" or "Unsupported URL", record it as unavailable
  with the reason and move on.
- **Never** hand-edit `cards/`, `evidence/` or `availability.json`. Re-run the
  script that produces them.
- **Do not** run cards before notes exist.
- Re-running probe overwrites `availability.json`. Re-running fetch overwrites
  the evidence for available sources. Notes are kept, but check that each quote
  still matches the transcript after a re-fetch.
- Every evidence file must be under 5 MB. fetch.py enforces this and fails the source if not.
- Evidence covers only the first 29.9 s of each source. Say so in any summary.
- Speech-to-text output is machine-generated (whisper tiny.en, a small model). Always
  label it as such, and never present it as platform captions.
- Licence: yt-dlp rarely reports one. Tell the user to check the creator's
  media-use guidelines before reusing any footage.

## Files

- `agent/common.py`: shared paths, creator-name checks, and transcript source names.
- `agent/probe.py`, `agent/fetch.py`, `agent/cards.py`: the three stages above.
- `agent/transcribe.py`: speech-to-text used by the fetch fallback. Run as
  `<WHISPER_PYTHON> agent/transcribe.py <audio> <out.txt>`. It needs faster-whisper and numpy
  in that interpreter, and ffmpeg on the PATH.
- `agent/run_all.py`: probe then fetch, with a reminder of the cards step.
- `creators/<name>/`: everything for one creator.
