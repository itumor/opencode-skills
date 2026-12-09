# BRIEF: narrated explainer video for the on-prem IRSA lab

Goal: one MP4 (1920x1080, H.264 + AAC, about 4-6 minutes) that a colleague can watch with no presenter:
architecture, code, real demo output, ownership. Everything local. No cloud API, no paid service.

V = /Users/eramadan/gitwork/iac/docs/coint-21929-onprem-irsa-demo/video   (work only inside V)
K = /Users/eramadan/gitwork/iac/docs/coint-21929-onprem-irsa-demo          (demo kit, READ-ONLY)

Source of truth: V/script.json. Scenes -> sentences. Each sentence has `text` (shown as caption,
never change it) and `visual` (what is on screen while it is spoken). Do not add, drop or reword
sentences. If a sentence cannot be true (see "requires" / fallbacks) report it, do not rewrite it.

## Hard rules (both workers)
- No git. No `aws sso login`. No `kind delete`, no `kubectl delete`, no `demo.sh reset`, no `demo.sh setup`.
  Delete nothing outside V. Inside V you may overwrite your own generated files.
- kubectl only with the literal flag `--context kind-onprem-lab`.
- Never print, store or show a token, a private key or AWS credentials. Run on every capture and on
  the final frames text: `grep -nE "BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|eyJ[A-Za-z0-9_-]{20,}|SecretAccessKey|SessionToken" <file>` -> must be empty.
- Python: `uv venv V/.venv` + `uv pip install --python V/.venv/bin/python ...`. Node: `npm install` inside V/render. Nothing global, no sudo, no brew.
- Report raw command output for every check. If a step fails twice, stop that step and report.

## Shared contract: V/audio/timeline.json (written by AUDIO worker, read by RENDER worker)
```json
{"sample_rate": 24000, "total_s": 0.0,
 "scenes": [{"id": "intro", "start_s": 0.0, "end_s": 0.0,
   "sentences": [{"i": 0, "start_s": 0.0, "end_s": 0.0, "text": "..."}]}]}
```
Times are seconds on the final video clock. Gap 0.35 s after each sentence, 0.9 s after each scene.
Final voice track: V/audio/voice.wav (mono, same clock, starts at 0).

## AUDIO worker
1. venv, install `kokoro-onnx` + `soundfile`. Download the two model files named in the kokoro-onnx
   README (kokoro-v1.0.onnx and voices-v1.0.bin, from the project's GitHub releases) into V/models/.
2. V/audio/make_audio.py: for each sentence build the spoken string = `text` with every key of
   `say_map` replaced by its value (longest key first, whole-word, case-sensitive). Voice from
   script.json `voice`, speed 1.0, lang en-us. One wav per sentence (V/audio/s/<scene>-<i>.wav), then
   voice.wav + timeline.json per the contract. Also V/audio/captions.srt from `text` + times, and
   V/audio/chapters.ffmeta (ffmpeg metadata chapters from scene `chapter` + scene start/end).
3. Check: whisper-cli (already installed, /opt/homebrew/bin/whisper-cli). Find a ggml model on disk
   (`find ~ -maxdepth 6 -name "ggml-*.bin" 2>/dev/null | head`); if none, download ggml-base.en.bin
   from the whisper.cpp Hugging Face repo into V/models/. Transcribe voice.wav (resample to 16 kHz
   with ffmpeg first). Compare with the spoken strings: lowercase, strip punctuation, compute word
   error rate with a small python difflib script. Report WER and list every sentence whose own WER
   is above 25 percent with what whisper heard. Do not "fix" by changing `text`; you may propose a
   better `say_map` entry in the report.
4. Report: total duration, per-scene durations, WER, file list, model file sizes.

## RENDER worker
1. Assets: copy (cp, do not move) into V/assets/:
   - /private/tmp/claude-502/-Users-eramadan-gitwork-iac/de52e474-431f-4bc2-9b6b-b59b8d8c1727/scratchpad/coint-21929/demo/lucid-page11-final.png -> architecture.png
   Look at the image (Read tool). Confirm the laptop/Kubernetes part is on the LEFT and AWS on the
   RIGHT. If not, STOP and report (the narration says left = laptop, right = AWS).
   Note in the report the approximate x split between the two halves (fraction of width).
2. Captures (real output, into V/captures/). From folder K run, each with stdout+stderr to a file:
   `./demo.sh preflight` first. If preflight reports something missing: wait 60 s, retry up to 3
   times (the cluster was restarted minutes ago). Still failing -> report, and build the video
   with the terminal scenes showing "not captured" (do NOT try to repair the cluster).
   Then `./demo.sh token`, `issuer`, `pod`, `deny`, and `audit` (audit needs AWS SSO; if it fails
   with an expired/absent session, do not log in, delete nothing, just leave captures/audit.txt
   absent so the scene uses `fallback_card`). Also `./demo.sh` with no args -> usage.txt.
   Live pod: `kubectl --context kind-onprem-lab -n demo get pod awscli-webhook -o yaml`, keep only
   spec.containers[0].env, spec.containers[0].volumeMounts, spec.volumes -> captures/live-pod.yaml.
   If that fails, the sentence with `"requires": "captures/live-pod.yaml"` cannot be shown: report it.
   Strip ANSI colour codes into a clean copy for display. Run the secret grep on every capture.
3. V/render/: one HTML player (player.html + player.js + style.css) that loads script.json,
   timeline.json and the captures, and plays the whole video on a clock:
   `window.startAt(t0)` starts; visuals switch at each sentence `start_s`. Visual types:
   - title: big heading + sub line.
   - bullets: heading + list; `show: n` = first n items visible, item n emphasised, later ones hidden.
     A bullets visual without heading/items reuses the last ones in the same scene.
   - image: the PNG on a white card. focus full = whole image; focus laptop / aws = smooth CSS
     transform zoom (about 1.6x, 0.8 s ease) into the left / right part using the split you measured.
     `step: n` = big round badge "n" plus the sentence's first clause as a side label.
     `callout` = boxed text over the lower part.
   - code: file path caption + code with line numbers, monospace 24px or larger, dark panel; `hl`
     lines get a bright background, other lines dimmed slightly. Files are under K (path relative
     to K); "TF" = /Users/eramadan/gitwork/iac/.worktrees/pref-coint21929-irsa-lab-stage2/lower/dev/services/onprem_irsa_lab.tf.
     Show exactly the `lines` range, content byte-exact (HTML-escaped). `hl_regex` = highlight
     matching lines. `label` = extra caption.
   - table: heading, 2-column table, optional footer. `keep: true` = same table stays.
   - terminal: dark terminal window. `show: usage` = usage.txt. Otherwise type the `cmd` at a
     prompt (typing animation about 0.8 s) and then reveal the capture lines progressively so the
     last line appears about 1 s before the sentence ends; if the capture is longer than fits,
     auto-scroll. If the capture file is absent and `fallback_card` exists, show that card instead;
     if absent with no fallback, show "not captured".
   - Always: caption bar at the bottom with the current sentence `text` (max 2 lines, 34px, good
     contrast), chapter name top-left, thin progress bar. 1920x1080 fixed stage, system fonts,
     no external resources (fonts, scripts, images) at all.
   Until V/audio/timeline.json exists, use a stub you generate (3.5 s per sentence) under
   V/render/timeline.stub.json so you can develop; the final render must use the real one.
4. Record with Playwright (npm `playwright`; chromium is already in ~/Library/Caches/ms-playwright,
   install the matching browser only if launch fails): viewport 1920x1080, `recordVideo` size
   1920x1080, open player via file://, call startAt, wait total_s + 1.5 s, close. Record the
   wall-clock offset between recording start and startAt and trim it with ffmpeg so video t=0 is
   timeline t=0 (verify: extract a frame at the start time of scene 2 + 0.5 s and at 3 other
   sentence starts + 0.5 s, Read those PNGs, confirm the caption text matches timeline).
5. Assemble with ffmpeg: video re-encoded H.264 yuv420p 30 fps CRF 20, audio voice.wav -> AAC 160k,
   soft subtitle track from captions.srt (mov_text), chapters from chapters.ffmeta, `-movflags +faststart`.
   Output V/out/onprem-irsa-lab.mp4. Also V/out/cover.png (frame from the title scene).
6. QA, report raw: `ffprobe` streams + duration + chapters; audio and video duration differ by
   under 0.5 s; 8 frames spread over the video saved to V/out/frames/ and looked at by you (Read):
   say for each what is on screen and whether any text is cut off, overlapping or unreadable;
   secret grep on captures; list of sentences whose visual fell back.
If timeline.json is still not there when your player works: wait (check every 60 s, up to 20 min),
then do steps 4-6. If it never appears, deliver the player + stub recording and say so.
