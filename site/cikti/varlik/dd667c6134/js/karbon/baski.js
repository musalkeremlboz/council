// The press of the carbon look: a small thing is modelled as distances, seen by one lamp, and printed as rows of dots that grow
// with the light (in the dark) or with the shade (on white paper). Nothing is loaded; every size and both schemes print sharp.
// The dots, their rows and their red are the look of COUNCIL's own site, which learned them from blood-lang.org (MIT); see lisanslar.txt.

// ---------------------------------------------------------------- what things are made of
let D = 0, M = 0;
/** Puts a part in: its distance, and what it is made of (MALZEME). */
export const koy = (d, m = 0) => { if (d < D) { D = d; M = m; } };
const { abs, floor, hypot, max, min, sin, cos, sqrt } = Math, TAU = Math.PI * 2;
export const kure = (x, y, z, r) => hypot(x, y, z) - r;
export const kutu = (x, y, z, a, b, c, r = 0.03) => { const p = abs(x) - a + r, q = abs(y) - b + r, s = abs(z) - c + r; return hypot(max(p, 0), max(q, 0), max(s, 0)) + min(max(p, q, s), 0) - r; };
/** Standing on y; `h` is half its height. */
export const silindir = (x, y, z, r, h, k = 0.02) => { const p = hypot(x, z) - r + k, q = abs(y) - h + k; return min(max(p, q), 0) + hypot(max(p, 0), max(q, 0)) - k; };
/** Lying round the y axis. */
export const simit = (x, y, z, R, r) => hypot(hypot(x, z) - R, y) - r;
export const cubuk = (x, y, z, ax, ay, az, bx, by, bz, r) => { const px = x - ax, py = y - ay, pz = z - az, vx = bx - ax, vy = by - ay, vz = bz - az, h = max(0, min(1, (px * vx + py * vy + pz * vz) / (vx * vx + vy * vy + vz * vz))); return hypot(px - vx * h, py - vy * h, pz - vz * h) - r; };
/** A cut cone on y: radius `a` below, `b` above. */
export const koni = (x, y, z, h, a, b, k = 0.02) => { const q = hypot(x, z), e = (b - a) / (2 * h), R = (a + b) / 2 + e * y; return max((q - R) / sqrt(1 + e * e), abs(y) - h + k) - k; };
export const birles = (a, b, k) => { const h = max(k - abs(a - b), 0) / k; return min(a, b) - h * h * k * 0.25; };
/** A turn: `X(a, b)` and `Y(a, b)` are the two turned coordinates. */
export const don = (a) => { const c = cos(a), s = sin(a); return { X: (p, q) => c * p + s * q, Y: (p, q) => c * q - s * p }; };
export const rast = (x, y = 0, z = 0) => { const h = sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return h - Math.floor(h); };

/** white, red, grey, black, half grey, a loose leaf: how much of the lamp each gives back */
const MALZEME = [0.9, 0.84, 0.36, 0.06, 0.62, 0.9];
export const AK = 0, KIRMIZI = 1, GRI = 2, KARA = 3, BOZ = 4, YAPRAK = 5;

// ---------------------------------------------------------------- the lamp and the paper
const ADIM = 2.05, SIRA = 0.866, KARELER = 12, POZ = 1000 / 11;   // how far the dots stand, in pixels of the page
const koyu = matchMedia("(prefers-color-scheme: dark)"), sakin = matchMedia("(prefers-reduced-motion: reduce)");
/** The inks of a scheme: dots, red dots, and the light ones on red. */
export const MUREKKEP = () => (koyu.matches ? { ak: "#efede7", kirmizi: "#dc1f3a", parlak: "#f4a3ab" } : { ak: "#141311", kirmizi: "#cf1b36", parlak: "#5e0a17" });
export const LAMBA = [-0.5, 0.62, 0.6];
const birim = (v) => { const u = hypot(...v); return v.map((a) => a / u); };

/** One pose of a thing on a grid of dots: where it is hit, how it stands to the eye, and how much light can get there. */
function* olc(s, t, en, boy, adim) {
  const f = s.f(t), [yon, egim, olcek, ky = 0] = s.c || [-0.55, 0.42, 1.25], cy = cos(yon), sy = sin(yon), ce = cos(egim), se = sin(egim);
  const sag = [cy, 0, -sy], on = [sy * ce, se, cy * ce], ust = [-sy * se, ce, -cy * se], r = birim(LAMBA), isik = [0, 1, 2].map((i) => sag[i] * r[0] + ust[i] * r[1] + on[i] * r[2]);   // the eye looks along -on
  const sutun = Math.ceil(en / adim), sira = Math.ceil(boy / (adim * SIRA)), kat = 2 * olcek / min(en, boy), n = sutun * sira, N = new Float32Array(n * 3), L = new Float32Array(n * 2), T = new Uint8Array(n);
  const u = (x, y, z) => { D = 9; M = 0; f(x, y, z); return D; };
  let son = performance.now();
  for (let j = 0; j < sira; j++) {
    for (let i = 0; i < sutun; i++) {
      const a = ((i + (j % 2 ? 0.75 : 0.25)) * adim - en / 2) * kat, b = ky - ((j + 0.5) * adim * SIRA - boy / 2) * kat;
      let x = sag[0] * a + ust[0] * b + on[0] * 3, y = sag[1] * a + ust[1] * b + on[1] * 3, z = sag[2] * a + ust[2] * b + on[2] * 3, yol = 0, d = 1;
      for (let k = 0; k < 64 && yol < 6; k++) { d = u(x, y, z); if (d < 0.004) break; d *= 0.92; x -= on[0] * d; y -= on[1] * d; z -= on[2] * d; yol += d; }
      if (d >= 0.02 || yol >= 6) continue;
      u(x, y, z);
      const k = j * sutun + i, e = 0.006, m = M;
      let nx = u(x + e, y, z) - u(x - e, y, z), ny = u(x, y + e, z) - u(x, y - e, z), nz = u(x, y, z + e) - u(x, y, z - e);
      const h = hypot(nx, ny, nz) || 1; nx /= h; ny /= h; nz /= h;
      let acik = 1, golge = 1;
      for (let q = 1; q < 4; q++) acik -= max(0, q * 0.075 - u(x + nx * q * 0.075, y + ny * q * 0.075, z + nz * q * 0.075)) * 2.6 / q;
      for (let q = 0.06, c = 0; q < 1.5 && c < 16; c++) { const g = u(x + nx * 0.015 + isik[0] * q, y + ny * 0.015 + isik[1] * q, z + nz * 0.015 + isik[2] * q); if (g < 0.003) { golge = 0; break; } golge = min(golge, 9 * g / q); q += max(0.03, g); }
      const renk = f.renk ? f.renk(x, y, z, m, nx, ny, nz) : s.renk?.(x, y, z, m, nx, ny, nz), ne = renk?.m ?? m;
      N[k * 3] = nx * sag[0] + ny * sag[1] + nz * sag[2]; N[k * 3 + 1] = nx * ust[0] + ny * ust[1] + nz * ust[2]; N[k * 3 + 2] = nx * on[0] + ny * on[1] + nz * on[2];
      L[k * 2] = MALZEME[ne] * (typeof renk === "number" ? renk : renk?.k ?? 1); L[k * 2 + 1] = max(0, acik) * (0.25 + 0.75 * golge); T[k] = ne === KIRMIZI ? 2 : 1;
    }
    if (performance.now() - son > 7) { yield; son = performance.now(); }
  }
  return { sutun, sira, N, L, T };
}

/** How light a dot of the thing is under a lamp at `r` (as the eye sees it). */
function parlaklik(o, k, r) {
  const a = o.N[k * 3], b = o.N[k * 3 + 1], c = o.N[k * 3 + 2], d = max(0, a * r[0] + b * r[1] + c * r[2]), h = max(0, (2 * d * c - r[2]));
  return min(1, o.L[k * 2] * (0.12 + (0.06 + 0.9 * d) * o.L[k * 2 + 1]) + 0.34 * h ** 16 * o.L[k * 2 + 1] * (o.L[k * 2] > 0.2 ? 1 : 0.35));
}

/** Prints dots on a canvas: `isik(k, i, j)` says how light one is (below 0: nothing there), `kizil(k)` whether it is red, `basili(i, j, k)` how much of it
 * was printed, `kay(k)` how far it has blown away from its place. */
export function bas(g, k, sutun, sira, adim, isik, kizil, basili = null, kay = null) {
  const r = MUREKKEP(), gece = koyu.matches, yol = [new Path2D(), new Path2D(), new Path2D()], A = adim * k;
  for (let j = 0, n = 0; j < sira; j++) for (let i = 0; i < sutun; i++, n++) {
    const l = isik(n, i, j);
    if (l < 0) continue;
    const q = kizil?.(n), u = kay?.(n), v = gece ? (q ? 0.34 + 0.66 * l : 0.035 + 0.965 * l) : q ? 0.42 + 0.58 * (1 - l) : 0.045 + 0.875 * (1 - l ** 0.78) ** 1.1;
    let b = sqrt(v) * 0.655 * A;
    if (basili) b *= basili(i, j, n);
    if (b < 0.22) continue;
    const x = (i + (j % 2 ? 0.75 : 0.25)) * A + (u ? u * 15 * k : 0), y = (j + 0.5) * A * SIRA - (u ? u * u * 9 * k : 0), p = yol[q ? (gece ? l > 0.94 : l < 0.16) ? 2 : 1 : 0];
    p.moveTo(x + b, y); p.arc(x, y, b, 0, TAU);
  }
  g.fillStyle = r.ak; g.fill(yol[0]); g.fillStyle = r.kirmizi; g.fill(yol[1]); g.fillStyle = r.parlak; g.fill(yol[2]);
}

// ---------------------------------------------------------------- a print that lives in a page
const hepsi = new Set();
let sira_ = [], calisiyor = false;
/** Measures one after the other, a few milliseconds at a time: many panels of one page share the same hand. */
function kuyruk(is) {
  sira_.push(is);
  if (calisiyor) return;
  calisiyor = true;
  const adim = () => { const i = sira_[0]; if (!i) { calisiyor = false; return; } let s; try { s = i.next(); } catch { s = { done: true }; } if (s.done) sira_.shift(); setTimeout(adim, 0); };
  adim();
}

/** A canvas that fits itself to its place, prints itself row by row when it is first seen, and stops when nobody looks. `p.ciz(g, k, en, boy, zaman)` does the drawing. */
export class Kagit {
  constructor(sinif, p) {
    const c = this.c = document.createElement("canvas");
    c.className = `fig baski ${sinif}`; c.width = c.height = 240; c.setAttribute("aria-hidden", "true");
    this.p = p; this.en = this.boy = 0; this.gorunur = false; this.basim = sakin.matches ? 1 : 0;
    this.o = new ResizeObserver(() => this.olcu()); this.o.observe(c);
    this.g = new IntersectionObserver((e) => { this.gorunur = e.at(-1).isIntersecting; if (this.gorunur) { this.olcu(); this.p.gorundu?.(); } }); this.g.observe(c);
    hepsi.add(this);
  }
  olcu() {
    const en = this.c.clientWidth, boy = this.c.clientHeight, k = min(3, max(1.5, devicePixelRatio || 1));
    if (!this.gorunur || en < 8 || boy < 8 || (en === this.en && boy === this.boy && k === this.k)) return;
    Object.assign(this, { en, boy, k }); this.c.width = Math.round(en * k); this.c.height = Math.round(boy * k);
    this.p.olcuDegisti?.(en, boy); this.ciz();
  }
  ciz() {
    if (!this.en || this.istek) return;
    this.istek = requestAnimationFrame((t) => { this.istek = 0; const g = this.c.getContext("2d"); g.clearRect(0, 0, this.c.width, this.c.height); this.p.ciz(g, this.k, this.en, this.boy, t); });
  }
  /** The first print: the rows come down like paper from a press. Answers with how far a row is. */
  baski(sira) {
    if (this.basim >= 1) return null;
    const t = performance.now(); this.ilk ??= t; this.basim = min(1, (t - this.ilk) / 620); const o = this.basim * 1.35;
    if (this.basim < 1) setTimeout(() => this.ciz(), 30);
    return (i, j) => max(0, min(1, (o - j / sira) / 0.3));
  }
  bitir() { this.o.disconnect(); this.g.disconnect(); hepsi.delete(this); }
}
for (const q of [koyu, sakin]) q.addEventListener("change", () => { for (const b of hepsi) b.ciz(); });

/** How a thing falls apart: a dot with a low number goes first (what is up on the right, and by chance), flies a little way, and leaves a trace. */
const UCAN = 0.13;
const duzen = (sutun, sira) => Float32Array.from({ length: sutun * sira }, (_, n) => { const i = n % sutun, j = floor(n / sutun); return 0.5 * rast(i, j, 5) + 0.5 * (1 - 0.62 * (i / sutun) - 0.38 * (1 - j / sira)); });

/** A thing of sekil.js as a print: it does its one movement when it is first seen, when the pointer comes to the panel, and now and then. */
export class Baski extends Kagit {
  constructor(s, sinif, { solgun = false, eriyen = false } = {}) {
    const poz = new Map(), ben = {
      ciz: (g, k) => {
        const o = poz.get(this.simdi) || poz.get(this.son);
        if (!o) return;
        this.son = poz.has(this.simdi) ? this.simdi : this.son;
        const b = this.baski(o.sira), r = this.lamba;
        if (eriyen) {
          if (this.sirali?.length !== o.T.length) this.sirali = duzen(o.sutun, o.sira);
          const e = (n) => max(0, min(1, (this.gitti * (1 + UCAN) - this.sirali[n]) / UCAN));
          return bas(g, k, o.sutun, o.sira, ADIM, (n) => (o.T[n] ? parlaklik(o, n, r) : -1), (n) => o.T[n] === 2 && e(n) < 1, (i, j, n) => { const u = e(n); return (b ? b(i, j) : 1) * (u < 1 ? 1 - 0.6 * u : 0.4); }, (n) => { const u = e(n); return u < 1 ? u : 0; });
        }
        bas(g, k, o.sutun, o.sira, ADIM, (n) => (o.T[n] ? parlaklik(o, n, r) : -1), solgun ? null : (n) => o.T[n] === 2, solgun ? (i, j) => 0.5 * (b ? b(i, j) : 1) : b);
      },
      olcuDegisti: () => { poz.clear(); this.iste(this.simdi); },
      gorundu: () => { if (eriyen && !this.gorundu_) { this.gorundu_ = true; this.erit(this.hedef, true); } clearTimeout(this.saat); if (!this.sessiz) this.saat = setTimeout(() => this.oynat(), 900 + Math.random() * 2600); },
    };
    super(sinif, ben);
    Object.assign(this, { s, poz, gitti: 0, hedef: 0, simdi: 0, son: 0, lamba: birim(LAMBA), sessiz: solgun || !s.kare });
    if (!solgun) {
      addEventListener("pointermove", (e) => { if (!this.gorunur || e.pointerType === "touch" || sakin.matches) return; const k = this.c.getBoundingClientRect(), x = (e.clientX - k.left - k.width / 2) / innerWidth, y = (e.clientY - k.top - k.height / 2) / innerHeight; this.lamba = birim([LAMBA[0] * 0.5 + x * 1.1, LAMBA[1] * 0.7 - y * 0.8, LAMBA[2]]); if (!this.ara) this.ara = setTimeout(() => { this.ara = 0; this.ciz(); }, 45); }, { passive: true });
      document.documentElement.addEventListener("pointerleave", () => { this.lamba = birim(LAMBA); this.ciz(); });
      document.documentElement.addEventListener("pointerenter", () => this.oynat());
      this.c.addEventListener("oyna", () => this.oynat());   // a panel has something to show with it (sahne-ajan.js)
    }
  }
  /** Measures a pose; `sonra` when it is there. */
  iste(no, sonra) {
    if (this.poz.has(no)) return sonra?.();
    const { en, boy } = this, ben = this;
    if (!en) return;
    kuyruk((function* () { if (en !== ben.en || boy !== ben.boy || ben.poz.has(no)) return sonra?.(); const o = yield* olc(ben.s, no / (ben.s.kare || 1), en, boy, ADIM); if (en !== ben.en || boy !== ben.boy) return; ben.poz.set(no, o); ben.ciz(); sonra?.(); })());
  }
  oynat() {
    if (this.oyunda || this.sessiz || sakin.matches || !this.gorunur || document.hidden) return;
    this.oyunda = true; clearTimeout(this.saat);
    const n = this.s.kare, adim = (i) => { const t = performance.now(); this.iste(i % n, () => { this.simdi = i % n; this.ciz(); if (i < n) setTimeout(() => adim(i + 1), max(0, (this.s.hiz || POZ) - (performance.now() - t))); else { this.oyunda = false; this.saat = setTimeout(() => this.oynat(), 9000 + Math.random() * 9000); } }); };
    adim(1);
  }
  /** Falls apart as far as `hedef` (0 whole, 1 only its trace); `bastan` makes it whole first. */
  erit(hedef, bastan = false) {
    this.hedef = hedef; clearTimeout(this.eriyor);
    if (!this.gorundu_) return;
    const a = bastan ? 0 : this.gitti, t0 = performance.now() + (bastan ? 420 : 0), ms = bastan ? 1700 : 700;
    const adim = () => { const t = sakin.matches ? 1 : max(0, min(1, (performance.now() - t0) / ms)); this.gitti = a + (hedef - a) * (1 - (1 - t) ** 3); this.ciz(); if (t < 1) this.eriyor = setTimeout(adim, 33); };
    adim();
  }
  /** Another thing in the same place. */
  degis(s) { if (s === this.s) return; this.s = s; this.simdi = this.son = 0; this.poz.clear(); this.oyunda = false; this.sessiz = !s.kare; this.iste(0); }
}
export { ADIM, SIRA, KARELER, birim, koyu, sakin };
