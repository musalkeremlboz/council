// Small pixel widgets for a Notion page (an embed). ?w=saat | gezegen | ay | yil | geri-sayim&tarih=YYYY-AA-GG&ad=... | telefon&tarih=...&ad=...
// Everything is worked out in the visitor's browser: nothing is sent, nothing is stored. Now and then the page asks
// whether there is a newer version of itself (tazele.js). The pictures come from the panels' world.
import { TAU, dokular, el, gurultu, karma, sinirla, yakla } from "./sahne-kit.js";
import { PAL, alev, ayCiz, bay, bulutSeridi, gokyuzu, kemer, mum, oda, piksel, rampa } from "./piksel.js";
import { ay, sozler } from "./metin.js";
import { hava, havaBak } from "../hava.js";

const MOR = rampa(268, 52), SAPKA = rampa(268, 34);

/** The hour in gold on a wall between two torches; the seconds run under it. */
function duvarSayi(k, soz) {
  let parla = 0;
  return {
    fps: 8, kenar: 9, vur() { parla = 1; k().patlat(k().W / 2, k().H * 0.5, { kac: 40, guc: 0.5, r: PAL.altin }); },
    adim(dt) { parla = yakla(parla, 0, 1.6, dt); },
    ciz(p, t) {
      const { W, H } = k(), s = soz(), yazi = s.sayi || "", q = Math.floor(t * 6) % 3, b = Math.max(2, Math.floor(Math.min((W - 46) / (yazi.length * 4 - 1 || 1), H * 0.56 / 5))), w = yazi.length * 4 * b - b, X = Math.round((W - w) / 2), Y = Math.round((H - 5 * b) / 2) - (s.pay === undefined ? 0 : 2), M = [[Math.max(9, X - 14), H * 0.5], [Math.min(W - 10, X + w + 13), H * 0.5]].map(([x, y]) => [Math.round(x), Math.round(y)]);
      k().arka(`duvar ${q} ${yazi.length}`, (a) => oda(a, H + 9, M.map((m) => [m[0], m[1] - 5, 0.85 + q * 0.07, 380]), k().acik() ? 0.75 : 0.36, (x, y) => (x > X - 5 && x < X + w + 4 && y > Y - 5 && y < Y + 5 * b + (s.pay === undefined ? 5 : 11) ? (x < X - 3 || y < Y - 3 ? 0.05 : 0.15) : undefined)));
      for (const m of M) { p.kare(m[0] - 1, m[1], 3, 8, PAL.tahta, 0.45); p.kare(m[0] - 2, m[1] - 1, 5, 2, PAL.celik, 0.42); alev(p, m[0], m[1] - 2, 11, t, m[0]); }
      const isilti = (t * 42) % (W * 2.6), gorunen = Math.floor(Date.now() / 1000) % 2 ? yazi.replace(":", " ") : yazi;
      p.rakam(gorunen, X + 1, Y + 1, b, PAL.altin, 0);
      p.rakam(gorunen, X, Y, b, PAL.altin, (x, y) => 0.94 - (y - Y) / (5 * b) * 0.42 + (Math.abs(x + y - isilti) < 3 ? 0.4 : 0) + parla * 0.4);
      if (s.pay !== undefined && yazi) for (let x = 0; x < w; x++) for (let y = 0; y < 2; y++) p.t(X + x, Y + 5 * b + 4 + y, PAL.altin, x <= s.pay * w ? (Math.abs(x - s.pay * w) < 2 ? 1 : 0.72 - y * 0.2) : 0.14);
    },
  };
}
const SAHNE = {
  saat: duvarSayi, telefon: duvarSayi, "geri-sayim": duvarSayi,
  /** The ringed planet over a sleeping country; a touch turns it fast and lets a star fall. */
  gezegen(k) {
    let don = 0, hiz = 0, kayan = 3;
    const at = (x, y) => k().parca({ x, y, vx: 150, vy: 62, omur: 1.1, r: PAL.gece, v: 1, boy: 2, kuyruk: 26 });
    return {
      fps: 12, kenar: 22, vur(x, y) { hiz = 9; at(x - 60, y - 26); },
      adim(dt) { hiz = yakla(hiz, 0, 0.9, dt); don += (0.28 + hiz) * dt; if ((kayan -= dt) < 0) { kayan = 5 + Math.random() * 6; at(Math.random() * k().W * 0.8, k().H * 0.1 * Math.random()); } },
      ciz(p, t) {
        const { W, H } = k(), r = Math.min(H * 0.31, W * 0.085), cx = W * 0.5, cy = H * 0.43, eg = -0.34, ce = Math.cos(eg), se = Math.sin(eg), G = k().acik() ? PAL.aksam : PAL.gece, yer = Math.round(H * 0.84), bulut = k().sakla("bulut", () => bulutSeridi(W, H, 0.54, 12));
        k().arka("gece", (a) => {
          gokyuzu(a, H, 0, { r: G, bulut, alttan: 0.4 }); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const u = Math.hypot((x - cx) / 2.2, y - cy) / (r * 2), n = dokular(x * 0.025, y * 0.04, 21); if (u < 1.4 && bay(x, y) < (1.4 - u) * n * 0.75) a.t(x, y, MOR, 0.2 + 0.2 * n * (1.4 - u)); }
          for (const [s, v, g, sik] of [[31, 0.13, 0.3, 0.013], [37, 0.06, 0.17, 0.024]]) for (let x = 0; x < W; x++) { const y0 = yer + H * 0.1 - dokular(x * sik, s) * H * g - (s === 31 ? H * 0.02 : 0); for (let y = Math.max(0, Math.floor(y0)); y < H; y++) a.t(x, y, PAL.tas, v + (y - y0 < 1.2 ? 0.16 : 0)); }
          const kule = (x, w, h, s) => { a.kare(x, yer - h, w, H - yer + h, PAL.tas, (i) => 0.06 + (i === 0 ? 0.13 : 0)); for (let j = 0; j < s; j++) { const g = w / 2 * (1 - j / s); for (let i = -g; i <= g; i++) a.t(x + w / 2 + i, yer - h - j, PAL.tas, 0.07 + (i < 0 ? 0.1 : 0)); } if (h > 12) a.kare(x + w / 2 - 1, yer - h + 4, 2, 3, PAL.ates, 0.7); };
          for (const o of [0.14, 0.79]) { const x = Math.round(W * o); kule(x, 7, 15, 9); kule(x + 9, 12, 9, 6); kule(x + 23, 7, 21, 11); kule(x + 32, 16, 6, 0); }
        });
        for (let i = 0; i < 30; i++) if (Math.sin(t * (0.7 + karma(i, 51)) + i * 2) > 0.2) { const u = karma(i, 52) * TAU, q = r * (1.5 + karma(i, 53) * 2.6), x = cx + Math.cos(u) * q * 1.6, y = cy + Math.sin(u) * q * 0.6; if (x < 4 || x > W - 4 || y < 2 || y > yer - 8 || Math.hypot(x - cx, (y - cy) * 1.4) < r * 1.5) continue; p.t(x, y, G, 0.98); if (i % 7 === 0) for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) p.t(x + a, y + b, G, 0.75); }
        const halka = (on) => { for (let y = -Math.ceil(r * 1.3); y <= r * 1.3; y++) for (let x = -Math.ceil(r * 2.5); x <= r * 2.5; x++) { const u = (x * ce - y * se) / r, v = (x * se + y * ce) / r / 0.27, q = Math.hypot(u, v); if (q < 1.36 || q > 2.3 || Math.abs(q - 1.86) < 0.06 || (v > 0) !== on) continue; const a = Math.atan2(v, u), golge = !on && Math.abs(u) < 0.9 && x > -r * 0.2 ? 0.3 : 1; p.t(cx + x, cy + y, q < 1.86 ? MOR : SAPKA, (0.4 + 0.22 * Math.sin(q * 26) + 0.16 * Math.sin(a * 7 - t * 0.9) + (on ? 0.14 : 0) - x / r * 0.05) * golge); } };
        halka(false);
        p.top(cx, cy, r, MOR, { v: (l, nx, ny, nz) => { const a = Math.atan2(nx, nz) + don, n = dokular(a * 1.6, ny * 5 + Math.sin(a * 2) * 0.4, 2); return l * (0.6 + n * 0.6) + (Math.hypot((((a + 9) % 3.6) - 1.8) * 1.5, (ny - 0.3) * 3.6) < 0.62 ? 0.14 : 0); } });
        halka(true);
      },
    };
  },
  /** Tonight's moon as it stands, over the hills. A touch runs it through a whole month. */
  ay(k, soz) {
    let kay = 0;
    return {
      fps: 8, kenar: 12, vur() { kay = 1; }, hareketli: () => kay > 0.01,
      adim(dt) { kay = Math.max(0, kay - dt / 3.6); },
      ciz(p, t) {
        const { W, H } = k(), G = k().acik() ? PAL.aksam : PAL.gece, r = Math.min(H * 0.35, W * 0.24), cx = W / 2, cy = H * 0.43, e = (soz().pay + (1 - (1 - kay) ** 2 * (3 - 2 * (1 - kay)))) % 1, dolu = 0.5 - 0.5 * Math.cos(e * TAU), yer = H * 0.88;
        k().arka("gece", (a) => gokyuzu(a, H, 0, { r: G, alttan: 0.3, bulut: bulutSeridi(W, H, 0.55, 14) }));
        for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const u = Math.hypot(x - cx, y - cy) - r; if (u > 0 && u < r * 0.8 && bay(x, y) < (1 - u / (r * 0.8)) ** 1.5 * 0.85 * dolu) p.t(x, y, G, 0.42 + 0.3 * (1 - u / r)); }
        ayCiz(p, cx, cy, r, e, PAL.ay, 1, true);
        for (let i = 0; i < W / 8; i++) { const x = karma(i, 41) * W, y = karma(i, 42) * H * 0.7; if (Math.hypot(x - cx, y - cy) > r + 3 && i % 3) p.t(x, y, G, 0.95); }
        for (let x = 0; x < W; x++) { const a = yer - dokular(x * 0.045 + 6, 4) * H * 0.2; for (let y = Math.floor(a); y < H; y++) p.t(x, y, PAL.tas, 0.08 + (y - a < 1.2 ? 0.14 + dolu * 0.2 : 0)); }
      },
    };
  },
  /** The year as a fuse: what is gone is ash, and the fire stands at today. */
  yil(k, soz) {
    let oran = 1;
    return {
      fps: 12, kenar: 8, vur() { oran = 0; }, hareketli: () => oran < 0.99, dur() { oran = 1; },
      adim(dt) { oran = Math.min(1, oran + dt / 1.4); const m = k(), x = 8 + (m.W - 16) * soz().pay * (1 - (1 - oran) ** 2); if (Math.random() < dt * 14) m.parca({ x, y: m.H * 0.62 - 3, vx: (Math.random() - 0.5) * 36, vy: -16 - Math.random() * 28, ag: 60, omur: 0.5 + Math.random() * 0.4, r: PAL.ates, v: 1, sakin: true }); },
      ciz(p, t) {
        const { W, H } = k(), pay = soz().pay * (1 - (1 - oran) ** 2), x0 = 8, x1 = W - 8, X = x0 + (x1 - x0) * pay, y = (x) => H * 0.62 + Math.sin(x * 0.07) * 1.6, q = Math.floor(t * 6) % 3;
        k().arka(`tas ${q} ${Math.round(X / 6)}`, (a) => oda(a, Math.round(H * 0.72), [[X, H * 0.5, 0.95 + q * 0.08, 520]], k().acik() ? 0.72 : 0.34));
        for (let x = x0; x <= x1; x++) for (let j = -1; j <= 1; j++) { if (x < X) { if (karma(x, j) > 0.2) p.t(x, y(x) + j + 1, PAL.duman, 0.32 + karma(x, j, 2) * 0.3 - j * 0.1); } else p.t(x, y(x) + j, PAL.tahta, 0.7 - j * 0.2 + ((x + j) % 4 < 2 ? 0.16 : -0.06)); }
        for (let i = 1; i < 12; i++) { const x = Math.round(x0 + (x1 - x0) * i / 12); p.kare(x, y(x) - 3, 1, 7, PAL.altin, x < X ? 0.3 : 0.75); }
        for (let j = -6; j <= 6; j++) for (let i = -6; i <= 6; i++) { const u = Math.hypot(i, j) / 6; if (u < 1 && bay(Math.floor(X + i), Math.floor(y(X) + j)) < (1 - u) * 0.8) p.t(X + i, y(X) + j, PAL.sicak, 0.6 + 0.4 * (1 - u)); }
        alev(p, X, y(X) + 1, 11, t, 2);
      },
    };
  },
};

function baslat(kok) {
  const secim = Object.fromEntries(new URLSearchParams(location.search)), w = Object.hasOwn(SAHNE, secim.w) ? secim.w : "saat";
  const ust = el("p", "ust"), resim = el("div", "resim"), alt = el("p", "alt"), satirlar = el("div", "satirlar");
  let dokunus = 0, k = null;
  kok.dataset.ad = w; kok.replaceChildren(ust, resim, alt, satirlar);
  const soz = () => {
    const s = sozler(w, new Date(), { ...secim, ters: Date.now() - dokunus < 5000 });
    if (hava.yazi && (w === "saat" || w === "telefon")) s.satirlar = [[hava.yuruyus || "Hava", hava.yazi], ...(s.satirlar || []).filter((x) => x[0] !== "Yılın geçen kısmı")];
    return s;
  };
  const S = SAHNE[w](() => k, soz);
  function yaz() {
    const s = soz(), koy = (e, y) => { y ||= ""; if (e.textContent !== y) e.textContent = y; e.hidden = !y; };
    koy(ust, s.ust); koy(alt, s.alt); resim.hidden = w === "geri-sayim" && !s.sayi;
    const y = JSON.stringify(s.satirlar || []); if (satirlar.dataset.y !== y) { satirlar.dataset.y = y; satirlar.replaceChildren(...(s.satirlar || []).map(([a, d]) => el("p", "", el("span", "", a), el("b", "", d)))); } satirlar.hidden = !s.satirlar;
    kok.ariaLabel = w === "gezegen" ? "Yıldızların arasında dönen halkalı gezegen; dokununca yıldız kayar" : [s.ust, s.sayi, s.alt, ...(s.satirlar || []).flat()].filter(Boolean).join(" ");
  }
  yaz();
  if (w === "saat" || w === "telefon") havaBak(() => { yaz(); k?.yenile(); });
  import("../tazele.js").then((m) => m.tazele());
  k = piksel(kok, { ...S, yer: () => ({ x: resim.offsetLeft, y: resim.offsetTop, en: resim.offsetWidth, boy: resim.offsetHeight }) });
  const dokun = (e) => { dokunus = Date.now(); const r = resim.getBoundingClientRect(); if (!k.durgun()) S.vur?.(sinirla((e.clientX || r.width / 2) - r.x, 0, r.width) / 2, sinirla((e.clientY || r.height / 2) - r.y, 0, r.height) / 2); yaz(); k.yenile(); };
  kok.addEventListener("click", dokun);
  kok.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); dokun(e); } });
  setInterval(() => { if (!document.hidden) { yaz(); if (k.durgun()) k.yenile(); } }, 1000);
}
baslat(document.getElementById("widget"));
