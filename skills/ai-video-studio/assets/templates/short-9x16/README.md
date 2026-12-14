# short-9x16

Vertical short for TikTok, Reels and Shorts: 1080x1920, 30 fps. The camera travels over one paper board. Each
station is one block; copy, delete or reorder them: `#s1` archive scan with ring and zoom, `#s2` web quote card read
at phone size with a highlighter and a count-up, `#s3` big letter typography over a photo, `#s4` A/B pronunciation
card (two words, IPA, the waveform of each real recording), which is also the final frame.

## Variables (on `<html>`)

`paper` `#EFEDE6` ground; `ink` `#121212` text and caption box; `accent` `#E5197F` rings, side B; `highlight`
`#FFE800` highlighter, spoken word; `accent3` `#1F6FEB` big letter, side A; `fontDisplay`, `fontBody` `Be Vietnam Pro`.

## Rules the layout keeps

- Words stay in y 288..1248, x 120..888 above y 840, x 120..780 below; content fills that band, hero at least 60 % wide.
- Every frame shows a visual: a station's elements land while the camera arrives. The last station holds 2 s or more.
- Never print a voice engine or model name; a recording is labelled by its language, source and speaker.
- Web cards: `K.mark(id, phrase, t, { read, lh })` zooms until one line is `lh` px tall and pans along the phrase.
- Keep the `<!--CAPTIONS-->`, `/*CAPTION_TL*/` markers and the timeline name `tl` for `captions_hf.py`.

## How new_project.py uses it

`new_project.py short-9x16 <dir>` copies this folder, adds the fonts and `assets/kit/`, keeps `script.json`
(`--engine`, `--voice`, `--lang` override its voice settings). Then: edit `script.json` (each line that opens a
station names it, `"scene": "s2"`), `make_voice.py <dir>` (writes `work/voice.wav`, slot `#voice`), `captions_hf.py
<dir>`, which writes the captions and times the composition to the voice: every station starts with its line, the root
and every `data-kit-full` clip last the voice plus 0.3 s, and every `data-at="s2:-0.1"` sound lands relative to its
station. Then `hf.py <dir> check --json`, `hf.py <dir> render -o work/render.mp4`. Web cards come from `grab_web.py`
and `web.json`. Audio slots: `#voice`, `#music`, `#say-a`/`#say-b` (`data-peaks` = loudness per 1/30 s), sfx lane 12.

## Placeholder media

| file | source | license |
|---|---|---|
| `assets/media/earthrise.jpg` | https://commons.wikimedia.org/wiki/File:NASA-Apollo8-Dec24-Earthrise.jpg | public domain (NASA) |
| `assets/media/aldrin.jpg` | https://commons.wikimedia.org/wiki/File:Aldrin_Apollo_11_original.jpg | public domain (NASA) |
| `assets/web/earthrise-nasa.png` | https://www.nasa.gov/image-article/apollo-8-earthrise/, captured by `grab_web.py` from `web.json` | public domain (text of a U.S. government agency, 17 U.S.C. 105; NASA guidelines: https://www.nasa.gov/nasa-brand-center/images-and-media/) |
| `assets/say/moon-en.m4a` | https://commons.wikimedia.org/wiki/File:LL-Q1860_(eng)-Grendelkhan-moon.wav | CC0, Lingua Libre |
| `assets/say/lune-fr.m4a` | https://commons.wikimedia.org/wiki/File:LL-Q150_(fra)-Poslovitch-lune.wav, silence trimmed, AAC | CC0, Lingua Libre |
| `assets/fonts/NotoSans-IPA.ttf` | subset of Noto Sans Regular (IPA, Latin), license in `OFL-NotoSans.txt` | OFL 1.1 |
| `assets/kit/music/bed.m4a` | https://commons.wikimedia.org/wiki/File:Erik_Satie_-_gymnopedies_-_la_1_ere._lent_et_douloureux.ogg | public domain |
