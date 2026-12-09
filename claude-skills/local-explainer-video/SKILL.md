---
name: local-explainer-video
description: Use when asked to make a narrated explainer or demo video of a solution (architecture diagram + code + real demo output) with only local tools - "make a video explaining X", "video for the team instead of a meeting", "record the demo with voice", Playwright + Kokoro + ffmpeg + Whisper, "no subscription / no API". Also for a second cut - "review the video for secrets", "mask / dim account ids", "zoom the diagram", "add a slide at the end".
---

# Local explainer video (HTML player + Playwright + Kokoro + ffmpeg + whisper.cpp)

One MP4, 1080p, voice-over + on-screen captions + subtitle track + chapters, built from one
`script.json`. Everything runs on the laptop: no API key, no subscription. Reference run:
COINT-21929, 2026-12-04, `~/gitwork/iac/docs/coint-21929-onprem-irsa-demo/video/` (5:48, 22 MB).

Working code: `template/` in this skill (copy it into `<project>/video/`).
Related plugin skills, if a fancier result is wanted: `tts-voiceover-script`, `narration-audio-mix`,
`voiceover-motion-graphics`. Remotion: not used, company use needs a paid licence (free up to 3 employees).

## Shape

| Piece | File | Notes |
|---|---|---|
| Script = source of truth | `script.json` | scenes -> sentences; each sentence has `text` (caption, shown as written) + `visual`; `say_map` = pronunciation of acronyms for the voice only |
| Voice | `audio/make_audio.py` | kokoro-onnx in `video/.venv` (uv), models in `video/models/` (~350 MB, GitHub release `model-files-v1.0`), voice `af_heart`. One wav per sentence -> `voice.wav`, `timeline.json`, `captions.srt`, `chapters.ffmeta` |
| Check | `audio/check_wer.py` | whisper-cli + existing model `~/local-ai-video/audio/models/ggml-small.bin`; word error rate per sentence |
| Player | `render/player.html|js|css`, `build-data.cjs` | plays the timeline on a clock; `data.js` because `file://` blocks fetch. Visual types: title, bullets, image (region zoom), code (line highlight), table, terminal (replays captured output) |
| Record | `render/record.cjs` | Playwright `recordVideo`, cached chromium in `~/Library/Caches/ms-playwright`. REAL TIME: 6 min video = 6 min recording |
| Assemble | `render/assemble.sh` | H.264 30 fps + AAC + mov_text subtitles + chapters |
| Stills | `render/still-v2.cjs` | `window.seekTo(t)` screenshots; check these BEFORE the long recording |

## Steps

1. Manager writes `script.json` (the narration is intent: do not delegate it). Plain short sentences;
   30-40 sentences is 5-6 minutes. Say only what was proven; mark the rest "not tested".
2. Two Haiku workers in parallel with a shared contract (`template/BRIEF.md`): AUDIO (voice, timeline,
   WER) and RENDER (captures, player, stub timeline until the real one exists). Timeline written last, atomically.
3. Real demo output: run the demo script per step, stdout to `captures/*.txt`, ANSI stripped. Terminal
   scenes replay these files. Never repair or delete cluster things from a worker; SSO expired ->
   use a `fallback_card` ("checked <date>, not re-run"), never log in for the user.
4. Still-test every visual type, then record once, assemble, then QA frames from the FINAL mp4.
5. Manager reads 3-4 final frames himself (Read PNG with `limit: 1`) before handing over.
6. Deliver with `SendUserFile`; draft the Slack line only when asked.

## Security pass (do it in the first cut, the user asked for it afterwards)

- Inventory worker (read-only): secrets, AWS ids, hosts, local paths, key ids, ticket/MR ids, plus
  text inside the diagram PNG with bounding boxes.
- Mask at display level in `build-data.cjs` (captures and sources stay untouched): AWS account id,
  role unique id `AROA...`, `/Users/<name>/`, internal GitLab host. On the diagram: opaque box as a
  child of the zoomed image layer so it moves with the zoom. Leftover count of each value in `data.js` must be 0.
- The mask list in `template/render/build-data.cjs` is from the reference run: replace the values.
- Say on the title slide that values are masked. Public things stay (issuer host, public key ids).

## Traps

- Session scratchpad is wiped on restart: diagram PNGs vanished. Keep assets in the project folder;
  re-export with `lucid_export_document_as_PNG` (max about 2300 px wide, no scale option).
- Whole diagram on a 1080p stage is unreadable. Zoom per narrated step into a measured region
  (region + 6 % margin, cap 3.2x). Left/right halves are not enough.
- Terminal reveal must finish about 1.5 s before the sentence ends, and long captures must have
  scrolled to the last line; wrap long command lines (`pre-wrap`), do not clip.
- Code panels: at most about 25 rows; centre on the highlighted lines, snap scroll to row tops.
- Kokoro + acronyms: "IRSA" spelled "I R S A" is heard as "IRS"; raw WER near 20 %, about 8 % after
  joining spelled letters. Nobody has listened to the audio unless the user did: say so.
- A changed script means new audio, new timeline, new recording. Batch script changes.
- Check a user's "improvement" idea before narrating it. Example: WAF IP allow list in front of a
  self-hosted OIDC issuer would block AWS STS (it fetches the keys from the public internet, no
  published source range). The slide then says what works and what does not, labelled "not tested".
- PNG reads: give the worker a budget (20-40) and forbid "looks fine" without a Read.
- Folder weight: about 450 MB with models, venv and node_modules; none of it belongs in git.
