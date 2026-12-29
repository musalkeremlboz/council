// Debts: a chain in a dungeon, from a ring in the wall to an iron weight. As much of it as has been paid lies broken on the
// floor; every payment bursts another link. Under it each debt, its own chain filled as far as it is paid.
import { el, gunYazi, gurultu, karma, say, sinirla, yakla } from "./sahne-kit.js";
import { PAL, bay, kemer, mum, oda, piksel, sayac } from "./piksel.js";

const HALKA = 16;

export function sahne() {
  const ekran = el("div", "ustekran"), sayi = sayac(), liste = el("div", "plist"), kok = el("div", "sahne listeli borc", ekran, liste);
  ekran.append(sayi.kutu);
  kok.style.setProperty("--ton", 146);
  let d = null, pay = 0, kirik = 0;
  const odenen = () => { const ilk = d.debts.reduce((a, b) => a + b.first, 0); return ilk > 0 ? sinirla(d.debts.reduce((a, b) => a + b.first - b.left, 0) / ilk) : 1; };
  const kirikSayisi = () => (odenen() >= 1 ? HALKA : Math.floor(odenen() * HALKA));

  const k = piksel(kok, {
    yer: () => ({ x: ekran.offsetLeft, y: ekran.offsetTop, en: ekran.offsetWidth, boy: ekran.offsetHeight }), fps: 12,
    hareketli: () => d && Math.abs(pay - kirikSayisi()) > 0.05,
    dur() { pay = d ? kirikSayisi() : 0; },
    adim(dt) { if (d) pay = yakla(pay, kirikSayisi(), 1.4, dt); },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, yer = H - 7, q = Math.floor(t * 6) % 3, M = [[9, yer - 18], [W - 10, yer - 22]];
      k.arka(`zindan ${q}`, (a) => oda(a, yer, M.map((m) => [m[0], m[1] - 5, 0.7 + q * 0.06, 340]), k.acik() ? 0.78 : 0.32, (x, y) => {
        const dx = x - W * 0.68;   // a barred window
        return kemer(dx, y, H * 0.3, 12) && y < H * 0.46 ? 0.1 : kemer(dx, y, H * 0.3, 15) && y < H * 0.46 + 3 ? 0.66 : undefined;
      }));
      for (let y = 0; y < H * 0.46; y++) for (let x = Math.floor(W * 0.68 - 12); x <= W * 0.68 + 12; x++) if (kemer(x - W * 0.68, y, H * 0.3, 11)) { if ((x - Math.round(W * 0.68) + 40) % 6 === 0) p.t(x, y, PAL.celik, 0.34); else p.t(x, y, k.acik() ? PAL.aksam : PAL.gece, 0.3 + (karma(x, y, 3) > 0.96 ? 0.6 : 0)); }
      // the links: from the ring on the right to the weight; the broken ones are on the floor
      const x0 = W - 24, y0 = Math.round(H * 0.3), x1 = Math.round(Math.max(W * 0.38, 70)), y1 = yer - 9, adim = Math.hypot(x0 - x1, y1 - y0) / HALKA, rx = Math.max(3.4, adim * 0.72), kac = HALKA - Math.round(pay);
      const nokta = (u) => [x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + Math.sin(u * Math.PI) * H * 0.13 + Math.sin(t * 1.4 + u * 5) * 0.6];
      const halka = (x, y, a, duz, v, acik_ = false) => { const c = Math.cos(a), s = Math.sin(a); if (!duz) { for (let i = -rx; i <= rx; i += 0.5) for (let j = 0; j < 2; j++) p.t(x + c * i - s * j, y + s * i + c * j, PAL.celik, v - j * 0.26); return; } for (let e = 0; e < 48; e++) { const f = e / 48 * Math.PI * 2; if (acik_ && f > 0.2 && f < 1.3) continue; for (const kal of [1, 0.72]) { const i = Math.cos(f) * rx * kal, j = Math.sin(f) * rx * 0.66 * kal; p.t(x + c * i - s * j, y + s * i + c * j, PAL.celik, v + (Math.sin(f) < 0 ? 0.16 : -0.14) - (kal < 1 ? 0.14 : 0)); } } };
      p.top(x0 + 4, y0 - 2, 4, PAL.celik); p.kare(x0, y0 - 7, 9, 2, PAL.celik, 0.4);
      for (let i = 0; i < kac; i++) { const u = (i + 0.5) / HALKA, a = nokta(u), b = nokta(u + 0.03); halka(a[0], a[1], Math.atan2(b[1] - a[1], b[0] - a[0]), i % 2 === 0, 0.68, i === kac - 1 && pay > 0.5); }
      for (let i = 0; i < Math.round(pay); i++) { const x = 16 + karma(i, 61) * (W - 40), y = yer - 1 + karma(i, 62) * 4; halka(x, y, (karma(i, 63) - 0.5) * 0.7, true, 0.46, true); }
      if (kac > 0) {   // the weight holds on to the end of what is left
        const e = nokta(kac / HALKA), r = Math.max(7, Math.min(12, H * 0.13)), bx = kac === HALKA ? x1 - r * 0.6 : e[0], by = yer - r + 2;
        p.cizgi(e[0], e[1], bx, by - r, PAL.celik, 0.5, 2);
        p.top(bx, by, r, PAL.celik, { amb: 0.06, guc: 0.66 }); p.kare(bx - 2, by - r - 2, 4, 3, PAL.celik, 0.5);
        for (let i = -r * 0.8; i <= r * 0.8; i++) p.t(bx + i, by + Math.sqrt(Math.max(0, r * r - i * i)) * 0.18, PAL.altin, 0.5 - Math.abs(i) / r * 0.2);
      } else for (let i = 0; i < 18; i++) if (Math.sin(t * 3 + i * 1.9) > 0) p.t(W * 0.3 + karma(i, 9) * W * 0.55, H * 0.2 + karma(i, 10) * H * 0.55, PAL.altin, 0.95);
      for (const m of M) mum(p, m[0], m[1], yer, t, m[0], true, 6);
      if (kac > 0 && kac < HALKA && karma(Math.floor(t * 7), 2) > 0.6) { const e = nokta(kac / HALKA); p.t(e[0] + (gurultu(t * 9, 1) - 0.5) * 6, e[1] + (gurultu(t * 9, 4) - 0.5) * 6, PAL.ates, 0.9); }
    },
  });
  const ver = k.durum((yeni) => {
    const once = d; d = yeni;
    if (!once) pay = 0;
    sayi.yaz(say(d.total), `TL kaldı${d.gone > 0 ? `\nBir ayda ${say(d.gone)} TL azaldı` : ""}`);
    if (once && d.total < once.total) setTimeout(() => { k.patlat(k.W * 0.6, k.H * 0.55, { kac: 70, guc: 0.6, r: PAL.ates, yukari: 40, ag: 160 }); k.sars(8); }, 300);
    const kay = liste.scrollTop;
    liste.replaceChildren(...d.debts.map((b) => {
      const oran = b.first > 0 ? sinirla(1 - b.left / b.first) : 1, zincir = el("i", "zincir");
      zincir.style.setProperty("--d", `${(oran * 100).toFixed(1)}%`);
      return el("div", `borcsat${b.left ? "" : " bitti"}`, el("div", "borcust", el("span", "tek ink", b.left ? b.name : `✓ ${b.name}`), el("b", "", b.left ? say(b.left) : "Bitti")), zincir,
        b.left > 0 ? el("div", "borcalt soz kucukyazi", el("span", "tek", b.next === null ? "" : `${say(b.next)} TL${b.days === null ? "" : `, ${gunYazi(b.days)}`}`), el("span", "", `yüzde ${Math.floor(oran * 100)}`)) : null);
    }));
    liste.scrollTop = kay;
  });
  return { kok, ver };
}
