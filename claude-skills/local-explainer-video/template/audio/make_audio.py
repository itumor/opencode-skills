#!/usr/bin/env python3
"""AUDIO worker: narration for the on-prem IRSA lab video.

Reads V/script.json, speaks each sentence with kokoro-onnx (spoken form =
`text` with say_map applied), and writes:
  V/audio/s/<scene>-<i>.wav   one wav per sentence (i = index inside the scene)
  V/audio/voice.wav           full narration track, mono 24 kHz, starts at 0
  V/audio/captions.srt        original `text` + times
  V/audio/chapters.ffmeta     ffmpeg chapters (scene chapter + scene start/end)
  V/audio/timeline.json       contract for the RENDER worker (written LAST, atomic)
"""
import json
import os
import re
import sys

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.dirname(HERE)
AUDIO = os.path.join(V, "audio")
SENT_DIR = os.path.join(AUDIO, "s")
MODELS = os.path.join(V, "models")

SR = 24000
GAP_S = 0.35        # after each sentence
SCENE_GAP_S = 0.9   # after each scene (replaces the sentence gap at scene end)
GAP = int(round(GAP_S * SR))
SCENE_GAP = int(round(SCENE_GAP_S * SR))


def spoken(text, say_map):
    """Replace every say_map key with its value: whole-word, case-sensitive,
    longest key first, single pass (inserted values are not re-replaced)."""
    keys = sorted(say_map, key=len, reverse=True)
    pat = re.compile("|".join(
        "(?<![A-Za-z0-9])" + re.escape(k) + "(?![A-Za-z0-9])" for k in keys))
    return pat.sub(lambda m: say_map[m.group(0)], text)


def fmt_srt(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def atomic_write_text(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def main():
    with open(os.path.join(V, "script.json"), encoding="utf-8") as f:
        script = json.load(f)
    voice = script["voice"]
    say_map = script["say_map"]

    kokoro = Kokoro(os.path.join(MODELS, "kokoro-v1.0.onnx"),
                    os.path.join(MODELS, "voices-v1.0.bin"))

    os.makedirs(SENT_DIR, exist_ok=True)
    track = []          # list of float32 arrays
    cursor = 0          # samples written so far
    timeline_scenes = []
    srt_blocks = []
    chapters = []
    srt_idx = 0
    report_rows = []

    for scene in script["scenes"]:
        scene_start = cursor / SR
        sent_out = []
        n = len(scene["sentences"])
        for i, s in enumerate(scene["sentences"]):
            say = spoken(s["text"], say_map)
            samples, sr = kokoro.create(say, voice=voice, speed=1.0, lang="en-us")
            if sr != SR:
                sys.exit(f"unexpected sample rate {sr}")
            audio = np.asarray(samples, dtype=np.float32).reshape(-1)
            sf.write(os.path.join(SENT_DIR, f"{scene['id']}-{i}.wav"), audio, SR,
                     subtype="PCM_16")

            start = cursor
            track.append(audio)
            cursor += len(audio)
            end = cursor
            gap = SCENE_GAP if i == n - 1 else GAP
            track.append(np.zeros(gap, dtype=np.float32))
            cursor += gap

            s_start = round(start / SR, 6)
            s_end = round(end / SR, 6)
            sent_out.append({"i": i, "start_s": s_start, "end_s": s_end,
                             "text": s["text"]})
            srt_idx += 1
            srt_blocks.append(f"{srt_idx}\n{fmt_srt(s_start)} --> {fmt_srt(s_end)}\n"
                              f"{s['text']}\n")
            report_rows.append((scene["id"], i, round((end - start) / SR, 3), say))

        scene_end = round(cursor / SR, 6)  # includes the 0.9 s scene gap
        timeline_scenes.append({"id": scene["id"], "start_s": round(scene_start, 6),
                                "end_s": scene_end, "sentences": sent_out})
        chapters.append((scene["chapter"], scene_start, scene_end))

    full = np.concatenate(track).astype(np.float32)
    total_s = round(len(full) / SR, 6)

    # 1. audio files first
    sf.write(os.path.join(AUDIO, "voice.wav.tmp.wav"), full, SR, subtype="PCM_16")
    os.replace(os.path.join(AUDIO, "voice.wav.tmp.wav"), os.path.join(AUDIO, "voice.wav"))

    atomic_write_text(os.path.join(AUDIO, "captions.srt"), "\n".join(srt_blocks))

    lines = [";FFMETADATA1"]
    for title, st, en in chapters:
        lines += ["[CHAPTER]", "TIMEBASE=1/1000",
                  f"START={int(round(st * 1000))}", f"END={int(round(en * 1000))}",
                  f"title={title}"]
    atomic_write_text(os.path.join(AUDIO, "chapters.ffmeta"), "\n".join(lines) + "\n")

    # 2. timeline.json LAST, atomic
    timeline = {"sample_rate": SR, "total_s": total_s, "scenes": timeline_scenes}
    atomic_write_text(os.path.join(AUDIO, "timeline.json"),
                      json.dumps(timeline, ensure_ascii=False, indent=2) + "\n")

    print(f"voice={voice} sr={SR} total_s={total_s} samples={len(full)}")
    for sid, i, dur, say in report_rows:
        print(f"{sid}-{i} {dur:.3f}s | {say}")
    for sc in timeline_scenes:
        print(f"scene {sc['id']}: {sc['start_s']:.3f} -> {sc['end_s']:.3f} "
              f"({sc['end_s'] - sc['start_s']:.3f} s)")


if __name__ == "__main__":
    main()
