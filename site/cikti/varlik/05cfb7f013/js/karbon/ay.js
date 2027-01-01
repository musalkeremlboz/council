// The Moon as it is: its seas and large pits stand at their true places, and tonight's light falls on it from where the Sun is.
// Numbers and shape come from the Moon of COUNCIL's own site (golge.blood); here they are worked out once, without a shader.
import { ADIM, Kagit, SIRA, bas, koyu, rast, sakin } from "./baski.js";

const DENIZ = [[-.231, .545, .806, .296], [.266, .469, .842, .183], [.433, .156, .888, .183], [.583, .122, .803, .166], [.82, .292, .493, .131], [.774, -.087, .627, .157], [.778, -.225, .586, .105], [.554, -.262, .79, .096], [-.788, .342, .512, .278], [-.753, .07, .654, .244], [-.609, .669, .426, .157], [-.57, -.407, .714, .11], [-.267, -.358, .895, .183], [-.385, -.174, .907, .131], [-.496, .122, .86, .157], [.061, .225, .972, .07], [.026, .035, .999, .061], [-.256, .839, .481, .08], [-.074, .848, .525, .08], [.113, .839, .533, .08], [.303, .809, .504, .08]];
const KRATER = [[-.144, -.686, .713, .035], [-.339, .167, .926, .04], [-.61, .141, .78, .026], [-.674, .402, .62, .026], [-.13, -.852, .508, .073], [-.031, -.16, .987, .052], [-.048, -.232, .972, .038], [.436, -.198, .878, .037], [.864, -.155, .479, .047], [.786, -.427, .447, .058], [-.1, .784, .613, .037], [-.061, .495, .867, .03], [.424, .527, .737, .031], [-.582, -.7, .414, .059]];
const ISIN = [[-.144, -.686, .713, .781], [-.339, .167, .926, .296], [-.61, .141, .78, .209], [-.674, .402, .62, .192], [.7, .277, .658, .14], [.684, -.537, .493, .209]];
const { abs, atan2, cos, exp, floor, hypot, log, max, min, sin, sqrt } = Math, TAU = Math.PI * 2;
const yumus = (a, b, x) => { const t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); }, kar = (a, b, t) => a + (b - a) * t;
function n3(x, y, z) {
  const i = floor(x), j = floor(y), k = floor(z), f = (v) => v * v * (3 - 2 * v), a = f(x - i), b = f(y - j), c = f(z - k), h = (p, q, r) => rast(i + p, j + q, k + r);
  return kar(kar(kar(h(0, 0, 0), h(1, 0, 0), a), kar(h(0, 1, 0), h(1, 1, 0), a), b), kar(kar(h(0, 0, 1), h(1, 0, 1), a), kar(h(0, 1, 1), h(1, 1, 1), a), b), c);
}
const f3 = (x, y, z) => n3(x, y, z) * 0.55 + n3(x * 2.1 + 7, y * 2.1 + 7, z * 2.1 + 7) * 0.3 + n3(x * 4.3 + 3, y * 4.3 + 3, z * 4.3 + 3) * 0.15;
/** A pit: how steep the ground is at `v` from its middle, added to E. */
function cukur(E, vx, vy, vz, g, r, k) {
  const d = hypot(vx, vy, vz) / r;
  if (d > 1.75) return;
  const c = vx * g[0] + vy * g[1] + vz * g[2], tx = vx - g[0] * c, ty = vy - g[1] * c, tz = vz - g[2] * c, u = max(hypot(tx, ty, tz), 1e-4), e = k * (d < 1 ? 1.25 * yumus(0.12, 0.8, d) * yumus(1.02, 0.9, d) : -0.8 * yumus(1, 1.12, d) * yumus(1.75, 1.12, d)) / u;
  E[0] += tx * e; E[1] += ty * e; E[2] += tz * e;
}
function serp(E, g, f, az, k) {
  const b = g.map((v) => floor(v * f - 0.5));
  for (let i = 0; i < 8; i++) {
    const c = [b[0] + (i & 1), b[1] + ((i >> 1) & 1), b[2] + (i >> 2)], h = rast(c[0] + f, c[1], c[2]);
    if (h > az) continue;
    const y = rast(c[0], c[1] + f, c[2]), o = (q) => 0.5 + (rast(c[0] + q, c[1] + f, c[2] - q) - 0.5) * 0.8;
    cukur(E, g[0] * f - c[0] - o(1), g[1] * f - c[1] - o(2), g[2] * f - c[2] - o(3), g, 0.1 + 0.22 * y * y + 0.02, k);
  }
}
const ISINLAR = ISIN.map(([x, y, z, r], i) => { const v = [y * 0.93 - z * 0.2, z * 0.31 - x * 0.93, x * 0.2 - y * 0.31], u = hypot(...v), h = v.map((q) => q / u); return { a: [x, y, z], r, s: i * 9 + 2, h, v: [y * h[2] - z * h[1], z * h[0] - x * h[2], x * h[1] - y * h[0]], k: i ? 0.62 : 1.3 }; });
/** The ground at a point of the globe (x right, y north, z to the Earth): how light it is, and how it leans (E). */
export function ayYuzu(x, y, z, ayrinti = true) {
  const g = [x, y, z], w = f3(x * 4, y * 4, z * 4) - 0.5, w2 = f3(x * 11 + 5, y * 11 + 5, z * 11 + 5) - 0.5, E = [0, 0, 0];
  let s = 1e-9;
  for (const d of DENIZ) s += exp(-20 * (hypot(x - d[0], y - d[1], z - d[2]) - d[3]));
  const m = yumus(0.05, -0.055, -log(s) / 20 + w * 0.3 + w2 * 0.2);
  if (ayrinti) { const k = 1 - 0.82 * m; serp(E, g, 6, 0.5, k); serp(E, g, 12, 0.6, 0.9 * k); serp(E, g, 23, 0.6, 0.6 * k); for (const c of KRATER) cukur(E, x - c[0], y - c[1], z - c[2], g, c[3], 1.15); }
  let al = kar(0.66 + w * 0.5 + w2 * 0.45, 0.24 + w * 0.28 + w2 * 0.2, m), q = 0;
  for (const i of ISINLAR) {
    const d = hypot(x - i.a[0], y - i.a[1], z - i.a[2]);
    if (d > i.r * 1.6) continue;
    const a = atan2(g[0] * i.v[0] + g[1] * i.v[1] + g[2] * i.v[2], g[0] * i.h[0] + g[1] * i.h[1] + g[2] * i.h[2]), u = d / (i.r * 1.6), n = n3(cos(a) * 3.4 + i.s, sin(a) * 3.4 + i.s, 1) * 0.75 + n3(cos(a) * 9 + i.s, sin(a) * 9 + i.s, 4) * 0.25;
    q = max(q, i.k * (yumus(0.42 + 0.12 * u, 0.82, n) * (1 - u) ** 1.2 * (0.72 + 0.56 * n3(x * 14, y * 14, z * 14)) + 0.7 * yumus(i.r * 0.3, i.r * 0.03, d)));
  }
  return { al: kar(al, 1.08, min(1, q) * 0.8), E };
}

/** The globe on a grid of dots: for each, its ground and its slope. Worked out once for a size. */
export function ayHaritasi(R, adim = ADIM) {
  const sutun = Math.ceil(2 * R / adim) + 1, sira = Math.ceil(2 * R / (adim * SIRA)) + 1, A = new Float32Array(sutun * sira).fill(-1), N = new Float32Array(sutun * sira * 3), G = new Float32Array(sutun * sira * 3);
  for (let j = 0, k = 0; j < sira; j++) for (let i = 0; i < sutun; i++, k++) {
    const x = ((i + (j % 2 ? 0.75 : 0.25)) * adim - R) / R, y = -((j + 0.5) * adim * SIRA - R) / R, q = x * x + y * y;
    if (q >= 1) continue;
    const z = sqrt(1 - q), o = ayYuzu(x, y, z), a = [x - o.E[0] * 0.62, y - o.E[1] * 0.62, z - o.E[2] * 0.62], u = hypot(...a);
    A[k] = o.al; for (let c = 0; c < 3; c++) { N[k * 3 + c] = a[c] / u; G[k * 3 + c] = [x, y, z][c]; }
  }
  return { sutun, sira, A, N, G, R };
}
/** How light a dot of the globe is when the month is at `p` (0 new, 0.5 full); the dark side keeps a little light of the Earth. */
export function ayIsigi(h, k, p) {
  if (h.A[k] < 0) return -1;
  const a = p * TAU, l = [sin(a), 0.1, -cos(a)], u = hypot(...l), d = (h.N[k * 3] * l[0] + h.N[k * 3 + 1] * l[1] + h.N[k * 3 + 2] * l[2]) / u, g = (h.G[k * 3] * l[0] + h.G[k * 3 + 1] * l[1] + h.G[k * 3 + 2] * l[2]) / u;
  return min(1, (h.A[k] * max(d, 0) ** 0.6 * (1.16 + 0.16 * cos(a)) * yumus(-0.03, 0.12, g) + 0.03 + 0.075 * h.A[k]) * (0.9 + 0.1 * h.G[k * 3 + 2]));
}

/** The Moon as a print of its own: `evre(p)` turns its light to a part of the month, slowly when it was seen before. */
export class AyBaski extends Kagit {
  constructor(sinif, p = 0.5, oran = 0.94) {
    const ben = {
      olcuDegisti: (en, boy) => { this.h = ayHaritasi(min(en, boy) / 2 * oran); },
      ciz: (g, k, en, boy) => {
        const h = this.h, b = this.baski(h.sira), fark = this.hedef - this.e;
        if (abs(fark) > 0.002 && !sakin.matches) { this.e += fark * 0.14; setTimeout(() => this.ciz(), 40); } else this.e = this.hedef;
        g.save(); g.translate((en / 2 - h.R) * k, (boy / 2 - h.R) * k);
        bas(g, k, h.sutun, h.sira, ADIM, (n) => { const l = ayIsigi(h, n, this.e); return l < 0 || !this.nefes ? l : l * this.nefes; }, null, b); g.restore();
      },
    };
    super(`ay_ ${sinif}`, ben); this.e = this.hedef = p; this.nefes = 0;
  }
  evre(p) { this.hedef = p; if (!this.basim) this.e = p; this.ciz(); }
}
export { koyu };
