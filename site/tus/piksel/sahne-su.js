// Water: a great flask in a niche between candles. What was drunk today is its level; a press lets a drop fall through its
// neck, tea and coffee bleed into it for a while, and small fish come as the day fills up.
import { KISA_GUN, TAU, degistiyse, dugme, el, gurultu, haftaGunu, karma, kutu, say as sayYaz, sinirla, yakla, yumusak } from "./sahne-kit.js";
import { PAL, bay, kemer, mum, oda, piksel, rampa, sayac, tugla } from "./piksel.js";

const TURLER = { water: ["Su", null], tea: ["Çay", 16], coffee: ["Kahve", 28] };
const BALIK = [["  ##  ", "#####o", "  ##  "], [" ##  #", "o#####", " ##  #"]];

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne"), sayi = sayac();
  kok.style.setProperty("--ton", 182);
  let d = null, tur = "water", seviye = 0, hizS = 0, hedef = 0, say = 0, damla = null, calka = 0;
  const boya = [], kabarcik = [], baliklar = [];

  const miktarlar = [200, 330, 500].map((ml, i) => { const b = dugme("", `${ml} ml`, `${ml} ml iç`); b.addEventListener("click", () => ic(d?.amounts?.[i] || ml, b)); return b; });
  const turler = Object.keys(TURLER).map((t) => { const b = dugme("cip", TURLER[t][0]); b.addEventListener("click", () => { tur = t; sec(); }); return [t, b]; });
  const baskaTus = dugme("dar", "ml", "Başka miktar"), baska = kutu("Kaç ml?", "numeric"), ekle = dugme("dar", "Ekle"), vazgec = dugme("dar", "×", "Vazgeç");
  const cevir = (v) => { for (const b of [...miktarlar, baskaTus]) b.hidden = v; for (const b of [baska, ekle, vazgec]) b.hidden = !v; if (v) baska.focus({ preventScroll: true }); };
  const elle = () => (/^\s*\d{1,4}\s*$/.test(baska.value) ? ic(Number(baska.value), ekle).then((o) => { if (o) { baska.value = ""; cevir(false); } }) : soyle("Kutuya bir sayı yaz.", true));
  baskaTus.addEventListener("click", () => cevir(true)); vazgec.addEventListener("click", () => cevir(false));
  ekle.addEventListener("click", elle);
  baska.addEventListener("keydown", (e) => { if (e.key === "Enter") elle(); });
  const alt1 = el("div", "dizi", ...miktarlar, baskaTus, baska, ekle, vazgec), alt2 = el("div", "dizi ustte", ...turler.map((x) => x[1])), hafta = el("div", "bardaklar");
  kok.append(alt2, sayi.kutu, hafta, alt1); cevir(false);
  const sec = () => turler.forEach(([t, b]) => { b.classList.toggle("secili", t === tur); b.setAttribute("aria-pressed", String(t === tur)); });
  sec();
  const pay = (x) => (x.goal ? Math.min(1, x.total / x.goal) : x.total ? 0.4 : 0);
  function ic(ml, b) {
    damla = { y: 3, vy: 0, r: 0, tam: 2 + Math.sqrt(ml) * 0.13, h: TURLER[tur][1], t: 0, dusuyor: false };
    return k.vur(() => bas(b, "add", { ml, kind: tur }), { oldu: () => { damla.dusuyor = true; } }).then((o) => { if (!o) damla = null; return o; });
  }
  const sise = () => { const { W, H } = k, r = Math.min(H * 0.365, W * 0.24); return { cx: W < 170 ? Math.round(W * 0.64) : W >> 1, cy: Math.round(H * 0.565), r, tas: Math.round(H * 0.565 + r + 1) }; };
  const yuzey = (x) => { const { cy, r } = sise(), t = k.saat; return cy + r - 3 - sinirla(seviye, 0, 1.02) * (2 * r - 9) + Math.sin(x * 0.33 + t * 4) * (0.7 + calka * 2.8) + Math.sin(x * 0.17 - t * 2.7) * (0.6 + calka * 2.4); };
  function vur() {
    const { cx } = sise(), y = yuzey(cx), g = damla.tam;
    calka = Math.min(1.6, 0.5 + g * 0.2); k.sars(2 + g * 0.4);
    k.patlat(cx, y, { kac: 16 + g * 5, guc: 0.34, r: damla.h === null ? PAL.su : rampa(damla.h, 62), yukari: 34, ag: 150, boy: 1 });
    if (damla.h !== null) boya.push({ y: y + 4, r: 4 + g, h: damla.h, t: 0 });
    for (let i = 0; i < 12; i++) kabarcik.push({ x: cx + (Math.random() - 0.5) * 14, y: y + 6 + Math.random() * 22, v: 12 + Math.random() * 16, b: Math.random() < 0.4 });
    hedef = pay(d); damla = null;
  }
  const k = piksel(kok, {
    yer: () => { const y = alt2.hidden ? 0 : alt2.offsetTop + alt2.offsetHeight + 4, asagi = hafta.offsetHeight ? hafta : alt1; sayi.kutu.style.top = `${y + 8}px`; return { x: 0, y, en: kok.clientWidth, boy: asagi.offsetTop - 6 - y }; }, fps: 14,
    hareketli: () => damla || boya.length || calka > 0.12 || Math.abs(hizS) > 0.004,
    dur() { seviye = hedef = d ? pay(d) : 0; say = d?.total || 0; damla = null; calka = 0; boya.length = 0; },
    tikla() { calka = Math.max(calka, 0.7); },
    adim(dt) {
      if (!d) return;
      hizS += ((hedef - seviye) * 34 - hizS * 7.5) * dt; seviye += hizS * dt;   // it rises too far and settles
      calka = yakla(calka, 0, 1.5, dt); say = Math.abs(d.total - say) < 1 ? d.total : damla ? say : yakla(say, d.total, 5, dt);
      const { cx, cy, r } = sise();
      if (damla) { damla.t += dt; if (damla.dusuyor) { damla.vy += 560 * dt; damla.y += damla.vy * dt; if (damla.y >= yuzey(cx)) vur(); } else damla.r = damla.tam * yumusak(damla.t / 0.4); }
      for (let i = boya.length - 1; i >= 0; i--) { const b = boya[i]; b.t += dt; b.y += 5 * dt; b.r += 15 * dt * Math.exp(-b.t * 0.5); if (b.t > 5) boya.splice(i, 1); }
      if (Math.random() < dt * (0.6 + seviye * 1.8)) kabarcik.push({ x: cx + (Math.random() - 0.5) * r * 1.2, y: cy + r * 0.8, v: 10 + Math.random() * 18, b: Math.random() < 0.3 });
      for (let i = kabarcik.length - 1; i >= 0; i--) { const b = kabarcik[i]; b.y -= b.v * dt; b.x += Math.sin(b.y * 0.4) * 6 * dt; if (b.y < yuzey(b.x) + 2 || Math.hypot(b.x - cx, b.y - cy) > r - 2) kabarcik.splice(i, 1); }
      const kac = r < 18 ? 0 : Math.min(3, Math.floor(seviye * 3.4));
      while (baliklar.length < kac) baliklar.push({ a: baliklar.length * 2.1, d: 0.3 + baliklar.length * 0.24, v: 0.35 + karma(baliklar.length, 5) * 0.4, h: [18, 46, 340][baliklar.length] });
      baliklar.length = Math.min(baliklar.length, kac);
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, { cx, cy, r, tas } = sise(), q = Math.floor(t * 6) % 3, M = [];
      for (const y of [-1, 1]) for (let i = 0; i < 8; i++) { const x = Math.round(cx + y * (r + 24 + i * 13 + Math.floor(i / 3) * 16)); if (x > 8 && x < W - 8) M.push([x, tas - 11 - Math.floor(karma(i, y + 3) * 14) - (i % 3 === 0 ? 8 : 0), i * 7 + y]); }
      k.arka(`nis ${q}`, (a) => oda(a, tas, M.map((m) => [m[0], m[1] - 5, 0.55 + q * 0.06]), k.acik() ? 0.8 : 0.42, (x, y) => { const dx = x - cx; return y >= tas ? (y - tas < 3 ? 0.85 - (y - tas) * 0.1 : tugla(x + 5, y - tas + 1) + 0.12) : kemer(dx, y, H * 0.44, r + 12) ? 0.2 + 0.1 * gurultu(x * 0.2, y * 0.2) + (Math.abs(dx) > r + 8 ? 0.12 : 0) : kemer(dx, y, H * 0.44, r + 16) ? 0.72 + (dx < 0 ? 0.1 : -0.1) - (y % 9 === 0 ? 0.35 : 0) : undefined; }));
      const S = PAL.su, B = boya.map((b) => ({ ...b, m: rampa(b.h, 62), g: 1 - b.t / 5 }));
      for (let y = Math.floor(cy - r); y <= cy + r; y++) for (let x = Math.floor(cx - r); x <= cx + r; x++) {
        const nx = (x + 0.5 - cx) / r, ny = (y + 0.5 - cy) / r, u = Math.hypot(nx, ny); if (u > 1) continue;
        const nz = Math.sqrt(1 - u * u), l = sinirla(-nx * 0.45 - ny * 0.4 + nz * 0.62), a = Math.atan2(ny, nx), s = yuzey(x);
        if (u > 1 - 1.5 / r) { p.t(x, y, S, 0.42 + 0.5 * sinirla(-nx * 0.6 - ny * 0.7) + 0.3 * sinirla(nx * 0.7 + ny * 0.6)); continue; }
        if (Math.abs(u - 0.8) < 0.045 && a < -1.9 && a > -2.95) { p.n(x, y, S[6]); continue; }
        if (Math.abs(u - 0.86) < 0.035 && a > 0.35 && a < 1.1) { p.t(x, y, S, 0.8); continue; }
        if (y > s) {
          const isin = Math.abs(gurultu(x * 0.09 - y * 0.05 + t * 0.35, 3) - 0.5) < 0.05 ? 0.14 : 0, v = y - s < 1.3 ? 1 : 0.17 + l * 0.36 + gurultu(x * 0.13 + t * 0.7, y * 0.13 - t * 0.5) * 0.2 + isin + (1 - u) * 0.08; let m = S;
          for (const b of B) if (Math.hypot(x - cx + Math.sin(y * 0.2 + t * 2) * 4, (y - b.y) * 1.1) < b.r * (0.7 + 0.5 * gurultu(x * 0.14, y * 0.14 - t)) && bay(x + 1, y + 2) < b.g) m = b.m;
          p.t(x, y, m, v);
        } else if (y > s - 3 && Math.abs(nx) < 0.9 && Math.abs(y - s + 2) < 1) p.t(x, y, S, 0.6);
        else if (bay(x, y) < 0.3 + l * 0.4) p.t(x, y, S, 0.08 + l * 0.26);
      }
      const dip = cy + r - 4, ust = yuzey(cx);
      for (const b of baliklar) { const a = t * b.v + b.a, X = cx + Math.sin(a) * r * 0.55, Y = ust + 5 + (dip - ust - 9) * b.d + Math.sin(t * 1.3 + b.a) * 1.5, m = rampa(b.h, 85); if (Y < dip - 3 && Y > ust + 3) p.desen(BALIK[Math.floor(t * 5 + b.a) % 2 ? 0 : 0], X - 3, Y - 1, { "#": [m, 0.66], o: [m, 0.1] }, Math.cos(a) < 0); }
      for (let y = Math.floor(cy - r - 13); y < cy - r + 3; y++) for (let x = -6; x <= 6; x++) { const dud = y < cy - r - 10; if (Math.abs(x) > (dud ? 7 : 5)) continue; if (dud || Math.abs(x) >= 4) p.t(cx + x, y, S, x < 0 ? 0.92 : 0.45); else if (x === -2) p.t(cx + x, y, S, 0.7); }
      for (let x = -7; x <= 7; x++) for (let y = 0; y < 3; y++) p.t(cx + x, cy - r - 1 + y, PAL.altin, 0.85 - Math.abs(x + 3) * 0.07 - y * 0.16);
      for (const s of [-1, 1]) for (let i = 0; i < 13; i++) { const u = i / 12, X = cx + s * (r * 0.55 + u * 8 + Math.sin(u * 3) * 3), Y = cy + r * 0.83 + u * r * 0.24; for (let j = 0; j < 3; j++) p.t(X + j * s, Y, PAL.altin, (s < 0 ? 0.85 : 0.55) - j * 0.2); }
      for (const [x, y, s] of M) mum(p, x, y, tas, t, s);
      for (const b of kabarcik) { p.n(b.x, b.y, S[6]); if (b.b) { p.n(b.x + 1, b.y, S[4]); p.n(b.x, b.y + 1, S[4]); p.n(b.x + 1, b.y + 1, S[5]); } }
      if (damla && damla.r > 0.5) { const m = damla.h === null ? S : rampa(damla.h, 62), g = damla.r; for (let j = -Math.ceil(g * 2); j <= g; j++) { const w = j < 0 ? g * (1 + j / (g * 2)) : Math.sqrt(Math.max(0, g * g - j * j)); for (let i = Math.ceil(-w); i <= w; i++) p.t(cx + i, damla.y + j, m, 0.72 - i / g * 0.22); } }
      if (d.goal && d.total >= d.goal) for (let i = 0; i < 10; i++) { const a = i / 10 * TAU + t * 0.3, u = r * (1.12 + 0.07 * Math.sin(t * 2 + i * 2)); if (Math.sin(t * 3 + i * 1.7) > -0.2) p.t(cx + Math.cos(a) * u, cy + Math.sin(a) * u, PAL.altin, 0.95); }
      sayi.yaz(sayYaz(say), !d.goal ? "ml" : `/ ${sayYaz(d.goal)} ml\n${d.total < d.goal ? `${sayYaz(d.goal - d.total)} ml kaldı` : "Bugünlük tamam"}`);
    },
  });
  const ver = k.durum((yeni) => {
    const ilk = !d, once = d; d = yeni;
    for (const [t, b] of turler) b.hidden = !d.kinds.includes(t);
    miktarlar.forEach((b, i) => { if (d.amounts?.[i]) { b.textContent = `${d.amounts[i]} ml`; b.setAttribute("aria-label", `${d.amounts[i]} ml iç`); } });
    alt2.hidden = d.kinds.length < 2; hafta.hidden = !d.week;
    const enc = d.goal || Math.max(...(d.week || []).map((g) => g.ml), 1);
    degistiyse(hafta, [d.week, enc], () => (d.week || []).map((g, i, l) => { const c = el("span", i === l.length - 1 ? "on" : "", el("i"), el("em", "", KISA_GUN[haftaGunu(g.date)])); c.style.setProperty("--d", `${(sinirla(g.ml / enc) * 100).toFixed(0)}%`); c.title = `${g.date.slice(8)}.${g.date.slice(5, 7)}: ${sayYaz(g.ml)} ml`; return c; }));
    if (ilk) { say = d.total; hedef = pay(d); seviye = hedef * 0.6; calka = 0.8; }
    else if (!damla) { hedef = pay(d); if (once.total !== d.total) calka = 1; }
  });
  return { kok, ver };
}
