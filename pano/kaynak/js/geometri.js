// geometri: pure geometry - layout mode, seat angles, column de-overlap, arcs.
// Angles are in degrees, 0 = right, growing clockwise (SVG). The table's mouth is the open side of the C, -45..45.

const KART_YUKSEKLIGI = 128; // one folder card plus the gap below it
const BASLIK = 56; // the header above the table
const SAG_ACILAR = [315, 45, 285, 75];
const UZUN_ACILAR = [240, 300, 60, 120];

export const f = (n) => Math.round(n * 100) / 100;
const rad = (a) => (a * Math.PI) / 180;
export const pol = (cx, cy, r, a) => [cx + r * Math.cos(rad(a)), cy + r * Math.sin(rad(a))];

export function yay(cx, cy, r, a0, a1) {
  const [x0, y0] = pol(cx, cy, r, a0);
  const [x1, y1] = pol(cx, cy, r, a1);
  return `M${f(x0)} ${f(y0)}A${r} ${r} 0 ${a1 - a0 > 180 ? 1 : 0} 1 ${f(x1)} ${f(y1)}`;
}

// W and H are the window's inner size; the header takes its 56 px off the height before the cards are measured.
export function kip(W, H, n) {
  if (W < 700) return "dar";
  if (W >= 960 && H <= W && n <= 8 && Math.ceil(n / 2) * KART_YUKSEKLIGI + 40 <= H - BASLIK) return "genis";
  if (n <= 4) return "uzun";
  return "dar";
}

export function koltukAcilari(mod, n) {
  if (mod === "uzun") return UZUN_ACILAR.slice(0, n);
  const sol = Math.min(Math.ceil(n / 2), 4);
  const acilar = [];
  for (let i = 0; i < sol; i++) acilar.push(sol === 1 ? 180 : 135 + (i * 90) / (sol - 1));
  return acilar.concat(SAG_ACILAR.slice(0, Math.min(n - sol, 4)));
}

// Boxes are {y, h}; the result holds the new y of each, in the order given. Input order by y is kept.
// Pushes down from the top, then back up from the bottom, so each box moves as little as the others allow.
export function sutunYerlestir(istekler, ust, alt, ara) {
  const sira = istekler.map((_, i) => i).sort((a, b) => istekler[a].y - istekler[b].y || a - b);
  const yler = new Array(istekler.length);
  let alta = ust;
  for (const i of sira) {
    yler[i] = Math.max(istekler[i].y, alta);
    alta = yler[i] + istekler[i].h + ara;
  }
  let ustu = alt;
  for (let j = sira.length - 1; j >= 0; j--) {
    const i = sira[j];
    yler[i] = Math.min(yler[i], ustu - istekler[i].h);
    ustu = yler[i] - ara;
  }
  return yler;
}
