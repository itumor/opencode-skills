#!/usr/bin/env python3
"""Transcribe V/audio/voice.wav and each V/audio/s/*.wav with whisper-cli and
compare with the spoken strings (script.json text + say_map).

Writes everything under V/audio/check/. Does not change text or say_map.
"""
import difflib
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.dirname(HERE)
AUDIO = os.path.join(V, "audio")
CHECK = os.path.join(AUDIO, "check")
SENT = os.path.join(AUDIO, "s")
MODEL = "/Users/eramadan/local-ai-video/audio/models/ggml-small.bin"
WHISPER = "/opt/homebrew/bin/whisper-cli"
FFMPEG = "/opt/homebrew/bin/ffmpeg"


def spoken(text, say_map):
    keys = sorted(say_map, key=len, reverse=True)
    pat = re.compile("|".join(
        "(?<![A-Za-z0-9])" + re.escape(k) + "(?![A-Za-z0-9])" for k in keys))
    return pat.sub(lambda m: say_map[m.group(0)], text)


def norm(s):
    s = s.lower().replace("’", "'")
    s = re.sub(r"[^a-z0-9']+", " ", s)
    return s.split()


def collapse_letters(words):
    """'a p i' -> 'api', 'a w s' -> 'aws' (spelled acronyms), for a second metric."""
    out, run = [], []
    for w in words + [None]:
        if w is not None and len(w) == 1 and w.isalpha():
            run.append(w)
            continue
        if len(run) >= 2:
            out.append("".join(run))
        else:
            out.extend(run)
        run = []
        if w is not None:
            out.append(w)
    return out


def wer(ref, hyp):
    if not ref:
        return 0.0
    sm = difflib.SequenceMatcher(a=ref, b=hyp, autojunk=False)
    errs = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace":
            errs += max(i2 - i1, j2 - j1)
        elif tag == "delete":
            errs += i2 - i1
        else:
            errs += j2 - j1
    return errs / len(ref)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"FAILED {' '.join(cmd)}\n{r.stderr}")
    return r


def to16k(src, dst):
    run([FFMPEG, "-y", "-loglevel", "error", "-i", src, "-ar", "16000", "-ac", "1",
         "-c:a", "pcm_s16le", dst])


def transcribe(wav16, stem):
    run([WHISPER, "-m", MODEL, "-f", wav16, "-l", "en", "-otxt", "-of", stem, "-np"])
    with open(stem + ".txt", encoding="utf-8") as f:
        return " ".join(f.read().split())


def main():
    os.makedirs(CHECK, exist_ok=True)
    with open(os.path.join(V, "script.json"), encoding="utf-8") as f:
        script = json.load(f)
    say_map = script["say_map"]

    # whole narration
    full16 = os.path.join(CHECK, "voice16k.wav")
    to16k(os.path.join(AUDIO, "voice.wav"), full16)
    full_hyp = transcribe(full16, os.path.join(CHECK, "voice_whisper"))

    rows = []
    ref_all, hyp_all = [], []
    for scene in script["scenes"]:
        for i, s in enumerate(scene["sentences"]):
            ref_txt = spoken(s["text"], say_map)
            wav = os.path.join(SENT, f"{scene['id']}-{i}.wav")
            w16 = os.path.join(CHECK, f"{scene['id']}-{i}.16k.wav")
            to16k(wav, w16)
            hyp_txt = transcribe(w16, os.path.join(CHECK, f"{scene['id']}-{i}"))
            r, h = norm(ref_txt), norm(hyp_txt)
            rc, hc = collapse_letters(r), collapse_letters(h)
            rows.append({"id": f"{scene['id']}-{i}", "wer": wer(r, h),
                         "wer_collapsed": wer(rc, hc), "ref": ref_txt,
                         "hyp": hyp_txt})
            ref_all += r
            hyp_all += h

    overall = wer(ref_all, hyp_all)
    overall_c = wer(collapse_letters(ref_all), collapse_letters(hyp_all))
    whole_ref = norm(" ".join(spoken(s["text"], say_map)
                              for sc in script["scenes"] for s in sc["sentences"]))
    whole_wer = wer(whole_ref, norm(full_hyp))

    summary = {"model": MODEL, "overall_wer_per_sentence_concat": round(overall, 4),
               "overall_wer_collapsed_acronyms": round(overall_c, 4),
               "whole_file_wer": round(whole_wer, 4),
               "whole_file_hyp": full_hyp, "sentences": rows}
    with open(os.path.join(CHECK, "wer.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"model: {MODEL}")
    print(f"WER whole voice.wav (one pass): {whole_wer:.4f}")
    print(f"WER per-sentence concatenated: {overall:.4f}  (acronym-collapsed: {overall_c:.4f})")
    print("sentences with own WER > 0.25 (raw | collapsed):")
    for r in rows:
        if r["wer"] > 0.25:
            print(f"  {r['id']}: raw={r['wer']:.3f} collapsed={r['wer_collapsed']:.3f}")
            print(f"    spoken : {r['ref']}")
            print(f"    whisper: {r['hyp']}")
    print("all sentences (id raw collapsed):")
    for r in rows:
        print(f"  {r['id']} {r['wer']:.3f} {r['wer_collapsed']:.3f}")


if __name__ == "__main__":
    main()
