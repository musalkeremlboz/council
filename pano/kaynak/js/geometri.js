// geometri: pure geometry - layout mode and arcs.
// Angles are in degrees, 0 = right, growing clockwise (SVG).

export const f = (n) => Math.round(n * 100) / 100;
const rad = (a) => (a * Math.PI) / 180;
export const pol = (cx, cy, r, a) => [cx + r * Math.cos(rad(a)), cy + r * Math.sin(rad(a))];

export function yay(cx, cy, r, a0, a1) {
  const [x0, y0] = pol(cx, cy, r, a0);
  const [x1, y1] = pol(cx, cy, r, a1);
  return `M${f(x0)} ${f(y0)}A${r} ${r} 0 ${a1 - a0 > 180 ? 1 : 0} 1 ${f(x1)} ${f(y1)}`;
}

// W is the window's inner width: under 700 px the page is the vertical rail, from 700 px up it is the board.
export function kip(W) {
  return W < 700 ? "dar" : "tahta";
}
