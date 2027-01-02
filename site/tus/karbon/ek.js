// The carbon look: COUNCIL's own site, brought into the page. Black and white print, one red, narrow capitals, no boxes around
// things; every panel has one thing printed in dots (sekil.js), and the night has the real Moon (ay.js).
import { el, sinirla, svg } from "../sahne-kit.js";
import { ay, yildizlar } from "../zaman.js";
import { AyBaski } from "./ay.js";
import { ADIM, Baski, Kagit, SIRA, bas, koyu, rast, sakin } from "./baski.js";
import { SEKIL } from "./sekil.js";

const TAU = Math.PI * 2, { abs, acos, ceil, cos, floor, hypot, max, min, sin, sqrt } = Math;

/** A glass of water with a straw. It stands as high as what was drunk; its surface is rough for a while when it has changed. */
function bardak() {
  let hedef = 0, su = 0, kuru = true, can = 0, zaman = 0;
  const k = new Kagit("bardak", {
    gorundu: () => canlan(1600),
    ciz(g, k_, en, boy, t) {
      const sutun = ceil(en / ADIM), sira = ceil(boy / (ADIM * SIRA)), b = this.p_?.baski(sira), gece = koyu.matches, cx = en * 0.47, ust = boy * 0.17, alt = boy * 0.945, H = alt - ust, kalan = max(0, can - t), dal = kalan > 0 ? min(1, kalan / 900) : 0, Rust = en * 0.4, Ralt = en * 0.3, hat = gece ? 0.62 : 0.16;
      su += (hedef - su) * 0.16; if (abs(hedef - su) < 0.002 || sakin.matches) su = hedef; else if (dal < 0.6) can = max(can, t + 500);
      const yuzey = alt - 6 - su * (H - 20), Ry = (R) => R * 0.2, ren = new Set();
      bas(g, k_, sutun, sira, ADIM, (n, i, j) => {
        const x = (i + (j % 2 ? 0.75 : 0.25)) * ADIM - cx, y = (j + 0.5) * ADIM * SIRA, v = sinirla((alt - y) / H), R = Ralt + (Rust - Ralt) * v, u = x / R;
        // the straw: behind the front of the glass, a little broken where it goes into the water
        const icte = !kuru && y > yuzey, sx = (icte ? x - 2.6 : x) - (en * 0.2 - (y - ust) * 0.36), kir = y < ust - boy * 0.03 ? -1 : 0, bx = kir ? x - en * 0.2 - (ust - y) * 0.36 : sx;
        if (abs(bx) < 3.7 && y > boy * 0.02 && y < alt - 8 && (kir || abs(u) < 0.93)) { const s = floor((y + bx * 0.5) / 7) % 2; if (s) ren.add(n); return (icte ? 0.66 : 1) * (0.9 - 0.34 * (bx + 3.7) / 7.4); }
        const ey = (y - ust) / Ry(Rust), ex = x / Rust, r1 = hypot(ex, ey), kalin = 1.5 / Ry(Rust);
        if (abs(r1 - 1) < kalin * (abs(ex) > 0.8 ? 0.62 : 1)) return gece ? 0.95 : 0.08;   // the rim
        if (y < ust + Ry(Rust) * sqrt(max(0, 1 - ex * ex))) return -1;
        const dip = alt - Ry(Ralt) + Ry(Ralt) * sqrt(max(0, 1 - u * u));
        if (abs(u) > 1 || y > dip) return -1;
        if (abs(u) > 1 - 2.1 / R || y > dip - 2) return hat;
        const nz = sqrt(1 - u * u);
        if (!kuru) {
          const w = dal * (2.6 * sin(x * 0.16 + t * 0.012) + 1.7 * sin(x * 0.29 - t * 0.017)), Rs = Ralt + (Rust - Ralt) * sinirla((alt - yuzey) / H), sy = (y - yuzey - w) / Ry(Rs), sr = hypot(x / Rs, sy);
          if (sr < 1) return sr > 0.9 ? (gece ? 1 : 0.3) : 0.72 + 0.2 * sin(x * 0.2 + y * 0.9 + t * 0.006 * dal);   // the surface
          if (y > yuzey + w) {
            for (let q = 0; q < 5; q++) { const s = (rast(q, 3) + t * 0.00045 * (0.6 + rast(q, 1)) * (dal ? 1 : 0)) % 1, by = dip - 8 - s * (dip - yuzey - 22), d = hypot(x - (rast(q, 2) - 0.5) * R * 1.3 - 2 * sin(s * 9), y - by); if (d < 2 + 2.4 * rast(q, 5) && by > yuzey + 12) return gece ? 1 : 0.95; }
            const par = u > -0.8 && u < -0.62 ? 0.34 : 0;
            return sinirla(0.3 + 0.34 * nz * (0.5 - 0.62 * u) + par + 0.12 * sin(x * 0.13 + sin(y * 0.11 + t * 0.002 * dal) * 2.2) * nz);
          }
        }
        return u > -0.8 && u < -0.66 && v > 0.16 && v < 0.84 ? (gece ? 0.3 : 0.62) : -1;
      }, (n) => ren.has(n), b);
      if (can > t || su !== hedef) setTimeout(() => k.ciz(), 42);
    },
  });
  k.p.p_ = k;
  const canlan = (ms) => { if (sakin.matches) { su = hedef; return k.ciz(); } can = max(can, performance.now() + ms); clearTimeout(zaman); zaman = setTimeout(() => k.gorunur && !document.hidden && canlan(1400), 11000 + Math.random() * 6000); k.ciz(); };
  document.documentElement.addEventListener("pointerenter", () => canlan(1500));
  return { kok: k.c, ver(oran, kuruMu) { const yeni = kuruMu ? 0 : max(0.06, sinirla(oran)); if (yeni === hedef && kuruMu === kuru) return; hedef = yeni; kuru = kuruMu; if (!k.en) su = yeni * 0.4; canlan(2600); } };
}

/** The Moon over the bed: the longer the sleep, the fuller; while the owner sleeps its light breathes. */
function gece() {
  const a = new AyBaski("aydede_", 0.5, 0.97); let saat = 0;
  return { kok: a.c, ver(oran, uyuyor) {
    a.evre(acos(1 - 2 * sinirla(oran, 0.06, 1)) / TAU); clearInterval(saat); a.nefes = 0;
    if (uyuyor && !sakin.matches) saat = setInterval(() => { if (!a.gorunur || document.hidden) return; a.nefes = 0.86 + 0.14 * cos(performance.now() / 1900); a.ciz(); }, 110);
  } };
}

const AY = 29.530588853;
/** The Moon tonight, as the small widget shows it. */
const kamer = (simdi) => { const a = new AyBaski("kamer", 0.02); a.evre(ay(simdi).p); return a.c; };
/** The wide band: the Moon, and around it the nights of this month as a ring. The red ones have gone by; the pointer walks through the others. */
function gezegen(kok, simdi, secim, ilk) {
  const en = innerWidth, boy = innerHeight, p = ay(simdi).p, no = `${en}x${boy}`;
  if (kok.dataset.no === no) return kok.ay_?.(p);
  kok.dataset.no = no;
  const R = min(boy * 0.4, en * 0.2), cx = en / 2, cy = boy / 2, rx = min(R * 2.35, en / 2 - 16), ry = R * 0.46, ac = -0.2, n = 30;
  const yer = (i) => { const a = i / n * TAU + 0.02, x = -sin(a) * rx, y = -cos(a) * ry; return [x * cos(ac) - y * sin(ac), x * sin(ac) + y * cos(ac), cos(a)]; };   // the full moon stands in front
  const nokta = (i) => { const [x, y, d] = yer(i); return svg("circle", { class: "gece_", "data-i": i, cx: x.toFixed(1), cy: y.toFixed(1), r: (R * 0.034 * (1.12 - 0.26 * d)).toFixed(2) }); };
  const kat = (sinif, ...ic) => svg("svg", { class: `kat ${sinif}`, viewBox: `${-cx} ${-cy} ${en} ${boy}`, "aria-hidden": "true" }, ...ic), sira = Array.from({ length: n }, (_, i) => i);
  const arka = kat("arka", ...yildizlar(en < 560 ? 26 : 64, R * 0.92, min(en, R * 11)).filter(([x, y]) => abs(y) < cy - 5 && hypot(x, y) > R * 1.12).map(([x, y, q, g], i) => svg("circle", { class: `yildiz y${i % 3}`, cx: x.toFixed(1), cy: y.toFixed(1), r: (q * 0.62).toFixed(2), style: `animation-delay:${-g}s` })), ...sira.filter((i) => yer(i)[2] > 0 && hypot(yer(i)[0], yer(i)[1]) > R * 1.03).map(nokta)), on = kat("on_", ...sira.filter((i) => yer(i)[2] <= 0).map(nokta));
  const a = new AyBaski("kamer", kok.dataset.once ? p : 0.02, 1), goster = (q) => { const g = Math.round(q * n) % n; for (const c of kok.querySelectorAll(".gece_")) { const i = Number(c.dataset.i); c.classList.toggle("gecti", i < g); c.classList.toggle("bugun", i === g); } a.evre(q); };
  a.c.style.cssText = `width:${2 * R}px;height:${2 * R}px;left:${cx - R}px;top:${cy - R}px`; kok.dataset.once = "1";
  let bu = p;
  kok.ay_ = (q) => { bu = q; goster(q); };
  kok.onpointermove = (e) => { const x = e.clientX - cx, y = e.clientY - cy; let iyi = 0, d = 1e9; for (const i of sira) { const [u, v] = yer(i), h = hypot(u - x, (v - y) * 1.6); if (h < d) { d = h; iyi = i; } } if (hypot(x / (rx + 24), y / (boy / 2)) < 1.05) goster((iyi + 0.02) / n); else goster(bu); };
  kok.onpointerleave = () => goster(bu);
  kok.setAttribute("role", "img"); kok.setAttribute("aria-label", `Bu gece ay: ${ay(simdi).ad}`);
  kok.replaceChildren(arka, a.c, on); goster(p);
}

/** One of the things of sekil.js; before a habit is done it is only hinted at, and the red and the light come with the tick. */
function cizim(ad, sinif) {
  const once = ad.endsWith("-once"), s = SEKIL[once ? ad.slice(0, -5) : ad] || SEKIL.is;
  return new Baski(s, sinif, { solgun: once }).c;
}
/** A thing that goes away: `ver(n)` how much of it is gone; `bastan` shows it whole once more. */
function eriyen(ad) {
  const b = new Baski(SEKIL[ad] || SEKIL["b-dugum"], "", { eriyen: true });
  return { kok: b.c, ver: (n, bastan) => b.erit(n, bastan) };
}
export const EK = { cizim, eriyen, bardak, gece, kamer, gezegen };

/** Patterns the sheet paints with: the red of a print that did not take everywhere, and rows of white dots. */
function desenler() {
  const k = 2, c = document.createElement("canvas"), g = c.getContext("2d"), al = () => `url(${c.toDataURL()})`, kok = document.documentElement.style;
  c.width = 220; c.height = 48; g.fillStyle = "#dc1f3a"; g.fillRect(0, 0, 220, 48);
  for (let y = 0; y < 48; y += 2) for (let x = 0; x < 220; x += 2) { const d = 0.5 + 0.5 * sin(x / 220 * TAU * 2 + sin(y / 48 * TAU) * 1.6 + 2 * sin(x / 220 * TAU)); if (rast(x, y, 3) < 0.07 + 0.34 * d * d) { g.fillStyle = rast(x, y, 9) < 0.5 ? "#33050a" : "#8d1024"; g.fillRect(x, y, 2, 2); } }
  kok.setProperty("--serpme", al()); kok.setProperty("--serpmeen", `${220 / k}px ${48 / k}px`);
  const nokta = (ad, renk, r) => { c.width = 8 * 1; c.height = 14; g.fillStyle = renk; for (const [x, y] of [[2, 3.5], [6, 10.5]]) for (const o of [-8, 0, 8]) { g.beginPath(); g.arc(x + o, y, r, 0, TAU); g.fill(); } kok.setProperty(ad, al()); };
  const r = koyu.matches ? "#efede7" : "#141311";
  nokta("--n1", r, 2.9); nokta("--n2", r, 2.1); nokta("--n3", r, 1.35); nokta("--n4", r, 0.8);
}
export function kur() {
  const f = (no, tohum) => svg("filter", { id: `damga${no}`, x: "-12%", y: "-25%", width: "124%", height: "150%", "color-interpolation-filters": "sRGB" }, svg("feTurbulence", { type: "fractalNoise", baseFrequency: ".055 .085", numOctaves: 2, seed: tohum, result: "n" }), svg("feDisplacementMap", { in: "SourceGraphic", in2: "n", scale: 3.4, xChannelSelector: "R", yChannelSelector: "G" }));
  document.body.append(svg("svg", { width: 0, height: 0, style: "position:absolute", "aria-hidden": "true" }, f(1, 7), f(2, 19), f(3, 31), f(4, 43)));
  desenler(); koyu.addEventListener("change", desenler);
}
