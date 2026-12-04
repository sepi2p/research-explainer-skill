---
name: youtube-shortmaker
description: Turn a finished explainer film (made with the research-explainer diorama engine) into hook-only YouTube Shorts - 30-45 s vertical teasers that build curiosity and send viewers to the full video, never answering the question. New hook and cliffhanger lines in the film's voice, native 9:16 animation with the film's own cast and sets, burned-in captions, cliffhanger end card, cover thumbnails and the upload text. Use when the user asks for shorts, teasers, reels, TikToks or vertical clips from a long video.
---

# YouTube Shortmaker

Makes **teasers**, not summaries. A Short shows the setup, the tension and the strange detail, then stops: "The full
story is in the video linked below." Owners reject Shorts that answer the question, and Shorts that crop the 16:9 film
into 9:16 (small figures, blurred bands). So the picture is re-animated natively in 9:16 with the film's own engine.

Works on a film made with the research-explainer **diorama engine** (`<film>/video/`: engine/core.js, components,
render_seg.mjs with `--format vertical`) that has: a finished export (`.mp4` + `.srt`), `timeline.json` (beats with
id/start/end/text), and a voice stem (48 kHz wav, film length). Music: the film's score generator (`audio.py` with
`section()`), or a slice of its music stem, or none.

`<skill>` below is this skill's folder. Python for the builder: numpy + soundfile (+ the generator's own deps).

## 1. Pick the moments (ask nothing you can decide)

Two Shorts per film is a good default. For each, pick one question the film answers and 2-3 stretches of the film's
narration (whole beats, or cut at a pause) that build it **without** answering it. Find pauses inside a clip with
`ffmpeg -i voice/N204.wav -af silencedetect=n=-38dB:d=0.18 -f null -`. Write down, per Short, what must NOT appear on
screen because it gives the answer away (verdict cards, "safe", the mechanism, advice).

## 2. Write the new lines

Per Short: a **hook** line (first 2 s; a question or a startling true claim) and a **cliffhanger** line that asks the open
question and ends with "The full story is in the video linked below." Accurate: a hook may ask, never state what is
false (no "proven" if it was only suggested). Keep the film's accuracy rules. Ids `T101, T102` (Short 1), `T201, T202`, ...
in `<film>/shorts/teaser_lines.json` (`[{"id", "text"}]`). Show the user the lines with the chosen beats.

Voice them in the film's voice into `<film>/shorts/voice/<id>.wav` (48 kHz). With the film's paid voice script
(research-explainer films: `voice.py` with `voice_one`) copy `<skill>/scripts/voice_lines.py` next to the config: it
reuses the film's model, voice and pronunciation rules, keeps its own usage log and cost cap, transcribes each clip back.
**Paid: ask before running it.** A transcript mismatch on numbers ("42" vs "forty-two") is fine.

## 3. Config and timing

`<film>/shorts/teaser_<n>_<slug>.json` (see the docstring of `<skill>/scripts/make_teaser.py`):

```json
{"name": "teaser1_scale", "video": "../export/film_1080p.mp4", "srt": "../export/film_en.srt",
 "timeline": "../timeline.json", "stems": {"voice": "../build/voice.wav", "sfx": "../build/sfx.wav"},
 "music": {"generator": "../audio.py", "kind": "theme", "seed": 11},
 "hook": "Why does the scale\\Nnever agree?", "tag": "THE BAKERY TEST", "end_title": "Averaging\\NNoisy Measurements",
 "pieces": [{"line": "T101", "shots": []}, {"film": [16.9, 29.7], "shots": []},
            {"film": [69.8, 77.6], "caption": "words actually heard when cut mid-beat", "shots": []},
            {"line": "T102", "shots": []}]}
```

`python3 <skill>/scripts/make_teaser.py teaser1_scale.json --layout-only` writes `work/<name>/layout.json` (every line at
teaser time, total length, end-card time = where "The full story" starts). Aim for 30-45 s.

## 4. The vertical page

Copy `<skill>/scripts/vert/` to `<film>/shorts/vert/`, then in it `python3 make_page.py <name>`: writes `<name>.html`
(the film's engine and components loaded read-only from `../../video/`, canvas 540 x 960) and `tl_<name>.js`. Write the
scene in `scenes/<name>.js`: `E.scenes['<name>'] = t => ({cam, bg, world, screen})`, exactly like a film scene, one scene
for the whole Short with its own cuts. `vtext.js` draws the hook box, the tag, the captions (band y 640-760) and the
end card; scenes never draw text of that kind.

The scene work is the bulk. Give each Short to its own agent with `vert/BRIEF.md` plus: the lines with times, the film
scenes to lift gags and helpers from, and the must-not-appear list. The brief holds the rules that made them work:
one big subject per frame, a word-cued change every 1.5-2.5 s and a new shot at least every 4 s, safe areas for the
Shorts UI (x 30-470, y 150-640 for anything that matters), readable cards (>= 22 px body), engine cadence only, the
strongest image just before the end card, three or more look-and-fix rounds on still sheets, `check_static` and
`check_cadence` on a 480 x 854 draft.

Draft: `node ../../video/render_seg.mjs <name>.html out.mp4 --format vertical --width 480 --height 854 --duration <total>`.
**Look at a contact sheet of every draft yourself** before sending it; check the must-not-appear list.

## 5. Sound and assembly

`make_teaser.py <cfg> --video <ABSOLUTE path of the rendered picture>` adds the sound: the film's voice (and foley) for
film pieces, the new lines levelled to the film voice, a fresh music bed ducked 12 dB under speech, loudness -14 LUFS,
true peak -1.5 dBTP. Output `<name>_vert_<W>x<H>.mp4`. (A relative `--video` path breaks when the score generator
changes directory.) Send 480 x 854 drafts first; export only when the user says so.

Quick mode (no `--video`): the same Short from crops of the 16:9 film plus burned-in ASS text, using each piece's
`shots` (`[t0, t1, cx0, cx1, w(, h, cy)]`). Good for a first look at the cut; not for posting.

## 6. Export, covers, upload text

- Export: `bash ../../video/render_par.sh <name>.html <abs>/export/<name>_picture_1080x1920.mp4 <total> 6 --format vertical --width 1080 --height 1920`
  (native, sharp: no upscaling), then `make_teaser.py <cfg> --width 1080 --video <that file>`. Run `check_glitch.py`
  (research-explainer scripts) on every export and measure loudness with `ffmpeg -af ebur128=peak=true`.
- Cover thumbnail: the page in thumbnail mode, at the strongest frame:
  `node ../../video/render_seg.mjs <name>.html /dev/null --format vertical --width 1080 --height 1920 --query "thumb=<url-encoded LINE|LINE|*SAFFRON WORDS*>" --stills <t> --stills-dir <dir>`
  then save as JPEG (`ffmpeg -i x.png -q:v 2 cover.jpg`, well under 2 MB). 2-3 short lines, 2-4 words each; the
  saffron words are the curiosity. Pick a frame whose top third is calm (the title sits there).
- Upload text: fill `<skill>/references/upload_template.md` per Short (title with #Shorts, description ending with the
  full video's link, sources, AI disclosure, tags, "Related video" = the full film, pinned comment). Shorts go up
  after the full video is live. Never upload; give the user the file paths.

## Lessons (from the first run)

- Crops of the landscape film looked second-hand; native 9:16 animation with the same cast is what the owner accepted.
- Never answer in a Short: list the giveaway cards/phrases per Short and check the frames for them (they hide in
  backgrounds and in cards that overlap the subject).
- The narration and lines are fixed before the picture; scenes are cued to words (`E.cue`), about +-0.3 s.
- The end card starts on "The full story": keep the last 1-2 s before it as the image people pause on.
