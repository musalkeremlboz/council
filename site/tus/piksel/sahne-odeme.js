// Payments on their way: chests in the vault, the next one in front, the others waiting in the dark. The heavier the sum the
// bigger the chest; its lock is red when the day has come. "Ödendi" throws it open.
import { ara, dugme, el, gunAy, gunYazi, gurultu, kapat, karma, sinirla, tl, yakla, yumusak } from "./sahne-kit.js";
import { PAL, bay, kemer, mum, oda, piksel, sayac, ustu } from "./piksel.js";


export function sahne({ bas }) {
  const kok = el("div", "sahne"), ad = el("div", "ink iri tek"), alt = el("div", "soz tek kucukyazi"), yazi = el("div", "", ad, alt);
  const once = dugme("dar", "‹", "önceki"), sonra = dugme("dar", "›", "sonraki"), tamam = dugme("", "Ödendi"), sayi = sayac();
  yazi.style.textAlign = "center";
  const herAy = dugme("dar", "Her ay");
  herAy.addEventListener("click", () => { const p = d.pays[sec]; bas(herAy, "repeat", { pay: p.id, on: !p.repeat }); });
  kok.append(sayi.kutu, yazi, el("div", "dizi", once, tamam, herAy, sonra));
  let d = null, sec = 0, kay = 0, acil = 0, dogus = 0;

  const agir = (p) => ara(0.5, 1, Math.sqrt(p.amount / Math.max(...d.pays.map((x) => x.amount), 1)));
  const ton = (p) => (p.days <= 0 ? 4 : p.days <= 7 ? 26 : 42);
  function secil(i, yon = 0) {
    sec = sinirla(i, 0, Math.max(0, d.pays.length - 1));
    const p = d.pays[sec];
    kay = yon * 1; if (!yon) dogus = 0;
    if (p) { ad.textContent = p.name; alt.textContent = [p.days < 0 ? gunYazi(p.days) : p.days < 2 ? gunYazi(p.days) : `${gunYazi(p.days)} sonra`, gunAy(p.date), p.to].filter(Boolean).join(" · "); kok.style.setProperty("--ton", ton(p)); }
    else { ad.textContent = "Hepsi ödendi"; alt.textContent = ""; kok.style.setProperty("--ton", 150); }
    herAy.hidden = !p; herAy.classList.toggle("secili", Boolean(p?.repeat)); herAy.setAttribute("aria-pressed", String(Boolean(p?.repeat))); if (p) herAy.setAttribute("aria-label", `${p.name}: her ay`);
    kapat(once, sec <= 0); kapat(sonra, sec >= d.pays.length - 1); kapat(tamam, !p);
    k.calis();
  }
  once.addEventListener("click", () => secil(sec - 1, -1));
  sonra.addEventListener("click", () => secil(sec + 1, 1));
  tamam.addEventListener("click", () => { const p = d.pays[sec]; k.vur(() => bas(tamam, "paid", { pay: p.id }), { bekle: 700, oldu: () => { const x = k.W * 0.4, y = k.H * 0.6; k.patlat(x, y, { kac: 130, guc: 0.8, r: PAL.altin, yay: 14, yukari: 110, ag: 190 }); k.dalga(x, y, { r: PAL.altin, guc: 1 }); k.sars(8); } }); });

  const k = piksel(kok, {
    yer: ustu(kok, yazi), fps: 15,
    hareketli: () => Math.abs(kay) > 0.02 || acil > 0.02,
    dur() { kay = 0; dogus = 1; acil = 0; },
    adim(dt) { kay = yakla(kay, 0, 6, dt); dogus = yakla(dogus, 1, 4, dt); acil = k.sarj ? yakla(acil, 0.35 + 0.1 * Math.sin(k.sarj.t * 50), 9, dt) : Math.max(0, acil - dt * 0.9); },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, yer = Math.round(H * 0.72), q = Math.floor(t * 6) % 3, M = [[W * 0.09, H * 0.52], [W * 0.91, H * 0.52]].map(([x, y]) => [Math.round(x), Math.round(y)]);
      k.arka(`mahzen ${q}`, (a) => oda(a, yer, M.map((m) => [m[0], m[1] - 3, 0.7 + q * 0.07, 420]).concat([[W * 0.42, H * 0.5, 0.16, 900]]), k.acik() ? 0.78 : 0.36, (x, y) => { const dx = x - W * 0.5; return y < yer && kemer(dx, y, H * 0.42, W * 0.27) ? 0.12 + 0.07 * gurultu(x * 0.1, y * 0.1) : y < yer && kemer(dx, y, H * 0.42, W * 0.27 + 4) ? 0.62 + (dx < 0 ? 0.12 : -0.1) - (Math.floor(Math.atan2(y - H * 0.42, dx) * 9) % 2 ? 0.1 : 0) : undefined; }));
      for (const m of M) { p.kare(m[0] - 2, m[1], 5, 2, PAL.altin, 0.55); p.kare(m[0] - 1, m[1] + 2, 3, 6, PAL.tahta, 0.45); mum(p, m[0], m[1], m[1], t, m[0], true, 8); }
      const L = d.pays.map((x, i) => ({ x, n: i - sec + kay })).filter((l) => l.n > -1.2 && l.n < 4.2).sort((a, b) => b.n - a.n);
      for (const { x, n } of L) { const z = 1 / (1 + Math.max(0, n) * 0.55), cx = n >= 0 ? W * (0.4 + 0.62 * (1 - z)) : W * (0.4 + n * 0.8), s = agir(x) * z * Math.min(1, H / 84) * (Math.abs(n) < 0.6 ? ara(0.6, 1, yumusak(dogus)) : 1); sandik(p, cx, yer + 2 + (H - yer) * 0.62 * z, s, x, Math.abs(n) < 0.6 ? acil : 0, z, t); }
      if (!d.pays.length) sandik(p, W * 0.5, yer + (H - yer) * 0.6, Math.min(1, H / 84), { days: 99, amount: 1 }, 1, 1, t, true);
      const x = d.pays[sec];
      if (x) sayi.yaz(`${Math.round(x.amount || 0).toLocaleString("tr-TR")} TL`, d.pays.length > 1 ? `${sec + 1}/${d.pays.length} · 31 günde ${tl(d.due)}` : ""); sayi.kutu.hidden = !x;
    },
  });
  /** A chest seen from the front: planks, iron, a lock; `ac` lifts the lid off what shines inside. */
  function sandik(p, cx, alt, s, x, ac, z, t, bos = false) {
    const w = Math.round(29 * s), h = Math.round(20 * s), kh = Math.round(13 * s), kilit = x.days <= 0 ? PAL.kan : x.days <= 7 ? PAL.ates : PAL.altin, v = 0.45 + 0.55 * z, ust = Math.round(alt - h), kal = Math.round(ac * kh * 0.9);
    for (let i = -w - 3; i <= w + 3; i++) for (let j = 0; j < 4; j++) if (bay(Math.floor(cx + i), Math.floor(alt + j)) > 0.3 + j * 0.15) p.t(cx + i, alt + j, PAL.tas, 0.02);
    if (ac > 0.02) { for (let j = 0; j < kal + 3; j++) for (let i = -w + 1; i < w; i++) p.t(cx + i, ust - j, bos ? PAL.tas : PAL.ates, bos ? 0.08 : 0.2 + 0.5 * (1 - j / (kal + 3))); if (!bos) for (let i = 0; i < w * 2.4; i++) p.top(cx + (karma(i, 1) - 0.5) * w * 1.7, ust - karma(i, 2) * kal * 0.6, 1.7, PAL.altin, { rx: 2.3, amb: 0.42 }); }
    for (let j = 0; j < h; j++) for (let i = -w; i <= w; i++) { const u = i / w, demir = Math.abs(u) > 0.9 || Math.abs(Math.abs(u) - 0.45) < 0.06 || j < 2 || j > h - 3; p.t(cx + i, ust + j, demir ? PAL.celik : PAL.tahta, v * (demir ? 0.52 - u * 0.16 + (j < 1 ? 0.2 : 0) : 0.62 - u * 0.14 - j / h * 0.22 - (j % 5 === 0 ? 0.2 : 0) + (gurultu((cx + i) * 0.12, j * 0.9) - 0.5) * 0.18)); }
    for (let j = 0; j < kh; j++) { const e = 1 - ((kh - j) / kh) ** 2 * 0.14; for (let i = Math.ceil(-w * e); i <= w * e; i++) { const u = i / w, demir = Math.abs(u) > 0.9 * e || Math.abs(Math.abs(u) - 0.45) < 0.06 || j > kh - 3; p.t(cx + i, ust - kh + j - kal, demir ? PAL.celik : PAL.tahta, v * ((demir ? 0.42 : 0.4) + 0.5 * Math.sin((j / kh) * 2.2 + 0.4) - u * 0.14 - (j % 5 === 2 ? 0.16 : 0))); } }
    const g = Math.max(2, Math.round(4 * s)); for (let j = -g; j <= g + 1; j++) for (let i = -g; i <= g; i++) if (Math.abs(i) + Math.max(0, j) * 0.5 <= g) p.t(cx + i, ust + 1 + j - (j < 1 ? kal : 0), kilit, v * (0.78 - i * 0.05 - j * 0.04) + (x.days <= 0 ? 0.12 * Math.sin(t * 3.4) : 0)); p.kare(cx, ust + 1, 1, Math.max(1, g - 1), PAL.tas, 0);
  }
  const ver = k.durum((yeni) => {
    const eski = d?.pays[sec]?.id;
    d = yeni;
    const i = d.pays.findIndex((p) => p.id === eski);
    if (i >= 0) { sec = i; secil(i, 0.001); } else secil(Math.min(sec, d.pays.length - 1), eski ? 1 : 0);
  });
  return { kok, ver };
}
