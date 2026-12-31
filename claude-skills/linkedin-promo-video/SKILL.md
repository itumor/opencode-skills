---
name: linkedin-promo-video
description: Use when making a short promotional or growth video for LinkedIn from real screenshots and verified metrics ("make a video about my LinkedIn growth", "promo video with motion graphics", "Shark video"), re-voicing it with ElevenLabs, or writing and publishing a LinkedIn post with a video through Chrome ("publish it on my LinkedIn").
---

# LinkedIn promo video and post

A 50-65 s, 1080p, 30 fps MP4 with voice, burned-in captions and motion graphics, then a LinkedIn post. Every frame is `renderFrame(t)`, a pure function of time, and every animation cue hangs on a spoken word.
Reference run 2026-12-30: `~/Downloads/Shark-LinkedIn-Astra-Materials/final-cut/` (three versions, published).
For a longer explainer of a technical solution use `local-explainer-video`.

## Editorial rules (from the user)

- **Promotional**: positive verified figures only. Drops, empty dashboards and "not logged yet" lines stay out of the video. Tell the user in the hand-back which true figure was left out, and keep the script free of any claim it would contradict.
- **Verified**: each figure on screen, in the voice and in the post comes from the user's metrics file. Assert them with a script. Growth is account-level: the assistant "helps", it did not "cause".
- **Sample data** explains a dashboard well. Every sample window carries a SAMPLE DATA tag, and the voice says it too. In Postfolio the 90D view has no red deltas; 7D and 30D do.
- **More motion graphics** is welcome when each one means something (419 dots = 419 followers, 24 of 25 nodes = 96%).
- Animation carries the numbers. AI video generation is used for neither figures nor screenshots.

## 1. Build

Copy `template/` to `<project>/build/`. `scene.js` is the reference run's full scene code: keep the helpers, camera and motion blur, replace the scenes.

| File | Role |
|---|---|
| `voice.py` | script `S`, per-line audio from `el/NN.mp3`, whisper word times -> `voice_raw.wav`, `timeline.json` |
| `index.html`, `scene.js` | the stage; cues via `q(sentenceIndex,'word')`, images in `img/`, Inter in `font/` |
| `render.cjs` | `prev t1 t2 ...` stills, `seg W N`, `thumb` |
| `sheet.sh` | contact sheet: many frames in one Read (`limit: 1`) |
| `build.sh` | `OUT=../Name-vN bash build.sh`: 5 render workers, -16 LUFS master, SRT, mux, thumbnail (~95 s) |

1. Capture screenshots from the live site with the pointer parked in a corner.
2. Write the script: about 130 words is 60-65 s. Spell numbers out for the voice; captions show digits. A caption chunk that starts with a numeral needs an entry in `alias`.
3. Voice (below), then `(printf 'const TL='; cat timeline.json) > data.js`.
4. Preview at 55% and at the end of every sentence. Look for overlaps while things move, not only at rest.
5. Build under a new version name; earlier versions stay.

Done when: ffprobe, loudness, full decode and freezedetect pass, contact sheets are read, and whisper has heard every line. Whisper can skip 20 s of a full-length file: transcribe in pieces of about 15-25 s before calling audio missing.

Adding or removing a sentence shifts the indexes in `q(...)`, `S[...]` and the last-caption test in `scene.js`.

## 2. Voice

ElevenLabs beats Kokoro; the user loved Eric (`cjVigY5qzO86Huf0OWal`, `eleven_v4`). One credit per character, about 900 for a full take. Spend when the user asks for it.

```bash
bash ~/claude-autoapprove/tools/list-voices.sh          # free, proves the key works
YES=1 TTS=elevenlabs VO=/abs/lines.txt bash ~/claude-autoapprove/tools/make-audio.sh
```

`lines.txt` rows are `index|sentence`. The tool loads its own key and prints one cached mp3 per line; copy them in order to `el/00.mp3`... Keep all key handling inside that tool. Spell the name "Ibraheem" for the voice. The voice says "I'm Ebrahim", so the post discloses that it is AI.
Free alternative: Kokoro, see `local-explainer-video`.

## 3. Post text

Match the user's own posts: plain hook with the main number, short lines, numbered workflow, a few bullets, one honest line, a closing question, 4 hashtags. Save as `linkedin-post-draft.txt` and show it in full.

## 4. Publish through Chrome

Publish only when the user has seen this exact text and video and then said to publish.

1. **Confirm the account**: `/analytics/creator/audience/` shows the expected follower count. (Profile name is "Ibrahim Timor", handle `ebrahim-ramadan`.)
2. **Upload copy**: `file_upload` takes under 10 MB. Two-pass x264 at about 1060k video + 112k audio gave 9.5 MB for 65 s, SSIM 0.99. Say so in the hand-back.
3. On the feed, stop the native file picker, then click **Video**:
   ```js
   const o=HTMLInputElement.prototype.click;HTMLInputElement.prototype.click=function(){if(this.type==='file')return;return o.call(this)}
   ```
   `find` the file input, `file_upload` to its ref. A timeout can mean nothing arrived: check `input.files`, then retry once.
4. In the editor: **CC** -> auto captions Off -> Apply (captions are burned in); **Thumbnail** -> upload the PNG -> Add (the first frame is black); **Next**.
5. Type the text, read it back from the editor, check audience "Anyone" and the hashtags, click **Post** once.
6. Stay on the page until "Processing..." ends, then confirm in a separate tab at `/in/<handle>/recent-activity/all/`: "now", globe icon, thumbnail. The user may be using the first tab.

Done when the post is seen live. Tell the user the 72-hour check date and time.

"Tab ... is not in Claude's tab group" comes and goes: start each `browser_batch` with `find`, which fails before anything is clicked, and resend the same batch. After a batch that contains the **Post** click, check the activity page before sending it again. If it keeps failing, use `ego-browser` (see `linkedin-profile-edit`).
