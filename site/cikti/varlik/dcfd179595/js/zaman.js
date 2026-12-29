// What the small widgets know about time and the sky, without a page around it.
const GUN = 86400000, TAU = Math.PI * 2;
const gunBasi = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());

/** Whole days from now to a YYYY-MM-DD day, or null when it is not a real day. */
export function kalanGun(simdi, tarih) {
  const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(tarih || "");
  if (!m) return null;
  const hedef = new Date(+m[1], m[2] - 1, +m[3]);
  if (hedef.getMonth() !== m[2] - 1 || hedef.getDate() !== +m[3]) return null;
  return Math.round((hedef - gunBasi(simdi)) / GUN);
}

/** How much of the year has gone, 0 to 1. */
export function yil(simdi) {
  const bas = new Date(simdi.getFullYear(), 0, 1), son = new Date(simdi.getFullYear() + 1, 0, 1);
  return (simdi - bas) / (son - bas);
}

const EVRELER = ["Yeni ay", "Hilal", "İlk dördün", "Şişkin ay", "Dolunay", "Şişkin ay", "Son dördün", "Hilal"];

/** The moon: its age as a share of its month (0 new, 0.5 full), its name, and the days left to the full moon. */
export function ay(simdi) {
  const yas = (t) => (((t - Date.UTC(2000, 0, 6, 18, 14)) / GUN / 29.530588853) % 1 + 1) % 1, adi = (p) => EVRELER[Math.round(p * 8) % 8], p = yas(+simdi);
  return { p, ad: adi(p), dolunay: [...Array(31).keys()].find((g) => adi(yas(+simdi + g * GUN)) === "Dolunay") };
}

/** The lit part of a round moon of radius r, as a path. */
export function aydinlik(p, r) {
  const k = Math.cos(p * TAU), sag = p < 0.5, ic = Math.abs(k) * r;   // the terminator is an ellipse; its side turns at the quarters
  return `M0 ${-r}A${r} ${r} 0 0 ${sag ? 1 : 0} 0 ${r}A${ic.toFixed(2)} ${r} 0 0 ${(k > 0) === sag ? 0 : 1} 0 ${-r}Z`;
}

/** Where the stars stand: around the planet only, never on it or its rings. */
export function yildizlar(n, r, en) {
  const l = [];
  for (let i = 0; l.length < n && i < n * 9; i++) {
    const z = (k) => { const h = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return h - Math.floor(h); }, a = z(1) * TAU, q = r * (1.3 + z(2) * 2.3), x = Math.cos(a) * q * 1.5, y = Math.sin(a) * q * 0.62;
    const u = x * Math.cos(0.3) - y * Math.sin(0.3), v = (x * Math.sin(0.3) + y * Math.cos(0.3)) / 0.3;
    if (Math.abs(x) < en / 2 - 6 && Math.hypot(x, y) > r * 1.16 && Math.hypot(u, v) > r * 2.12) if (l.every(([a2, b2]) => Math.hypot(a2 - x, b2 - y) > r * 0.24)) l.push([x, y, 0.8 + z(3) * 1.3, z(4) * 5]);
  }
  return l;
}
