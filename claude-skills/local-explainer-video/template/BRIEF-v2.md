# BRIEF v2: second cut of the explainer video

Read V/BRIEF.md first (hard rules still apply: no git, no aws login, no kubectl, delete nothing
outside V). V = /Users/eramadan/gitwork/iac/docs/coint-21929-onprem-irsa-demo/video
Everything from the first cut exists (V/render, V/audio scripts, V/captures, V/assets, V/out).
V/script.json was CHANGED by the manager (new Terraform sentences in scene "code", new hardening
sentences in scene "real", say_map changes). Never edit script.json or V/captures/*.

## A. Audio again (script changed)
Run V/audio/make_audio.py with V/.venv/bin/python (read it first to see its arguments), then
V/audio/check_wer.py. Report total duration, sentence count, WER, and what whisper heard for every
sentence containing "IRSA" or "WAF".

## B. Architecture image: sharper and with real zoom
1. Re-export Lucid page (doc a29b2286-108f-40f2-83a9-330712cf1c29, page 11 "Lab as built -
   architecture", read-only) with the largest size the export tool offers (look at the tool's
   parameters: scale / dpi / width; aim for 4000 px wide or more). Save over V/assets/architecture.png.
   Report pixel size. If 2300 px is the maximum, keep it and say so.
2. Layout: image card uses the full stage width (1800 px) and all height between the header
   strip and the caption bar. Image rendering must stay sharp when zoomed (scale the full-res
   image with CSS transform; no pre-downscaled copy).
3. Replace the left/right focus by named regions. Measure each region's bounding box on the new
   PNG (Read it; fractions of width/height) and put the map in build-data.cjs (not script.json).
   Apply per sentence of scene "architecture" (index in order):
   0 intro sentence : full view for 3 s, then slow zoom (over the rest) to about 1.25x centre
   1 step 1 : webhook stack box + namespace demo box (service account, pod)
   2 step 2 : signing key box + kube-apiserver + token text + pod
   3 step 3 : the pod and AWS STS with arrows 3 and 6 between them
   4 step 4 : STS, arrow 4, CloudFront, S3 bucket, ACM, Route 53
   5 step 5 : STS, IAM role, IAM OIDC provider
   6 step 6 : pod, arrows 6 and 6b, box "AWS services the pod calls"
   7 step 7 : STS and CloudTrail
   8 callout: orange network note at the bottom right + STS
   Zoom so the region (plus 6 percent margin) fills the card as much as its aspect allows, scale
   capped at 3.2x, 0.9 s ease between regions. Labels inside the region must be readable in the
   recorded 1080p frame (check by Reading still frames).
4. Step badge + label stay in the header strip, outside the image.

## C. Security masking (display only; source files and captures stay untouched)
Apply in build-data.cjs to ALL text that goes into data.js (code slices, captures, script texts):
- AWS account id `468381823127` -> `************`
- role unique id: regex `AROA[A-Z0-9]{17}` -> `AROA*****************`
- `/Users/eramadan/` -> `/Users/<user>/`
- GitLab host `sfo-devopsgit01.eqxdev.exigengroup.com` -> `<gitlab-host>`
Image: cover ONLY the 12 digits of the account id in the AWS account header with an opaque white
rectangle that is a child of the zoomed image layer (so it moves and scales with the image);
measure its box on the new PNG; verify on a zoomed still that the digits are fully hidden and
"AWS account pto-reference" and "(us-west-2)" stay visible.
After the build: `grep -c 468381823127 V/render/data.js` must be 0; same for `AROAW2`, `eramadan`,
`exigengroup`. Report raw counts. Add one small line on the title scene, bottom: "Account id and
local paths are masked".

## D. New script content to check
- Scene "code" now has 5 Terraform views (file "TF", ranges 52-80, 90-113, 115-128, 130-153,
  155-183, each with `hl` lines and a `label`). Ranges up to 29 lines: the panel must fit them or
  scroll so that all `hl` lines are visible for at least 3 s each; long lines wrap or shrink, not
  clip. `label` shown as a heading above the code panel.
- The table sentence no longer has a footer sentence after it.
- Scene "real" now has a second bullets list (new heading "Possible hardening of the issuer (not
  built, not tested)"): a bullets visual WITH heading/items replaces the previous list.
  Item 3 is long: must wrap, not clip.

## E. Build, test, record, QA
1. node build-data.cjs. Still tests with still-test.cjs / window.seekTo (sentence start + 60
   percent of its duration): all 9 architecture sentences, the 5 Terraform views, the kind config
   view, the pod terminal view, the 4 hardening bullets states (last one), the title. Read each
   frame (limit: 1); fix until readable, nothing clipped, masks in place.
2. node record.cjs (real time, about 6 minutes; long timeout or background + wait), assemble.sh.
   Output V/out/onprem-irsa-lab.mp4 (overwrite), cover.png.
3. QA on the final MP4: ffprobe (durations, chapters); frames at sentence start + 60 percent for:
   architecture sentences 1, 4, 5, 7; Terraform views 1 and 5; pod terminal; deny terminal;
   hardening item 3; saved as V/out/frames/v2_*.png, Read each, one line each: what is visible,
   caption matches timeline, masked values hidden, anything clipped/unreadable.
PNG read budget: 40. Do not claim a frame is fine unless you Read it.

## Report
Raw outputs of all checks; PNG size; region map (fractions); every file changed; mask counts;
audio duration + WER; list of anything still wrong, not checked, or deviating from this brief.
