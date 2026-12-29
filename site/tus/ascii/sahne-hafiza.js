// The memory: a galaxy with an arm for each project and a dim star for each note. What changed lately burns; the one being
// told is ringed and joined to its project's others.
import { TAU, dugme, el, gunAy, karma, kutu, sinirla, tohum, tuval, yakla } from "./sahne-kit.js";

export function sahne({ bas }) {
  const kok = el("div", "sahne bekle hafizali"), bosluk = el("div", "ekran"), liste = el("div", "liste");
  const soru = kutu("hafızada ara"), sil = dugme("cip dar", "×", "aramayı kapat"), arama = el("div", "dizi", soru, sil);
  let ariyor = false, son = null;
  soru.type = "search"; soru.maxLength = 80; sil.hidden = true; soru.dataset.delik = sil.dataset.delik = 0;
  soru.addEventListener("keydown", (e) => { if (e.key !== "Enter" || soru.value.trim().length < 2) return; ariyor = true; bas(sil, "search", { query: soru.value.trim() }); });
  sil.addEventListener("click", () => { ariyor = false; soru.value = ""; sil.hidden = true; liste.classList.remove("bulundu"); k.yenile(); if (son) yaz_(son); });
  kok.append(bosluk, el("div", "yanliste", arama, liste));
  let d = null, don = 0, sec = 0, sonraki = 5, tutuldu = false, yildiz = [], kollar = [], notlar = [], hx = 0, hy = 0;
  const TON = [268, 200, 150, 28, 330, 48, 178, 2, 236, 95, 300, 16, 220, 60];

  function secil(i, elle = false) {
    if (!notlar[i]) return;
    sec = i; tutuldu = elle; sonraki = k.saat + (elle ? 14 : 4.5);
    if (!ariyor) [...liste.children].forEach((b, j) => b.classList.toggle("acik", j === i));
    if (elle) k.dalga(hx, hy, { h: notlar[i].h, guc: 0.3, basik: 1, omur: 0.6 });
    k.calis();
  }
  const yer = (r, a) => { const w = bosluk.offsetWidth, b = bosluk.offsetHeight, R = Math.min(w * 0.5, b * 0.92), A = a + don / (0.35 + r * 0.65), x = Math.cos(A) * r * R, y = Math.sin(A) * r * R * 0.46; return [bosluk.offsetLeft + w / 2 + x * 0.985 + y * 0.18, bosluk.offsetTop + b / 2 + y - x * 0.17, Math.sin(A)]; };

  const k = tuval(kok, {
    hucre: 7.4, fps: 26,
    tikla(x, y) { let en = 900, i = -1; notlar.forEach((n, j) => { const p = yer(n.r, n.a), u = (p[0] - x) ** 2 + (p[1] - y) ** 2; if (u < en) { en = u; i = j; } }); if (i >= 0) secil(i, true); },
    adim(dt) {
      don += dt * 0.05;
      if (k.saat > sonraki && notlar.length && !ariyor) secil((sec + 1) % Math.min(notlar.length, liste.children.length || 1));
      const n = notlar[sec];
      if (n) { const p = yer(n.r, n.a); hx = yakla(hx || p[0], p[0], 8, dt); hy = yakla(hy || p[1], p[1], 8, dt); }
    },
    ciz() {
      if (!d) return;
      const S = k.saat;
      for (const s of yildiz) { const [x, y, z] = yer(s.r, s.a); k.koy(s.v > 0.66 ? "+" : s.v > 0.3 ? "·" : ".", x, y, k.renk(s.h, (0.2 + s.v * 0.42) * (0.82 + z * 0.18), 45)); }
      for (let i = 0; i < 230; i++) { const r = 0.2 * Math.pow(karma(i, 1), 1.4), [x, y] = yer(r, karma(i, 2) * TAU), v = 1 - r / 0.21; k.koy("#%*+=:"[sinirla(Math.floor((1 - v) * 6), 0, 5)], x, y, k.renk(ara_(v), 0.35 + v * 0.65, 55)); }
      const n = notlar[sec];
      if (n) for (const m of notlar) if (m !== n && m.project && m.project === n.project) { const p = yer(m.r, m.a); k.cizgi(hx, hy, p[0], p[1], k.renk(n.h, 0.42, 50), "·"); }
      notlar.forEach((m, i) => { const [x, y] = yer(m.r, m.a), v = 1 - i / notlar.length * 0.55; k.koy(i < 8 ? "@" : "*", x, y, k.renk(m.h, v, 85)); });
      if (n) {
        for (let i = 0; i < 22; i++) { const a = i / 22 * TAU + S * 0.8; k.koy(i % 2 ? "·" : "-", hx + Math.cos(a) * 15, hy + Math.sin(a) * 11, k.renk(n.h, 0.95, 80)); }
        const yazi = n.project || "genel", X = sinirla(hx + 20, 0, bosluk.offsetLeft + bosluk.offsetWidth - yazi.length * 7); const Y = Math.max(hy - 14, bosluk.offsetTop + 3 + 7.8 * k.hh); k.sil(X - 2, Y - 6, yazi.length * 6.8, 8); k.yaz(yazi, X, Y, 11, k.renk(n.h, 1, 60));
      }
      k.rakam(d.total, bosluk.offsetLeft + 3, bosluk.offsetTop + 3, k.renk(268, 1, 45), { bos: true });
      k.sil(0, bosluk.offsetTop + 3 + 5.6 * k.hh, 150, k.hh * 0.9);
      k.yaz(`not · ${d.skills} beceri · ${d.rules} kural`, bosluk.offsetLeft + 4, bosluk.offsetTop + 3 + 6.3 * k.hh, 11, k.renk(268, 0.8, 25));
    },
  });
  const ara_ = (v) => 268 + (1 - v) * -60;
  const ver = k.durum((yeni) => {
    if (!yeni.hits) return yaz_(yeni);
    d ||= yeni;
    if (!ariyor) return;
    sil.hidden = false; liste.classList.add("bulundu");
    liste.replaceChildren(...(yeni.hits.length ? yeni.hits.map((x) => el("div", "bulgu", el("div", "ink", x.name, x.project && el("span", "soz kucukyazi", ` ${x.project}`)), el("div", "soz kucukyazi", x.text))) : [el("div", "soz", "Bulunamadı")]));
  });
  function yaz_(yeni) {
    d = son = yeni;
    kollar = d.projects;
    const toplam = kollar.reduce((t, p) => t + p.count, 0) || 1, kac = 3;
    yildiz = [];
    kollar.forEach((p, i) => { for (let n = 0; n < Math.min(p.count, 120); n++) { const r = 0.2 + 0.8 * Math.sqrt(karma(n, i, 1)); yildiz.push({ r, a: (i % kac) / kac * TAU + r * 4.2 + (karma(n, i, 2) + karma(n, i, 4) - 1) * 0.55, h: TON[i % TON.length], v: 0.35 + karma(n, i, 3) * 0.65 }); } });
    for (let n = 0; n < 520; n++) { const r = 0.16 + 0.86 * Math.pow(karma(n, 60), 0.8); yildiz.push({ r, a: (n % kac) / kac * TAU + r * 4.2 + (karma(n, 61) + karma(n, 62) - 1) * 0.62, h: 262 - r * 50, v: karma(n, 63) * 0.4 }); }
    for (let n = 0; n < Math.min(140, Math.max(0, d.total - toplam)); n++) yildiz.push({ r: 0.2 + 0.8 * karma(n, 77), a: karma(n, 78) * TAU, h: 268, v: karma(n, 79) * 0.6 });
    notlar = d.notes.map((n) => { const i = kollar.findIndex((p) => p.name === n.project), s = tohum(n.name) | 0, r = 0.32 + 0.64 * karma(s, 5); return { ...n, r, a: (i < 0 ? karma(s, 6) : (i % kac) / kac) * TAU + r * 4.2 + (karma(s, 7) - 0.5) * 0.5, h: i < 0 ? 268 : TON[i % TON.length] }; });
    if (!ariyor) liste.replaceChildren(...notlar.slice(0, 18).map((n, i) => { const b = dugme("yalin not", el("span", "tek", n.name)); b.append(el("span", "", gunAy(n.date))); b.style.setProperty("--hat", `hsl(${n.h} 55% 55%)`); b.addEventListener("click", () => secil(i, true)); return b; }));
    secil(Math.min(sec, notlar.length - 1), tutuldu);
  }
  return { kok, ver };
}
