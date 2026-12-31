"""Narration: one take per sentence (ElevenLabs v4, voice Eric; files in el/, Kokoro version in v2/), assembled with deliberate pauses.
Writes voice.wav (48 kHz) and timeline.json {dur, sents:[{id,scene,s,e,words:[{w,s,e}],caps:[...]}]}.
Word times come from whisper-cli, mapped back onto the script words; script text stays the caption."""
import difflib
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
M = "/Users/eramadan/gitwork/iac/docs/coint-21929-onprem-irsa-demo/video/models/"
WH = "/Users/eramadan/local-ai-video/audio/models/ggml-small.bin"
os.makedirs(f"{HERE}/s", exist_ok=True)

# (scene, on-screen caption with | = caption break, spoken form or None, pause after)
S = [
    (1, "What happens when an AI assistant | helps turn engineering ideas | into useful content?", None, 0.5),
    (2, "I'm Ebrahim. | Meet Shark, my AI partner.", None, 0.32),
    (2, "It helps me research and verify claims, | then draft the post and visual.", None, 0.34),
    (2, "I review. I approve.", None, 0.32),
    (2, "Then we publish, | and measure at 72 hours.", "Then we publish, and measure at seventy-two hours.", 0.6),
    (3, "Since November 23rd, | my account grew by 419 followers, | to 6,591.",
        "Since November twenty-third, my account grew by four hundred and nineteen followers, to six thousand, five hundred and ninety-one.", 0.7),
    (4, "Over seven days, LinkedIn recorded | more than 100,000 impressions, | 66,000 members reached, | and 99 saves.",
        "Over seven days, LinkedIn recorded more than a hundred thousand impressions, sixty-six thousand members reached, and ninety-nine saves.", 0.36),
    (4, "And 96% of those impressions | came from outside my network.",
        "And ninety-six percent of those impressions came from outside my network.", 0.6),
    (5, "Just one Kubernetes post | passed 87,000 lifetime impressions.",
        "Just one Kubernetes post passed eighty-seven thousand lifetime impressions.", 0.7),
    (6, "Postfolio is our private control room. | Here it is with sample data: | track followers, | plan every post, | and compare results at 72 hours.",
        "Postfolio is our private control room. Here it is with sample data: track followers, plan every post, and compare results at seventy-two hours.", 0.65),
    (7, "Next target? 10,000 followers.", "Next target? Ten thousand followers.", 0.7),
    (7, "One workflow. | Continuous improvement.", "One workflow. Continuous improvement.", 0.0),
]
LEAD, TAIL, SR = 0.8, 1.5, 48000
TEMPO = float(os.environ.get("TEMPO", 1))
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())



def synth(i):
    scene, cap, say, gap = S[i]
    text = say or cap.replace(" |", "")
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f"{HERE}/el/{i:02d}.mp3", "-af", f"atempo={TEMPO}", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).copy()
    on = np.where(np.abs(a) > 0.01)[0]                  # trim silence, keep soft edges
    a = a[max(0, on[0] - SR // 20): on[-1] + SR // 11].copy()
    rms = np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2))     # even out line-to-line level, at most 3 dB
    a *= np.clip(0.1 / rms, 0.71, 1.41)
    f = SR // 100
    a[:f] *= np.linspace(0, 1, f); a[-f * 4:] *= np.linspace(1, 0, f * 4)
    return a, text


takes = [synth(i) for i in range(len(S))]


def words(i):
    a, text = takes[i]
    p = f"{HERE}/s/{i:02d}"
    sf.write(p + "_24.wav", a, SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p + "_24.wav", "-af", "apad=pad_dur=0.6", "-ar", "16000", p + ".wav"], check=True)
    subprocess.run(["whisper-cli", "-m", WH, "-f", p + ".wav", "-ml", "1", "-sow", "-oj", "-of", p, "-l", "en", "-t", "3", "-np"], check=True, capture_output=True)
    j = json.load(open(p + ".json"))["transcription"]
    hw = [(x["text"].strip(), x["offsets"]["from"] / 1000, x["offsets"]["to"] / 1000) for x in j if norm(x["text"])]
    sw = text.split()
    t = [None] * len(sw)
    for a0, b0, n in difflib.SequenceMatcher(None, [norm(w) for w in sw], [norm(h[0]) for h in hw]).get_matching_blocks():
        for d in range(n):
            t[a0 + d] = hw[b0 + d][1]
    # unmatched words (numerals heard as digits etc.): spread by letter count between known neighbours
    dur = len(a) / SR
    if t[0] is None: t[0] = 0.03
    known = [n for n in range(len(sw)) if t[n] is not None] + [len(sw)]
    for a0, b0 in zip(known, known[1:]):
        end = t[b0] if b0 < len(sw) else dur
        L = [len(w) + 1 for w in sw[a0:b0]]
        for n in range(a0 + 1, b0):
            t[n] = t[a0] + (end - t[a0]) * sum(L[: n - a0]) / sum(L)
    # whisper pins words after a pause to the start of the pause: snap phrase starts to the real audio onset
    h = int(.01 * SR); e = np.array([np.sqrt(np.mean(a[q:q + h] ** 2)) for q in range(0, len(a) - h, h)]) > 0.012
    gaps, g0 = [], None
    for q, v in enumerate(e):
        if not v and g0 is None: g0 = q
        if v and g0 is not None:
            if g0 > 0 and q - g0 >= 7: gaps.append((g0 * .01, q * .01))
            g0 = None
    st = [0] + [n + 1 for n, w in enumerate(sw[:-1]) if w[-1] in ",.?:"]
    new = {0: t[0]}
    for n in st[1:]:
        c = [g for g in gaps if g[1] > t[n] - .45 and g[0] < t[n] + .45]
        if c: new[n] = max(c, key=lambda g: g[1] - g[0])[1]
        else: new[n] = t[n]
    b = st + [len(sw)]
    old = t + [dur]; new[len(sw)] = dur
    t = [new[x0] + (old[n] - old[x0]) / max(old[x1] - old[x0], .01) * (new[x1] - new[x0]) for x0, x1 in zip(b, b[1:]) for n in range(x0, x1)]
    print(i, "snap", {sw[n]: (round(old[n], 2), round(new[n], 2)) for n in st[1:]})
    return sw, t, " ".join(h[0] for h in hw)


with ThreadPoolExecutor(3) as ex:
    W = list(ex.map(words, range(len(S))))

out, sents, pos = [np.zeros(int(LEAD * SR))], [], LEAD
for i, (scene, cap, say, gap) in enumerate(S):
    a = takes[i][0]; dur = len(a) / SR
    sw, t, heard = W[i]
    ws = [{"w": w, "s": round(pos + x, 3)} for w, x in zip(sw, t)]
    chunks, caps, n = [c.strip() for c in cap.split("|")], [], 0
    spoken_chunks = None
    # caption chunk start = first spoken word of the chunk; chunks align at the same commas/phrases
    for c in chunks:
        first = norm(c.split()[0])
        idx = next((q for q in range(n, len(sw)) if norm(sw[q]) == first), None)
        if idx is None:                                  # chunk starts with a numeral
            alias = {"66000": "sixtysix", "96": "ninetysix"}
            idx = next(q for q in range(n, len(sw)) if norm(sw[q]) == alias[first])
        caps.append({"t": c, "s": ws[idx]["s"]}); n = idx + 1
    for q, c in enumerate(caps):
        c["e"] = caps[q + 1]["s"] if q + 1 < len(caps) else round(pos + dur + min(0.25, gap * .5), 3)
    caps[0]["s"] = round(pos, 3)
    sents.append({"id": i, "scene": scene, "s": round(pos, 3), "e": round(pos + dur, 3), "words": ws, "caps": caps})
    print(f"{i:2d} sc{scene} {pos:6.2f}-{pos+dur:6.2f}  {takes[i][1]}\n{'':20s}heard: {heard}")
    out += [a, np.zeros(int(gap * SR))]; pos += dur + gap
out.append(np.zeros(int(TAIL * SR))); pos += TAIL
sf.write(f"{HERE}/voice_raw.wav", np.concatenate(out), SR)
json.dump({"dur": round(pos, 2), "sents": sents}, open(f"{HERE}/timeline.json", "w"), indent=1, ensure_ascii=False)
print("total", round(pos, 2))
