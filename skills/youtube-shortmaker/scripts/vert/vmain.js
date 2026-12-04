// Frame composer for the vertical teasers (from ../../video/main.js, portrait canvas, one scene per teaser).
// The scene file registers E.scenes[<teaser name>] = t => ({cam, bg, world, screen}) exactly like a film scene
// (screen coordinates are the 540 x 960 canvas). The text layer (hook, tag, captions, end card) is drawn by vtext.js over it.
(() => {
  const { C } = E, ORDER = E.ORDER;
  const Q = new URLSearchParams(location.search);
  E.DEV = Q.get('dev') === '1';
  E.CAM_DRIFT = Q.get('drift') === '0' ? 0 : 1;
  const defs = () => `<defs>
    <pattern id="gridp" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M10,0 L0,0 0,10" fill="none" stroke="${C.grid}" stroke-width="0.7"/></pattern>
    <linearGradient id="shaftg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF8E6" stop-opacity="0.9"/><stop offset="1" stop-color="#FFF8E6" stop-opacity="0"/></linearGradient>
    <radialGradient id="lampg"><stop offset="0" stop-color="#FFE3A8" stop-opacity="0.95"/><stop offset="1" stop-color="#FFE3A8" stop-opacity="0"/></radialGradient>
    <radialGradient id="vign" cx="0.5" cy="0.5" r="0.8"><stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#2A1A0A" stop-opacity="0.3"/></radialGradient>
    <linearGradient id="vcapg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0E1220" stop-opacity="0"/><stop offset="1" stop-color="#0E1220" stop-opacity="0.55"/></linearGradient>
    <linearGradient id="vtopg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0E1220" stop-opacity="0.5"/><stop offset="1" stop-color="#0E1220" stop-opacity="0"/></linearGradient>
    <filter id="flat"><feOffset dx="0" dy="0"/></filter>
    <clipPath id="vp"><rect x="0" y="0" width="${E.W}" height="${E.H}"/></clipPath>
    ${E.GRAIN ? `<pattern id="grain" width="256" height="256" patternUnits="userSpaceOnUse"><image href="${E.GRAIN}" width="256" height="256"/></pattern>` : ''}
    ${E.extraDefs ? E.extraDefs() : ''}
  </defs>`;
  E.camTf = cam => `translate(${(E.W / 2).toFixed(2)},${(E.H / 2).toFixed(2)}) scale(${cam.z.toFixed(4)}) translate(${(-cam.x).toFixed(2)},${(-cam.y).toFixed(2)})`;
  const drift = (t, cam) => E.CAM_DRIFT ? { x: cam.x + E.noise1(t * 0.05, 'cx') * 4 * E.CAM_DRIFT / cam.z, y: cam.y + E.noise1(t * 0.05, 'cy') * 3 * E.CAM_DRIFT / cam.z, z: cam.z } : cam;
  let frameT = null;
  E.toScreen = (cam, p) => { const c = frameT === null ? cam : drift(frameT, cam); return [(p[0] - c.x) * c.z + E.W / 2, (p[1] - c.y) * c.z + E.H / 2]; };
  E.view = cam => ({ x0: cam.x - E.W / 2 / cam.z, x1: cam.x + E.W / 2 / cam.z, y0: cam.y - E.H / 2 / cam.z, y1: cam.y + E.H / 2 / cam.z });
  const devOverlay = t => {
    const b = E.beatAt(t);
    let s = E.rect(0, 0, 300, 20, { fill: '#000', opacity: 0.6 }) + E.text(6, 10.5, `${t.toFixed(2)} s  ${b ? b.id : '(pause)'}`, { size: 12, fill: '#fff', anchor: 'start', font: E.FONT.mono });
    const iss = E.stageCheck();
    iss.slice(0, 8).forEach((x, i) => { s += E.rect(0, 24 + i * 17, E.W, 16, { fill: '#C8372D', opacity: 0.85 }) + E.text(4, 32.5 + i * 17, `${x.rule} ${x.who}: ${x.detail}`.slice(0, 80), { size: 11, fill: '#fff', anchor: 'start', font: E.FONT.mono }); });
    return s;
  };
  window.renderFrame = t => {
    frameT = t;
    const id = ORDER[0], f = E.scenes[id];
    let body;
    if (!f) body = E.rect(0, 0, E.W, E.H, { fill: '#333' }) + E.text(E.W / 2, E.H / 2, 'missing scene ' + id, { fill: '#fff' });
    else {
      E.stageBegin(); const r = f(t); const cam = drift(t, r.cam || { x: E.W / 2, y: E.H / 2, z: 1 }); E.stageEnd(cam);
      body = (r.bg || '') + (r.world ? `<g transform="${E.camTf(cam)}">${r.world}</g>` : '') + (r.screen || '');
      body = `<g clip-path="url(#vp)">${body}</g>`;
    }
    const grain = E.GRAIN ? `<rect width="${E.W}" height="${E.H}" fill="url(#grain)" opacity="0.07" style="mix-blend-mode:multiply"/>` : '';
    document.getElementById('stage').innerHTML = defs() + `<rect width="${E.W}" height="${E.H}" fill="${C.paper}"/>` + body +
      `<rect width="${E.W}" height="${E.H}" fill="url(#vign)"/>` + grain + (E.vtext ? E.vtext(t) : '') + (E.DEV ? devOverlay(t) : '');
  };
  window.setupPromo = async () => {
    const c = document.createElement('canvas'); c.width = c.height = 256;
    const x = c.getContext('2d'), im = x.createImageData(256, 256), r = E.rng(1234);
    for (let i = 0; i < im.data.length; i += 4) { const v = 150 + r() * 105; im.data[i] = v; im.data[i + 1] = v * 0.97; im.data[i + 2] = v * 0.9; im.data[i + 3] = 255; }
    x.putImageData(im, 0, 0); E.GRAIN = c.toDataURL('image/png');
    for (const f of ['400 16px Inter', '500 16px Inter', '600 16px Inter', '700 16px Inter', '400 14px "JetBrains Mono"', '700 14px "JetBrains Mono"', '400 16px Caveat', '700 16px Caveat']) await document.fonts.load(f);
    await document.fonts.ready;
    if (E.fontsLoaded) E.fontsLoaded();
  };
  window.promoReady = new Promise(resolve => {
    const go = async () => { await window.setupPromo(); resolve(true); };
    if (document.readyState === 'complete') go(); else window.addEventListener('load', go);
  });
})();
