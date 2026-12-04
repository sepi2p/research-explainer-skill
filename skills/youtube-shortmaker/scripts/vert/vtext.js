// Text layer of a vertical teaser (screen space, 540 x 960), drawn over the scene by vmain.js. Written once, shared by every
// teaser; scenes never draw captions, the hook, the tag or the end card themselves.
//   hook      big boxed question/claim at the top for the first TEASER.hook_s seconds (pops in, fades out)
//   tag       small saffron label at the top for 6 s after the hook
//   captions  the words being spoken, 1-4 words at a time, centred at y ~ 690 (above the Shorts title area, left of the
//             like/comment buttons); the hook's own words are not captioned while the hook is on screen
//   end card  from TEASER.end_at: the picture dims, "FULL STORY", the film title, "video linked below" with a nudging arrow
// Safe areas (YouTube Shorts UI): keep anything that matters inside x 30..470 and y 90..790. Scenes: keep faces and the
// object being talked about between y 150 and 640; the band y 640..760 belongs to the captions.
(() => {
  const T = window.TEASER, { C } = E;
  const CAP_Y = 700, HOOK_Y = 128;
  E.VSAFE = { x0: 30, x1: 470, top: 150, capTop: 640, capBottom: 760 };
  const esc = E.esc;
  const chunk = txt => { const out = []; let cur = [];
    for (const w of txt.split(/\s+/)) { cur.push(w); if (cur.length >= 4 || (cur.length >= 2 && /[,.:;?!"”]$/.test(w))) { out.push(cur.join(' ')); cur = []; } }
    if (cur.length) out.push(cur.join(' ')); return out; };
  const caps = [];
  for (const b of E.TL.beats) {
    const ch = chunk(b.text), n = ch.reduce((a, c) => a + c.length + 3, 0); let x = b.start;
    for (const c of ch) { const d = (b.end - b.start) * (c.length + 3) / n; caps.push([x, x + d, c]); x += d; }
  }
  const outline = (x, y, s, o) => {   // white bold words with a dark rim (paint-order keeps the rim outside)
    const w = o.weight || 800, size = o.size, fill = o.fill || '#fff';
    return `<text x="${x}" y="${y}" text-anchor="middle" dominant-baseline="central" font-family="Inter, sans-serif" font-weight="${w}" font-size="${size}"
      fill="${fill}" stroke="#141826" stroke-width="${o.sw || size * 0.16}" stroke-linejoin="round" paint-order="stroke" letter-spacing="${o.ls || 0}"
      ${o.op !== undefined ? `opacity="${o.op.toFixed(3)}"` : ''}>${esc(s)}</text>`;
  };
  const wrap = (s, size, maxW) => { const words = s.split(' '), lines = []; let cur = '';
    for (const w of words) { const t2 = cur ? cur + ' ' + w : w; if (E.textW(t2, size, 800) > maxW && cur) { lines.push(cur); cur = w; } else cur = t2; }
    if (cur) lines.push(cur); return lines; };
  // thumbnail mode (?thumb=LINE|LINE|*SAFFRON WORDS*): no captions/hook/tag/end card, a big title over the picture
  const TH = new URLSearchParams(location.search).get('thumb');
  const thumb = () => {
    const lines = TH.split('|'), lh = 78, y0 = 150;
    let s = `<rect width="${E.W}" height="460" fill="url(#vtopg)"/>`;
    lines.forEach((l, i) => {
      const size = Math.min(70, 480 / E.textW(l.replace(/\*/g, ''), 1, 800));
      const parts = l.split('*'); let x = E.W / 2 - E.textW(l.replace(/\*/g, ''), size, 800) / 2, y = y0 + i * lh, out = '';
      parts.forEach((pt, k) => { if (!pt) return; const w = E.textW(pt, size, 800);
        out += `<text x="${x.toFixed(1)}" y="${y}" font-family="Inter, sans-serif" font-weight="800" font-size="${size}" fill="${k % 2 ? '#F2C14E' : '#fff'}" stroke="#141826" stroke-width="11" stroke-linejoin="round" paint-order="stroke" dominant-baseline="central">${esc(pt)}</text>`; x += w; });
      s += out; });
    return s;
  };
  E.vtext = t => {
    if (TH) return thumb();
    let s = '';
    // ---- end card
    if (t >= T.end_at) {
      const k = E.clamp((t - T.end_at) / 0.4);
      s += E.rect(0, 0, E.W, E.H, { fill: '#121624', opacity: 0.86 * E.ease.out(k) });
      const a1 = E.clamp((t - T.end_at - 0.15) / 0.3), a2 = E.clamp((t - T.end_at - 0.3) / 0.35), a3 = E.clamp((t - T.end_at - 0.7) / 0.35);
      s += outline(E.W / 2, 330, 'FULL STORY', { size: 26, fill: '#F2C14E', ls: 4, op: a1, sw: 0 });
      const lines = T.end_title.split('\n'), sc = 0.85 + 0.15 * E.ease.out(a2);
      s += `<g transform="translate(${E.W / 2},${430}) scale(${sc.toFixed(3)})">` +
        lines.map((l, i) => outline(0, (i - (lines.length - 1) / 2) * 56, l, { size: 50, op: a2, sw: 0 })).join('') + '</g>';
      const yb = 430 + lines.length * 28 + 70, nud = 6 * Math.sin(Math.max(0, t - T.end_at - 0.7) * 5);
      s += outline(E.W / 2, yb, 'video linked below', { size: 26, weight: 600, op: a3, sw: 0 });
      s += `<g transform="translate(${E.W / 2},${yb + 48 + nud * a3})" opacity="${a3.toFixed(3)}"><path d="M-14,-10 L0,6 L14,-10" fill="none" stroke="#F2C14E" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></g>`;
      return s;
    }
    // ---- hook
    if (t < T.hook_s + 0.25) {
      const pin = E.ease.out(E.clamp(t / 0.22)), out = 1 - E.clamp((t - T.hook_s) / 0.25), sc = 0.82 + 0.18 * pin;
      const lines = T.hook.split('\n'), size = 48, lh = 58, bw = Math.max(...lines.map(l => E.textW(l, size, 800))) + 44, bh = lines.length * lh + 26;
      s += `<g transform="translate(${E.W / 2},${HOOK_Y + bh / 2}) scale(${sc.toFixed(3)})" opacity="${(pin * out).toFixed(3)}">` +
        E.rect(-bw / 2, -bh / 2, bw, bh, { fill: "#141826", opacity: 0.78, r: 14 }) +
        lines.map((l, i) => outline(0, (i - (lines.length - 1) / 2) * lh, l, { size, sw: 0 })).join('') + '</g>';
    } else if (t < T.hook_s + 6.3) {
      const a = Math.min(E.clamp((t - T.hook_s) / 0.3), 1 - E.clamp((t - T.hook_s - 6) / 0.3));
      s += outline(E.W / 2, 92, T.tag, { size: 19, fill: '#F2C14E', ls: 2.5, op: a, sw: 4.5 });
    }
    // ---- captions
    const c = caps.find(([a, b]) => t >= a && t < b);
    if (c && !(c[0] < T.hook_s - 0.1)) {
      const age = t - c[0], pop = 0.9 + 0.1 * E.ease.out(E.clamp(age / 0.09));
      const lines = wrap(c[2], 40, 430);
      s += `<g transform="translate(${E.W / 2},${CAP_Y}) scale(${pop.toFixed(3)})">` +
        lines.map((l, i) => outline(0, (i - (lines.length - 1) / 2) * 48, l, { size: 40 })).join('') + '</g>';
    }
    return s;
  };
})();
