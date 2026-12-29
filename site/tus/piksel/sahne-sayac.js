// The timer: a great hourglass in brass. It runs for a habit and ticks it when the time is over; the sand falls with the time,
// and for a habit of breathing a ring of embers breathes around it.
import { TAU, dugme, el, gurultu, karma, secenek, sinirla, yakla } from "./sahne-kit.js";
import { PAL, bay, kemer, mum, oda, piksel, sayac } from "./piksel.js";

const saat_ = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s) % 60).padStart(2, "0")}`;

export function sahne({ bas }) {
  let d = null, alindi = 0, saat = 0, sec = "", dakika = 10, bitiyor = false, pay = 0, devir = 0;
  const ekran = el("div", "ustekran"), sayi = sayac(), neler = el("div", "dizi sar"), sure = el("div", "dizi"), basla = dugme("", "Başla"), birak = dugme("", "Bırak"), bitti = dugme("", "Bitti");
  const kok = el("div", "sahne sayaci", ekran, neler, sure, el("div", "dizi", basla, birak, bitti));
  ekran.append(sayi.kutu);
  kok.style.setProperty("--ton", 268);
  const kalan = () => Math.max(0, d.running.left - (performance.now() - alindi) / 1000 * (d.speed || 1));
  const gecen = () => (d.running ? 1 - kalan() / (d.running.minutes * 60) : d.habits.find((x) => x.id === sec)?.done ? 1 : 0);
  basla.addEventListener("click", () => k.vur(() => bas(basla, "start", { habit: sec, minutes: dakika }), { bekle: 380, oldu: () => { devir = 1; k.sars(4); } }));
  birak.addEventListener("click", () => bas(birak, "stop"));
  const bitir = () => k.vur(() => bas(bitti, "finish"), { bekle: 300, oldu: () => { k.patlat(k.W / 2, k.H * 0.5, { kac: 110, guc: 0.8, r: PAL.altin, yukari: 40, ag: 90 }); k.dalga(k.W / 2, k.H * 0.55, { r: PAL.altin, guc: 1.1 }); k.sars(6); } });
  bitti.addEventListener("click", bitir);

  const k = piksel(kok, {
    yer: () => ({ x: ekran.offsetLeft, y: ekran.offsetTop, en: ekran.offsetWidth, boy: ekran.offsetHeight }), fps: 14,
    hareketli: () => devir > 0.02,
    dur() { pay = d ? gecen() : 0; devir = 0; },
    adim(dt) { devir = yakla(devir, 0, 3, dt); if (d) pay = yakla(pay, gecen(), 5, dt); },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, h = Math.max(14, Math.min(58, H * 0.4)), w = Math.round(Math.min(h * 0.72, W * 0.2)), cx = Math.round(sinirla(W * 0.55, 62 + w, W - w - 8)), cy = Math.round(H * 0.5), yer = Math.round(Math.min(H - 4, cy + h + 7)), q = Math.floor(t * 6) % 3, M = [[cx - w - 18, yer - 14], [cx + w + 16, yer - 18], [cx + w + 27, yer - 9]].filter((m) => m[0] > 6 && m[0] < W - 4).map(([x, y]) => [Math.round(x), Math.round(y)]);
      const r = d.running, nefesli = r && d.habits.find((x) => x.id === r.id)?.breath;
      k.arka(`oda ${q}`, (a) => oda(a, yer, M.map((m) => [m[0], m[1] - 5, 0.7 + q * 0.06, 320]), k.acik() ? 0.78 : 0.32, (x, y) => { const dx = x - cx; return y < yer && kemer(dx, y, H * 0.4, w + 9) ? 0.14 : y < yer && kemer(dx, y, H * 0.4, w + 13) ? 0.64 + (dx < 0 ? 0.1 : -0.12) - (y % 8 === 0 ? 0.26 : 0) : undefined; }));
      if (nefesli) { const f = (t % 9) / 9, nefes = f < 0.45 ? f / 0.45 : f < 0.55 ? 1 : 1 - (f - 0.55) / 0.45, u = (w + 8) + nefes * Math.min(22, W * 0.12); for (let i = 0; i < 90; i++) { const a = i / 90 * TAU + t * 0.15, x = cx + Math.cos(a) * u, y = cy + Math.sin(a) * u * 0.86; if (bay(Math.floor(x), Math.floor(y)) < 0.35 + nefes * 0.45) p.t(x, y, PAL.ates, 0.5 + nefes * 0.45); } }
      if (!r && d.habits.find((x) => x.id === sec)?.done) for (let y = -h; y <= h; y++) for (let x = -w * 2; x <= w * 2; x++) { const u = Math.hypot(x / (w * 2), y / h); if (u < 1 && bay(cx + x, cy + y + 300) < (1 - u) * 0.6) p.t(cx + x, cy + y, PAL.sicak, 0.62); }
      const gen = (u) => Math.max(1.6, w * Math.min(1, 0.07 + 0.95 * Math.pow(u, 0.62)) * (u > 0.9 ? 1 - (u - 0.9) * 1.4 : 1));
      const sy = devir * Math.sin(devir * 9) * 3, ustSeviye = h * 0.86 * Math.pow(1 - pay, 0.62), yigin = h * 0.74 * Math.pow(pay, 0.55);
      for (let y = -h; y <= h; y++) {
        const u = Math.abs(y) / h, g = gen(u);
        for (let x = -Math.ceil(g); x <= g; x++) {
          const X = cx + x + sy * (y / h), Y = cy + y, v = Math.abs(x) / g;
          if (Math.abs(x) > g - 1.2) { p.t(X, Y, PAL.su, x < 0 ? 0.84 : 0.5); continue; }
          const ust_ = y < 0 && -y < ustSeviye - (1 - v) * Math.min(5, ustSeviye * 0.25) * (pay > 0.01 ? 1 : 0), alt_ = y > 0 && y > h - yigin + (v * g) * 0.55 - 3;
          if (ust_ || alt_) p.t(X, Y, PAL.altin, 0.56 + (karma(x, y, ust_ ? 1 : 2) - 0.5) * 0.42 - (x / g) * 0.2);
          else if (Math.abs(x / g + 0.6) < 0.09 || Math.abs(x / g - 0.72) < 0.05) p.t(X, Y, PAL.su, 0.82); else if (bay(Math.floor(X), Y) < 0.4) p.t(X, Y, PAL.su, 0.14);
        }
      }
      if (r && pay < 0.999) for (let y = 0; y < h - yigin; y++) if (karma(y, Math.floor(t * 24)) < 0.7) { p.t(cx, cy + y, PAL.altin, 0.9); if (karma(y, Math.floor(t * 24), 4) > 0.86) p.t(cx + (karma(y, 5) > 0.5 ? 1 : -1), cy + y, PAL.altin, 0.6); }
      for (const y of [cy - h - 5, cy + h + 1]) for (let j = 0; j < 5; j++) for (let x = -w - 6; x <= w + 6; x++) if (j % 4 || Math.abs(x) <= w + 5) p.t(cx + x, y + j, PAL.altin, 0.86 - j * 0.13 - Math.abs(x + 5) / (w + 6) * 0.3);
      for (const s of [-1, 1]) for (let y = -h; y <= h; y++) { const boru = Math.abs((((y + h) / (h * 2)) * 6 % 1) - 0.5) > 0.4; for (let i = 0; i < 3; i++) p.t(cx + s * (w + 3) + i - 1, cy + y, PAL.altin, 0.68 - i * 0.18 + (boru ? 0.22 : 0)); }
      for (const m of M) mum(p, m[0], m[1], yer, t, m[0], true, 6);
      for (let i = 0; i < 6; i++) { const u = (t * (0.04 + karma(i, 1) * 0.04) + karma(i, 2)) % 1, x = cx + (karma(i, 3) - 0.5) * w * 4, y = yer - u * yer; p.t(x, y, PAL.sicak, 0.55 + 0.35 * Math.sin(t + i)); }
    },
  });

  function yaz() {
    const r = d.running, h = d.habits.find((x) => x.id === sec);
    kok.classList.toggle("suruyor", Boolean(r));
    if (r) {
      const s = kalan();
      sayi.yaz(saat_(Math.ceil(s)), r.name);
      if (s <= 0 && !bitiyor) { bitiyor = true; bas(bitti, "finish").then(() => { bitiyor = false; }); }
    } else sayi.yaz(saat_(dakika * 60), h?.done ? `${h.name}\nbugün tamam` : d.today ? `Bugün\n${d.today} dakika` : "");
  }
  const ver = k.durum((yeni) => {
    d = yeni; alindi = performance.now(); goz();
  });
  function goz() {
    if (!d.habits.some((x) => x.id === sec)) sec = (d.habits.find((x) => !x.done) || d.habits[0])?.id || "";
    const r = d.running;
    neler.hidden = sure.hidden = basla.hidden = Boolean(r); birak.hidden = bitti.hidden = !r;
    neler.replaceChildren(...d.habits.map((x) => secenek("cip", x.name, x.id === sec, () => { sec = x.id; goz(); k.yenile(); })));
    sure.replaceChildren(...d.minutes.map((m) => secenek("cip", `${m} dk`, m === dakika, () => { dakika = m; goz(); k.yenile(); })));
    yaz(); clearInterval(saat);
    if (r) saat = setInterval(() => { if (!document.hidden || kalan() <= 0) yaz(); }, 250);
  }
  return { kok, ver };
}
