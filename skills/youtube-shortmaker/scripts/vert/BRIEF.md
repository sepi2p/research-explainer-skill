# Brief: native 9:16 teaser scenes (YouTube Shorts)

Never publish, push or upload; no paid API calls; never print secrets. Small stills only, under shorts/vert/proof/<teaser>/.

## What a teaser is
A 30-45 s vertical Short that makes people want the full film. It NEVER answers the question: it shows the setup, the
tension, the strange detail, and stops on a cliffhanger. The narration is final and already timed (new hook/cliffhanger
lines T1xx/T2xx in the same voice + exact stretches of the film's narration). Cropping the 16:9 film into 9:16 (quick mode) gives
small figures and a blurred band; owners notice. Your job: the PICTURE, drawn natively for a portrait screen with the film's own engine, cast, sets and props.

## The page (already built; do not change it)
- `shorts/vert/<teaser>.html` loads the film's engine and components READ-ONLY from `../../video/` (lib, engine/core.js,
  components/*.js), then `vsize.js` (E.W = 540, E.H = 960), `tl_<teaser>.js` (the timeline: window.TL beats with teaser-time
  start/end/text, window.TEASER), `vtext.js` (the text layer), your `scenes/<teaser>.js`, and `vmain.js` (the composer).
- Your scene file registers `E.scenes['<teaser>'] = t => ({cam, bg, world, screen})` exactly like a film scene
  (read `../../video/ENGINE.md`: scene contract, camera, E.etrack, E.at, E.twos, E.cue(id, 'exact words'), E.B(id), staging
  rules, palette). Only differences: the canvas is 540 x 960 (screen space), there is one scene for the whole teaser (do your
  own shot changes inside it: hard cuts with 0.01 s E.etrack keys, or your own short dissolves by drawing two shots with
  opacity), and `t` is TEASER time (0 .. TEASER.total).
- vtext.js draws the hook (top, first TEASER.hook_s s), a small tag, the captions (centred around y 700, band y 640..760)
  and the end card (from TEASER.end_at: the picture is dimmed to ~14 % and covered by the title). NEVER draw captions,
  the hook text or an end card yourself. Keep drawing a good picture until TEASER.total (it shows faintly under the card).
- Shorts UI safe area: everything that matters inside x 30..470 and y 150..640 (faces, the object being talked about,
  readable cards). Below y 760 the YouTube title/channel overlay sits; on the right (x > 470, y 480..820) the buttons.
  During the hook (t < hook_s) the top band y 90..260 is covered by the hook box: keep the subject below it.

## What good looks like here (Shorts pace, not film pace)
- Native portrait composition: one big subject, centred, filling the frame (a character at z 1.6-2.4 is 300-450 px tall;
  a prop or card 300-440 px wide). Use the vertical: stack things (a gift above a crowd, a galaxy above a lockpick, a card
  above a face). No small figures in a wide street.
- Something meaningful changes every 1.5-2.5 s, tied to the words (E.cue): a cut to a new framing, a reveal, a prop
  arriving, a stamp, a push-in on the key word. A new shot at least every ~4 s. Faster than the film; never frantic.
  No meaningless wobble or drift (the composer already adds the film's tiny idle drift).
- Stepped animation stays on the engine cadence (E.twos: 15 steps/s; boil 7.5/s): never invent another stepped rate.
- Reuse the film's acting and gags for these exact lines: read the film scene(s) listed below and lift their helpers and
  beats (copy code into your file's closure; never edit the film). Characters: both arms attached, props in hand or on a
  surface, nobody's mouth moves (the narrator has no body), nothing over a face.
- Readable: card body text >= 22 px, labels >= 18 px on the 540-wide canvas. Real quotes/numbers keep their source line
  (as in the film), shown big and briefly. One focal card at a time.
- Hard rule for teasers: do not show anything that answers the teaser's question (listed per teaser below). Curiosity, not
  conclusions.
- The last 1-2 s before TEASER.end_at should be the strongest, most intriguing image (it is what people pause on).

## Method
1. Read: this brief, the teaser's tl_<teaser>.js (beats, times, text), ../teaser_lines.json, the film's script / claims ledger
   (accuracy rules) and the direction for these lines, ../../video/ENGINE.md, the APIs at the top of the components you use,
   and the film scene(s) listed for your teaser. Look at the film's proof sheets in ../../proof/ if useful.
2. Write a shot list as a comment at the top of your file (time, beat/cue word, framing, what changes).
3. Implement. Render stills (from shorts/vert/):
   `node ../../video/render_seg.mjs <teaser>.html /dev/null --format vertical --width 540 --height 960 --stills "0.5,1.5,..." --stills-dir proof/<teaser>`
   every ~1 s over the whole teaser plus 0.2 s strips around cuts and reveals. Tile them into sheets (ffmpeg tile or the
   imaging Python <a python with Pillow/numpy>) and LOOK at every sheet with the Read tool.
   Criticise as a demanding owner: is every frame a strong vertical picture? Is the subject big? Does the picture show what is
   being said right now? Anything cut at the edge, overlapping, floating, unreadable, or giving away the answer?
   `?dev=1` (add `--query dev=1`) shows the staging check's issues on the frame.
4. Render the whole teaser as a draft video:
   `node ../../video/render_seg.mjs <teaser>.html proof/<teaser>/draft.mp4 --format vertical --width 480 --height 854 --duration <TEASER.total>`
   and run `<a python with Pillow/numpy> <research-explainer>/scripts/check_static.py proof/<teaser>/draft.mp4 --srt <an srt you write from the beats into proof/<teaser>/>`
   (no still stretch >= 2.5 s under speech) and `<research-explainer>/scripts/check_cadence.py` (read-only). Fix.
5. At least three rounds of look-and-fix. Then delete nothing; leave draft.mp4 in proof/<teaser>/.

Files you may write: ONLY `shorts/vert/scenes/<teaser>.js` and `shorts/vert/proof/<teaser>/*`. Do not edit the page, vtext.js,
vmain.js, tl_*.js, make_page.py, anything in ../../video/, the film, the installed skills or any other project. If something
in the shared files is in your way, work around it in your file and report it.

RETURN: the shot list with times, what you rendered and looked at (how many rounds), check results, remaining weaknesses,
anything you would change in vtext.js / the timing.
