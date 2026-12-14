# kit

Shared motion and sound of the templates. `new_project.py` copies this whole folder into every project as
`assets/kit/`.

| file | what | source | license |
|---|---|---|---|
| `kit.js` | motion helpers on one GSAP timeline; the helper list is the comment at its top | written for this plugin | MIT, as the repo |
| `sfx/pop.wav` | 0.14 s pop, a sine gliding from about 1,260 Hz to 260 Hz | synthesized with ffmpeg, commands below | MIT, no third-party material |
| `sfx/stamp.wav` | 0.3 s thump: a 70 Hz sine with a short noise burst | synthesized with ffmpeg | MIT |
| `sfx/tick.wav` | 0.04 s tick, a 2,400 Hz sine | synthesized with ffmpeg | MIT |
| `sfx/whoosh.wav` | 0.5 s whoosh: pink noise, band-pass at 1,400 Hz, fade in and out | synthesized with ffmpeg | MIT |
| `music/bed.m4a` | 40 s music bed, Satie, Gymnopédie No. 1, played by Robin Alciatore | https://commons.wikimedia.org/wiki/File:Erik_Satie_-_gymnopedies_-_la_1_ere._lent_et_douloureux.ogg | public domain |

All four sounds are 48 kHz mono 16-bit WAV, peak between -7 and -2 dBFS. The commands give the same bytes on every run
(the noise sources are seeded); run them in `sfx/` to rebuild or tune a sound:

```sh
R=48000
ffmpeg -v error -y -f lavfi -i "aevalsrc='0.6*sin(2*PI*(260*t+40*(1-exp(-25*t))))*exp(-30*t)':s=$R:d=0.14" -c:a pcm_s16le pop.wav
ffmpeg -v error -y -f lavfi -i "aevalsrc='0.55*sin(2*PI*(70*t+6*(1-exp(-20*t))))*exp(-12*t)+0.28*(2*random(0)-1)*exp(-45*t)':s=$R:d=0.3" -c:a pcm_s16le stamp.wav
ffmpeg -v error -y -f lavfi -i "aevalsrc='0.5*sin(2*PI*2400*t)*exp(-120*t)':s=$R:d=0.04" -c:a pcm_s16le tick.wav
ffmpeg -v error -y -f lavfi -i "anoisesrc=d=0.5:c=pink:r=$R:a=0.6:seed=7" -af "bandpass=f=1400:width_type=o:width=2,afade=t=in:d=0.32:curve=qsin,afade=t=out:st=0.32:d=0.18:curve=qsin,volume=2.8" -ac 1 -c:a pcm_s16le whoosh.wav
```

The music bed lasts 40 s; a longer video needs a longer track in its place (keep the file name, or change the `src`
of `#music`), since `captions_hf.py` stretches the `#music` clip, not the file.
