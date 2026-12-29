// The memory: a library, a case of shelves for each project and a book for each note. What changed lately glows; the librarian
// walks to the one that is being told and lights it.
import { TAU, dugme, el, gunAy, gurultu, karma, kutu, sinirla, tohum, yakla } from "./sahne-kit.js";
import { PAL, bay, gezgin, isikli, mum, piksel, rampa, sayac, sicaklik } from "./piksel.js";


export function sahne({ bas }) {
  const kok = el("div", "sahne bekle hafizali"), ekran = el("div", "ekran"), liste = el("div", "liste"), sayi = sayac(), tabela = el("div", "levha tabela");
  kok.style.setProperty("--ton", 34); tabela.setAttribute("aria-hidden", "true"); tabela.hidden = true;
  const soru = kutu("Hafızada ara"), sil = dugme("dar", "✕", "aramayı kapat"), bulgu = el("div", "bulgular");
  let ariyor = false;
  soru.type = "search"; soru.maxLength = 80; sil.hidden = true; bulgu.hidden = true;
  soru.addEventListener("keydown", async (e) => { if (e.key !== "Enter" || soru.value.trim().length < 2) return; ariyor = true; await bas(sil, "search", { query: soru.value.trim() }); });
  sil.addEventListener("click", () => { ariyor = false; soru.value = ""; ara_(); });
  /** What a search found, in place of the list. */
  function ara_() {
    sil.hidden = !ariyor; const var_ = ariyor && d?.hits;
    liste.hidden = Boolean(var_); bulgu.hidden = !var_;
    if (var_) bulgu.replaceChildren(...(d.hits.length ? d.hits.map((x) => el("div", "bulguk", el("div", "ink", x.name, x.project ? el("span", "soz kucukyazi", ` ${x.project}`) : null), el("div", "soz kucukyazi", x.text))) : [el("div", "soz", "Bulunamadı")]));
  }
  kok.append(ekran, sayi.kutu, tabela, el("div", "yanliste", el("div", "dizi arama", soru, sil), bulgu, liste));
  let d = null, sec = 0, sonraki = 5, tutuldu = false, kollar = [], notlar = [], hx = 20, yon = 1, varis = 0, adimSay = 0;
  const TON = [268, 200, 150, 28, 330, 48, 178, 2, 236, 95, 300, 16, 220, 60];

  function secil(i, elle = false) {
    if (!notlar[i]) return;
    sec = i; tutuldu = elle; sonraki = k.saat + (elle ? 14 : 4.5);
    [...liste.children].forEach((b, j) => b.classList.toggle("acik", j === i));
    k.calis();
  }

  const k = piksel(kok, {
    yer: () => ({ x: ekran.offsetLeft, y: ekran.offsetTop, en: ekran.offsetWidth, boy: ekran.offsetHeight }), fps: 14,
    tikla(x, y) { let en = 400, i = -1; notlar.forEach((n, j) => { const p = yer(n), u = (p.x - x) ** 2 + (p.y - y) ** 2; if (u < en) { en = u; i = j; } }); if (i >= 0) secil(i, true); },
    dur() { const n = notlar[sec]; if (n) { hx = yer(n).x - 12; varis = 1; } },
    adim(dt) {
      if (k.saat > sonraki && notlar.length) secil((sec + 1) % Math.min(notlar.length, liste.children.length || 1));
      const n = notlar[sec]; if (!n) return;
      const h = yer(n).x + (yer(n).x > hx ? -12 : 12), u = h - hx; if (Math.abs(u) > 1.5) { yon = Math.sign(u); hx += yon * Math.min(Math.abs(u), (26 + Math.abs(u) * 0.5) * dt); adimSay += dt * 9; varis = yakla(varis, 0, 9, dt); } else { yon = Math.sign(yer(n).x - hx) || 1; varis = yakla(varis, 1, 4, dt); }
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, { raf, kac, x0, en, ust, zem } = dolap(), q = Math.floor(t * 6) % 3, I = [[x0 - 9, zem - 24], [x0 + kac * en + 8, zem - 20]].filter((m) => m[0] > 3 && m[0] < W - 3), n = notlar[sec], sp = n ? yer(n) : null, EN = Math.max(...kollar.map((c) => c.count), 1);
      k.arka(`raf ${q} ${kac} ${d.total}`, (a) => {
        const S = I.map((m) => [m[0], m[1] - 5, 0.8 + q * 0.07, 700]).concat(Array.from({ length: Math.ceil(kac / 3) }, (_, i) => [x0 + en * (i * 3 + 1.5), ust - 6, 0.5 + q * 0.04, 900])), amb = k.acik() ? 0.8 : 0.42;
        for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
          const s = sicaklik(S, x, y), c = Math.floor((x - x0) / en), ix = x - x0 - c * en, icinde = c >= 0 && c < kac && y >= ust && y < zem;
          if (y >= zem) { isikli(a, x, y, (y - zem < 1 ? 0.7 : 0.34) + (gurultu(x * 0.06, y * 1.1) - 0.5) * 0.24, amb, s); continue; }
          if (!icinde) { const su = Math.abs(((x - x0) % en + en) % en - en / 2) < 2.5; isikli(a, x, y, y < ust ? (y > ust - 3 ? 0.62 : su ? 0.4 : 0.2 + 0.1 * gurultu(x * 0.2, y * 0.2)) : 0.3 + 0.1 * gurultu(x * 0.2, y * 0.3), amb, s); continue; }
          if (ix < 2 || ix >= en - 1) { isikli(a, x, y, ix < 1 ? 0.74 : 0.5, amb, s); continue; }
          const r = Math.floor((y - ust) / raf), iy = (y - ust) % raf; if (iy >= raf - 2) { isikli(a, x, y, iy === raf - 2 ? 0.78 : 0.42, amb, s); continue; }
          const pr = kollar[c], satir = Math.floor((zem - ust) / raf), yuvalar = satir * Math.floor((en - 3) / 3), no = (satir - 1 - r) * Math.floor((en - 3) / 3) + Math.floor((ix - 2) / 3), dolu = pr && no < dolu_(c, yuvalar, EN), boy = raf - 4 - Math.floor(karma(no, c, 2) * 4);
          if (!dolu || iy < raf - 2 - boy) { isikli(a, x, y, 0.07, amb, s); continue; }
          const kx = (ix - 2) % 3, v = (0.2 + karma(no, c, 3) * 0.26 + (kx === 0 ? 0.13 : kx === 2 ? -0.1 : 0) + ((iy - (raf - 2 - boy)) === 2 ? 0.16 : 0)) * (0.62 + Math.min(1, s) * 0.75 + (amb - 0.42) * 0.4); a.t(x, y, rampa(TON[c % TON.length] + (karma(no, c, 4) - 0.5) * 26, 44), v);
        }
      });
      for (const m of I) mum(p, Math.round(m[0]), Math.round(m[1]), zem, t, m[0], true, 7);
      for (let i = 0; i < Math.ceil(kac / 3); i++) { const x = Math.round(x0 + en * (i * 3 + 1.5)); p.cizgi(x, 0, x, ust - 13, PAL.altin, 0.36); p.kare(x - 5, ust - 9, 11, 1, PAL.altin, 0.62); for (const e of [-5, 0, 5]) { p.kare(x + e, ust - 11, 1, 2, PAL.mum, 0.8); p.t(x + e, ust - 12, PAL.ates, 0.86); p.t(x + e, ust - 13 - (Math.sin(t * 9 + e) > 0 ? 1 : 0), PAL.ates, 0.6); } }
      notlar.forEach((x, i) => { if (i === sec) return; const y = yer(x), v = 0.62 + 0.2 * Math.sin(t * 1.6 + i); for (let j = 0; j < y.boy; j++) for (let e = 0; e < 2; e++) p.t(y.sol + e, y.alt - j, x.h, v - e * 0.14); });
      if (sp) {
        const o = varis, r = 11; for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) { const u = Math.hypot(i, j) / r; if (u < 1 && bay(sp.x + i, sp.y + j + 100) < (1 - u) * 0.8 * o) p.t(sp.x + i, sp.y + j, PAL.sicak, 0.5 + 0.45 * (1 - u)); }
        const Y = Math.round(sp.alt + o * 2), g = 1 + o; for (let j = 0; j < sp.boy + o; j++) for (let e = -g; e < 2 + g; e++) p.t(sp.sol + e, Y - j, n.h, (e < 0 ? 0.92 : 0.74) - (j % 4 === 2 ? 0.2 : 0));
        for (let i = 0; i < 5; i++) { const a = t * 0.8 + i / 5 * TAU; if (o > 0.6 && Math.sin(t * 3 + i * 2) > -0.3) p.t(sp.x + Math.cos(a) * 9, sp.y + Math.sin(a) * 8, PAL.altin, 0.95); }
      }
      gezgin(p, Math.round(hx), Math.min(H - 1, zem + 5), varis > 0.5 ? 0 : adimSay, yon, 1, t);
      tabela.hidden = !n || varis < 0.4 || H < 80;
      if (n && sp) { const ad = n.project || "genel"; if (tabela.textContent !== ad) tabela.textContent = ad; const w = tabela.offsetWidth; tabela.style.transform = `translate(${ekran.offsetLeft + Math.round(sinirla(sp.x * 2 - w / 2, 2, W * 2 - w - 2))}px, ${ekran.offsetTop + Math.round(sp.y * 2 + (sp.y > H * 0.5 ? -44 : 24))}px)`; }
      sayi.yaz(d.total, `not · ${d.skills} beceri · ${d.rules} kural`);
    },
  });
  /** How many places of a case hold a book. */
  const dolu_ = (c, yuvalar, EN) => Math.max(3, Math.floor(yuvalar * Math.pow((kollar[c]?.count || 0) / EN, 0.42)));
  /** The cases: how many fit, how wide, and where their shelves are. */
  function dolap() { const { W, H } = k, kac = Math.max(1, Math.min(kollar.length || 1, Math.floor((W - 30) / 17))), en = Math.min(34, Math.floor((W - 30) / kac)), zem = Math.round(H * 0.9), raf = 13, sat = Math.max(1, Math.floor((zem - 30) / raf)), ust = zem - sat * raf; return { kac, en, zem, raf, ust, sat, x0: Math.round((W - kac * en) / 2) }; }
  /** Where a note's book stands. */
  function yer(n) { const { kac, en, raf, ust, sat, x0 } = dolap(), c = (n.c < 0 ? Math.floor(karma(n.s, 6) * kac) : n.c % kac), y = Math.floor((en - 3) / 3), no = Math.floor(karma(n.s, 5) * Math.min(sat * y, dolu_(c, sat * y, Math.max(...kollar.map((x) => x.count), 1)))), i = no % y, r = sat - 1 - Math.floor(no / y), sol = x0 + c * en + 2 + i * 3, alt = ust + (r + 1) * raf - 3; return { sol, alt, boy: 9, x: sol + 1, y: alt - 4 }; }
  const ver = k.durum((yeni) => {
    if (yeni.hits && d) { d = { ...d, hits: yeni.hits }; return ara_(); }   // what was found: the library stays as it is
    d = yeni;
    kollar = d.projects;
    notlar = d.notes.map((n) => { const c = kollar.findIndex((p) => p.name === n.project), ton = c < 0 ? 42 : TON[c % TON.length]; return { ...n, c, s: Math.floor(tohum(n.name) * 13), ton, h: rampa(ton, 70) }; });
    liste.replaceChildren(...notlar.slice(0, 18).map((n, i) => { const b = dugme("yalin not", el("span", "tek", n.name)); b.append(el("span", "", gunAy(n.date))); b.style.setProperty("--ton", n.ton); b.classList.add("tonlu"); b.addEventListener("click", () => secil(i, true)); return b; }));
    secil(Math.min(sec, notlar.length - 1), tutuldu);
    ara_();
  });
  return { kok, ver };
}
