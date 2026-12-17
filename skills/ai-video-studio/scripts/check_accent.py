#!/usr/bin/env python3
"""Score every sentence of a Vietnamese voice as northern, central or southern, to catch a TTS voice that drifts.

usage: check_accent.py <project dir>... [--want N]     reads work/voice.wav and work/voice.json, exit 1 on a drift
       check_accent.py --wav FILE...                   one score per file

Runs in its own venv (~/.ai-video-studio/venv-accent, about 1.5 GB with the model, made by: uv venv <dir>;
uv pip install --python <dir>/bin/python torch --index-url https://download.pytorch.org/whl/cpu; uv pip install ...
transformers soundfile numpy); started with another Python it restarts itself there.
Model: thangtrungnguyen/vietnamese-regional-accent-classification-model, F1 0.82 on its own test set, CC BY-NC 4.0,
used for checking only. One short sentence (under 1.5 s) or one with foreign words can be scored wrong;
2 marked sentences in a row, or a marked 6 s window, is a real drift.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

VENV = Path.home() / ".ai-video-studio/venv-accent/bin/python"
ID = "thangtrungnguyen/vietnamese-regional-accent-classification-model"


def scorer():
    import numpy as np
    import torch
    from transformers import AutoFeatureExtractor, Wav2Vec2ForSequenceClassification
    torch.set_num_threads(4)
    fe, m = AutoFeatureExtractor.from_pretrained(ID), Wav2Vec2ForSequenceClassification.from_pretrained(ID).eval()

    def load(p):
        raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(p), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()

    def prob(x):
        with torch.no_grad():
            z = m(**fe(x, sampling_rate=16000, return_tensors="pt")).logits[0].softmax(-1).numpy()
        return {"N": float(z[1]), "C": float(z[2]), "S": float(z[0])}
    return load, prob


def drifts(rows):
    """rows of (index, seconds, score of the wanted accent): runs of 2 or more marked sentences, or one long clear one"""
    runs, run = [], []
    for i, sec, p in rows:
        if p < .5:
            run.append((i, sec, p))
            continue
        runs, run = runs + [run], []
    return [[i for i, _, _ in r] for r in runs + [run] if len(r) > 1 or (r and r[0][1] >= 1.5 and r[0][2] < .3)]


def main(argv):
    want = "N"
    if "--want" in argv:
        i = argv.index("--want")
        want = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    load, prob = scorer()
    if argv[0] == "--wav":
        for f in argv[1:]:
            print(Path(f).name, " ".join(f"{k} {v:.2f}" for k, v in prob(load(f)[:16000 * 12]).items()))
        return 0
    bad = 0
    for d in map(Path, argv):
        x, rows = load(d / "work/voice.wav"), []
        print("##", d.name)
        for i, l in enumerate(json.loads((d / "work/voice.json").read_text(encoding="utf-8"))["lines"]):
            a, b = l["start"], l["end"]
            if b - a <= .4:
                continue
            r = prob(x[int(a * 16000):int(b * 16000)])
            rows.append((i, b - a, r[want]))
            print(f"{i:3} {a:6.1f} {b - a:4.1f}s N{r['N']:.2f} C{r['C']:.2f} S{r['S']:.2f} {'   ' if r[want] >= .5 else '<<<'} {l['say'][:70]}")
        dr = drifts(rows)
        bad += len(dr)
        print("accent OK" if not dr else f"ACCENT DRIFT in sentences {dr}: read them again in a call of at most 25 s")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
    elif Path(sys.prefix) != VENV.parent.parent:
        if not VENV.exists():
            sys.exit(f"accent not checked: {VENV} is missing, see check_accent.py --help")
        os.execv(str(VENV), [str(VENV), __file__, *sys.argv[1:]])
    else:
        sys.exit(main(sys.argv[1:]))
