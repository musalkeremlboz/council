// The pixel world of the drawn panels: a small picture of few inks, dithered between them, that the page shows twice as large.
// Everything stands in one dark country (stone, candle, fire, night water), so nineteen panels read as places of one world.
// What does not move is painted once and kept; a frame copies it and draws only what lives.
import { TAU, adimla, ara, dokular, el, gurultu, kareAra, karma, sinirla, yumusak } from "./sahne-kit.js";

export const B = 2;   // points of the page a pixel takes
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
export const bay = (x, y) => BAYER[(y & 3) * 4 + (x & 3)];
const sayi = (r, g, b) => ((255 << 24) | (b << 16) | (g << 8) | r) >>> 0;
/** A ramp of inks from dark to light. */
export const R = (...h) => Uint32Array.from(h, (s) => { const n = parseInt(s, 16); return sayi(n >> 16, (n >> 8) & 255, n & 255); });
const hsl = (h, s, l) => { const a = s * Math.min(l, 1 - l), f = (n) => { const k = (n + h / 30) % 12; return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))); }; return sayi(f(0), f(8), f(4)); };
const rampalar = new Map();
/** A ramp of one colour the way a painter mixes it: shadows lean to blue, lights to yellow. */
export function rampa(h, doy = 60) {
  const no = Math.round(((h % 360) + 360) % 360) * 1000 + Math.round(doy);
  if (!rampalar.has(no)) rampalar.set(no, Uint32Array.from([0.05, 0.11, 0.2, 0.33, 0.48, 0.64, 0.79, 0.92], (l, i) => { const g = i < 4 ? 250 : 52, f = ((g - h + 540) % 360) - 180; return hsl((h + f * [0.42, 0.3, 0.17, 0.05, 0.03, 0.1, 0.2, 0.3][i] + 360) % 360, doy / 100 * (i > 5 ? 0.85 : 1), l); }));
  return rampalar.get(no);
}
export const PAL = {
  tas: R("08070d", "120f1b", "1f1a2c", "322b45", "4a4261", "6d6485", "978eab"), sicak: R("0c0709", "25100d", "4b1f12", "7e3a17", "b7651f", "e29d42", "f8d98c"),
  gece: R("060818", "0b112c", "142049", "223670", "3a559a", "6f8fc6", "b9d0ee"), aksam: R("2c1f45", "5a3560", "99506d", "d67c6c", "f0b07e", "fbe2b4"), safak: R("33204d", "6b335f", "b34c63", "e67f5e", "f8b873", "fdeab8"),
  ates: R("2b0b0a", "5e130c", "9c220d", "d5470f", "f2801a", "fcb834", "fde585", "fffce6"), celik: R("15141f", "343648", "666c82", "a9b1c2", "eef3f7"), altin: R("2a1808", "5e3a10", "9d6a1c", "d9a53a", "fbe08c"),
  su: R("04121f", "07263b", "0c4560", "127089", "2ba3ad", "7fdccf", "e2fff4"), kumas: R("08060c", "1a111c", "371c25", "6b3027", "ad5a2b", "eca24b"), mum: R("4a3524", "8a6a45", "cfae7a", "f6e6bb"),
  tahta: R("0e0808", "26140f", "452518", "6e3f23", "9c6434", "cf9553"), kan: R("12060c", "2e0a16", "5c0f1f", "95182a", "cf3a3a", "f2826a", "ffd9b8"), kagit: R("2a1c1c", "5c4434", "96785a", "cbb083", "eeddb4", "fff8e2"),
  yosun: R("070d10", "0f1d1c", "1b3529", "2f5636", "548048", "93ad63"), ay: R("222a4c", "4a5687", "8492bd", "c3cbe0", "f3f2e6"), duman: R("16141f", "2c2938", "4a4659", "716c80", "a29db0"),
};
const HANE = { 0: "75557", 1: "26227", 2: "71747", 3: "71717", 4: "55711", 5: "74717", 6: "74757", 7: "71222", 8: "75757", 9: "75717", ":": "02020", "-": "00700", ",": "00024", S: "74717", B: "65656", " ": "00000" };

export class Resim {
  constructor(W, H) { this.W = W; this.H = H; this.d = new Uint32Array(W * H); }
  n(x, y, c) { x = Math.floor(x); y = Math.floor(y); if (x >= 0 && y >= 0 && x < this.W && y < this.H) this.d[y * this.W + x] = c; }
  /** One pixel of a ramp at strength v; what lies between two inks is dithered. */
  t(x, y, r, v) { x = Math.floor(x); y = Math.floor(y); if (x < 0 || y < 0 || x >= this.W || y >= this.H) return; const q = sinirla(v) * (r.length - 1), i = Math.floor(q); this.d[y * this.W + x] = r[Math.min(r.length - 1, i + (q - i > bay(x, y) ? 1 : 0))]; }
  kare(x, y, w, h, r, v) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.t(x + i, y + j, r, typeof v === "function" ? v(i, j) : v); }
  cizgi(x0, y0, x1, y1, r, v, kal = 1) { const n = Math.max(1, Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)))); for (let i = 0; i <= n; i++) for (let a = 0; a < kal; a++) for (let b = 0; b < kal; b++) this.t(ara(x0, x1, i / n) + a, ara(y0, y1, i / n) + b, r, v); }
  /** A lit ball; `v` may bend the light by the point of its surface. */
  top(cx, cy, ry, r, { rx = ry, amb = 0.12, guc = 0.95, isik = [-0.5, -0.55, 0.67], v = null } = {}) {
    for (let y = Math.floor(cy - ry); y <= cy + ry; y++) for (let x = Math.floor(cx - rx); x <= cx + rx; x++) {
      const nx = (x + 0.5 - cx) / rx, ny = (y + 0.5 - cy) / ry, q = nx * nx + ny * ny; if (q > 1) continue;
      const nz = Math.sqrt(1 - q), l = amb + guc * Math.max(0, nx * isik[0] + ny * isik[1] + nz * isik[2]); this.t(x, y, r, v ? v(l, nx, ny, nz, x, y) : l);
    }
  }
  /** A drawing in letters; `renkler` gives each letter its ramp and strength. Spaces are see-through. */
  desen(satirlar, x, y, renkler, ters = false) { satirlar.forEach((s, j) => { for (let i = 0; i < s.length; i++) { const c = renkler[s[ters ? s.length - 1 - i : i]]; if (c) this.t(x + i, y + j, c[0], c[1]); } }); }
  rakam(yazi, x, y, k, r, v) { [...String(yazi)].forEach((c, n) => { for (let j = 0; j < 5; j++) for (let i = 0; i < 3; i++) if ((HANE[c] || "00000")[j] & (4 >> i)) { const X = x + (n * 4 + i) * k, Y = y + j * k; this.kare(X, Y, k, k, r, typeof v === "function" ? (a, b) => v(X + a, Y + b) : v); } }); return String(yazi).length * 4 * k - k; }
}

// ---------------------------------------------------------------- the country

export const tugla = (x, y) => { const r = Math.floor(y / 7), o = x + (r & 1) * 7, b = Math.floor(o / 14), mx = ((o % 14) + 14) % 14, my = ((y % 7) + 7) % 7; return my === 0 || mx < 1 ? 0.13 : 0.34 + karma(b, r) * 0.2 + gurultu(x * 0.35, y * 0.35) * 0.16 + (my === 1 ? 0.12 : 0) - (my === 6 ? 0.08 : 0); };
/** Paving seen from the front; `q` 0 at the wall, 1 at the feet of the one who looks. */
export const doseme = (x, q, cx) => { const X = (x - cx) / (0.7 + q * 1.1), s = Math.floor(Math.pow(q, 0.7) * 4), e = X + (s & 1) * 9; return (((e % 18) + 18) % 18 < 1.2 / (0.7 + q) || Math.pow(q, 0.7) * 4 - s < 0.13 ? 0.16 : 0.46 + karma(Math.floor(e / 18), s) * 0.2) + gurultu(x * 0.4, q * 9) * 0.12; };
/** Stone under a cold sky and a warm flame: every pixel takes the stronger of the two. */
export const isikli = (p, x, y, alb, amb, sicak) => { const w = sicak / (sicak + amb * 0.62 + 0.001); if (w > 0.28 + bay(x, y) * 0.44) p.t(x, y, PAL.sicak, alb * (amb * 0.5 + sicak)); else p.t(x, y, PAL.tas, alb * (amb + sicak * 0.6)); };
export const kemer = (dx, y, ys, hw) => (y >= ys ? Math.abs(dx) <= hw : Math.hypot(dx + hw, y - ys) <= 2 * hw && Math.hypot(dx - hw, y - ys) <= 2 * hw);
/** Warmth of the lights [x, y, strength, reach] at a point. */
export const sicaklik = (I, x, y) => { let s = 0; for (const [a, b, g, u = 210] of I) s += g / (1 + ((x - a) ** 2 + (y - b) ** 2) / u); return s; };
/** A room: wall down to `yer`, paving under it, lit by `I`. `ek(x, y)` may give another albedo, or null for a hole. */
export function oda(p, yer, I, amb, ek = null) {
  const cx = p.W >> 1;
  for (let y = 0; y < p.H; y++) for (let x = 0; x < p.W; x++) {
    const e = ek ? ek(x, y) : undefined; if (e === null) continue;
    isikli(p, x, y, e ?? (y >= yer ? doseme(x, (y - yer) / Math.max(1, p.H - yer), cx) : tugla(x, y)), amb * (0.62 + 0.38 * (1 - y / p.H)), sicaklik(I, x, y));
  }
}
/** Night sky to `alt`: stars, a moon [x, y, r], drifting cloud from a strip that was made once. */
export function gokyuzu(p, alt, t, { r = PAL.gece, ay = null, bulut = null, yildiz = true, alttan = 0.36, yer = null } = {}) {
  for (let y = 0; y < alt; y++) for (let x = 0; x < p.W; x++) {
    if (yer && !yer(x, y)) continue;
    const c = bulut ? bulut[y * p.W * 2 + ((x + Math.floor(t * 2)) % (p.W * 2))] : 0; let v = 0.05 + alttan * (y / alt) + c * 0.5;
    if (ay) { const a = Math.hypot(x - ay[0], y - ay[1]); if (a < ay[2]) { p.t(x, y, r, 0.98 - (gurultu(x * 0.3 - ay[0] * 0.3 + 40, y * 0.3 - ay[1] * 0.3 + 40) > 0.6 ? 0.22 : 0) - Math.max(0, (x - ay[0] + y - ay[1]) / (ay[2] * 6))); continue; } v += 0.6 * Math.exp(-(a - ay[2]) / (ay[2] * 0.9)) + c * 0.7 * Math.exp(-a / 40); }
    if (yildiz && c < 0.05 && karma(x, y, 3) > 0.993 && y < alt * 0.8) { p.n(x, y, r[karma(x, y, Math.floor(t * 1.5)) > 0.25 ? r.length - 1 : r.length - 3]); continue; }
    p.t(x, y, r, v);
  }
}
/** One moon: which side is lit follows from its age; the dark side stays just visible. */
export function ayCiz(p, x, y, r, e, r_, v, ayrinti) {
  const L = [Math.sin(e * TAU), -Math.cos(e * TAU)];
  for (let j = Math.floor(y - r); j <= y + r; j++) for (let i = Math.floor(x - r); i <= x + r; i++) {
    const nx = (i + 0.5 - x) / r, ny = (j + 0.5 - y) / r, q = nx * nx + ny * ny; if (q > 1) continue;
    const nz = Math.sqrt(1 - q), l = nx * L[0] + nz * L[1], isik = sinirla(l * (ayrinti ? 3.2 : 5)); let c = 0.98 * v;
    if (ayrinti) { const n = dokular(nx * 1.7 + 6, ny * 1.7 + 2, 3); c -= n > 0.56 ? 0.24 : n > 0.5 ? 0.1 : 0; for (const [a, b, g] of KRATER) { const u = Math.hypot(nx - a, ny - b) / g; if (u < 1) c -= u > 0.72 ? (nx - a + ny - b < 0 ? 0.16 : -0.08) : 0.1; } c -= q * 0.14; }
    p.t(i, j, r_, (ayrinti ? 0.1 : 0.05) * v + isik * (c - 0.1 * v));
  }
}
const KRATER = [[-0.35, -0.3, 0.2], [0.3, 0.2, 0.26], [0.36, -0.44, 0.13], [-0.22, 0.5, 0.17], [-0.62, 0.12, 0.12], [0.05, -0.02, 0.1], [0.62, 0.02, 0.1]];
export const bulutSeridi = (W, H, kapali = 0.52, s = 4) => { const a = new Float32Array(W * 2 * H); for (let y = 0; y < H; y++) for (let x = 0; x < W * 2; x++) { const u = x / (W * 2), f = (X) => dokular(X * 0.024, y * 0.08, s), n = u < 0.8 ? f(x) : ara(f(x), f(x - W * 2), (u - 0.8) / 0.2); a[y * W * 2 + x] = Math.max(0, n - kapali) * 1.6; } return a; };
export const dag = (x, s, y, g, sik = 0.024) => y - dokular(x * sik + s, s * 1.7) * g;

export function alev(p, x, y, boy, t, s = 0, r = PAL.ates) {   // a small flame that stands on y
  const b = boy * (0.85 + gurultu(t * 7, s) * 0.3), kol = boy * 0.34;
  for (let j = 0; j < b; j++) { const q = j / b, hw = Math.sin(Math.PI * Math.min(1, q * 0.85 + 0.22)) * kol, e = (gurultu(t * 5, s + 9) - 0.5) * boy * 0.5 * q; for (let i = Math.round(-hw); i <= hw; i++) p.t(x + i + e, y - j, r, 1 - q * 0.42 - Math.abs(i) / Math.max(1, kol) * 0.24); }
}
export function mum(p, x, ust, alt, t, s = 0, yanar = true, boy = 7) {
  for (let j = ust; j < alt; j++) for (let i = -2; i <= 2; i++) p.t(x + i, j, PAL.mum, (yanar ? 0.78 : 0.42) - i * 0.12 - (j - ust) * 0.016 + (j - ust < 2 && yanar ? 0.2 : 0));
  p.n(x, ust - 1, PAL.kumas[0]); if (yanar) alev(p, x, ust - 2, boy, t, s);
}
/** A fire that climbs row by row, each cell cooler than the one it came from. */
export class Ates {
  constructor(en, boy) { this.en = en; this.boy = boy; this.d = new Float32Array(en * boy); }
  adim(gen, guc, sogu) {
    const { en, boy, d } = this;
    for (let i = 0; i < en; i++) { const u = Math.abs(i - en / 2) / gen; d[(boy - 1) * en + i] = u < 1 ? (1 - u * u) * guc * (0.72 + Math.random() * 0.5) : 0; }
    for (let j = 0; j < boy - 1; j++) for (let i = 1; i < en - 1; i++) { const n = (j + 1) * en + i; d[j * en + i] = Math.max(0, d[n + Math.floor(Math.random() * 3) - 1] * 0.62 + d[n] * 0.38 - Math.random() * sogu); }
  }
  ciz(p, x, y, r = PAL.ates) { for (let j = 0; j < this.boy; j++) for (let i = 0; i < this.en; i++) { const v = this.d[j * this.en + i]; if (v > 0.13) p.t(x - this.en / 2 + i, y - this.boy + 1 + j, r, v * 0.92); } }
}
/** Somebody in a hooded cloak, 14 by 24, a lantern in hand; `adim` moves the feet. */
export function gezgin(p, x, y, adim, yon = 1, fener = 1, t = 0) {
  const k = PAL.kumas, s = Math.sin(adim), e = Math.abs(s) > 0.5 ? 1 : 0;
  for (let j = 0; j < 24; j++) {
    const q = j / 24, hw = j < 2 ? 1.2 : j < 8 ? 3.1 : j < 10 ? 3.8 : 3.6 + (j - 10) * 0.2, on = j < 8 ? yon * 0.8 : 0;
    for (let i = Math.ceil(-hw); i <= hw; i++) { const u = i / hw * yon; if (j > 3 && j < 8 && u > -0.1 && u < 0.85) { p.n(x + i + on, y - 24 + j + e, k[0]); continue; } if (j > 21 && Math.abs(i + s * 2 * yon) < 1) continue; p.t(x + i + on, y - 24 + j + (j < 20 ? e : 0), k, 0.14 + 0.12 * Math.sin(i * 1.7 + j * 0.25) + fener * Math.max(0, u + 0.3) * 0.62 + (u < -0.75 ? 0.14 : 0)); }
  }
  if (fener) { const fx = x + yon * 8, fy = y - 11 + e; p.cizgi(x + yon * 3, y - 14 + e, fx, fy - 3, k, 0.6); p.kare(fx - 1, fy - 3, 3, 1, PAL.altin, 0.6); p.kare(fx - 1, fy - 2, 3, 4, PAL.ates, 0.72 + 0.24 * gurultu(t * 6, 3)); p.kare(fx - 1, fy + 2, 3, 1, PAL.altin, 0.45); }
}

// ---------------------------------------------------------------- a picture in a panel

/** The picture of a panel. `s`: yer() its place in the panel (points of the page), adim(dt), ciz(p, t, dt), hareketli(), dur(),
    tikla(x, y), kenar (how far its edges come apart into dots), fps. Everything is told in pixels of the picture. */
export function piksel(kok, s) {
  const t = el("canvas", "piksel"), cx = t.getContext("2d");
  t.setAttribute("aria-hidden", "true"); kok.prepend(t);
  const koyu = matchMedia("(prefers-color-scheme: dark)"), durgunluk = matchMedia("(prefers-reduced-motion: reduce)");
  const parcalar = [], dalgalar = [], saklanan = new Map();
  let p = null, img = null, bosluk = null, son = 0, istek = 0, ilgi = performance.now(), gorunur = true, cizildi = false, sonAdim = 0.05, olculen = "";
  const k = { kok, W: 0, H: 0, saat: 0, titre: 0, sarj: null, imlec: { x: 0, y: 0, var: false }, durgun: () => durgunluk.matches, acik: () => !koyu.matches };

  /** Something worked out once for this size and theme. */
  k.sakla = (ad, is) => { if (!saklanan.has(ad)) { if (saklanan.size > 40) saklanan.clear(); saklanan.set(ad, is()); } return saklanan.get(ad); };
  /** The part of the picture that does not move. */
  k.arka = (ad, ciz) => p.d.set(k.sakla(`arka ${ad}`, () => { const r = new Resim(k.W, k.H); ciz(r); return r; }).d);
  k.parca = (q) => { if (parcalar.length < 420) parcalar.push({ x: 0, y: 0, vx: 0, vy: 0, ag: 0, sur: 1, t: 0, omur: 1, r: PAL.ates, v: 1, boy: 1, ...q }); };
  k.patlat = (x, y, { kac = 60, guc = 1, r = PAL.ates, yukari = 0, ag = 0, yay = 0, boy = 2 } = {}) => {
    if (k.durgun()) return;
    for (let i = 0; i < kac; i++) { const a = Math.random() * TAU, h = (30 + Math.random() * 130) * guc; k.parca({ x: x + Math.cos(a) * yay * Math.random(), y: y + Math.sin(a) * yay * Math.random(), vx: Math.cos(a) * h, vy: Math.sin(a) * h - yukari, ag, sur: 0.16, omur: 0.5 + Math.random() * 0.8, r, v: 0.75 + Math.random() * 0.25, boy: Math.random() < 0.35 ? boy : 1 }); }
  };
  k.dalga = (x, y, { r = PAL.ates, guc = 1, basik = 0.5 } = {}) => { if (!k.durgun()) dalgalar.push({ x, y, r, guc, basik, t: 0 }); };
  k.sars = (n) => { k.titre = Math.max(k.titre, n); };

  function ilerlet(dt) {
    k.saat += dt; k.titre *= Math.exp(-7 * dt); if (k.sarj) k.sarj.t += dt;
    s.adim?.(dt);
    for (let i = parcalar.length - 1; i >= 0; i--) { const q = parcalar[i], d = q.sur === 1 ? 1 : Math.pow(q.sur, dt); if ((q.t += dt) >= q.omur) { parcalar.splice(i, 1); continue; } q.vx *= d; q.vy = q.vy * d + q.ag * dt; q.x += q.vx * dt; q.y += q.vy * dt; }
    for (let i = dalgalar.length - 1; i >= 0; i--) if ((dalgalar[i].t += dt) > 0.9) dalgalar.splice(i, 1);
  }
  function ciz() {
    if (!p) return;
    cizildi = true; p.d.fill(0);
    s.ciz(p, k.saat, sonAdim);
    for (const d of dalgalar) { const q = d.t / 0.9, r = 5 + yumusak(Math.sqrt(q)) * 86 * d.guc, n = Math.round(r * 5); for (let i = 0; i < n; i++) { const a = i / n * TAU, x = d.x + Math.cos(a) * r, y = d.y + Math.sin(a) * r * d.basik; if (bay(Math.floor(x), Math.floor(y)) > q) p.t(x, y, d.r, 1 - q * 0.6); } }
    for (const q of parcalar) { const u = q.t / q.omur, v = q.v * (1 - u * u * 0.75); for (let i = q.kuyruk || 0; i > 0; i--) p.t(q.x - q.vx * i * 0.0075, q.y - q.vy * i * 0.0075, q.r, v * (1 - i / q.kuyruk) * 0.95); p.t(q.x, q.y, q.r, v); if (q.boy > 1) { p.t(q.x + 1, q.y, q.r, v * 0.85); p.t(q.x, q.y + 1, q.r, v * 0.85); p.t(q.x + 1, q.y + 1, q.r, v * 0.7); } }
    for (const n of bosluk) p.d[n] = 0;
    cx.clearRect(0, 0, k.W, k.H);
    const g = k.titre > 0.6 && !k.durgun() ? k.titre * 0.6 : 0; cx.putImageData(img, Math.round((Math.random() - 0.5) * g), Math.round((Math.random() - 0.5) * g));
  }
  k.olc = () => {
    const y = s.yer(), var_ = y.en > 16 && y.boy > 16; t.hidden = !var_; if (!var_) return;   // no room, no picture
    const W = Math.floor(y.en / B), H = Math.floor(y.boy / B), im = `${W} ${H} ${koyu.matches}`;
    t.style.left = `${Math.round(y.x)}px`; t.style.top = `${Math.round(y.y)}px`;
    if (im === olculen) return;
    olculen = im; k.W = W; k.H = H; t.width = W; t.height = H; t.style.width = `${W * B}px`; t.style.height = `${H * B}px`;
    p = new Resim(W, H); img = new ImageData(new Uint8ClampedArray(p.d.buffer), W, H); saklanan.clear(); cizildi = false; bosluk = [];
    const pay = Math.min(s.kenar ?? 14, W * 0.16), pu = pay * 0.7, pa = pay * 0.45;   // no frame: the edges come apart into dots
    if (pay) for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const m = Math.min(i / pay, (W - 1 - i) / pay, j / pu, (H - 1 - j) / pa); if (m < 1 && m < bay(i, j) * 0.95 + gurultu(i * 0.2, j * 0.2) * 0.25 - 0.1) bosluk.push(j * W + i); }
    s.olc?.();
  };
  function kare(z) {
    istek = 0;
    if (!kok.isConnected || !p || ((document.hidden || !gorunur) && cizildi)) { son = 0; return; }
    const gecen = son ? (z - son) / 1000 : 1;   // the first picture does not wait
    if (k.durgun() || document.hidden || !gorunur) {   // no motion wanted, or nobody looks: one picture, with everything where it was going
      for (let i = 0; i < 60; i++) s.adim?.(0.05);
      s.dur?.(); parcalar.length = dalgalar.length = 0; k.titre = 0; k.saat += 3; sonAdim = 0.05;
      for (let i = 0; i < (s.isin || 1); i++) ciz();
      return;
    }
    if (k.imlec.var) ilgi = z;
    if (gecen >= kareAra(parcalar.some((q) => !q.sakin) || dalgalar.length || k.sarj || s.hareketli?.(), (z - ilgi) / 1000, s.fps || 15)) { son = z; sonAdim = Math.min(0.12, gecen); adimla(sonAdim, ilerlet); ciz(); }
    istek = requestAnimationFrame(kare);
  }
  k.calis = () => { if (!istek) istek = requestAnimationFrame(kare); };
  k.yenile = () => { k.olc(); k.calis(); };

  /** A press with weight: something gathers until the answer is here (never shorter than the eye needs), then it lands or gives
      way. `istek_` returns true when it was written. The new state waits until it has landed. */
  k.vur = async (istek_, { oldu = null, bekle = 430 } = {}) => {
    if (k.sarj) return false;
    ilgi = performance.now(); k.sarj = { t: 0 }; k.calis();
    const bas = performance.now(), iyi = await istek_(), kalan = k.durgun() || document.hidden ? 0 : bekle - (performance.now() - bas);
    if (kalan > 0) await new Promise((r) => setTimeout(r, kalan));
    k.sarj = null; if (iyi) oldu?.(); else k.sars(6);
    bosalt(); k.calis(); return iyi;
  };
  let bekleyen = null, uygula = null;
  const bosalt = () => { if (bekleyen) { const d = bekleyen; bekleyen = null; uygula(d); cizildi = false; ilgi = performance.now(); k.yenile(); } };
  /** The scene's ver(): states that arrive during a press are kept until it has landed. */
  k.durum = (is) => { uygula = is; return (d) => { bekleyen = d; if (!k.sarj) bosalt(); }; };

  const konum = (e) => { const r = t.getBoundingClientRect(); k.imlec.x = (e.clientX - r.x) / B; k.imlec.y = (e.clientY - r.y) / B; };
  kok.addEventListener("pointermove", (e) => { konum(e); k.imlec.var = e.pointerType !== "touch"; });
  kok.addEventListener("pointerleave", () => { k.imlec.var = false; });
  if (s.tikla) kok.addEventListener("click", (e) => { if (e.target.closest("button, input, select, a")) return; konum(e); if (k.imlec.x >= 0 && k.imlec.y >= 0 && k.imlec.x < k.W && k.imlec.y < k.H) { s.tikla(k.imlec.x, k.imlec.y); k.calis(); } });
  /** Where an element of the page stands in the picture. */
  k.nerede = (e) => { const r = e.getBoundingClientRect(), q = t.getBoundingClientRect(); return { x: (r.x + r.width / 2 - q.x) / B, y: (r.y + r.height / 2 - q.y) / B }; };
  new ResizeObserver(k.yenile).observe(kok);
  new IntersectionObserver((g) => { gorunur = g.at(-1).isIntersecting; k.calis(); }).observe(kok);
  document.addEventListener("visibilitychange", k.calis); koyu.addEventListener("change", k.yenile); document.fonts?.ready.then(k.yenile);
  return k;
}

/** The number over a picture and the words under it. */
export function sayac() { const b = el("b"), alt = el("span"), kutu = el("div", "psayi", b, alt); return { kutu, yaz(n, soz = "") { n = String(n); if (b.textContent !== n) b.textContent = n; if (alt.textContent !== soz) alt.textContent = soz; } }; }
/** A picture that fills the panel down to the first row under it. */
export const ustu = (kok, ...sira) => () => ({ x: 0, y: 0, en: kok.clientWidth, boy: (sira.find((e) => e.offsetHeight)?.offsetTop ?? kok.clientHeight + 6) - 8 });
