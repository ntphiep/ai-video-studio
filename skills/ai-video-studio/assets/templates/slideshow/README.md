# slideshow
Photo slideshow: full-frame photos with Ken Burns motion (`K.kenBurns`, a different move per photo), a title chip
with the credit on each photo, burned-in captions, and a whip or iris between photos.

## Any ratio

The layout is in % and vmin. Change `data-width` and `data-height` on `#root` and the viewport `<meta>`, nothing
else: 1920x1080 (default), 1080x1920, 1080x1080. A portrait canvas moves the chip and the captions into the band
TikTok, Reels and Shorts leave clear (y 288..1248, x 120..780 low).

## Variables (on `<html>`)

| id | default | used for |
|---|---|---|
| `paper` | `#EFEDE6` | chip |
| `ink` | `#121212` | ground behind photos, caption box |
| `accent` | `#E5197F` | year in the chip |
| `highlight` | `#FFE800` | spoken word |
| `fontDisplay`, `fontBody` | `Be Vietnam Pro` | any family with an `@font-face` to `assets/fonts/` |

## Add or retime a photo

Copy one `<section class="clip slide">`, give it the next id, name it in the line of `script.json` that opens it
(`"scene": "p5"`), add `["p5", "whip-left"]` (or `"whip-up"`, `"iris"`) to `SLIDES` in the script. `captions_hf.py`
then times every photo to its line, keeps the 0.3 s overlap and sets the root and every `data-kit-full` clip.

## How new_project.py uses it

`new_project.py slideshow <dir>` copies this folder, adds the fonts and `assets/kit/`, keeps `script.json`.
Then `make_voice.py`, `captions_hf.py` (`--max-letters 24`; it also times the photos and sets the root and every
`data-kit-full` clip to the voice length plus 0.3 s), `hf.py <dir> check --json`, `hf.py <dir> render`. Audio slots: `#voice` (`work/voice.wav`), `#music` (`assets/kit/music/bed.m4a`, replace the file), whooshes from `assets/kit/sfx/`.

## Placeholder media

| file | source | license |
|---|---|---|
| `assets/media/earthrise.jpg` | https://commons.wikimedia.org/wiki/File:NASA-Apollo8-Dec24-Earthrise.jpg | public domain (NASA) |
| `assets/media/blue-marble.jpg` | https://commons.wikimedia.org/wiki/File:The_Earth_seen_from_Apollo_17.jpg | public domain (NASA) |
| `assets/media/great-wave.jpg` | https://commons.wikimedia.org/wiki/File:Tsunami_by_hokusai_19th_century.jpg | public domain |
| `assets/media/red-fuji.jpg` | https://commons.wikimedia.org/wiki/File:Red_Fuji_southern_wind_clear_morning.jpg | public domain |
