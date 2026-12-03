# COMBINED: NASA and Blender across the four platforms

Run date: 2026-12-03. Both creators were collected with the same `video-research` pipeline (probe, fetch, notes, cards). The evidence is on disk in `creators/nasa/` and `creators/blender/`.

Sample size: one YouTube video and one TikTok post per creator, plus two platform profile or page URLs per creator that could not be read. Everything below describes these posts only. It says nothing about either creator's output as a whole.

## How to read the labels

Each statement carries one of these tags:

- **[transcript]**: taken from a caption cue in `transcript.txt`, which is the platform's own English caption track for the first 29.9 s.
- **[machine STT]**: taken from a `transcript.txt` that is machine speech-to-text (whisper tiny.en, run locally). It is NOT platform captions, it may contain errors, and it is a small model's output.
- **[metadata]**: taken from `meta.json` or `availability.json`, which come from yt-dlp (title, uploader, dates, duration, caption tracks, licence) or from the uploader's own description.
- **[frame]**: a visual reading of a sampled frame. For Blender this is `shot.jpg`. For NASA it is the sampled frames recorded in NASA's existing card and notes, which I did not re-read here.
- **[inference]**: my reading of the tagged facts. It is not in the evidence itself.

Anything with no tag is a fact about the pipeline run, not about the creator.

## Source status

| Platform | NASA | Blender |
|---|---|---|
| YouTube | Available. "We Are NASA", 143 s, uploaded 2018-11-16 **[metadata]** | Available. "Blender Conference 2026 Recap", 149 s, uploaded 2026-10-13 **[metadata]** |
| Instagram | Unavailable. The profile `instagram.com/nasa/` gave "Unable to extract data" **[metadata]** | Unavailable. `instagram.com/blender.official` gave the same error **[metadata]** |
| TikTok | Available. Post `7710449624397450509`, 50 s, uploaded 2026-11-21 **[metadata]** | Available. Post `7714736005932272929`, 31 s, uploaded 2026-12-02 **[metadata]** |
| Facebook | Unavailable. `facebook.com/NASA` gave "Unsupported URL" **[metadata]** | Unavailable. `facebook.com/YourOwn3DSoftware` gave "Unsupported URL" **[metadata]** |

Blender's Instagram and Facebook handles come from the official Blender YouTube channel description **[metadata]**. NASA's Instagram and Facebook URLs were chosen without that check. Neither creator's Instagram or Facebook was reachable, so no statement about either can be made from this evidence.

## Side-by-side

| Dimension | NASA | Blender |
|---|---|---|
| YouTube video | "We Are NASA" (2018) **[metadata]** | "Blender Conference 2026 Recap" (2026) **[metadata]** |
| YouTube caption track | Manual English (`en-manual`) **[metadata]** | Auto-generated English only (`en-auto-generated`) **[metadata]** |
| YouTube cues in the first 29.9 s | 9 **[transcript]** | 1, a sound tag, `[music]`, with no words **[metadata]** (the transcript header says so) |
| YouTube speech in the first 29.9 s | Captioned narration **[transcript]** | One line near the end, at 25.4 to 29.9 s: "Blender is just such a great tool and environment to share your passions." **[machine STT]** |
| YouTube licence | Not reported by yt-dlp **[metadata]** | Creative Commons Attribution, reuse allowed **[metadata]** |
| YouTube content of the clip | Spoken narration about launch and the Moon: "Ignition sequence start.", "We choose to go to the Moon, before this decade is out." **[transcript]** | Opening music over an audience at a conference hall **[frame]** for the hall, and the `[music]` tag **[metadata]**; the one spoken line is above **[machine STT]** |
| TikTok post | 50 s promo for the Dragonfly mission to Titan **[metadata]** | 31 s cartoon animation, title "Meet Bowie, a dachshund who can't sit still…" (truncated) **[metadata]** |
| TikTok English captions | None **[metadata]** | None **[metadata]** |
| TikTok speech | None found. The machine check reports "no speech detected" **[machine STT]** | A spoken voice-over about a clay pencil add-on and 2D animation without a rig, from about 0 to 27 s. The transcript is rough and partly garbled **[machine STT]** |
| TikTok text and visuals | On-screen text such as "Fly your name to another world" **[frame]**, as recorded in NASA's card. Sign-up and 2028 launch date from the uploader's description **[metadata]** | A cartoon dachshund on a blue background, with a 3D timeline bar **[frame]** |
| Quotes used in cards | 3 verified against captions **[transcript]** | 1 verified against captions, now the speech line, **[machine STT]**; TikTok has 2 verified against machine speech-to-text **[machine STT]** |
| Only spoken content in the clip | Captioned narration **[transcript]** on YouTube; no speech found on TikTok **[machine STT]** | One line on YouTube and a spoken voice-over on TikTok, both from machine speech-to-text **[machine STT]** |

## What each creator does, by platform

**NASA**

- **YouTube.** Posts an older narrated montage of launches, the Moon and the ISS. Its manual English captions carry the whole narrative **[transcript]**. The licence is not in the metadata **[metadata]**.
- **TikTok.** Posts a recent vertical promo that frames a real mission as a trip people can join. It has no English captions, and the machine speech check found no speech, so the message is on screen **[frame]** and in the uploader's description **[metadata]**. The description includes a sign-up call to action **[metadata]**.
- **Instagram and Facebook.** No public content could be read **[metadata]**.

**Blender**

- **YouTube.** Posts recent conference recap footage with auto-generated English captions **[metadata]**. The captions hold only a music tag in the first 30 seconds **[metadata]**. The machine transcript finds one spoken line near the end **[machine STT]**. The licence is Creative Commons Attribution **[metadata]**. The description points viewers to blender.org and the conference site **[metadata]**.
- **TikTok.** Posts short animation content from `@blender_org`, with a named character and a 3D-production interface visible **[frame]**. The machine transcript has a spoken demo of a grease-pencil animation workflow **[machine STT]**. The post has no English captions **[metadata]**.
- **Instagram and Facebook.** No public content could be read **[metadata]**.

## What I could learn from both

1. **Check the caption type before choosing a YouTube source.** NASA's manual captions gave nine cues in the clip and three verifiable quotes **[transcript]**. Blender's auto-generated track had no words in the clip, only the `[music]` tag **[metadata]**. The speech-to-text fallback then found one line **[machine STT]**. An auto-generated track can look complete on the probe (`has_en_captions: true`) and still carry no speech in the span you need **[inference]**.

2. **Licence metadata is uneven.** Blender's YouTube upload reports Creative Commons Attribution, while NASA's reports none **[metadata]**. A reported licence is a useful starting point. It should still be checked on the platform page before any reuse, which is the pipeline's standing advice.

3. **Short-form posts often carry the message in text or pictures, and speech is not always there.** Both TikTok posts have no English captions **[metadata]**. NASA's machine check found no speech, so its message is on-screen text and visuals **[frame]** plus the description **[metadata]**. Blender's machine transcript has a spoken voice-over **[machine STT]**, so its message is partly spoken. Both readings are weaker than captions **[inference]**.

4. **The two creators use YouTube differently.** NASA's example is an older narrated piece with a strong spoken arc **[transcript]**. Blender's example is recent conference footage with a quiet, music-led opening **[metadata, frame]** and one spoken line near the end **[machine STT]**. Both are single posts, so this is a contrast of two examples, not a finding about either channel **[inference]**.

5. **Instagram and Facebook need a different collection method.** yt-dlp could not read either creator's profile or page on either platform **[metadata]**. A future run should not treat these as absent content. The gap is in the tooling, and the pipeline's rules forbid logins or cookies to get around it **[inference]**.

6. **Time coverage is capped.** Every clip covers only the first 29.9 s of its source **[metadata]**. The NASA YouTube clip covers 29.9 s of a 143 s video, and the Blender YouTube clip covers 29.9 s of a 149 s video **[metadata]**. Any claim about the rest of either video is outside this evidence.

## Limits

- One YouTube video and one TikTok post per creator. Instagram and Facebook were not reachable for either creator.
- Clips are the first 29.9 s of each source. Platform caption cues that straddle the boundary are excluded.
- Speech-to-text is a local small model (whisper tiny.en), used only where a clip had no usable captions. It is labelled **[machine STT]** everywhere it is used. Its words may be wrong, it can miss speech, and "no speech detected" is not a listening check. The Blender TikTok transcript is rough, and several of its words are garbled.
- Frame readings are one or a few sampled frames per source, read visually.
- The Blender YouTube source has auto-generated English captions, not manual ones. That is a weaker transcript than NASA's, and its only speech comes from the machine fallback.
