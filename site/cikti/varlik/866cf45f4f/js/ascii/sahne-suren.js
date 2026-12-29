// What is under way: each task is a ship crossing the same sky. "Bitti" folds space: the stars stretch and it is gone.
import { TAU, dugme, el, karma, tohum, tuval, yakla } from "./sahne-kit.js";

const GEMI = [
  ["   __", " _/==\\__", "=)>__o__D>", "   \\=/"],
  ["  _\\\\_", "=[##|_o_>", "  ‾//‾"],
  [" \\\\__", "=>=##o#D", " //‾‾"],
];

export function sahne({ bas }) {
  const kok = el("div", "sahne suren"), geri = dugme("cip", "geri al"), kose = el("div", "kose", geri);
  kok.style.setProperty("--ton", 214);
  kok.append(kose);
  geri.addEventListener("click", () => k.vur(() => bas(geri, "undo"), { h: 214 }));
  let d = null, hiz = 1;
  const gemiler = new Map();
  const yildiz = Array.from({ length: 120 }, (_, i) => ({ x: karma(i, 1), y: karma(i, 2), z: 0.25 + karma(i, 3) ** 2 * 1.4 }));

  function atla(g) {
    return k.vur(() => bas(g.b, "done", { task: g.id }), { bekle: 760, h: g.h, oldu: () => { g.git = 0.001; k.dalga(g.x, g.y, { h: g.h, guc: 1.1, basik: 0.5 }); k.sars(8); } });
  }
  const k = tuval(kok, {
    hucre: 7.8, fps: 30,
    hareketli: () => k.sarj || [...gemiler.values()].some((g) => g.git),
    dur() { for (const g of gemiler.values()) g.x = g.hx; },
    adim(dt) {
      hiz = yakla(hiz, k.sarj ? 16 : 1, k.sarj ? 3 : 2.2, dt);
      for (const y of yildiz) { y.x -= y.z * 0.035 * hiz * dt; if (y.x < 0) { y.x += 1; y.y = Math.random(); } }
      for (const g of gemiler.values()) {
        g.hx = 16 + 10 * k.hw * 0.25 + Math.sin(k.saat * 0.5 + g.faz) * 5; g.hy = g.kol.offsetTop + 17;
        if (g.git) { g.git += dt; g.x += 240 * Math.exp(g.git * 7) * dt; k.parca({ x: g.x, y: g.y, vx: -500, omur: 0.4, boy: 11, g: "=", h: g.h }); if (g.x > k.en + 300) { g.kol.remove(); gemiler.delete(g.id); } continue; }
        g.x = yakla(g.x, g.hx, 2.4, dt); g.y = yakla(g.y, g.hy + Math.sin(k.saat * 1.3 + g.faz) * 2.5, 5, dt);
        if (Math.random() < dt * 26 && !k.durgun()) k.parca({ x: g.x - 2, y: g.y + (Math.random() - 0.5) * 5, vx: -60 - Math.random() * 90, omur: 0.35 + Math.random() * 0.3, boy: 7, sakin: true, g: "=-~·"[Math.floor(Math.random() * 4)], h: 28 + Math.random() * 20, v: 0.9 });
      }
    },
    ciz() {
      if (!d) return;
      for (const y of yildiz) {
        const n = Math.max(1, Math.round(y.z * hiz * 0.42)), x = y.x * k.en;
        for (let i = 0; i < n; i++) k.koy(n > 2 ? "-" : y.z > 1.1 ? "+" : "·", x + i * k.hw, y.y * k.boy, k.renk(220, (0.2 + y.z * 0.3) * (1 - i / n * 0.7), 30));
      }
      for (const g of gemiler.values()) {
        const tit = k.sarj && g.b.classList.contains("basili") ? Math.sin(k.saat * 70) * 2 : 0, uz = g.git ? Math.min(30, g.git * 60) : 0;
        k.resim(g.sekil, g.x + tit, g.y - k.hh * 1.5, (c, i) => k.renk(c === "o" ? 48 : g.h, c === "=" ? 0.55 : 0.75 + i * 0.03, 70));
        for (let i = 1; i < uz; i++) k.koy("=", g.x - i * k.hw, g.y, k.renk(g.h, 1 - i / uz));
      }
      if (!d.tasks.length) k.yaz("yolda iş yok", k.en / 2, k.boy / 2, 13, k.renk(214, 0.85), "center");
    },
  });
  const ver = k.durum((yeni) => {
    d = yeni;
    geri.hidden = !d.undo;
    const var_ = new Set(d.tasks.map((t) => t.id));
    for (const g of [...gemiler.values()]) if (!var_.has(g.id) && !g.git) { g.kol.remove(); gemiler.delete(g.id); }
    d.tasks.forEach((t, i) => {
      let g = gemiler.get(t.id);
      if (!g) {
        g = { id: t.id, x: -120 - i * 60, y: 40 + i * 70, hx: 0, hy: 0, faz: tohum(t.id) % TAU, h: [214, 268, 172, 330, 20][i % 5], sekil: GEMI[i % GEMI.length], git: 0, b: dugme("cip dar", "bitti", `${t.name} bitti`), yazi: el("div", "yazi") };
        g.kol = el("div", "gemi", g.yazi, g.b);
        g.yazi.dataset.delik = 1; g.b.dataset.delik = 1;
        g.b.addEventListener("click", () => atla(g));
        gemiler.set(t.id, g);
        kok.append(g.kol);
      }
      g.yazi.replaceChildren(el("div", "ink tek", t.name), el("div", "soz tek kucukyazi", [t.area, t.next].filter(Boolean).join(" · ")));
      if (t.still >= 7) g.yazi.append(el("div", "duruyor tek kucukyazi", `${t.still} gündür duruyor`));
      g.yazi.title = t.next || "";
    });
  });
  return { kok, ver };
}
