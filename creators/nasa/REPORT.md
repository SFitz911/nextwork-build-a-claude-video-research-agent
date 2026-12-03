# REPORT: NASA (creator A) across four platforms

Run date: 2026-12-03. Pipeline: `python3 -I agent/run_all.py nasa creators/nasa/sources.json` (probe, fetch), then notes written by hand, then `python3 -I agent/cards.py nasa` (cards).

## Source status

| Platform | Status | Source checked | Why |
|---|---|---|---|
| YouTube | available | `youtube.com/watch?v=WeA7edXsU40` ("We Are NASA", 143 s) | Usable. Manual English captions exist. |
| Instagram | **unavailable** | `instagram.com/nasa/` | yt-dlp failed with "Unable to extract data" on the profile. A plain public fetch returned a generic 200 page with no `/p/` or `/reel/` links, so no public post could be identified. The cause is not confirmed; a login wall is one possibility I could not check without logging in. |
| TikTok | available | `tiktok.com/@nasa/video/7710449624397450509` (50 s) | Usable. It was listed on the public @nasa profile. The platform has no English captions for it. |
| Facebook | **unavailable** | `facebook.com/NASA` | yt-dlp returned "Unsupported URL" for page URLs. A plain public fetch returned HTTP 400 for `facebook.com/NASA` and `facebook.com/NASA/videos/`. No public video URL could be identified. |

Two of the four platforms produced evidence. Everything below rests on those two sources, one post each, so it describes these posts and nothing wider about NASA or the platforms.

## Cross-platform findings

1. **Both usable posts promote spaceflight with launch imagery.** The YouTube montage shows a rocket liftoff and a Space Shuttle launch (sampled frames, 9 s and 27 s). The TikTok promo shows a launch pad and a rocket liftoff under the text "Fly your name to another world".
2. **The two posts deliver their message differently.** The YouTube clip has spoken narration with English captions, 9 cues inside the clip (`evidence/youtube-WeA7edXsU40/transcript.txt`). The TikTok clip has no English captions, so its message rests on on-screen text. Its audio went through the local speech-to-text fallback (whisper tiny.en, not captions), which reported "no speech detected", so no spoken narration was found in its first 29.9 s. That is a small machine model's result, not a listening check.
3. **Both posts frame the message as travel to a destination.** The YouTube narration says "We choose to go to the Moon, before this decade is out." The TikTok overlays say "To Saturn's moon Titan" and "Fly your name to another world".
4. **Caption coverage is a real gap.** One of two usable sources had platform captions. Without them, a post's message can only be read from on-screen text. The speech-to-text fallback found no speech in the TikTok, which supports reading it as text-led, but it is a partial check by a small model.

## Three video ideas

1. **"Ignition to the Moon in 30 seconds."** Recut the YouTube clip as a vertical countdown that keeps its captions in order: "Ignition sequence start." (00:05.24), "We choose to go to the Moon, before this decade is out." (00:13.38), and "One small step for man." (00:22.91). The captions give the structure; the edit adds timing, not new claims. Check NASA's media-use guidelines before reusing any footage, because the yt-dlp metadata gives no license.
2. **"Put your name on a Titan-bound probe: how the sign-up works."** Built from the TikTok on-screen sequence ("Fly your name to another world", then "Get your boarding pass", then "To Saturn's moon Titan") and the uploader's description, which says the mission launches in 2028 and invites viewers to sign up to have their name placed on a chip aboard Dragonfly. The machine speech-to-text check found no speech in this clip, so the sign-up message comes from on-screen text and the description only. Before publishing, check the sign-up and the 2028 date on NASA's own pages, since this video's description is the only source for them.
3. **"Caption versus picture: what the frame shows when the narrator speaks."** At the midpoint of the YouTube clip, `shot.jpg` (14.95 s) shows a rocket engine plume over Earth. The caption at 13.38 to 17.60 s reads "We choose to go to the Moon, before this decade is out." The pairing lets a viewer test whether the words and the picture agree, and it uses only what the evidence shows.

## Limits and notes

- **Sample size.** Two of four platforms, one post each. These are not claims about NASA's output in general.
- **Clip span.** Each clip is the first 29.9 s of its source. Captions are kept only if they fall fully inside that span. One YouTube cue that straddled the boundary was left out, as recorded in `transcript.txt`. The TikTok clip covers 0 to 29.9 s of a 50 s video; the other 20 s are not in the evidence.
- **Licence.** yt-dlp returned no licence field for either video. `meta.json` says so for each source. Check NASA's media-use guidelines before reusing any of this footage.
- **Speech-to-text.** The TikTok transcript is machine speech-to-text (whisper tiny.en, local CPU), labelled as such in `transcript.txt` and its card. It reports no speech, which may miss quiet or music-covered voices. The YouTube transcript is platform captions and was not replaced.
- **Tooling warning.** yt-dlp reported that no JavaScript runtime (deno) is installed. Formats were still returned for both usable sources, but some formats may be missing in other runs.
- **Sizes.** The largest evidence file is 828 KB (`clip.mp4`), well under the 5 MB limit.

## Files

- `creators/nasa/sources.json`: the four chosen sources and why each was chosen.
- `creators/nasa/availability.json`: probe results with reasons.
- `creators/nasa/evidence/<platform>-<id>/`: clip, screenshot, audio, metadata and transcript for each usable source.
- `creators/nasa/cards/<platform>-<id>.md`: one evidence card per usable source. Quotes are checked against the transcript.
- `creators/nasa/notes/`: the per-source descriptions and quotes that `cards.py` checks.
- `agent/`: the shared pipeline scripts (`probe.py`, `fetch.py`, `cards.py`, `run_all.py`, `common.py`).
