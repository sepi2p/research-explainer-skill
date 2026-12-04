#!/usr/bin/env python3
"""Voice the new teaser lines with the FILM's own voice script (PAID when the film uses a paid voice: ask the user first).
Copy next to the teaser configs (<film>/shorts/) and run there:
    python3 voice_lines.py [--lines teaser_lines.json] [--cap 0.50]
Needs the film's voice.py (research-explainer films: functions voice_one(line), spent(); globals V, USAGE, CAP_USD) one folder
up. Same model, voice and pronunciation rules as the film; its own usage log (voice/usage.jsonl) and cost cap; every clip is
transcribed back and compared with its text. Clips: voice/<id>.wav (48 kHz)."""
import sys, json, pathlib
H = pathlib.Path.cwd(); sys.path.insert(0, str(H.parent))
import voice as v
LINES = sys.argv[sys.argv.index('--lines') + 1] if '--lines' in sys.argv else 'teaser_lines.json'
v.V = H / 'voice'; v.V.mkdir(exist_ok=True); v.USAGE = v.V / 'usage.jsonl'
v.CAP_USD = float(sys.argv[sys.argv.index('--cap') + 1]) if '--cap' in sys.argv else 0.50
NAR = json.loads((H.parent / 'narration.json').read_text())
first = [l for s in NAR['scenes'] for l in s['lines']][0]                  # the narrator's speaker code and voice
for l in json.loads((H / LINES).read_text()):
    r = v.voice_one({'speaker': first['speaker'], 'voice': first['voice'], **l})
    print(f"{r['id']}: {r['dur']:.1f}s sim {r['sim']} tries {r['tries']}" + ("  <-- CHECK (numbers as digits are fine)" if r['sim'] < 0.93 else '') + f"\n   heard: {r['transcript']}")
print(f'teaser voice cost so far {v.spent():.3f} USD (cap {v.CAP_USD})')
