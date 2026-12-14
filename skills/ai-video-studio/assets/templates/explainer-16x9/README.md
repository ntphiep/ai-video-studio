# explainer-16x9

Landscape explainer for YouTube long form: 1920x1080, 30 fps. One scene clip per beat (`#sc1..#sc3`), each with one
untimed wrapper `.in` that the kit moves: a claim beside a real print, a camera push into a detail of it, then a
count-up beside a second print. Transitions: whip (`K.whip`) and iris (`K.iris`).

## Variables (on `<html>`)

| id | default | used for |
|---|---|---|
| `paper` | `#EFEDE6` | ground |
| `ink` | `#121212` | text, shadows, caption box |
| `accent` | `#E5197F` | rings, big number, tag |
| `highlight` | `#FFE800` | keyword underline, spoken word |
| `accent3` | `#1F6FEB` | links |
| `fontDisplay`, `fontBody` | `Be Vietnam Pro` | any family with an `@font-face` to `assets/fonts/` |

## Layout rules

- Words stay in the 80 % title-safe box: x 192..1728, y 108..972. Captions sit centred with their bottom above y 972.
- A beat starts with the line of `script.json` that names it (`"scene": "sc2"`); `captions_hf.py` sets its
  `data-start` and `data-duration` and keeps the overlap with the next beat (0.3 to 0.7 s) that `index.html` has.
- Keep the caption markers and the timeline name `tl` for `captions_hf.py` (use `--max-letters 30` in landscape).

## How new_project.py uses it

`new_project.py explainer-16x9 <dir>` copies this folder, adds the fonts and `assets/kit/`, keeps `script.json`.
Then `make_voice.py`, `captions_hf.py` (captions, beats timed to their lines, root and every `data-kit-full`
clip set to the voice length plus 0.3 s, `data-at` sounds placed), `hf.py <dir> check --json`, `hf.py <dir> render`.
Audio slots: `#voice` (`work/voice.wav`), `#music` (`assets/kit/music/bed.m4a`, replace the file), sound effects
from `assets/kit/sfx/` on one lane.

## Placeholder media

| file | source | license |
|---|---|---|
| `assets/media/great-wave.jpg` | https://commons.wikimedia.org/wiki/File:Tsunami_by_hokusai_19th_century.jpg | public domain |
| `assets/media/red-fuji.jpg` | https://commons.wikimedia.org/wiki/File:Red_Fuji_southern_wind_clear_morning.jpg | public domain |
| `assets/kit/music/bed.m4a` | https://commons.wikimedia.org/wiki/File:Erik_Satie_-_gymnopedies_-_la_1_ere._lent_et_douloureux.ogg | public domain (Musopen) |
