// The morning: the sun behind the towers of an abbey. The better it is said to be, the higher and clearer it rises; a sign
// that must not wait turns the sky red, sets the bell swinging and leaves one sentence and one call.
import { KISA_GUN, dugme, el, gurultu, haftaGunu, karma, secenek, yakla } from "./sahne-kit.js";
import { PAL, bay, bulutSeridi, dag, gokyuzu, piksel, sayac } from "./piksel.js";

const TON = [150, 188, 42, 24, 2];   // the five answers, best first

export function sahne({ bas }) {
  const ekran = el("div", "ustekran"), baslik = sayac(), nasil = el("div", "dizi sar nasil"), belirti = el("div", "dizi sar belirti"), uyari = el("div", "acil"), hafta = el("div", "yedigun");
  const kok = el("div", "sahne sabah", ekran, uyari, nasil, belirti, hafta);
  ekran.append(baslik.kutu); baslik.kutu.classList.add("baslikli");
  kok.style.setProperty("--ton", 34);
  let d = null, yuk = 0.3, bulut = 0.15, acil = 0;

  const durum = () => (d?.level === null || d?.level === undefined ? null : d.level);
  const hedefler = () => { const i = durum(), a = d?.signs.some((x) => x.on && x.stop) ? 1 : 0; return [i === null ? 0.34 : [1, 0.8, 0.55, 0.36, 0.16][i], i === null ? 0.18 : [0, 0.18, 0.45, 0.72, 1][i], a]; };
  const k = piksel(kok, {
    yer: () => ({ x: ekran.offsetLeft, y: ekran.offsetTop, en: ekran.offsetWidth, boy: ekran.offsetHeight }), fps: 12,
    hareketli: () => { if (!d) return false; const [a, b] = hedefler(); return Math.abs(yuk - a) + Math.abs(bulut - b) > 0.02; },
    dur() { [yuk, bulut, acil] = hedefler(); },
    adim(dt) {
      if (!d) return;
      const [a, b, c] = hedefler(); yuk = yakla(yuk, a, 1.6, dt); bulut = yakla(bulut, b, 1.6, dt); acil = yakla(acil, c, 4, dt);
      if (durum() === 4 && !c && Math.random() < dt * 40) k.parca({ x: Math.random() * k.W, y: 0, vx: -12, vy: 130, omur: 0.8, r: PAL.su, v: 0.75, sakin: true });
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, G = acil > 0.5 ? PAL.kan : k.acik() ? PAL.safak : PAL.safak, yer = Math.round(H * 0.86), sx = W * 0.64, sy = H * 0.92 - yuk * H * 0.66, ar = Math.max(6, Math.min(13, H * 0.16)), kay = Math.floor(t * 2), C = k.sakla("bulut", () => bulutSeridi(W, H, 0.4, 15));
      for (let y = 0; y < yer + 4; y++) for (let x = 0; x < W; x++) {
        const c = Math.max(0, C[y * W * 2 + (x + kay) % (W * 2)] - 0.3 * (1 - bulut)) * (0.4 + bulut * 1.2), a = Math.hypot(x - sx, y - sy);
        if (a < ar && c < 0.3) { p.t(x, y, acil > 0.5 ? PAL.kan : PAL.ates, 0.99 - (a / ar) ** 3 * 0.2); continue; }
        const v = 0.04 + (0.3 + yuk * 0.34) * (y / yer) + (0.62 * Math.exp(-(a - ar) / (10 + yuk * 16))) * (1 - bulut * 0.6) - bulut * 0.14 + (acil > 0.5 ? 0.14 * Math.sin(t * 5) : 0);
        if (c > 0.12) p.t(x, y, PAL.duman, Math.min(1, c * 0.8 + 0.3 * Math.exp(-a / 40))); else p.t(x, y, G, v + c);
      }
      if (yuk > 0.4 && bulut < 0.5) for (let i = 0; i < 11; i++) { const a = -Math.PI * (0.06 + i * 0.088) + Math.sin(t * 0.3) * 0.04; for (let u = ar + 3; u < ar + 30; u++) { const x = sx + Math.cos(a) * u, y = sy + Math.sin(a) * u; if (bay(Math.floor(x), Math.floor(y)) < (1 - (u - ar) / 30) * 0.6 * yuk) p.t(x, y, G, 0.94); } }
      for (let x = 0; x < W; x++) { const y0 = dag(x, 7, yer - H * 0.04, H * 0.3); for (let y = Math.floor(y0); y < H; y++) p.t(x, y, PAL.tas, 0.24 + (y - y0 < 1.2 ? 0.16 + yuk * 0.14 : 0) - (y - y0) / H * 0.3); }
      // the abbey: towers, a nave between them, a bell in the middle one
      const kule = (x, w, h, sivri) => { for (let y = yer - h; y < H; y++) for (let i = 0; i < w; i++) p.t(x + i, y, PAL.tas, 0.09 + (i > w - 3 ? 0.14 * yuk + 0.08 : 0) + (y === yer - h ? 0.16 : 0) + (karma(x + i >> 1, y >> 1) - 0.5) * 0.07); for (let j = 0; j < sivri; j++) { const g = w / 2 * (1 - j / sivri); for (let i = -g; i <= g; i++) p.t(x + w / 2 + i, yer - h - j, PAL.tas, 0.08 + (i > 0 ? 0.16 * yuk + 0.06 : 0)); } p.kare(x + w / 2, yer - h - sivri - 4, 1, 5, PAL.altin, 0.6); p.kare(x + w / 2 - 1, yer - h - sivri - 3, 3, 1, PAL.altin, 0.6); };
      const X = Math.round(Math.max(6, W * 0.12)), o = Math.min(1, H / 80);
      kule(X, 10 * o + 2, Math.round(H * 0.3), Math.round(H * 0.16));
      kule(X + 14 * o, Math.round(28 * o), Math.round(H * 0.16), Math.round(H * 0.08));
      kule(X + 44 * o, 12 * o + 2, Math.round(H * 0.36), Math.round(H * 0.18));
      kule(Math.round(W * 0.8), 9, Math.round(H * 0.14), 8); kule(Math.round(W * 0.88), 12, Math.round(H * 0.22), 10);
      const bx = X + 50 * o + 1, by = yer - H * 0.3, salla = acil > 0.3 ? Math.sin(t * 9) * 3 : Math.sin(t) * 0.3;
      p.kare(bx - 4 * o, by - 1, 8 * o + 1, 8 * o + 1, PAL.tas, 0); for (let j = 1; j < 7 * o; j++) { const g = 1 + j * 0.45; p.kare(bx - g + salla * (j / (7 * o)), by + j, g * 2 + 1, 1, PAL.altin, 0.75 - j * 0.04); }
      for (const [x, y] of [[X + 3, yer - H * 0.18], [X + 20 * o, yer - H * 0.08], [X + 34 * o, yer - H * 0.08], [Math.round(W * 0.88) + 5, yer - H * 0.12]]) if (yuk < 0.75 || acil > 0.5) p.kare(x, y, 2, 3, PAL.ates, 0.66 + 0.16 * gurultu(t * 4, x));
      for (let y = yer; y < H; y++) for (let x = 0; x < W; x++) p.t(x, y, PAL.yosun, 0.14 + (y === yer ? 0.3 * yuk + 0.1 : 0) + (gurultu(x * 0.15, y * 0.7) - 0.5) * 0.2);
      if (durum() === 0 && acil < 0.3) for (let i = 0; i < 6; i++) { const x = ((t * (8 + i) + i * 37) % (W + 30)) - 15, y = H * (0.2 + 0.05 * i) + Math.sin(t + i) * 3, f = Math.sin(t * 7 + i * 2) > 0 ? -1 : 1; for (const [a, b] of [[-2, f], [-1, 0], [0, 0], [1, 0], [2, f]]) p.n(x + a, y + b, PAL.tas[1]); }
    },
  });

  const ver = k.durum((yeni) => {
    const ilk = !d; d = yeni;
    if (ilk) [yuk, bulut, acil] = hedefler();
    const dur = d.signs.filter((x) => x.on && x.stop);
    kok.classList.toggle("acilde", dur.length > 0);
    const alt = !dur.length && d.level !== null ? (d.signs.some((x) => x.on) ? "Geçmezse hekimine sor" : "Yazıldı") : "";
    baslik.yaz(dur.length ? "Dur ve yardım iste" : "Bu sabah nasılsın?", alt);
    uyari.hidden = !dur.length;
    if (dur.length) { const ara_ = el("a", "", "112'yi ara"); ara_.href = "tel:112"; ara_.target = "_top"; uyari.replaceChildren(el("p", "", `${dur.map((x) => x.name).join(", ")} beklemez. Oruçtaysan bırak, yalnız kalma.`), ara_); }
    nasil.replaceChildren(...d.levels.map((x, i) => { const b = secenek("cip", x, d.level === i, (y) => k.vur(() => bas(y, "level", { value: i }), { bekle: 250, oldu: () => { if (i < 2) k.patlat(k.W * 0.64, k.H * 0.4, { kac: 40, guc: 0.5, r: PAL.altin }); } })); b.style.setProperty("--ton", TON[i]); b.classList.add("tonlu"); return b; }));
    belirti.replaceChildren(...d.signs.map((x) => { const b = secenek("cip", x.name, x.on, (y) => bas(y, "sign", { value: x.name })); if (x.stop) { b.style.setProperty("--ton", 2); b.classList.add("tonlu", "durdurur"); } return b; }));
    hafta.replaceChildren(...d.week.map((g) => { const s = el("span", g.level === null ? "" : "var", el("i"), KISA_GUN[haftaGunu(g.date)]); if (g.level !== null) { s.style.setProperty("--ton", TON[g.level]); s.classList.add("tonlu"); s.title = d.levels[g.level]; } return s; }));
  });
  return { kok, ver };
}
