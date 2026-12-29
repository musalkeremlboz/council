// The week beside the one before it: a double colonnade, a golden pillar for this week and a stone one for the last, filled by
// the other panels. It gives no grade.
import { el, gunAy, gurultu, karma, sinirla, yakla } from "./sahne-kit.js";
import { PAL, bay, gokyuzu, kemer, mum, oda, piksel, rampa } from "./piksel.js";

const TON = [200, 222, 146, 268, 28, 340, 42];

export function sahne() {
  const ekran = el("div", "ustekran"), tarih = el("div", "ink"), alt = el("div", "soz kucukyazi"), baslik = el("div", "karnebas", tarih, alt), liste = el("div", "plist"), kok = el("div", "sahne listeli karne", ekran, baslik, liste);
  kok.style.setProperty("--ton", 42);
  let d = null, yukselis = 0;
  const k = piksel(kok, {
    yer: () => ({ x: ekran.offsetLeft, y: ekran.offsetTop, en: ekran.offsetWidth, boy: ekran.offsetHeight }), fps: 12,
    hareketli: () => yukselis < 0.99,
    dur() { yukselis = 1; },
    adim(dt) { yukselis = yakla(yukselis, 1, 1.8, dt); },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, yer = H - 6, n = d.rows.length || 1, q = Math.floor(t * 6) % 3, G = k.acik() ? PAL.aksam : PAL.gece, adim = (W - 16) / n, en = Math.max(3, Math.min(7, Math.floor(adim * 0.34))), tavan = Math.round(H * 0.36), M = [[6, yer - 16], [W - 7, yer - 16]];
      k.arka(`dehliz ${q}`, (a) => {
        oda(a, yer, M.map((m) => [m[0], m[1] - 5, 0.66 + q * 0.06, 320]), k.acik() ? 0.8 : 0.34, (x, y) => (y < yer && kemer(((x - 8) % adim + adim) % adim - adim / 2, y, tavan, adim / 2 - 1.5) ? null : undefined));
        gokyuzu(a, yer, 0, { r: G, alttan: 0.5, yer: (x, y) => kemer(((x - 8) % adim + adim) % adim - adim / 2, y, tavan, adim / 2 - 1.5) });
      });
      d.rows.forEach((r, i) => {
        const enc = Math.max(r.now, r.before, 1e-9), orta = 8 + adim * (i + 0.5), yuk = (v) => Math.max(v > 0 ? 6 : 2, Math.round((yer - tavan - 2) * sinirla(v / enc) * yukselis));
        for (const [x, h, bu] of [[Math.round(orta - en - 0.5), yuk(r.now), true], [Math.round(orta + 1), yuk(r.before), false]]) {
          const renk = bu ? PAL.altin : PAL.tas, ust = yer - h;
          for (let y = ust; y < yer; y++) for (let j = 0; j < en; j++) { const u = j / Math.max(1, en - 1); p.t(x + j, y, renk, (bu ? 0.82 : 0.72) - u * 0.42 - ((y - ust) % 6 === 0 ? 0.14 : 0) + (karma(x + j, y >> 1) - 0.5) * 0.1); }
          p.kare(x - 1, ust - 2, en + 2, 2, renk, bu ? 0.92 : 0.8); p.kare(x - 1, yer - 2, en + 2, 2, renk, bu ? 0.6 : 0.5);
          if (bu && h > 3) { const f = 0.85 + gurultu(t * 7, i) * 0.3; for (let j = 0; j < 5 * f; j++) p.kare(x + en / 2 - (j < 2 ? 1.5 : 0.5), ust - 3 - j, j < 2 ? 3 : 1, 1, PAL.ates, 0.96 - j * 0.1); }
        }
        const renk = rampa(TON[i % TON.length], 70); p.kare(orta - 2, yer + 2, 4, 3, renk, 0.66);
      });
      for (const m of M) mum(p, m[0], m[1], yer, t, m[0], true, 6);
      for (let i = 0; i < 6; i++) { const u = (t * (0.03 + karma(i, 1) * 0.04) + karma(i, 2)) % 1, x = karma(i, 3) * W, y = yer - u * yer; if (bay(Math.floor(x), Math.floor(y)) < 0.6) p.t(x, y, PAL.sicak, 0.55 + 0.3 * Math.sin(t + i)); }
    },
  });
  const ver = k.durum((yeni) => {
    d = yeni;
    tarih.textContent = `${gunAy(d.from)} – ${gunAy(d.to)}`; alt.textContent = "Altta geçen hafta";
    const kay = liste.scrollTop;
    liste.replaceChildren(...d.rows.map((x, i) => {
      const enc = Math.max(x.now, x.before, 1e-9), cubuk = (v, s) => { const c = el("i", `pbar ${s}`); c.style.setProperty("--d", `${(sinirla(v / enc) * 100).toFixed(1)}%`); return c; };
      const s = el("div", "karnesat tonlu", el("span", "tek ink", x.name), el("span", "ciftbar", cubuk(x.now, "bu"), cubuk(x.before, "gecen")), el("span", "karnesayi", el("b", "", x.text), el("span", "soz kucukyazi", x.old)));
      s.style.setProperty("--ton", TON[i % TON.length]);
      return s;
    }));
    liste.scrollTop = kay;
  });
  return { kok, ver };
}
