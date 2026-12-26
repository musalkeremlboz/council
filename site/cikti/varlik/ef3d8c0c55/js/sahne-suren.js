// What is under way: each task is a ship on the same night sea, its light on the water. "Bitti" fills its sail and it is over
// the edge of the world.
import { dugme, el, gurultu, karma, tohum, yakla } from "./sahne-kit.js";
import { PAL, bay, bulutSeridi, gokyuzu, piksel, rampa } from "./piksel.js";


export function sahne({ bas }) {
  const kok = el("div", "sahne suren"), geri = dugme("cip", "geri al"), kose = el("div", "kose", geri);
  kok.style.setProperty("--ton", 214);
  const bos = el("div", "eserbos", el("div", "", "yolda iş yok"));
  kok.append(kose, bos);
  geri.addEventListener("click", () => k.vur(() => bas(geri, "undo")));
  let d = null;
  const gemiler = new Map();

  function atla(g) {
    return k.vur(() => bas(g.b, "done", { task: g.id }), { bekle: 560, oldu: () => { g.git = 0.001; k.dalga(g.x, g.y + 3, { r: PAL.gece, guc: 0.5, basik: 0.24 }); } });
  }
  const k = piksel(kok, {
    yer: () => ({ x: 0, y: 0, en: d?.tasks.length || gemiler.size ? Math.min(150, kok.clientWidth * 0.36) : kok.clientWidth, boy: kok.clientHeight }), fps: 14, kenar: 10,
    hareketli: () => k.sarj || [...gemiler.values()].some((g) => g.git),
    dur() { for (const g of gemiler.values()) { g.x = k.W * 0.5; g.y = g.hy ?? 40; } },
    adim(dt) {
      for (const g of gemiler.values()) {
        g.hy = (g.kol.offsetTop + g.kol.offsetHeight * 0.5) / 2 + 9; g.y ??= g.hy;
        if (g.git) { g.git += dt; g.x += 12 * Math.exp(g.git * 3.4) * dt; if (g.x > k.W + 30) { g.kol.remove(); gemiler.delete(g.id); } continue; }
        g.x = yakla(g.x, k.W * 0.5 + Math.sin(k.saat * 0.35 + g.faz) * 3, 1.8, dt); g.y = yakla(g.y, g.hy, 5, dt);
      }
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, ufuk = Math.round(H * (d.tasks.length || gemiler.size ? 0.16 : 0.36)), acik = k.acik(), G = acik ? PAL.aksam : PAL.gece, ax = W * 0.72, bulut = k.sakla("bulut", () => bulutSeridi(W, Math.max(1, ufuk), 0.5, 5));
      k.arka("gok", (a) => gokyuzu(a, ufuk, 0, { r: G, ay: [ax, ufuk * 0.52, Math.max(4, ufuk * 0.3)], bulut, alttan: 0.5 }));
      for (let y = ufuk; y < H; y++) for (let x = 0; x < W; x++) { const q = (y - ufuk) / (H - ufuk), n = gurultu(x * 0.13 + t * 0.5, y * 0.95, t * 0.45), sut = Math.abs(x - ax + (n - 0.5) * 14) < 2 + q * 6 && n > 0.52; p.t(x, y, G, (acik ? 0.2 : 0.1) + 0.2 * (1 - q) + (n > 0.7 ? 0.2 : n > 0.6 ? 0.08 : 0) + (sut ? 0.42 - q * 0.2 : 0)); }
      for (const g of [...gemiler.values()].sort((a, b) => a.y - b.y)) gemi(p, g.x, g.y + Math.sin(t * 1.3 + g.faz) * 1.2, g.h, Math.sin(t * 1.1 + g.faz) * 0.05, g.git ? 1 : k.sarj && g.b.classList.contains("basili") ? 0.8 : 0, t, g.faz);
      if (!d.tasks.length && !gemiler.size) { const x = Math.round(W * 0.2), y = ufuk; p.kare(x - 2, y - 13, 5, 14, PAL.tas, (i) => 0.6 - i * 0.09); p.kare(x - 1, y - 16, 3, 3, PAL.ates, 0.8); const a = t * 0.8; for (let i = 3; i < 54; i++) { const X = x + 0.5 + Math.cos(a) * i, w = 0.6 + i * 0.11; for (let j = Math.ceil(-w); j <= w; j++) if (bay(Math.floor(X), y + j) < 0.75 - i / 80) p.t(X, y - 15 + j, PAL.mum, 0.9 - i / 80); } }
    },
  });
  /** A small round ship: planks, one sail in the task's colour, a lantern at the stern. */
  function gemi(p, x, y, h, e, yel, t, faz) {
    const Y = rampa(h, 58), dn = (X, Z) => [x + X - Z * e, y + Z + X * e], kon = (X, Z, r, v) => { const [a, b] = dn(X, Z); p.t(a, b, r, v); };
    for (let X = -8; X < 9; X++) for (let Z = 2; Z < 7; Z++) if (karma(X, Z, Math.floor(t * 4 + faz)) > 0.45 + Z * 0.07) p.t(x + X - 9, y + Z + 1, PAL.ates, 0.62 - Z * 0.05);   // the lantern on the water
    for (let Z = -24; Z < -2; Z++) kon(1, Z, PAL.tahta, 0.6);
    for (let X = -10; X <= 11; X++) kon(X, -22, PAL.tahta, 0.5);
    for (let Z = -21; Z <= -8; Z++) { const v = (Z + 21) / 13, be = Math.sin(v * Math.PI) * (2.4 + yel * 5), sol = -9 + be * 0.6, sag = 10 + be; for (let X = Math.ceil(sol); X <= sag; X++) { const u = (X - sol) / (sag - sol); kon(X, Z, Y, 0.34 + 0.42 * Math.sin(u * 2.6 + 0.3) - (Math.floor(u * 5) & 1 ? 0.1 : 0) + (Z === -21 ? -0.1 : 0)); } }
    for (let i = 0; i < 6; i++) kon(1 - i, -25 + Math.sin(t * 5 + i + faz) * 0.7, Y, 0.8 - i * 0.05);
    for (let X = -14; X <= 14; X++) { const u = X / 14, ust = -3 - u * u * 4 - (X < -8 ? 3 : 0), alt = 3.4 - Math.abs(u) ** 3 * 4; for (let Z = Math.ceil(ust); Z <= alt; Z++) kon(X, Z, PAL.tahta, 0.62 - (Z - ust) * 0.05 - u * 0.08 + (Z - ust < 1 ? 0.24 : 0) - ((Z + 20) % 3 === 0 ? 0.16 : 0)); }
    for (let i = 0; i < 6; i++) kon(14 + i, -6 - i * 0.7, PAL.tahta, 0.55);
    kon(-13, -12, PAL.altin, 0.6); for (const [a, b] of [[-14, -11], [-13, -11], [-12, -11], [-14, -10], [-13, -10], [-12, -10]]) kon(a, b, PAL.ates, 0.72 + 0.24 * gurultu(t * 6, faz)); kon(-13, -9, PAL.tahta, 0.5); kon(-13, -8, PAL.tahta, 0.5);
    for (let X = -17; X <= 17; X++) if (karma(X, 3, Math.floor(t * 5)) > 0.3) p.t(x + X, y + 3 + Math.round(gurultu(X * 0.4 + t, 2) * 2), PAL.gece, 0.8);
  }
  const ver = k.durum((yeni) => {
    d = yeni;
    geri.hidden = !d.undo;
    const var_ = new Set(d.tasks.map((t) => t.id));
    for (const g of [...gemiler.values()]) if (!var_.has(g.id) && !g.git) { g.kol.remove(); gemiler.delete(g.id); }
    d.tasks.forEach((t, i) => {
      let g = gemiler.get(t.id);
      if (!g) {
        g = { id: t.id, x: -20 - i * 22, faz: tohum(t.id) % 6.28, h: [206, 2, 44, 276, 150][i % 5], git: 0, b: dugme("cip dar", "bitti", `${t.name} bitti`), yazi: el("div", "yazi") };
        g.kol = el("div", "gemi", g.yazi, g.b);
        g.b.addEventListener("click", () => atla(g));
        gemiler.set(t.id, g);
        kok.append(g.kol);
      }
      g.yazi.replaceChildren(el("div", "ink tek", t.name), el("div", "soz tek kucukyazi", [t.area, t.next].filter(Boolean).join(" · ")));
      g.yazi.title = t.next || "";
    });
    bos.hidden = Boolean(d.tasks.length); kok.classList.toggle("dolu", Boolean(d.tasks.length));
  });
  return { kok, ver };
}
