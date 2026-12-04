#!/usr/bin/env python3
"""make_teaser.py: a hook-only YouTube Short (9:16) cut from a finished explainer film. It never answers the question:
it ends on a cliffhanger card that points to the full video ("FULL STORY ... video linked below").

    python3 make_teaser.py teaser_x.json --layout-only          # timing only: work/<name>/layout.json (for vert/make_page.py)
    python3 make_teaser.py teaser_x.json --video <abs.mp4>       # sound for a picture drawn natively in 9:16 (vert/): the usual way
    python3 make_teaser.py teaser_x.json                         # quick mode: 9:16 crops of the 16:9 film + burned-in text
    add --width 1080 for the export (default 480 = draft; the height is 16/9 of the width)

Config (paths relative to the config file):
  name, hook ("Why does the scale\\Nnever agree?"), tag (small label after the hook), end_title, hook_s (default 2.8),
  video (the film's finished 16:9 export: picture for quick mode), srt (its subtitles: captions for film pieces),
  timeline (the film's timeline.json with beats {id, start, end, text}; default ../timeline.json),
  stems: {voice: the film's voice stem wav (48 kHz, film length), sfx: optional foley stem},
  lines: the new lines file (default teaser_lines.json: [{id, text}], clips in voice/<id>.wav, 48 kHz),
  music: {generator: "../audio.py", kind, seed}  (a fresh stretch from the film's own score generator, if it has
         section()/S.render like the research-explainer films) | {file: "../build/music.wav", from: 120.0} | omitted,
  pieces: played back to back:
    {"film": [a, b], "shots": [[t0, t1, cx0, cx1, w(, h, cy)], ...]}  film speech (+ foley) a..b; shots used in quick mode
    {"line": "T101", "shots": [...]}                                  a new line over film picture (muted) in quick mode
    optional "caption": the words actually heard, when a film piece starts or ends inside a beat
  The last piece must be a new line containing "The full story": the end card starts there.
Output: <name>_<W>x<H>.mp4 (quick) or <name>_vert_<W>x<H>.mp4 (--video). Mix: -14 LUFS, true peak -1.5 dBTP (ffmpeg loudnorm).
Needs: python3 with numpy + soundfile, ffmpeg with libass."""
import json, sys, subprocess, pathlib, re, wave, importlib.util, os
import numpy as np, soundfile as sf
ARGV = sys.argv[:]
CFGP = pathlib.Path(ARGV[1]).resolve(); HERE = CFGP.parent; cfg = json.loads(CFGP.read_text())
W = int(ARGV[ARGV.index('--width') + 1]) if '--width' in ARGV else 480
H = round(W * 16 / 9 / 2) * 2; k = W / 1080; SR = 48000
P = lambda v: (HERE / v).resolve() if v else None
SRC, SRT = P(cfg.get('video')), P(cfg.get('srt'))
TLF = P(cfg.get('timeline', '../timeline.json'))
WORK = HERE / 'work' / cfg['name']; WORK.mkdir(parents=True, exist_ok=True)
VOICEDIR = P(cfg.get('voice_dir', 'voice')); LINES = P(cfg.get('lines', 'teaser_lines.json'))

def clip_dur(lid):
    with wave.open(str(VOICEDIR / f'{lid}.wav')) as w: return w.getnframes() / w.getframerate()
LEAD, TAIL = 0.12, 0.30
pieces, t = [], 0.0
for p in cfg['pieces']:
    d = (p['film'][1] - p['film'][0]) if 'film' in p else LEAD + clip_dur(p['line']) + TAIL
    pieces.append({**p, 'at': t, 'dur': d}); t += d
SPEECH_END = t; HOLD = cfg.get('hold_s', 1.4); TOTAL = t + HOLD
lines = {l['id']: l['text'] for l in json.loads(LINES.read_text())}

# ------------------------------------------------------------------ captions (quick mode) and the end-card time
def ts(s): h, m, r = s.split(':'); a, b = r.split(','); return int(h) * 3600 + int(m) * 60 + int(a) + int(b) / 1000
cues = []
if SRT and SRT.exists():
    for blk in re.split(r'\n\s*\n', SRT.read_text().strip()):
        L = blk.strip().splitlines(); a, b = [ts(x.strip()) for x in L[1].split('-->')]; cues.append((a, b, ' '.join(L[2:])))
def chunk(txt):
    out, cur = [], []
    for w in txt.split():
        cur.append(w)
        if len(cur) >= 4 or (len(cur) >= 2 and w[-1] in ',.:;?!"'): out.append(' '.join(cur)); cur = []
    if cur: out.append(' '.join(cur))
    return out
def spread(a, b, txt, sink):
    ch = chunk(txt); n = sum(len(c) + 3 for c in ch); x = a
    for c in ch: d = (b - a) * (len(c) + 3) / n; sink.append((x, x + d, c)); x += d
caps = []
for p in pieces:
    if 'film' in p:
        a0, b0 = p['film']
        if 'caption' in p: spread(p['at'] + 0.1, p['at'] + p['dur'] - 0.25, p['caption'], caps); continue
        for a, b, txt in cues:
            if b <= a0 or a >= b0: continue
            ws = txt.split(); fa = max(0, (a0 - a) / (b - a)); fb = min(1, (b0 - a) / (b - a))
            ws = ws[round(fa * len(ws)): round(fb * len(ws))] if (fa > 0 or fb < 1) else ws
            if ws: spread(p['at'] + max(a, a0) - a0, p['at'] + min(b, b0) - a0, ' '.join(ws), caps)
    else: spread(p['at'] + LEAD, p['at'] + LEAD + clip_dur(p['line']), lines[p['line']], caps)
last = pieces[-1]; lt = lines[last['line']]; i_fs = lt.rfind('The full story'); tail_txt = lt[i_fs:] if i_fs >= 0 else lt[-30:]
END_AT = last['at'] + LEAD + clip_dur(last['line']) * (1 - len(tail_txt) / len(lt)) - 0.15
caps = [(a, min(b, END_AT), c) for a, b, c in caps if a < END_AT - 0.2]

# ------------------------------------------------------------------ layout for the vertical page
FTL = json.loads(TLF.read_text()); FB = FTL['beats'] if isinstance(FTL['beats'], list) else list(FTL['beats'].values())
beats = []
for p in pieces:
    if 'film' in p:
        a0, b0 = p['film']; inb = [x for x in FB if x['end'] > a0 and x['start'] < b0]
        for x in inb:
            s0, e0 = max(x['start'], a0), min(x['end'], b0)
            txt = p['caption'] if ('caption' in p and len(inb) == 1) else x['text']
            beats.append({'id': x['id'], 'speaker': 'NAR', 'text': txt, 'start': round(p['at'] + s0 - a0, 3), 'end': round(p['at'] + e0 - a0, 3)})
    else:
        beats.append({'id': p['line'], 'speaker': 'NAR', 'text': lines[p['line']], 'start': round(p['at'] + LEAD, 3), 'end': round(p['at'] + LEAD + clip_dur(p['line']), 3)})
layout = {'name': cfg['name'], 'total': round(TOTAL, 3), 'speech_end': round(SPEECH_END, 3), 'end_at': round(END_AT, 3),
          'hook': cfg['hook'].replace('\\N', '\n'), 'hook_s': cfg.get('hook_s', 2.8), 'tag': cfg['tag'],
          'end_title': cfg['end_title'].replace('\\N', '\n'), 'beats': beats, 'pieces': [{k2: v for k2, v in p.items() if k2 != 'shots'} for p in pieces]}
(WORK / 'layout.json').write_text(json.dumps(layout, indent=1))
if '--layout-only' in ARGV: print('layout', WORK / 'layout.json'); sys.exit(0)
VIDEO = ARGV[ARGV.index('--video') + 1] if '--video' in ARGV else None

# ------------------------------------------------------------------ sound
def rd(path):
    x, sr = sf.read(str(path), dtype='float32', always_2d=True)
    if sr != SR: raise SystemExit(f'{path}: {sr} Hz, expected {SR}')
    return x if x.shape[1] == 2 else np.repeat(x[:, :1], 2, axis=1)
def active_rms(x):   # RMS of the speech itself (50 ms blocks above -40 dBFS)
    m = x.mean(axis=1); n = len(m) // 2400 * 2400; b = m[:n].reshape(-1, 2400); r = np.sqrt((b ** 2).mean(axis=1)); r = r[r > 0.01]
    return float(np.sqrt((r ** 2).mean())) if len(r) else 1e-3
st = cfg.get('stems', {}); VOX = rd(P(st.get('voice', '../build/voice.wav'))); SFX = rd(P(st['sfx'])) if st.get('sfx') else None
N = int(round(TOTAL * SR)); voice = np.zeros((N, 2), np.float32); sfx = np.zeros((N, 2), np.float32); speech, ref = [], []
for p in pieces:
    if 'film' not in p: continue
    i = int(p['at'] * SR); a, b = int(p['film'][0] * SR), int(p['film'][1] * SR); seg = VOX[a:b]; n = len(seg)
    f = np.ones(n, np.float32); m = int(0.03 * SR); f[:m] = np.linspace(0, 1, m); f[-m:] = np.linspace(1, 0, m)
    voice[i:i + n] += seg * f[:, None]; ref.append(active_rms(seg)); speech.append((p['at'], p['at'] + p['dur']))
    if SFX is not None: sfx[i:i + n] += SFX[a:b] * f[:, None]
target = float(np.median(ref)) if ref else 0.1
for p in pieces:
    if 'line' not in p: continue
    x = rd(VOICEDIR / f"{p['line']}.wav"); x *= np.float32(target / active_rms(x))
    i = int((p['at'] + LEAD) * SR); voice[i:i + len(x)] += x[: N - i]; speech.append((p['at'] + LEAD, p['at'] + LEAD + len(x) / SR))
mus, music, info = cfg.get('music') or {}, None, 'no music'
if mus.get('generator'):
    try:
        cwd = os.getcwd(); spec = importlib.util.spec_from_file_location('film_audio', P(mus['generator'])); A = importlib.util.module_from_spec(spec)
        argv0 = sys.argv; sys.argv = sys.argv[:1]; sys.path.insert(0, str(P(mus['generator']).parent)); spec.loader.exec_module(A); sys.argv = argv0; os.chdir(cwd)
        ev, bpm = A.section(mus['kind'], TOTAL + 1.0, mus.get('seed', 7), lead=None)
        ev = [e for e in ev if (e['t'] if isinstance(e, dict) else e[0]) < TOTAL - 0.4]
        music = A.S.render(ev, TOTAL + 4.0, master=False); music = A.S.room(music, size=.5, mix=.24, predelay=.02, damp=.6)[:N]
        info = f"music: {mus['kind']} {bpm} bpm from {mus['generator']}"
    except Exception as e: print('music generator failed, falling back:', e)
if music is None and mus.get('file'):
    x = rd(P(mus['file'])); a = int(mus.get('from', 0) * SR); music = x[a:a + N]; info = f"music: {mus['file']} from {mus.get('from', 0)} s"
if music is not None:
    music = np.pad(music, ((0, max(0, N - len(music))), (0, 0)))[:N]
    music *= np.float32(target * 10 ** (-10 / 20) / max(active_rms(music), 1e-4))          # bed 10 dB under the voice
    env = np.zeros(N, np.float32); tt = np.arange(N) / SR
    for a, b in speech: env = np.maximum(env, np.interp(tt, [a - 0.3, a, b, b + 0.6], [0, 1, 1, 0]).astype(np.float32))
    music *= (10 ** (-12.0 * env / 20))[:, None]                                            # ducked 12 dB under speech
    i0 = int((TOTAL - 1.6) * SR); fo = np.ones(N, np.float32); fo[i0:] = np.cos(np.linspace(0, np.pi / 2, N - i0)) ** 2; music *= fo[:, None]
else: music = np.zeros((N, 2), np.float32)
raw = WORK / 'mix_raw.wav'; sf.write(str(raw), voice + music + sfx, SR, subtype='FLOAT')
meas = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(raw), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                      capture_output=True, text=True).stderr
J = json.loads(meas[meas.rfind('{'): meas.rfind('}') + 1])
ln = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={J['input_i']}:measured_TP={J['input_tp']}:measured_LRA={J['input_lra']}:measured_thresh={J['input_thresh']}:offset={J['target_offset']}:linear=true"
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-af', ln + ',aresample=48000', '-c:a', 'pcm_s24le', str(WORK / 'mix.wav')], check=True)
raw.unlink()

# ------------------------------------------------------------------ picture
if VIDEO:
    out = HERE / f"{cfg['name']}_vert_{W}x{H}.mp4"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VIDEO, '-i', str(WORK / 'mix.wav'), '-map', '0:v', '-map', '1:a', '-t', f'{TOTAL:.3f}', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k' if W < 1080 else '320k', '-ar', '48000', '-movflags', '+faststart', str(out)], check=True)
    print(f"{out.name}: {TOTAL:.1f} s, end card at {END_AT:.1f} s, {info}"); sys.exit(0)

# quick mode: each shot is a crop window of the 16:9 film (w = share of the frame width; <= 0.45 fills the 9:16 frame;
# wider windows sit over a blurred copy; optional h, cy crop a band), panning cx0 -> cx1 (smoothstep)
FW, FH = [int(x) for x in subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(SRC)], capture_output=True, text=True).stdout.strip().split(',')]
segs = []
for i, p in enumerate(pieces):
    shots = [list(s) for s in p['shots']]; need = p['dur']; have = sum(s[1] - s[0] for s in shots)
    for j, sh in enumerate(shots):
        t0, t1, cx0, cx1, w = sh[:5]; hh = sh[5] if len(sh) > 5 else 1.0; cy = sh[6] if len(sh) > 6 else 0.5
        d = t1 - t0 + ((need - have) if j == len(shots) - 1 else 0); play = min(d, t1 - t0); f = WORK / f'p{i:02d}_s{j}.mp4'
        cw = min(FW, max(2, round(FW * w / 2) * 2)); full = w <= 0.45 and hh >= 1.0
        ch = min(FH, round(FH * hh / 2) * 2); ys = max(0, min(FH - ch, round(cy * FH - ch / 2)))
        if full: cw = round(FH * W / H / 2) * 2
        sm = f"(({cx0})+(({cx1})-({cx0}))*(st(0,min(1,t/{max(play, 0.01):.3f}))*0+ld(0)*ld(0)*(3-2*ld(0))))"
        xexp = f"max(0,min(iw-ow,{sm}*iw-ow/2))"
        if full: vf = f"[0:v]crop={cw}:{FH}:x='{xexp}':y=0,scale={W}:{H}:flags=lanczos,setsar=1"
        else:
            fh = round(W * ch / cw / 2) * 2; y = round((H * 0.40 - fh / 2) / 2) * 2; bgw = round(ch * W / H / 2) * 2
            vf = (f"[0:v]split[a][b];[a]crop={bgw}:{ch}:x='{xexp}':y={ys},scale={W}:{H},gblur=sigma={max(6, round(28 * k))},eq=brightness=-0.10:saturation=0.8[bg];"
                  f"[b]crop={cw}:{ch}:x='{xexp}':y={ys},scale={W}:{fh}:flags=lanczos[fg];[bg][fg]overlay=0:{y},setsar=1")
        vf += f",fps=30,tpad=stop_mode=clone:stop_duration={max(0, d - play) + 0.1:.3f},trim=duration={d:.3f}"
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t0:.3f}', '-t', f'{play:.3f}', '-i', str(SRC), '-filter_complex', vf, '-an',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', str(f)], check=True)
        segs.append(f)
(WORK / 'list.txt').write_text(''.join(f"file '{s}'\n" for s in segs))
def at(x): return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
fs = lambda v: round(v * k); HOOK_END = cfg.get('hook_s', 2.8)
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,Inter ExtraBold,{fs(92)},&H00FFFFFF,&H00FFFFFF,&H40101318,&H40101318,0,0,0,0,100,100,0,0,3,{fs(18)},0,8,{fs(70)},{fs(70)},{fs(220)},1
Style: Tag,Inter ExtraBold,{fs(40)},&H0058D6FF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,{fs(4)},{fs(2)},8,{fs(70)},{fs(70)},{fs(150)},1
Style: Cap,Inter ExtraBold,{fs(80)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,{fs(7)},{fs(3)},8,{fs(110)},{fs(170)},{fs(1240)},1
Style: Box,Inter,{fs(20)},&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: E1,Inter ExtraBold,{fs(46)},&H0058D6FF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,2,0,1,0,0,5,{fs(80)},{fs(80)},0,1
Style: E2,Inter ExtraBold,{fs(96)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,{fs(80)},{fs(80)},0,1
Style: E3,Inter ExtraBold,{fs(54)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,{fs(80)},{fs(80)},0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ass += f"Dialogue: 2,{at(0)},{at(HOOK_END)},Hook,,0,0,0,,{{\\fscx80\\fscy80\\t(0,180,\\fscx100\\fscy100)\\fad(0,200)}}{cfg['hook']}\n"
ass += f"Dialogue: 2,{at(HOOK_END)},{at(min(END_AT, HOOK_END + 6.0))},Tag,,0,0,0,,{{\\fad(250,150)}}{cfg['tag']}\n"
for a, b, c in caps:
    if a < HOOK_END - 0.1: continue
    ass += f"Dialogue: 1,{at(a)},{at(b)},Cap,,0,0,0,,{{\\fscx90\\fscy90\\t(0,90,\\fscx100\\fscy100)}}{c}\n"
ass += f"Dialogue: 3,{at(END_AT)},{at(TOTAL)},Box,,0,0,0,,{{\\fad(350,0)\\1c&H1A1310&\\1a&H18&\\p1}}m 0 0 l {W} 0 {W} {H} 0 {H}{{\\p0}}\n"
cy = H * 0.42
ass += f"Dialogue: 4,{at(END_AT + 0.15)},{at(TOTAL)},E1,,0,0,0,,{{\\pos({W / 2},{cy - fs(250)})\\fad(250,0)}}FULL STORY\n"
ass += f"Dialogue: 4,{at(END_AT + 0.30)},{at(TOTAL)},E2,,0,0,0,,{{\\pos({W / 2},{cy})\\fad(250,0)}}{cfg['end_title']}\n"
ass += f"Dialogue: 4,{at(END_AT + 0.65)},{at(TOTAL)},E3,,0,0,0,,{{\\pos({W / 2},{cy + fs(300)})\\fad(250,0)}}video linked below  ↓\n"
(WORK / 'text.ass').write_text(ass)
out = HERE / f"{cfg['name']}_{W}x{H}.mp4"
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(WORK / 'list.txt'), '-i', str(WORK / 'mix.wav'),
                '-filter_complex', f"[0:v]ass={WORK / 'text.ass'}[v]", '-map', '[v]', '-map', '1:a', '-t', f'{TOTAL:.3f}',
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '20' if W < 1080 else '16', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '192k' if W < 1080 else '320k', '-ar', '48000', '-movflags', '+faststart', str(out)], check=True)
print(f"{out.name}: {TOTAL:.1f} s, {len(segs)} shots, end card at {END_AT:.1f} s, {info}")
